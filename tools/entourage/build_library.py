"""Build the NicBim entourage library from the downloaded CC0 models (decision P27).

    pixi run python -I tools/entourage/build_library.py DOWNLOAD_DIR standards/entourage

For each category of library.json it writes `<category>.ifc` (IFC4, millimetres, the unit NicBim projects
use): one type per asset, with a Body representation map (one triangulated face set per colour, each with
its surface style) and a Plan "Annotation" map that NicBim draws as the plan symbol (D86). It also writes
catalogue.json (asset id -> file, type GlobalId, size), contact-sheet.png and CREDITS.md.
"""
from __future__ import annotations

import colorsys
import json
import math
import pathlib
import sys
import uuid

import ifcopenshell
import ifcopenshell.api.context
import ifcopenshell.api.project
import ifcopenshell.api.root
import ifcopenshell.api.unit
import ifcopenshell.guid
import numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import MultiPoint

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import convert as C  # noqa: E402
import preview as P  # noqa: E402

MM = 1000.0
CLASSES = {"tree": ("IfcGeographicElementType", "TREE"), "plant": ("IfcGeographicElementType", "PLANT"),
           "person": ("IfcBuildingElementProxyType", "PERSON"), "vehicle": ("IfcBuildingElementProxyType", "VEHICLE"),
           "boat": ("IfcBuildingElementProxyType", "BOAT"), "furniture": ("IfcFurnitureType", "FURNITURE"),
           "street": ("IfcFurnitureType", "STREET FURNITURE"), "rock": ("IfcGeographicElementType", "ROCK")}


