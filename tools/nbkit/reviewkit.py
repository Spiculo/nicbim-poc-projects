"""Tools for the integral review of the POC projects (decisions P34 to P36): used by projects/*/scripts/review.py.

- clean(s): takes out the people, the parked cars, the street trees and the loose furniture of the old "life" stages
- city(s): the measured city (tools/geo/context.py) in place of the old blocks
- door(s, level, p, ...): a door in the wall that passes at a point
- furnish(s, level, name, use): furnishes the rooms of a name with layout.py, from their real outline, doors, windows
- doors(level), windows(level), rooms(level): what the model holds, in metres
"""
from __future__ import annotations

import collections
import json

import ifcopenshell.geom
import ifcopenshell.util.element as E
import ifcopenshell.util.placement as P
import numpy as np
from shapely.geometry import MultiPoint, Point, Polygon

import layout as LAY
from nbkit import ToolError

PEOPLE, TREES, FURNITURE = {"person"}, {"tree"}, {"furniture", "street"}


def model():
    from kimbim import app_bridge as B
    return B._model


def storey(e):
    st = E.get_container(e)
    if st is None and e.is_a("IfcSpace"):
        st = E.get_aggregate(e)
    return st.Name if st is not None else ""


def status(e):
    from kimbim import renovation as R
    return R.status_of(e)


def tag_of(e):
    return next((r.RelatingType.Tag for r in getattr(e, "IsTypedBy", None) or () if r.RelatingType), None) or ""


def type_name(e):
    return next((r.RelatingType.Name for r in getattr(e, "IsTypedBy", None) or () if r.RelatingType), None) or ""


def xyz(e):
    m = P.get_local_placement(e.ObjectPlacement)
    return m[0][3] / 1000.0, m[1][3] / 1000.0, m[2][3] / 1000.0


def on(level, cls="IfcProduct", live=True):
    """The elements of a class on a level (without the ones to demolish)."""
    return [e for e in model().by_type(cls) if storey(e) == level and not (live and status(e) == "demolish")]


def _box(f, w, d, h):
    """The shape of an opening: a box from the wall's face, in millimetres."""
    pts = f.create_entity("IfcCartesianPointList2D", [(0.0, 0.0), (0.0, d), (w, d), (w, 0.0), (0.0, 0.0)])
    area = f.create_entity("IfcArbitraryClosedProfileDef", "AREA", None, f.create_entity("IfcIndexedPolyCurve", pts, None, False))
    at = f.create_entity("IfcAxis2Placement3D", f.create_entity("IfcCartesianPoint", (0.0, 0.0, 0.0)))
    solid = f.create_entity("IfcExtrudedAreaSolid", area, at, f.create_entity("IfcDirection", (0.0, 0.0, 1.0)), h)
    return f.create_entity("IfcShapeRepresentation", _context(f, "Body"), "Body", "SweptSolid", [solid])


def _context(f, name, view="MODEL_VIEW"):
    subs = [c for c in f.by_type("IfcGeometricRepresentationSubContext") if c.ContextIdentifier == name]
    return next((c for c in subs if c.TargetView == view), subs[0])


def _thick(wall):
    """A wall's thickness in millimetres, from its layers."""
    m = E.get_material(wall, should_skip_usage=True)
    if m is None or not m.is_a("IfcMaterialLayerSet"):
        raise ValueError(f"no layers: {wall.Name}")
    return sum(q.LayerThickness for q in m.MaterialLayers)


def bare(f):
    """The elements that should have a shape and have none (a stair or a ramp has its shape in its parts)."""
    return [e for e in f.by_type("IfcElement") if not e.Representation and not e.IsDecomposedBy and e.is_a() not in ("IfcStair", "IfcRamp", "IfcElementAssembly")]


