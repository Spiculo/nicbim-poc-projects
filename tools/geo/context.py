"""The site context for NicBim from site.json (decision P28).

    pixi run python -I tools/geo/context.py projects/<slug>/site

Reads site/site.json and site/context.json (the project's choices) and writes site/context/:
- terrain.json: terrain points [x, y, z] (z from the project zero), the water outline, the project zero's
  height above sea level, and the ground height function's grid (for the build scripts)
- buildings.obj, roads.obj, sidewalks.obj, squares.obj, green.obj, beach.obj, rails.obj: meshes in local
  metres, draped on the same smoothed terrain, for NicBim's mesh import
- buildings.npz: the same buildings for the renderer, with walls and party walls told apart
- placements.json: the measured trees with their heights, parked cars and their headings

context.json keys: radius (context extent), terrain_radius, exclude_buildings (OSM ids the project replaces),
exclude_areas (polygons where no context is drawn: the project's own site), zero (metres above sea level for
the project zero, or "auto"), flatten (graded areas, applied before anything is draped: [polygon, z, blend]
where z is metres above sea, a plane [z0, gx, gy] giving z0 + gx * x + gy * y, or a beach {"shore": [z0, slope,
zmax]} rising from z0 at the water's edge by slope per metre up to zmax, and blend is the distance in
metres over which the grade meets the surrounding ground, default 25; the first area that holds a point wins),
tree_radius (measured trees nearer than this are placed), cars (parked cars per 100 m of street).
"""
from __future__ import annotations

import json
import math
import pathlib
import random
import sys

import numpy as np
from shapely import constrained_delaunay_triangles
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon, box, shape
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

ROADS = {"motorway", "trunk", "primary", "secondary", "tertiary", "residential", "unclassified", "living_street",
         "service"}
WALKS = {"pedestrian", "footway", "path", "steps", "cycleway"}
GREEN = {"park", "garden", "grass", "recreation_ground", "village_green", "meadow", "wood", "scrub", "forest",
         "playground", "pitch", "golf_course", "cemetery"}
SQUARES = {"square", "pedestrian", "marketplace"}
BEACH = {"beach", "sand"}


class Ground:
    """The smoothed terrain: bilinear on the DEM grid, with levelled areas."""

    def __init__(self, dem: dict, land, flatten):
        xs = np.asarray(dem["xs"])
        n = len(xs)
        z = np.asarray(dem["z"], dtype=float).reshape(n, n)
        if land is not None:  # the sea floor drops away from the coast
            for j, y in enumerate(xs):
                for i, x in enumerate(xs):
                    if not land.buffer(5).contains(Point(x, y)):
                        z[j, i] = -2.5
        k = np.array([[1, 2, 1], [2, 4, 2], [1, 2, 1]], float) / 16  # the DEM is a surface model: soften it
        pad = np.pad(z, 1, mode="edge")
        z = sum(k[a, b] * pad[a:a + n, b:b + n] for a in range(3) for b in range(3))
        self.xs, self.z, self.step = xs, z, float(dem["step"])
        self.flatten = [(Polygon(f[0]).buffer(0), f[1] if isinstance(f[1], (list, dict)) else [float(f[1]), 0.0, 0.0],
                         float(f[2]) if len(f) > 2 else 25.0) for f in flatten]
        self.land = land
        self.shore = land.boundary if land is not None else None

    def level(self, z, x, y):
        """A graded height: a plane [z0, gx, gy], or {"shore": [z0, slope, zmax]}: z0 at the water's edge,
        rising by `slope` per metre away from it, up to zmax (a beach)."""
        if isinstance(z, dict):
            z0, slope, zmax = z["shore"]
            return min(z0 + slope * self.shore.distance(Point(x, y)), zmax)
        z0, gx, gy = z
        return z0 + gx * x + gy * y

    def raw(self, x, y):
        fx = np.clip((x - self.xs[0]) / self.step, 0, len(self.xs) - 1.001)
        fy = np.clip((y - self.xs[0]) / self.step, 0, len(self.xs) - 1.001)
        i, j = int(fx), int(fy)
        u, v = fx - i, fy - j
        z = self.z
        return (z[j, i] * (1 - u) * (1 - v) + z[j, i + 1] * u * (1 - v) + z[j + 1, i] * (1 - u) * v
                + z[j + 1, i + 1] * u * v)

    def at(self, x, y):
        h = self.raw(x, y)
        p = Point(x, y)
        for poly, z, blend in self.flatten:
            level = self.level(z, x, y)
            d = poly.distance(p)
            if d == 0:
                return level
            if d < blend:  # blend into the surrounding ground
                t = d / blend
                h = level * (1 - t) + h * t
        return h


