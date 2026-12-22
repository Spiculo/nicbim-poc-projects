"""Finds a good camera in every furnished room of a model, for render.json.

    tools/nbkit/run tools/render/roomcam.py model.ifc cameras.json [least area]

Also writes cameras-rooms.json: every room with its level, area and middle, for labels.

The eye stands 1.55 m above the floor, near a wall or a corner, where most of the floor and most of the furniture are in
a 74 degree view and nothing tall stands close by. Writes {"Level / Room": {eye, target, fov, interior, score, area}}."""
import json
import math
import sys

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element as E
import numpy as np
from shapely import contains_xy, make_valid
from shapely.geometry import LineString, MultiPoint, Point, Polygon
from shapely.ops import unary_union

import ifcfix

FOV = 74


def main(src, out, least=16.0):
    f = ifcopenshell.open(src)
    ifcfix.repair(f)
    s = ifcopenshell.geom.settings()
    s.set("use-world-coords", True)
    rooms, things = [], []
    inc = [e for c in ("IfcSpace", "IfcFurnishingElement", "IfcWall", "IfcColumn", "IfcMember", "IfcBuildingElementProxy") for e in f.by_type(c) if e.Representation]
    it = ifcopenshell.geom.iterator(s, f, 6, include=inc)
    ok = it.initialize()
    while ok:
        sh = it.get()
        e = f.by_id(sh.id)
        v = np.array(sh.geometry.verts).reshape(-1, 3)
        if len(v) and len(v) < 400000:
            if e.is_a("IfcSpace"):
                t = np.array(sh.geometry.faces).reshape(-1, 3)
                a = unary_union([make_valid(p) for p in (Polygon(v[q][:, :2]) for q in t) if p.area > 1e-4])
                st = E.get_container(e) or E.get_aggregate(e)
                rooms.append((f"{st.Name if st else ''} / {e.LongName or e.Name}", a, v[:, 2].min(), v[:, 2].max()))
            elif np.ptp(v[:, 0]) < 60:
                things.append((MultiPoint(v[:, :2]).convex_hull, v[:, 2].min(), v[:, 2].max(), e.is_a("IfcFurnishingElement") or bool(E.get_type(e) and getattr(E.get_type(e), "Tag", None))))
        ok = it.next()
    res = {}
    for name, area, z0, z1 in rooms:
        if area.is_empty or area.area < least:
            continue
        near = [t for t in things if t[1] < z0 + 2.2 and t[2] > z0 + .1 and t[0].intersects(area)]
        goods = [t[0].centroid for t in near if t[3] and area.contains(t[0].centroid)]
        if not goods:
            continue
        tall = [t[0] for t in near if t[2] > z0 + 1.45]
        block = unary_union([t.buffer(.02) for t in tall if t.area < area.area * .5]) if tall else Polygon()
        free = area.buffer(-.45).difference(block.buffer(.4)).difference(unary_union([t[0].buffer(.15) for t in near if t[2] > z0 + .4] or [Polygon()]))
        if free.is_empty:
            continue
        x0, y0, x1, y1 = area.bounds
        g = np.stack(np.meshgrid(np.linspace(x0, x1, 26), np.linspace(y0, y1, 26)), -1).reshape(-1, 2)
        g = g[contains_xy(area, g[:, 0], g[:, 1])]
        rim = []
        for p in getattr(free, "geoms", [free]):
            n = max(8, int(p.exterior.length / 1.1))
            rim += [p.exterior.interpolate(k / n, normalized=True) for k in range(n)]
        best = None
        for q in rim[:160]:
            def seen(pts):
                return np.array([area.buffer(.05).contains(LineString([q, p])) and not LineString([q, p]).intersects(block) for p in map(Point, pts)], bool)
            vis = g[seen(g)]
            if len(vis) < 6:
                continue
            gd = np.array([(p.x, p.y) for p in goods])
            sg = gd[np.array([area.buffer(.05).contains(LineString([q, p])) for p in goods], bool)]
            e = np.array([q.x, q.y])
            for k in range(24):
                a = k * math.pi / 12
                d = np.array([math.cos(a), math.sin(a)])

                def cone(p):
                    if not len(p):
                        return 0, 0
                    r = p - e
                    L = np.linalg.norm(r, axis=1)
                    m = (r @ d) / np.maximum(L, .01) > math.cos(math.radians(FOV / 2 - 3))
                    return (m & (L < 22)).sum(), (m & (L < 1.3)).sum()
                va, _ = cone(vis)
                fa, close = cone(sg)
                score = va / len(g) + .9 * fa / len(gd) - .25 * close
                if best is None or score > best[0]:
                    best = (score, e, d)
        if best:
            score, e, d = best
            reach = min(9.0, math.sqrt(area.area))
            t = e + d * reach
            res.setdefault(name, []).append({
                "eye": [round(float(e[0]), 2), round(float(e[1]), 2), round(float(z0) + 1.55, 2)],
                "target": [round(float(t[0]), 2), round(float(t[1]), 2), round(float(z0) + 1.25, 2)],
                "fov": FOV, "interior": True, "score": round(float(score), 2), "area": round(area.area, 1), "height": round(float(z1 - z0), 2)})
    res = {f"{n} #{k + 1}" if k else n: c for n, cams in sorted(res.items())      # the best room of a name has no number
           for k, c in enumerate(sorted(cams, key=lambda c: (-c["score"], c["eye"])))}
    json.dump(res, open(out, "w"), indent=1)
    plan = []                                             # every room, for the labels and the areas of a booklet
    for name, area, z0, z1 in rooms:
        if not area.is_empty:
            level, room = name.split(" / ", 1)
            big = max(getattr(area, "geoms", [area]), key=lambda q: q.area)
            c = big.centroid if big.buffer(-.8).contains(big.centroid) else big.representative_point()
            plan.append({"level": level, "name": room, "area": round(area.area, 1), "x": round(c.x, 2), "y": round(c.y, 2)})
    json.dump(plan, open(out.replace(".json", "") + "-rooms.json", "w"), indent=0, ensure_ascii=False)
    print(len(res), "cameras")


main(sys.argv[1], sys.argv[2], *(float(q) for q in sys.argv[3:]))