def _bring(f, old, e):
    """An older model's shape of the same element, with its colours, for this model."""
    shapes = []
    for r in e.Representation.Representations:
        new = f.add(r)
        for sub, had in [(new, r)] + [(f.add(x), x) for x in old.traverse(r) if x.is_a("IfcShapeRepresentation") and x != r]:
            c = had.ContextOfItems
            if c.is_a("IfcGeometricRepresentationSubContext"):
                sub.ContextOfItems = _context(f, c.ContextIdentifier, c.TargetView)
        for x in old.traverse(r):
            for st in getattr(x, "StyledByItem", None) or ():
                item = f.add(x)
                if not item.StyledByItem:
                    styles = [next((q for q in f.by_type(y.is_a()) if q.Name == y.Name), None) or f.add(y) for y in st.Styles]
                    f.create_entity("IfcStyledItem", item, styles, st.Name)
        # its own list of items: no two elements share a shape
        shapes.append(f.create_entity("IfcShapeRepresentation", new.ContextOfItems, new.RepresentationIdentifier, new.RepresentationType, new.Items))
    return f.create_entity("IfcProductDefinitionShape", None, None, shapes)


def mend(s, slug):
    """Elements that lost their shape get it back (finding F53): from the newest backup that has it, or, for an opening and its
    door or window, drawn again from its size."""
    import glob
    import os

    import ifcopenshell
    from kimbim import app_bridge as B
    from kimbim import authoring as A
    f = model()
    lost = {e.GlobalId: e for e in bare(f)}
    if not lost:
        return print("mended: no element without a shape", flush=True)
    home = os.path.expanduser("~/nicbim-projects-backup/")
    files = [d + "/.kimbim/working.ifc" for d in glob.glob(home + f"before-*/{slug}") + glob.glob(home + slug + "-*")]
    files = sorted((x for x in files if os.path.exists(x)), key=os.path.getmtime, reverse=True)

    def action():
        back, drawn, hosts = 0, 0, []
        for path in files:
            if not lost:
                break
            old = ifcopenshell.open(path)
            for g in list(lost):
                try:
                    e = old.by_guid(g)
                except RuntimeError:
                    continue
                if e.Representation:
                    lost[g].Representation = _bring(f, old, e)
                    hosts.append(lost.pop(g))
                    back += 1
        for g, e in list(lost.items()):
            if e.is_a("IfcOpeningElement") and e.HasFillings and e.VoidsElements:
                d = e.HasFillings[0].RelatedBuildingElement
                r = _box(f, d.OverallWidth, _thick(e.VoidsElements[0].RelatingBuildingElement) + 20.0, d.OverallHeight)
            elif e.is_a() in ("IfcDoor", "IfcWindow"):
                r = A._filling_representation(e.is_a()[3:].lower(), E.get_type(e), e.OverallWidth / 1000.0, e.OverallHeight / 1000.0)
            else:
                continue
            e.Representation = f.create_entity("IfcProductDefinitionShape", None, None, [r])
            hosts.append(lost.pop(g))
            drawn += 1
        guids = [x.VoidsElements[0].RelatingBuildingElement.GlobalId if x.is_a("IfcOpeningElement") else x.GlobalId for x in hosts]
        print(f"mended: {back} from a backup, {drawn} drawn again, {len(lost)} left: {[e.Name for e in lost.values()][:8]}", flush=True)
        return len(hosts), list(dict.fromkeys(guids)), []
    with s.milestone("Shapes that were lost come back", "Elements that shared one shape lost it when one of them was deleted. Each has its own shape now."):
        B._run(action)


def delete(s, guids):
    guids = [g for g in dict.fromkeys(guids) if g]
    for i in range(0, len(guids), 200):
        s.t("elements.delete", elements=guids[i:i + 200])
    return len(guids)