class Obj:
    def __init__(self):
        self.v, self.f = [], []

    def tri(self, a, b, c):
        n = len(self.v)
        self.v += [a, b, c]
        self.f.append((n + 1, n + 2, n + 3))

    def quad(self, a, b, c, d):
        self.tri(a, b, c)
        self.tri(a, c, d)

    def write(self, path):
        with open(path, "w") as fh:
            fh.write("# generated by tools/geo/context.py from OpenStreetMap (ODbL), IDEuy (Datos Abiertos Uruguay) and Copernicus\n")
            for x, y, z in self.v:
                fh.write(f"v {x:.3f} {y:.3f} {z:.3f}\n")
            for a, b, c in self.f:
                fh.write(f"f {a} {b} {c}\n")
        return len(self.f)


def drape(obj: Obj, poly, ground: Ground, zero: float, offset: float, cell: float = 12.0):
    """Triangulate a polygon (with holes) cut into cells, each vertex on the ground plus an offset."""
    if poly.is_empty:
        return
    x0, y0, x1, y1 = poly.bounds
    for gx in np.arange(math.floor(x0 / cell) * cell, x1, cell):
        for gy in np.arange(math.floor(y0 / cell) * cell, y1, cell):
            piece = poly.intersection(box(gx, gy, gx + cell, gy + cell))
            if piece.is_empty or piece.area < 0.01:
                continue
            for t in constrained_delaunay_triangles(piece).geoms:
                pts = list(t.exterior.coords)[:3]
                obj.tri(*[(x, y, ground.at(x, y) - zero + offset) for x, y in pts])


def extrude(obj: Obj, poly: Polygon, base: float, top: float):
    for t in constrained_delaunay_triangles(poly).geoms:
        a, b, c = list(t.exterior.coords)[:3]
        obj.tri((*a, top), (*b, top), (*c, top))
    for ring in [poly.exterior, *poly.interiors]:
        pts = list(ring.coords)
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            obj.quad((ax, ay, base), (bx, by, base), (bx, by, top), (ax, ay, top))


def canopy(out):
    """A test for the "buildings" that OpenStreetMap does not have: is the aerial photograph green there? Dense crowns are
    as high and as flat as a roof in the surface model."""
    path = out / "ortho.jpg"
    if not path.exists():
        return lambda poly: False
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    im = Image.open(path).convert("RGB")
    R = json.loads((out / "ortho.json").read_text())["extent"][2]
    k = 2400 / im.width
    a = np.asarray(im.resize((2400, round(im.height * k)))).astype(float)
    green = (2 * a[..., 1] - a[..., 0] - a[..., 2]) / np.maximum(a.sum(-1), 1) > .035
    m = green.shape[1] / (2 * R)

    def leafy(poly):
        from rasterio.features import rasterize
        from rasterio.transform import from_origin
        x0, y0, x1, y1 = poly.bounds
        c0, r0 = max(0, int((x0 + R) * m)), max(0, int((R - y1) * m))
        g = green[r0:int((R - y0) * m) + 1, c0:int((x1 + R) * m) + 1]
        if min(g.shape) < 2:
            return False
        on = rasterize([(poly, 1)], out_shape=g.shape, transform=from_origin(-R + c0 / m, R - r0 / m, 1 / m, 1 / m), fill=0, dtype="uint8") > 0
        return on.sum() > 8 and g[on].mean() > .45
    return leafy