def _hex(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def recolour(parts, spec: dict):
    """`foliage`: every green/yellow/red/teal leafy part takes the target colour, keeping each part's
    relative lightness; `trunk`: the brown parts likewise; `map`: [[near, to], ...] exact replacements."""
    if not spec:
        return parts
    if "tint" in spec:  # every part takes the colour, keeping its relative lightness
        th, tl, ts = colorsys.rgb_to_hls(*_hex(spec["tint"]))
        mean = np.mean([colorsys.rgb_to_hls(*c)[1] for c, _v, _f in parts]) or 0.5
        return [(np.array(colorsys.hls_to_rgb(th, min(0.92, max(0.06, tl * colorsys.rgb_to_hls(*c)[1] / mean)), ts)), v, f)
                for c, v, f in parts]
    out = []
    groups = {"foliage": [], "trunk": []}
    for i, (c, _v, _f) in enumerate(parts):
        h, l, s = colorsys.rgb_to_hls(*c)
        if s > 0.18 and (0.12 <= h <= 0.55 or h >= 0.94 or h <= 0.04) and l > 0.12:
            groups["foliage"].append(i)
        elif s > 0.08 and 0.02 <= h <= 0.12 and l < 0.55:
            groups["trunk"].append(i)
    means = {k: np.mean([colorsys.rgb_to_hls(*parts[i][0])[1] for i in idx]) if idx else 0.5
             for k, idx in groups.items()}
    for i, (c, v, f) in enumerate(parts):
        new = c
        for key in ("foliage", "trunk"):
            if key in spec and i in groups[key]:
                th, tl, ts = colorsys.rgb_to_hls(*_hex(spec[key]))
                rel = colorsys.rgb_to_hls(*c)[1] / max(means[key], 1e-6)
                new = np.array(colorsys.hls_to_rgb(th, min(0.92, max(0.06, tl * rel)), ts))
        for near, to in spec.get("map", []):
            if np.linalg.norm(c - _hex(near)) < 0.12:
                new = _hex(to)
        out.append((new, v, f))
    return out


# ---------------------------------------------------------------- plan symbols (metres)

def _symbol(parts, kind: str, symbol: str):
    pts = np.vstack([v[np.unique(f)][:, :2] for _c, v, f in parts])
    hull = MultiPoint([tuple(p) for p in pts]).convex_hull
    curves = []
    if symbol in ("tree", "palm"):
        cx, cy = hull.centroid.x, hull.centroid.y
        r = math.sqrt(max(hull.area, 1e-6) / math.pi)
        if symbol == "tree":
            ring = []
            for k in range(25):
                a = 2 * math.pi * k / 24
                rr = r * (1.0 if k % 2 == 0 else 0.93)
                ring.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
            curves.append(("poly", ring))
            curves.append(("circle", (cx, cy, max(0.12, r * 0.06))))
            for k in range(7):
                a = 2 * math.pi * k / 7 + 0.3
                curves.append(("poly", [(cx + r * 0.1 * math.cos(a), cy + r * 0.1 * math.sin(a)),
                                        (cx + r * 0.62 * math.cos(a), cy + r * 0.62 * math.sin(a))]))
        else:
            for k in range(11):
                a = 2 * math.pi * k / 11
                curves.append(("poly", [(cx, cy), (cx + r * math.cos(a), cy + r * math.sin(a))]))
            curves.append(("circle", (cx, cy, max(0.2, r * 0.12))))
    else:
        shape = hull.simplify(0.02)
        coords = list(shape.exterior.coords) if hasattr(shape, "exterior") else list(shape.coords)
        curves.append(("poly", coords))
    return curves


# ---------------------------------------------------------------- IFC

def stable_guid(key: str) -> str:
    """The same GlobalId for the same asset on every build, so a rebuild does not change every file."""
    return ifcopenshell.guid.compress(uuid.uuid5(uuid.NAMESPACE_URL, f"nicbim-poc/entourage/{key}").hex)


class Library:
    def __init__(self, name: str):
        f = ifcopenshell.api.project.create_file(version="IFC4")
        project = ifcopenshell.api.root.create_entity(f, ifc_class="IfcProject", name=f"POC entourage: {name}")
        project.GlobalId = stable_guid(f"project/{name}")
        ifcopenshell.api.unit.assign_unit(f)  # millimetres, like new NicBim projects
        model = ifcopenshell.api.context.add_context(f, context_type="Model")
        plan = ifcopenshell.api.context.add_context(f, context_type="Plan")
        self.body = ifcopenshell.api.context.add_context(f, context_type="Model", context_identifier="Body",
                                                          target_view="MODEL_VIEW", parent=model)
        self.annotation = ifcopenshell.api.context.add_context(f, context_type="Plan", context_identifier="Annotation",
                                                                target_view="PLAN_VIEW", parent=plan)
        self.lib = ifcopenshell.api.root.create_entity(f, ifc_class="IfcProjectLibrary", name=f"POC entourage: {name}")
        self.lib.GlobalId = stable_guid(f"library/{name}")
        self.name = name
        self.f = f
        self.styles = {}
        self.types = []

    def style(self, rgb) -> object:
        key = tuple(np.round(rgb, 3))
        if key not in self.styles:
            f = self.f
            colour = f.createIfcColourRgb(None, *[float(x) for x in key])
            shading = f.createIfcSurfaceStyleShading(colour, 0.0)
            name = "#%02x%02x%02x" % tuple(int(round(x * 255)) for x in key)
            self.styles[key] = f.createIfcSurfaceStyle(name, "BOTH", [shading])
        return self.styles[key]

    def add(self, asset_id: str, name: str, kind: str, parts, curves, description: str) -> str:
        f = self.f
        items = []
        for colour, v, tri in parts:
            pts = f.createIfcCartesianPointList3D([[float(x) * MM for x in p] for p in v])
            fs = f.createIfcTriangulatedFaceSet(pts, None, None, [[int(i) + 1 for i in t] for t in tri], None)
            f.createIfcStyledItem(fs, [self.style(colour)], None)
            items.append(fs)
        body = f.createIfcShapeRepresentation(self.body, "Body", "Tessellation", items)
        symbols = []
        for kind_, data in curves:
            if kind_ == "poly":
                symbols.append(f.createIfcPolyline([f.createIfcCartesianPoint((float(x) * MM, float(y) * MM))
                                                    for x, y in data]))
            else:
                cx, cy, r = data
                pos = f.createIfcAxis2Placement2D(f.createIfcCartesianPoint((cx * MM, cy * MM)), None)
                symbols.append(f.createIfcCircle(pos, r * MM))
        plan = f.createIfcShapeRepresentation(self.annotation, "Annotation", "GeometricCurveSet",
                                              [f.createIfcGeometricCurveSet(symbols)])
        origin = f.createIfcAxis2Placement3D(f.createIfcCartesianPoint((0.0, 0.0, 0.0)), None, None)
        maps = [f.createIfcRepresentationMap(origin, body), f.createIfcRepresentationMap(origin, plan)]
        ifc_class, element_type = CLASSES[kind]
        t = ifcopenshell.api.root.create_entity(f, ifc_class=ifc_class, name=name, predefined_type="USERDEFINED")
        t.GlobalId = stable_guid(f"type/{asset_id}")
        t.ElementType = element_type
        t.Description = description
        t.Tag = asset_id
        t.RepresentationMaps = maps
        self.types.append(t)
        return t.GlobalId

    def write(self, path: pathlib.Path) -> None:
        self.f.createIfcRelDeclares(stable_guid(f"declares/{self.name}"), None, None, None, self.lib, self.types)
        self.f.write(str(path))


# ---------------------------------------------------------------- build

def main(downloads: pathlib.Path, out: pathlib.Path) -> None:
    spec = json.loads((HERE / "library.json").read_text())
    out.mkdir(parents=True, exist_ok=True)
    catalogue, credits, tiles = {}, {}, []
    for category, assets in spec.items():
        lib = Library(category)
        for asset in assets:
            src = downloads / asset["source"]
            meta = json.loads((src / "source.json").read_text())
            parts = C.load(src / meta["file"], asset.get("nodes"), asset.get("animation"), asset.get("phase", 0.0),
                           colour_limit=asset.get("colours", 10))
            parts = C.normalise(parts, height=asset.get("height"), size=asset.get("size"),
                                rotate=asset.get("rotate", 0.0))
            parts = C.decimate(parts, asset.get("budget", 2000))
            parts = recolour(parts, asset.get("recolour", {}))
            lo, hi = C.bounds(parts)
            curves = _symbol(parts, asset["kind"], asset.get("symbol", "outline"))
            description = f"{meta['title']} by {meta['author']} ({meta['licence']}), {meta['page']}"
            guid = lib.add(asset["id"], asset["name"], asset["kind"], parts, curves, description)
            catalogue[asset["id"]] = {"file": f"{category}.ifc", "guid": guid, "name": asset["name"],
                                      "kind": asset["kind"], "category": category,
                                      "size": [round(float(x), 3) for x in (hi - lo)],
                                      "triangles": int(sum(len(t) for _c, _v, t in parts)),
                                      "tags": asset.get("tags", [])}
            credits.setdefault((meta["title"], meta["author"], meta["page"]), []).append(asset["id"])
            tiles.append((P.render(parts, 180), asset["id"]))
            print(category, asset["id"], catalogue[asset["id"]]["triangles"])
        lib.write(out / f"{category}.ifc")
    (out / "catalogue.json").write_text(json.dumps(catalogue, indent=1) + "\n")
    lines = ["# Entourage credits", "", "Every model is CC0 1.0 (public domain). Credit is given anyway.", "",
             "| Source model | Author | Page | Library assets |", "|---|---|---|---|"]
    for (title, author, page), ids in sorted(credits.items()):
        lines.append(f"| {title} | {author} | {page} | {', '.join(ids)} |")
    (out / "CREDITS.md").write_text("\n".join(lines) + "\n")
    cols = 12
    sheet = Image.new("RGB", (180 * cols, 200 * ((len(tiles) + cols - 1) // cols)), "white")
    draw = ImageDraw.Draw(sheet)
    for i, (tile, label) in enumerate(tiles):
        x, y = 180 * (i % cols), 200 * (i // cols)
        sheet.paste(tile, (x, y))
        draw.text((x + 3, y + 183), label[:30], fill="black")
    sheet.save(out / "contact-sheet.png")


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]))