def clean(s, site, keep=(), furniture=True, plants=False, levels=None):
    """Delete the people, vehicles, loose furniture and the trees outside the site polygon (the renderer and the drawings
    take those from the survey). `keep`: tags that stay."""
    area = Polygon(site)
    gone, count = [], collections.Counter()
    for e in model().by_type("IfcProduct"):
        t = tag_of(e)
        if t not in s.catalogue or t in keep or levels and storey(e) not in levels:
            continue
        kind = s.catalogue[t]["kind"]
        x, y, _ = xyz(e)
        if kind in PEOPLE or kind == "vehicle" or kind in TREES and not area.contains(Point(x, y)) or furniture and kind in FURNITURE or plants and kind == "plant":
            gone.append(e.GlobalId)
            count[kind] += 1
    delete(s, gone)
    print("cleaned", dict(count), flush=True)
    return count


def city(s, folder, level, layer="C-CONTEXT"):
    """The old context blocks out, the measured ones in."""
    old = [e.GlobalId for e in model().by_type("IfcBuildingElementProxy") if (e.Name or "") == "Context buildings"]
    delete(s, old)
    s.mesh(level, folder / "buildings.obj", "Context buildings", "Context", layer)
    print("city", len(old), "block meshes replaced", flush=True)


def site_plan(s, b):
    """The site map on A-100, drawn again to fill the sheet (the old picture comes off)."""
    for it in s.t("sheets.get", sheet="A-100").get("symbols", []):
        if it.get("kind") in ("image", "picture"):
            s.t("sheets.remove_item", sheet="A-100", item="symbol", id=it["id"])
    s.t("sheets.place_picture", sheet="A-100", path=str(b.site_plan_png()), at=[20, 20], width=800)


# ---------------------------------------------------------------- what the model holds

def _opening(e):
    """(middle x, y), width of a door or a window."""
    m = np.array(P.get_local_placement(e.ObjectPlacement))
    w = float(e.OverallWidth or 1000) / 1000
    p = m[:2, 3] / 1000 + m[:2, 0] * w / 2
    return (float(p[0]), float(p[1])), w


def doors(level):
    return [_opening(e) for e in on(level, "IfcDoor")]


def windows(level):
    return [_opening(e) for e in on(level, "IfcWindow")]


def outline(space):
    """A room's floor outline (world metres), from the profile it is extruded from."""
    m = np.array(P.get_local_placement(space.ObjectPlacement))
    for rep in space.Representation.Representations:
        for it in rep.Items:
            while it.is_a("IfcBooleanResult"):
                it = it.FirstOperand
            if not it.is_a("IfcExtrudedAreaSolid"):
                continue
            k = m @ np.array(P.get_axis2placement(it.Position)) if it.Position else m
            c = getattr(it.SweptArea, "OuterCurve", None)
            if c is None:
                x, y = it.SweptArea.XDim / 2, it.SweptArea.YDim / 2
                pts = [(-x, -y), (x, -y), (x, y), (-x, y)]
            elif c.is_a("IfcPolyline"):
                pts = [q.Coordinates[:2] for q in c.Points]
            else:
                pts = [q[:2] for q in c.Points.CoordList]
            w = [(k @ np.array([q[0], q[1], 0, 1]))[:2] / 1000 for q in pts]
            p = Polygon(w).buffer(0)
            return max(p.geoms, key=lambda q: q.area) if p.geom_type == "MultiPolygon" else p
    raise ValueError(f"no outline for {space.LongName or space.Name}")


def rooms(level, name=None):
    """[(space, outline)]"""
    return [(e, outline(e)) for e in on(level, "IfcSpace", live=False) if name is None or name in (e.Name, e.LongName)]


def walls_plan(level):
    """The walls of a level as plan rectangles (a room's outline can lie inside a thick wall)."""
    st = ifcopenshell.geom.settings()
    st.set("use-world-coords", True)
    st.set("disable-opening-subtractions", True)
    out = []
    for e in on(level, "IfcWall"):
        try:
            v = np.array(ifcopenshell.geom.create_shape(st, e).geometry.verts).reshape(-1, 3)
            out.append(MultiPoint(v[:, :2]).minimum_rotated_rectangle)
        except RuntimeError:
            continue
    return [q for q in out if q.geom_type == "Polygon"]