def buildings(site, folder, out, ground, zero, frame, holes, exclude, cfg) -> int:
    """The surrounding buildings, with the roof steps measured by IDEuy (site/roofs.json, tools/geo/ideuy.py); a
    building without a measure keeps its OpenStreetMap height. Writes buildings.obj for NicBim and buildings.npz for
    the renderer: the same faces, with their kind (0 roof, 1 wall with windows, 2 blank party wall), their building
    and their place on the wall (metres along it, metres above the ground)."""
    path = folder / "roofs.json"
    roofs = json.loads(path.read_text()) if path.exists() else {"buildings": {}, "extra": []}
    steps = []                                            # (polygon, base, top, building number)
    n = 0

    def add(parts, outline):
        nonlocal n
        pts = [ground.at(x, y) - zero for x, y in outline.exterior.coords]
        low, mid = min(pts) - 0.3, float(np.median(pts))
        for g, h in parts:
            g = g.intersection(frame)
            for q in getattr(g, "geoms", [g]):
                if q.geom_type == "Polygon" and q.area > 1 and h > 1.0:
                    steps.append((q, low, mid + h, n))
        n += 1

    for b in site["buildings"]:
        p = Polygon(b["outline"]).buffer(0)
        if b["id"] in exclude or b.get("part") and roofs["buildings"] or p.is_empty or p.geom_type != "Polygon" \
                or not p.intersects(frame) or p.intersects(holes):
            continue
        measured = roofs["buildings"].get(str(b["id"]))
        add([(Polygon(s["outline"], s["holes"]).buffer(0), s["h"]) for s in measured] if measured
            else [(p.simplify(0.05), b["height"])], p)
    away = unary_union([holes] + [Polygon(b["outline"]).buffer(0) for b in site["buildings"] if b["id"] in exclude])
    leafy, dropped = canopy(out), 0
    for parts in roofs["extra"]:
        gs = [(Polygon(s["outline"], s["holes"]).buffer(0), s["h"]) for s in parts]
        whole = unary_union([g for g, _ in gs])
        whole = max(getattr(whole, "geoms", [whole]), key=lambda g: g.area)
        if whole.geom_type == "Polygon" and leafy(whole):  # the photograph shows trees there, not a roof
            dropped += 1
            continue
        if whole.intersects(frame) and not whole.intersects(away) and whole.geom_type == "Polygon":
            add(gs, whole)

    print("tree crowns taken for buildings, left out:", dropped)
    tree = STRtree([s[0] for s in steps])
    obj, kind, owner, uv = Obj(), [], [], []

    def face(a, b, c, k, i, ua, ub, uc):
        obj.tri(a, b, c)
        kind.append(k)
        owner.append(i)
        uv.append((ua, ub, uc))

    for me, (poly, base, top, i) in enumerate(steps):
        for t in constrained_delaunay_triangles(poly).geoms:
            a, b, c = list(t.exterior.coords)[:3]
            if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) < 0:
                b, c = c, b
            face((*a[:2], top), (*b[:2], top), (*c[:2], top), 0, i, a[:2], b[:2], c[:2])
        for ring in [orient(poly).exterior, *orient(poly).interiors]:
            pts = list(ring.coords)
            run = 0.0
            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                L = math.hypot(bx - ax, by - ay)
                if L < 0.05:
                    continue
                nx, ny = (by - ay) / L, -(bx - ax) / L    # outwards: the ring runs counter-clockwise
                m = max(1, int(L / 3.0))
                spans = []                                # what stands against each 3 m of the wall
                for j in range(m):
                    q = Point(ax + (bx - ax) * (j + .5) / m + nx * 0.45, ay + (by - ay) * (j + .5) / m + ny * 0.45)
                    foot, k = base, 1
                    for o in tree.query(q, predicate="intersects"):
                        if o != me and steps[o][2] > foot:
                            foot, k = steps[o][2], 1 if steps[o][3] == i else 2
                    if spans and abs(spans[-1][2] - foot) < 0.01 and spans[-1][3] == k:
                        spans[-1][1] = j + 1
                    else:
                        spans.append([j, j + 1, foot, k])
                for j0, j1, foot, k in spans:
                    if foot >= top - 0.05:
                        continue
                    p0 = (ax + (bx - ax) * j0 / m, ay + (by - ay) * j0 / m)
                    p1 = (ax + (bx - ax) * j1 / m, ay + (by - ay) * j1 / m)
                    u0, u1 = run + L * j0 / m, run + L * j1 / m
                    if L < 2.2 or top - foot < 2.4:
                        k = 2
                    z0, z1 = foot - base - 0.3, top - base - 0.3
                    face((*p0, foot), (*p1, foot), (*p1, top), k, i, (u0, z0), (u1, z0), (u1, z1))
                    face((*p0, foot), (*p1, top), (*p0, top), k, i, (u0, z0), (u1, z1), (u0, z1))
                run += L
    np.savez_compressed(out / "buildings.npz", v=np.array(obj.v, np.float32), kind=np.array(kind, np.uint8),
                        owner=np.array(owner, np.int32), uv=np.array(uv, np.float32))
    return obj.write(out / "buildings.obj")


