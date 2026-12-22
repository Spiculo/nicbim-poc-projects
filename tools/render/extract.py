"""An IFC model as a render scene: meshes once, instances with their type, for tools/render/scene.py (Blender).

    tools/nbkit/run tools/render/extract.py model.ifc scene.npz [catalogue.json]

Every element keeps its GlobalId, class, name, storey, renovation status and entourage tag, so the renderer can swap
an entourage type for a better one, hide a class, or cut a floor away. People are left out (decision P34).
"""
from __future__ import annotations

import json
import multiprocessing
import pathlib
import sys

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element as E
import numpy as np

import ifcfix

def finishes(f, styles_of):
    """Material name -> "surface|r,g,b|transparency": the surface NicBim gives the material."""
    out = {}
    for m in f.by_type("IfcMaterial"):
        for r in m.HasRepresentation or ():
            for q in r.Representations:
                for it in q.Items:
                    for st in it.Styles or ():
                        if st.is_a("IfcSurfaceStyle") and st.Name in styles_of:
                            out[m.Name] = "{}|{:.3f},{:.3f},{:.3f}|{:.2f}".format(st.Name, *styles_of[st.Name])
    return out


def layered(e, finish):
    """(finish on the -Y or bottom side, finish on the +Y or top side) of a wall or slab made of layers. The export
    gives these elements no surface of their own, only the one of each layer's material."""
    m = E.get_material(e)
    if m is None or not m.is_a("IfcMaterialLayerSetUsage"):
        if m is None or not m.is_a("IfcMaterialLayerSet"):
            return None
        names, up = [x.Material.Name for x in m.MaterialLayers if x.Material], True
    else:
        names, up = [x.Material.Name for x in m.ForLayerSet.MaterialLayers if x.Material], m.DirectionSense == "POSITIVE"
    if not names:
        return None
    a, b = finish.get(names[0]), finish.get(names[-1])
    if e.is_a("IfcSlab") or e.is_a("IfcRoof") or e.is_a("IfcCovering"):
        if b and b.split("|")[0].lower() in ("brick", "generic", "timber - structural"):
            b = "Ceiling white|0.930,0.915,0.885|0.00"   # a ceiling is plastered under its structure
        return b, a                                      # the first layer of a floor is its finish, on top
    return (a, b) if up else (b, a)


SKIP = ("IfcSpace", "IfcOpeningElement", "IfcAnnotation", "IfcGrid", "IfcVirtualElement", "IfcSite")


def room_lights(f, step=4.0):
    """One lamp under the ceiling every `step` metres of each room: [x, y, z]. A building in use has its lights on, and
    without them its glass is black from the street."""
    from shapely import make_valid
    from shapely.geometry import Point, Polygon
    from shapely.ops import unary_union
    s, out = ifcopenshell.geom.settings(), []
    s.set("use-world-coords", True)
    rooms = f.by_type("IfcSpace")
    if not rooms:
        return out
    it = ifcopenshell.geom.iterator(s, f, 4, include=rooms)
    ok = it.initialize()
    while ok:
        g = it.get().geometry
        v, t = np.array(g.verts).reshape(-1, 3), np.array(g.faces).reshape(-1, 3)
        parts = [Polygon(v[q][:, :2]) for q in t]
        area = unary_union([make_valid(q) for q in parts if q.area > 1e-4])
        if not area.is_empty and v[:, 2].max() - v[:, 2].min() > 1.8:
            x0, y0, x1, y1 = area.bounds
            z, inner, n = float(v[:, 2].max()) - .25, area.buffer(-.5), 0
            for i in range(max(1, round((x1 - x0) / step))):
                for j in range(max(1, round((y1 - y0) / step))):
                    q = Point(x0 + (i + .5) * (x1 - x0) / max(1, round((x1 - x0) / step)), y0 + (j + .5) * (y1 - y0) / max(1, round((y1 - y0) / step)))
                    if inner.contains(q):
                        out.append([q.x, q.y, z])
                        n += 1
            if not n:
                q = area.representative_point()
                out.append([q.x, q.y, z])
        ok = it.next()
    return out