def solids(level, up=0.0):
    """Plan boxes of what already stands on a floor: columns, shafts, counters, planters, stairs. `up`: the floor's height
    over the level (a deck, a raised floor)."""
    st = ifcopenshell.geom.settings()
    st.set("use-world-coords", True)
    z = next(float(q.Elevation or 0) / 1000 for q in model().by_type("IfcBuildingStorey") if q.Name == level) + up
    out = []
    for cls in ("IfcColumn", "IfcWall", "IfcSlab", "IfcStairFlight", "IfcStair", "IfcRailing", "IfcSanitaryTerminal", "IfcMember"):
        for e in on(level, cls):
            try:
                v = np.array(ifcopenshell.geom.create_shape(st, e).geometry.verts).reshape(-1, 3)
            except RuntimeError:
                continue
            lo, hi = v[:, 2].min(), v[:, 2].max()
            if hi > z + .15 and lo < z + 1.8:
                out.append(MultiPoint(v[(v[:, 2] > z + .1)][:, :2]).minimum_rotated_rectangle.buffer(.03))
    return out


def furnish(s, level, name, use, n=None, pick=None, keep=(), z=0.0, blocks=None):
    """Furnish the rooms with a name. `pick`: only these numbers, in the order of the model. Returns the pieces placed."""
    d, w = doors(level), windows(level)
    blocks = solids(level, z) if blocks is None else blocks
    total, walls = 0, walls_plan(level)
    for k, (sp, poly) in enumerate(rooms(level, name)):
        if pick is not None and k not in pick:
            continue
        for q_ in walls:
            if q_.intersects(poly):
                cut = poly.difference(q_)
                if cut.geom_type == "MultiPolygon":
                    cut = max(cut.geoms, key=lambda q: q.area)
                if cut.area > .6 * poly.area:
                    poly = cut
        poly = poly.buffer(-.05, join_style=2).buffer(.05, join_style=2)
        poly = max(poly.geoms, key=lambda q: q.area) if poly.geom_type == "MultiPolygon" else poly
        near = [b for b in blocks if b.intersects(poly.buffer(-.25))]
        r = LAY.Room(list(poly.exterior.coords), d, w, keep=list(keep) + near)
        items = LAY.furnish(r, use, n)
        for a, x, y, dz, ang in items:
            s.place_at(a, level, x, y, z + dz, ang)
        total += len(items)
    print(f"furnished {level} {name} as {use}: {total}", flush=True)
    return total


def furnish_box(s, level, pts, use, n=None, z=0.0, dress=False):
    """Furnish a part of a floor given by its corners (world metres)."""
    poly = Polygon(pts)
    r = LAY.Room(pts, doors(level), [], keep=[q for q in solids(level, z) if q.intersects(poly)])
    items = LAY.furnish(r, use, n, dress)
    for a, x, y, dz, ang in items:
        s.place_at(a, level, x, y, z + dz, ang)
    print(f"furnished a part of {level} as {use}: {len(items)}", flush=True)
    return len(items)


def slab_outline(s, e):
    """A slab's outline in world metres (its placement is not at a corner), or an empty polygon."""
    q = json.loads((s.t("elements.get", elements=[e.GlobalId])["items"][0].get("properties", {}).get("KIMBIM_Slab") or {}).get("Points", "[]"))
    return Polygon(q).buffer(0) if len(q) > 2 else Polygon()


def cut_floor(s, level, at, pts):
    """An opening in every floor slab of a level under a point."""
    n = 0
    for e in on(level, "IfcSlab"):
        q = json.loads((s.t("elements.get", elements=[e.GlobalId])["items"][0].get("properties", {}).get("KIMBIM_Slab") or {}).get("Points", "[]"))
        if len(q) > 2 and Polygon(q).buffer(0).contains(Point(*at)):
            try:
                s.t("create.slab_opening", slab=e.GlobalId, points=[list(p) for p in pts])
                n += 1
            except ToolError as ex:
                print("floor not cut:", level, e.Name, str(ex)[:120], flush=True)
    return n