def main(folder: pathlib.Path) -> None:
    site = json.loads((folder / "site.json").read_text())
    cfg = json.loads((folder / "context.json").read_text())
    out = folder / "context"
    out.mkdir(exist_ok=True)
    rnd = random.Random(cfg.get("seed", 7))
    R = cfg.get("radius", site["anchor"]["radius"])
    TR = cfg.get("terrain_radius", R)
    frame = box(-R, -R, R, R)
    land = shape(site["land"]) if site.get("land") else None
    dtm = folder / "dtm.json"                             # the national terrain model, when the project has it
    ground = Ground(json.loads(dtm.read_text()) if dtm.exists() else site["dem"], land, cfg.get("flatten", []))
    zero = cfg["zero"] if isinstance(cfg.get("zero"), (int, float)) else round(float(ground.at(0, 0)), 2)
    holes = unary_union([Polygon(p).buffer(0) for p in cfg.get("exclude_areas", [])]) if cfg.get("exclude_areas") \
        else Polygon()
    exclude = set(cfg.get("exclude_buildings", []))

    # terrain points: a regular grid inside the terrain radius, plus the water outline at sea level
    step = cfg.get("terrain_step", 15.0)
    pts = []
    for x in np.arange(-TR, TR + 1e-6, step):
        for y in np.arange(-TR, TR + 1e-6, step):
            pts.append([round(float(x), 2), round(float(y), 2), round(float(ground.at(x, y) - zero), 2)])
    fine = cfg.get("grade_step", 4.0)  # graded areas get a finer grid, so the terrain follows the grade
    for poly, _, blend in ground.flatten:
        area = poly.buffer(blend)
        x0, y0, x1, y1 = area.bounds
        for x in np.arange(math.floor(x0 / fine) * fine, x1, fine):
            for y in np.arange(math.floor(y0 / fine) * fine, y1, fine):
                if abs(x) <= TR and abs(y) <= TR and area.contains(Point(x, y)) and (x % step or y % step):
                    pts.append([round(float(x), 2), round(float(y), 2), round(float(ground.at(x, y) - zero), 2)])
    gs = fine if ground.flatten else ground.step  # the grid for the build scripts: graded areas included
    gx = np.arange(-TR, TR + gs, gs)
    grid = [[round(float(ground.at(x, y) - zero), 3) for x in gx] for y in gx]
    water = frame.difference(land) if land is not None else Polygon()
    (out / "terrain.json").write_text(json.dumps({
        "points": pts, "zero": zero, "radius": TR,
        "water": [list(map(list, p.exterior.coords)) for p in getattr(water, "geoms", [water]) if not p.is_empty
                  and p.area > 100],
        "grid": {"xs": gx.tolist(), "z": grid, "step": gs}}))

    # buildings
    counts = {"buildings": buildings(site, folder, out, ground, zero, frame, holes, exclude, cfg)}

    # streets and sidewalks
    roads = [LineString(s["line"]).buffer(s["width"] / 2, cap_style=2, join_style=2) for s in site["streets"]
             if s["kind"] in ROADS and not s.get("tunnel")]
    walks = [LineString(s["line"]).buffer(s["width"] / 2, cap_style=2) for s in site["streets"]
             if s["kind"] in WALKS and not s.get("tunnel")]
    road = unary_union(roads).intersection(frame).difference(holes) if roads else Polygon()
    side = unary_union(roads).buffer(3.2, join_style=2).difference(unary_union(roads)) if roads else Polygon()
    plots = unary_union([Polygon(b["outline"]).buffer(0) for b in site["buildings"] if not b.get("part")])
    side = side.difference(plots.buffer(-0.2)).intersection(frame).difference(holes)
    if land is not None:
        road, side = road.intersection(land), side.intersection(land)
    squares = unary_union([Polygon(a["outline"]).buffer(0) for a in site["areas"] if a["kind"] in SQUARES
                           and len(a["outline"]) > 3] + walks).intersection(frame).difference(holes)
    green = unary_union([Polygon(a["outline"]).buffer(0) for a in site["areas"] if a["kind"] in GREEN
                         and len(a["outline"]) > 3]).intersection(frame).difference(holes).difference(road)
    beach = unary_union([Polygon(a["outline"]).buffer(0) for a in site["areas"] if a["kind"] in BEACH
                         and len(a["outline"]) > 3]).intersection(frame).difference(holes)
    for name, poly, offset in (("roads", road, 0.06), ("sidewalks", side, 0.16), ("squares", squares, 0.12),
                               ("green", green, 0.09), ("beach", beach, 0.04)):
        o = Obj()
        drape(o, poly, ground, zero, offset)
        counts[name] = o.write(out / f"{name}.obj")
    r_obj = Obj()
    for rl in site["rails"]:
        if rl["kind"] not in ("rail", "light_rail", "tram"):
            continue
        line = LineString(rl["line"]).intersection(frame).difference(holes)
        if line.is_empty:
            continue
        drape(r_obj, line.buffer(1.5, cap_style=2), ground, zero, 0.2, cell=20)
    counts["rails"] = r_obj.write(out / "rails.obj")

    # placements: the measured trees [x, y, z, height] and parked cars [x, y, z, heading]
    place = {"trees": [], "cars": []}
    roofs = json.loads((folder / "roofs.json").read_text()) if (folder / "roofs.json").exists() else {"trees": []}
    plots = unary_union([Polygon(b["outline"]).buffer(0) for b in site["buildings"] if not b.get("part")])
    near_trees = cfg.get("tree_radius", 260)
    for x, y, h in roofs["trees"]:                        # the real trees, measured (tools/geo/ideuy.py)
        p = Point(x, y)
        if math.hypot(x, y) > near_trees or not frame.buffer(-3).contains(p) or holes.contains(p) or plots.contains(p):
            continue
        if land is not None and not land.contains(p):
            continue
        place["trees"].append([x, y, round(ground.at(x, y) - zero, 2), h])
    per100 = cfg.get("cars", 3)
    for s in site["streets"]:
        if s["kind"] not in ("residential", "tertiary", "secondary", "unclassified") or not per100:
            continue
        line = LineString(s["line"])
        off = line.parallel_offset(s["width"] / 2 - 1.3, "right", join_style=2)
        for geom in getattr(off, "geoms", [off]):
            n = int(geom.length / 100 * per100)
            for _ in range(n):
                d = rnd.uniform(4, max(5, geom.length - 4))
                p = geom.interpolate(d)
                q = geom.interpolate(min(geom.length, d + 0.5))
                if not frame.buffer(-8).contains(p) or holes.buffer(3).contains(p):
                    continue
                ang = math.degrees(math.atan2(q.y - p.y, q.x - p.x))
                place["cars"].append([round(p.x, 2), round(p.y, 2), round(ground.at(p.x, p.y) - zero + 0.06, 2),
                                      round(ang, 1)])
    (out / "placements.json").write_text(json.dumps(place))
    print(json.dumps({"zero": zero, "triangles": counts, "trees": len(place["trees"]), "cars": len(place["cars"])}))


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]))