def main(src: str, out: str, catalogue: str | None) -> None:
    f = ifcopenshell.open(src)
    ifcfix.repair(f)
    cat = json.loads(pathlib.Path(catalogue).read_text()) if catalogue else {}
    people = {k for k, v in cat.items() if v["kind"] == "person"}
    styles, colours = {}, {}                             # the rendering entity's id -> the NicBim surface's name
    for st in f.by_type("IfcSurfaceStyle"):
        for r in st.Styles or ():
            styles[str(r.id())] = st.Name or ""
            if r.is_a("IfcSurfaceStyleShading") and r.SurfaceColour:
                c = r.SurfaceColour
                colours[st.Name] = (c.Red, c.Green, c.Blue, float(r.Transparency or 0) if hasattr(r, "Transparency") else 0.0)
    finish = finishes(f, colours)
    faces, white = {}, set()
    info, include = {}, []
    left = 0
    for e in f.by_type("IfcProduct"):
        if not e.Representation or any(e.is_a(c) for c in SKIP):
            continue
        t = E.get_type(e)
        tag = (t.Tag if t is not None and hasattr(t, "Tag") else None) or ""
        if tag in people or (e.Name or "").lower() == "person":
            left += 1
            continue
        st = E.get_container(e)
        status, face = "", ""
        for name, ps in E.get_psets(e, psets_only=True).items():
            if name == "KIMBIM_Surfaces":                # a surface the architect put on the whole element
                face = ps.get("All faces") or ""
            if isinstance(ps, dict) and ps.get("Status"):
                s = ps["Status"]
                status = str(s[0] if isinstance(s, (list, tuple)) else s)
        info[e.id()] = [e.GlobalId, e.is_a(), e.Name or "", st.Name if st is not None else "", status, tag,
                        (t.Name if t is not None else "") or "",
                        "{}|{:.3f},{:.3f},{:.3f}|{:.2f}".format(face, *colours.get(face, (.7, .7, .7, 0))) if face else ""]
        if e.is_a("IfcSlab") and ((t.Name if t is not None else "") or "").lower().startswith(("slab", "floor", "oak floor", "marble", "vaulted", "terrazzo")):
            white.add(e.id())
        if not tag:
            two = layered(e, finish)
            if two:
                faces[e.id()] = two
        include.append(e)
    s = ifcopenshell.geom.settings()
    s.set("weld-vertices", False)
    s.set("mesher-linear-deflection", 0.02)
    it = ifcopenshell.geom.iterator(s, f, max(2, multiprocessing.cpu_count() - 2), include=include)
    meshes, order, inst, mats = {}, [], [], {}
    V, F, M, vo, fo = [], [], [], [0], [0]
    ok = it.initialize()
    while ok:
        shape = it.get()
        g = shape.geometry
        two = faces.get(shape.id)
        key_ = (g.id, two, shape.id in white)
        if key_ not in meshes:
            v = np.array(g.verts, np.float32).reshape(-1, 3)
            t = np.array(g.faces, np.int32).reshape(-1, 3)
            names = []
            for m in g.materials:
                name = getattr(m, "name", "") or "Generic"
                name = styles.get(name.rsplit("-", 1)[-1], name)
                c = m.diffuse
                rgb = [c.r(), c.g(), c.b()] if hasattr(c, "r") and callable(c.r) else [c.r, c.g, c.b]
                tr = m.transparency if m.has_transparency else 0.0
                key = f"{name}|{rgb[0]:.3f},{rgb[1]:.3f},{rgb[2]:.3f}|{0.0 if tr != tr else tr:.2f}"
                names.append(mats.setdefault(key, len(mats)))
            ids = np.array(g.material_ids, np.int32)
            mm = np.array([names[i] if 0 <= i < len(names) else mats.setdefault("Generic|0.8,0.8,0.8|0.00", len(mats))
                           for i in ids], np.int32) if len(ids) else np.zeros(len(t), np.int32)
            if two and any(n.split("|")[0].startswith(("Ifc", "DefaultMaterial")) for n in (list(mats)[i] for i in set(mm.tolist()))):
                n = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
                n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
                ax = n[:, 1] if f.by_id(shape.id).is_a("IfcWall") else n[:, 2]
                lo, hi = (mats.setdefault(x or "Generic|0.8,0.8,0.8|0.00", len(mats)) for x in two)
                mm = np.where(ax > .5, hi, lo).astype(np.int32)
            if shape.id in white:                         # rooms have a white ceiling; canopies and balconies stay as they are
                n = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
                n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
                bare = np.array([not any(w in q.split("|")[0].lower() for w in ("oak", "timber")) for q in mats])[mm]
                mm = np.where((n[:, 2] < -.7) & bare, mats.setdefault("Ceiling white|0.930,0.915,0.885|0.00", len(mats)), mm).astype(np.int32)
            meshes[key_] = len(order)
            order.append(key_)
            V.append(v); F.append(t); M.append(mm)
            vo.append(vo[-1] + len(v)); fo.append(fo[-1] + len(t))
        m = np.array(shape.transformation.matrix, np.float64).reshape(4, 4).T
        inst.append((meshes[key_], m, info[shape.id]))
        ok = it.next()
    np.savez_compressed(out, v=np.concatenate(V), f=np.concatenate(F), m=np.concatenate(M), vo=np.array(vo), fo=np.array(fo),
                        mesh=np.array([i[0] for i in inst]), matrix=np.array([i[1] for i in inst]),
                        info=np.array(json.dumps([i[2] for i in inst])), materials=np.array(json.dumps(list(mats))), lamps=np.array(room_lights(f), np.float32).reshape(-1, 3))
    print(f"{src}: {len(inst)} elements, {len(order)} meshes, {fo[-1]} triangles, {len(mats)} materials; "
          f"{left} people left out")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