def curtain_door(s, level, p, height, width=1.4, door_height=2.4, type="Glass wall 60"):
    """A glass door in a curtain wall: the bay at the point p opens and a glass wall with a door fills it."""
    best = None
    for w in on(level, "IfcCurtainWall"):
        info = s.t("create.curtain_wall_info", curtain_wall=w.GlobalId)
        a, e = np.array(info["axis"][:2]), np.array(info["axis"][2:4])
        d = (e - a) / np.linalg.norm(e - a)
        r = np.array(p) - a
        t, off = float(r @ d), abs(float(-r[0] * d[1] + r[1] * d[0]))
        for bay in info.get("panels") or []:
            lo, hi = bay["from"], bay["to"]
            if lo <= t <= hi and off < 2.5 and (best is None or off < best[0]):
                best = (off, w, bay["index"], a + d * lo, a + d * hi)
    if best is None:
        print("NO CURTAIN BAY for a door:", level, [round(float(q), 1) for q in p], flush=True)
        return []
    _, w, k, a, b = best
    s.t("create.curtain_panel", curtain_wall=w.GlobalId, index=k, kind="open")
    g = s.wall(level, [float(q) for q in a], [float(q) for q in b], height=height, type=type, join=False)
    L = float(np.linalg.norm(b - a))
    return [g, s.opening("door", g, round(L / 2, 3), min(width, L - .12), door_height, sill=0.0)]


def put(s, level, F, angle, items, z=0.0):
    """items: [(asset, u, v, turn[, z])] in the project's grid."""
    for it in items:
        s.place_at(it[0], level, *F(it[1], it[2]), z + (it[4] if len(it) > 4 else 0.0), angle + it[3])


def facing(s, slug, drop=("back", "glass", "front", "art"), keep=()):
    """Turn every piece that looks the wrong way, and take out the ones that a turn does not help (decision P40). The rules
    are those of the audit (tools/audit/facing.py), run on the model as it is now. keep: tags to leave where they are."""
    import os
    import pathlib
    import subprocess
    import tempfile
    root = pathlib.Path(__file__).resolve().parents[2]
    with tempfile.TemporaryDirectory() as tmp:
        ifc, out = pathlib.Path(tmp) / f"{slug}.ifc", pathlib.Path(tmp) / "bad.json"

        def look():
            s.export_ifc(str(ifc))
            r = subprocess.run(["pixi", "run", "python", "tools/audit/facing.py", str(ifc), "--list", "12", "--json", str(out)], cwd=root, capture_output=True, text=True,
                               env={k: v for k, v in os.environ.items() if k != "PYTHONPATH"})
            print(r.stdout, r.stderr[-800:] if not r.stdout else "", flush=True)
            return json.loads(out.read_text())
        with s.milestone("Furniture looks the right way", "Chairs look at their table, beds and cupboards stand with their back to a wall, screens look at "
                         "their chair, benches look at the view. Pieces with no wall behind them or no room in front of them come off."):
            for go in range(2):
                bad, done, turned = look(), set(), 0
                for rule, group in bad.items():
                    for b in group:
                        if b["guid"] in done or b["tag"] in keep:
                            continue
                        if b["turn"]:
                            s.t("elements.rotate", elements=[b["guid"]], angle=b["turn"], center=b["at"][:2])
                            turned += 1
                        elif rule not in drop:
                            continue
                        done.add(b["guid"])
                spun = {b["guid"] for r in bad for b in bad[r] if b["turn"]}      # a turn can also give it its room in front
                off = [b["guid"] for r in bad if r in drop for b in bad[r] if b["guid"] not in spun and b["tag"] not in keep]
                delete(s, off)
                print(f"facing: {turned} turned, {len(set(off))} taken out", flush=True)
            look()


# ---------------------------------------------------------------- doors

def _axis(wall):
    m = P.get_local_placement(wall.ObjectPlacement)
    d = np.array([m[0][0], m[1][0]])
    return np.array([m[0][3], m[1][3]]) / 1000.0, d / (np.linalg.norm(d) or 1)


def wall_at(s, level, p, near=.35):
    """(GlobalId, distance along it) of the wall of a level that passes nearest to a point."""
    best = None
    for w in on(level, "IfcWall"):
        a, d = _axis(w)
        r = np.array(p) - a
        t, off = float(r @ d), abs(float(-r[0] * d[1] + r[1] * d[0]))
        if off < near and t > 0 and (best is None or off < best[0]):
            if t < s.t("elements.get", elements=[w.GlobalId])["items"][0]["dimensions"]["values"].get("Length", 0):
                best = (off, w.GlobalId, round(t, 3))
    return best[1:]


def door(s, level, p, width=1.0, height=2.1, sill=0.0, kinds=("IfcWall",), hole=False, near=.9, tall=None, name=None):
    """A door (or a plain opening, `hole`) in the wall that passes at the point p. `tall`: another level that holds the
    wall (a shaft or core drawn from the ground), with the sill measured from there."""
    best = None
    for k in kinds:
        for w in on(tall or level, k):
            a, d = _axis(w)
            r = np.array(p) - a
            t, off = float(r @ d), abs(float(-r[0] * d[1] + r[1] * d[0]))
            if off < near and t > width / 2 and (best is None or off < best[0]):
                L = s.t("elements.get", elements=[w.GlobalId])["items"][0]["dimensions"]["values"].get("Length", 0)
                if t < L - width / 2 + .02:
                    best = (off, w, t)
    if best is None:
        print("NO WALL for a door:", level, [round(q, 1) for q in p], flush=True)
        return None
    _, w, t = best
    try:
        if hole:
            r = s.t("create.wall_opening", wall=w.GlobalId, along=round(t, 3), width=width, height=height, sill=sill)
            g = r.get("guid") or (r.get("guids") or [None])[0]
        else:
            g = s.opening("door", w.GlobalId, round(t, 3), width, height, sill=sill)
        if name:
            s.t("elements.rename", elements=[g], name=name)
        return g
    except ToolError as ex:
        print("door refused:", level, [round(q, 1) for q in p], str(ex)[:140], flush=True)
        return None


def span(e):
    """(from, to, sill, head) of a door or a window along its wall, in metres."""
    wall = e.FillsVoids[0].RelatingOpeningElement.VoidsElements[0].RelatingBuildingElement
    m = np.linalg.inv(P.get_local_placement(wall.ObjectPlacement)) @ P.get_local_placement(e.ObjectPlacement)
    a = m[0][3] / 1000.0
    b = a + m[0][0] * e.OverallWidth / 1000.0
    z = m[2][3] / 1000.0
    return min(a, b), max(a, b), z, z + e.OverallHeight / 1000.0


def fills(wall):
    """The live doors and windows of a wall, with their span: [(element, (from, to, sill, head))]."""
    es = [f.RelatedBuildingElement for r in wall.HasOpenings for f in r.RelatedOpeningElement.HasFillings]
    return [(e, span(e)) for e in es if status(e) != "demolish"]


def on_axis(s, level, wall, places, width, height, near=1.6):
    """Doors on the axis of an old window: the window goes, its opening goes down to the floor, and the masonry between
    two windows stays whole. places: distances along the wall; each takes the nearest window. The new doors of the wall
    go out first. Returns the doors and their axes."""
    w = next(e for e in on(level, "IfcWall") if e.Name == wall)
    fills = [f.RelatedBuildingElement for r in w.HasOpenings for f in r.RelatedOpeningElement.HasFillings]
    old = [e for e in fills if e.is_a("IfcDoor") and status(e) == "new" and any(abs(sum(span(e)[:2]) / 2 - p) < 4.5 for p in places) and e.OverallWidth > 2000]
    wins = {e.GlobalId: sum(span(e)[:2]) / 2 for e in fills if e.is_a("IfcWindow")}
    pick = {p: min(wins, key=lambda g: abs(wins[g] - p)) for p in places}
    guid = w.GlobalId
    delete(s, [e.GlobalId for e in old] + list(pick.values()))
    made = [s.opening("door", guid, round(wins[pick[p]], 3), width, height, sill=0.0) for p in places]
    s.surface(made, "Clear glass")
    s.status(made, "new")
    return made, [round(wins[pick[p]], 2) for p in places]


class Rails:
    """Balustrades that follow a slope. NicBim's railing tool makes level rails only, so these are one mesh for each project
    stage: posts, uprights, a hand rail and a foot rail in flat steel."""

    def __init__(self, F):
        self.F, self.v, self.f = F, [], []

    def bar(self, p, q, w, h):
        p, q = np.array(p, float), np.array(q, float)
        d = (q - p) / (np.linalg.norm(q - p) or 1)
        side = np.cross(d, (0, 0, 1.0))
        side = side / np.linalg.norm(side) if np.linalg.norm(side) > 1e-3 else np.array((1.0, 0, 0))
        up = np.cross(side, d)
        n = len(self.v)
        for c in (p, q):
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                self.v.append(tuple(c + side * a * w / 2 + up * b * h / 2))
        for a, b, c, e in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
            self.f += [(n + a, n + b, n + c), (n + a, n + c, n + e)]

    def run(self, a, b, height=1.05, every=.125):
        """From a to b, each (u, v, z of the floor)."""
        p, q = np.array((*self.F(a[0], a[1]), a[2])), np.array((*self.F(b[0], b[1]), b[2]))
        L = float(np.linalg.norm((q - p)[:2]))
        z = np.array((0, 0, 1.0))
        self.bar(p + z * height, q + z * height, .06, .04)
        self.bar(p + z * .09, q + z * .09, .03, .03)
        n = max(1, round(L / 1.6))
        for k in range(n + 1):
            c = p + (q - p) * k / n
            self.bar(c - z * .05, c + z * height, .045, .045)
        m = max(1, round(L / every))
        for k in range(1, m):
            c = p + (q - p) * k / m
            self.bar(c + z * .09, c + z * (height - .02), .012, .012)

    def place(self, s, level, folder, name="Balustrade", surface="Steel"):
        if not self.f:
            return None
        path = folder / (name.lower().replace(" ", "-") + ".obj")
        path.write_text("".join(f"v {x:.3f} {y:.3f} {c:.3f}\n" for x, y, c in self.v) + "".join(f"f {a + 1} {b + 1} {c + 1}\n" for a, b, c in self.f))
        print(name, len(self.f), "triangles", flush=True)
        return s.mesh(level, path, name, surface)


def ground_sheet(s, level, folder, name, surface, polygon, F, up=.07, step=2.0):
    """A thin surface that follows the ground inside a polygon of grid metres (sand, planting): one mesh."""
    from shapely.geometry import box
    from shapely.ops import triangulate
    x0, y0, x1, y1 = polygon.bounds
    V, T = [], []
    for i in range(int((x1 - x0) // step) + 1):
        for j in range(int((y1 - y0) // step) + 1):
            c = box(x0 + i * step, y0 + j * step, x0 + (i + 1) * step, y0 + (j + 1) * step).intersection(polygon)
            for g in getattr(c, "geoms", [c]):
                if g.geom_type != "Polygon" or g.area < .01:
                    continue
                hull = g.convex_hull                    # a piece with a corner cut out: triangles, so nothing covers the corner
                for q in [hull] if g.area > .995 * hull.area else [t for t in triangulate(g) if g.contains(t.representative_point())]:
                    pts = list(q.exterior.coords)[:-1]
                    if q.exterior.is_ccw is False:
                        pts.reverse()
                    n = len(V)
                    V += [(*F(u, v), s.ground(*F(u, v)) + up) for u, v in pts]
                    T += [(n, n + k, n + k + 1) for k in range(1, len(pts) - 1)]
    path = folder / (name.lower().replace(" ", "-") + ".obj")
    path.write_text("".join(f"v {x:.3f} {y:.3f} {z:.3f}\n" for x, y, z in V) + "".join(f"f {a + 1} {b + 1} {c + 1}\n" for a, b, c in T))
    return s.mesh(level, path, name, surface)


OAK = ("library", "reading", "study", "office", "studio", "lounge", "club room", "classroom", "meeting", "co-working", "events", "training",
       "day centre", "referees", "staff", "consulting", "physio", "living", "bedroom", "music", "room of")
NOT_OAK = ("store", "changing", "toilet", "shower", "lobby")
OAK_TYPE = {"composites": [{"name": "Oak finish 20", "type": "IfcSlabType", "layers": [{"material": "Oak boards", "thickness": .02, "core": True}]}]}


def finishes(s, levels, oak=OAK, skip=NOT_OAK, title="Floor finishes and walls"):
    """Oak boards in the rooms where people sit or move, and nothing hung in front of glass: prints, boards and slat panels
    that the furnishing engine put on a glass wall come off."""
    with s.milestone(title, "Oak floors in the rooms where people sit, read, meet and dance. Pictures, boards and slat panels hang on "
                     "solid walls only."):
        from shapely.ops import unary_union
        s.materials({"materials": OAK_TYPE})
        st = ifcopenshell.geom.settings()
        st.set("use-world-coords", True)
        made, off = 0, []
        for level in levels:
            z = next(float(q.Elevation or 0) / 1000 for q in model().by_type("IfcBuildingStorey") if q.Name == level)
            glass = []
            for cls in ("IfcWall", "IfcCurtainWall", "IfcWindow", "IfcPlate"):
                for e in on(level, cls):
                    if cls == "IfcWall" and "glass" not in type_name(e).lower():
                        continue
                    try:
                        v = np.array(ifcopenshell.geom.create_shape(st, e).geometry.verts).reshape(-1, 3)
                    except RuntimeError:
                        continue
                    glass.append(MultiPoint(v[:, :2]).minimum_rotated_rectangle.buffer(.16))
            panes = unary_union(glass) if glass else Polygon()
            for e in on(level, "IfcProduct"):
                if tag_of(e) in ("picture_a", "picture_b", "pin_board", "slat_panel") and panes.intersects(Point(*xyz(e)[:2])):
                    off.append(e.GlobalId)
            stand = [q for q in solids(level) if q.area > .02]
            for sp, poly in rooms(level):
                n = (sp.LongName or sp.Name or "").lower()
                if not any(k in n for k in oak) or any(k in n for k in skip) or poly.area < 8:
                    continue
                q = poly.buffer(-.01, join_style=2)
                for b in stand:                           # not under a wall or a stair
                    if b.area > 1.2 and b.intersects(q):
                        q = q.difference(b)
                q = q.buffer(-.05, join_style=2).buffer(.05, join_style=2)
                for g in getattr(q, "geoms", [q]):
                    if g.area > 4:
                        try:
                            s.slab(level, [list(c) for c in g.exterior.simplify(.01).coords][:-1], "Oak finish 20", .02)
                            made += 1
                        except ToolError as ex:
                            print("no finish:", level, n, str(ex)[:100], flush=True)
        delete(s, off)
        print("oak floors", made, "; taken off glass", len(off), flush=True)


def more(s, level, name, use, n=None, dress=False):
    """Add pieces of a second use to rooms that have furniture already."""
    here = [LAY.foot(tag_of(e), *xyz(e)[:2], 0).buffer(.25) for e in on(level, "IfcFurnishingElement") if tag_of(e) in LAY.CAT]
    keep, LAY.Room.dress = LAY.Room.dress, (LAY.Room.dress if dress else lambda self, use: None)
    try:
        return furnish(s, level, name, use, n, blocks=solids(level) + here)
    finally:
        LAY.Room.dress = keep
