"""Does every piece of furniture look the right way? (decision P40)

    pixi run python tools/audit/facing.py model.ifc [--list 40] [--json out.json] [--plan folder]

The library's rule: at angle 0 an object has its back towards +y and looks to -y. For every piece this reads the
direction from its placement and checks it against what stands round it:

- table    a chair or a stool within reach of a table or a desk looks at it
- wall     a seat does not look at a wall (or a rail one cannot see through) closer than 0.9 m
- view     a bench or a sofa with a wall close to one side has its back, not its face, to that wall
- back     a tall unit, a kitchen unit, a toilet, a basin, a locker or a bed's head stands with its back to a wall
- glass    a tall unit does not stand in front of a glass wall or a window
- front    there is 0.55 m free in front of a unit one has to open or use
- screen   a computer screen looks at a chair
- art      a picture, a pin board or a slat panel hangs on a solid wall over its whole width, not on glass or past a corner
- sofa     a television stands where a sofa or a chair looks at it

--plan draws each floor: the walls, and every piece with an arrow where it looks (red: wrong).
It prints the number of pieces checked and wrong for each rule. Exit code 1 when more than 1 % are wrong.
"""
from __future__ import annotations

import collections
import json
import math
import pathlib
import sys

import ifcopenshell
import ifcopenshell.util.element as E
import ifcopenshell.util.placement as P
import numpy as np
from shapely import STRtree
from shapely.geometry import LineString, Point

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import audit as A  # noqa: E402

TABLES = {"table", "tableCross", "tableRound", "desk", "work_table", "reception_desk", "kitchenBar"}
CHAIRS = {"chair", "chairCushion", "chairModernCushion", "chairDesk", "stoolBar"}
SEATS = {"loungeSofa", "loungeSofaLong", "loungeDesignSofa", "loungeSofaCorner", "loungeChair", "loungeDesignChair", "timber_bench", "park_bench",
         "park_benchcushion", "painted_wooden_bench"}
UNITS = {"bookcaseOpen": .5, "bookcaseClosedWide": .55, "wooden_bookshelf_worn": .55, "steel_frame_shelves_01": .55, "kitchenFridgeLarge": .55, "kitchenCabinet": .55,
         "kitchenSink": .55, "kitchenStove": .55, "toilet": .45, "bathroomSink": .45, "washer": .55, "lockers": .6, "wc_cubicle": .5, "shower_cubicle": .5, "washbasins": .5,
         "cabinetTelevision": .5, "bedDouble": .4, "bedSingle": .4}
HUNG = {"picture_a", "picture_b", "pin_board", "slat_panel"}
SEE = ("IfcWall", "IfcColumn", "IfcCurtainWall", "IfcPlate", "IfcWindow", "IfcBuildingElementProxy", "IfcDoor", "IfcSlab")


def read(path):
    f = ifcopenshell.open(path)
    A.ifcfix.repair(f)
    things, cuts, panes, low = [], collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(list)
    solids = []
    for e, v, t in A.shapes(f):
        ty = E.get_type(e)
        tag = (getattr(ty, "Tag", None) or "") if ty is not None else ""
        if (e.Name or "").startswith("Context ") or not len(v):
            continue
        if any(str(ps.get("Status", "")).upper().find("DEMOLISH") >= 0 for ps in E.get_psets(e, psets_only=True).values() if isinstance(ps, dict)):
            continue
        if tag in A.CAT:
            m = P.get_local_placement(e.ObjectPlacement)
            look = (-m[0][1], -m[1][1])
            n = math.hypot(*look) or 1
            st = E.get_container(e)
            things.append({"tag": tag, "x": float((v[:, 0].min() + v[:, 0].max()) / 2), "y": float((v[:, 1].min() + v[:, 1].max()) / 2), "z": float(v[:, 2].min()),
                           "look": (look[0] / n, look[1] / n), "storey": st.Name if st is not None else "", "guid": e.GlobalId, "d": A.FOOT.get(tag, A.CAT[tag]["size"][:2])[1], "w": A.CAT[tag]["size"][0]})
        elif any(e.is_a(c) for c in SEE):
            solids.append((e, v, t))
    levels = sorted({round(q["z"], 1) for q in things})
    for e, v, t in solids:
        lo, hi = v[:, 2].min(), v[:, 2].max()
        glass = (e.is_a("IfcWall") and "Glass" in ((E.get_type(e).Name or "") if E.get_type(e) else "")) and hi - lo < 1.4
        for z in levels:
            h = z + .337                                  # below the sills, and no round number: an edge at the cut gives no line
            if lo < h < hi and not glass:
                k = v[t]
                s = k[:, :, 2] - h
                hit = (s.min(1) < 0) & (s.max(1) > 0)
                for tri, q in zip(k[hit], s[hit]):
                    p = [tri[a][:2] + (tri[b][:2] - tri[a][:2]) * (q[a] / (q[a] - q[b])) for a, b in ((0, 1), (1, 2), (2, 0)) if q[a] * q[b] < 0]
                    if len(p) == 2 and np.hypot(*(p[0] - p[1])) > .02:
                        cuts[z].append(LineString(p))
        clear = e.is_a("IfcCurtainWall") or e.is_a("IfcPlate") or e.is_a("IfcWindow") or e.is_a("IfcWall") and "Glass" in ((E.get_type(e).Name or "") if E.get_type(e) else "")
        for z, up, into in ((z, up, into) for z in levels for up, into in ((1.337, panes), (.337, low))) if clear else ():      # glass behind a tall unit, or a picture
            h = z + up
            if lo < h < hi:
                k = v[t]
                s = k[:, :, 2] - h
                hit = (s.min(1) < 0) & (s.max(1) > 0)
                for tri, q in zip(k[hit], s[hit]):
                    p = [tri[a][:2] + (tri[b][:2] - tri[a][:2]) * (q[a] / (q[a] - q[b])) for a, b in ((0, 1), (1, 2), (2, 0)) if q[a] * q[b] < 0]
                    if len(p) == 2 and np.hypot(*(p[0] - p[1])) > .02:
                        into[z].append(LineString(p))
    return things, *({z: (STRtree(c), c) for z, c in q.items()} for q in (cuts, panes, low))


def draw(folder, name, things, cuts, bad):
    """One picture for each floor, with an arrow where every piece looks."""
    from PIL import Image, ImageDraw
    folder = pathlib.Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    wrong = {b["guid"] for r in bad.values() for b in r}
    floors = collections.defaultdict(list)
    for q in things:
        floors[q["storey"]].append(q)
    for level, group in floors.items():
        group = [q for q in group if q["tag"] in TABLES | CHAIRS | SEATS | set(UNITS) | {"computerScreen", "sun_lounger", "exam_couch", "treadmill", "spin_bike", "market_stall"}]
        if len(group) < 4:
            continue
        x, y = [q["x"] for q in group], [q["y"] for q in group]
        w, h = max(x) - min(x) + 8, max(y) - min(y) + 8
        k = min(2600 / w, 1900 / h, 60)
        pic = Image.new("RGB", (round(w * k), round(h * k)), "white")
        pen = ImageDraw.Draw(pic)
        at = lambda p, x0=min(x) - 4, y1=max(y) + 4: ((p[0] - x0) * k, (y1 - p[1]) * k)      # noqa: E731, B023
        for z in {round(q["z"], 1) for q in group}:
            for c in cuts[z][1] if z in cuts else ():
                pen.line([at(p) for p in c.coords], fill="#999999", width=2)
        for q in group:
            a, d = A.FOOT.get(q["tag"], A.CAT[q["tag"]]["size"][:2])
            lx, ly = q["look"]
            c = "#D00000" if q["guid"] in wrong else "#1560A8" if q["tag"] in CHAIRS | SEATS else "#444444"
            put = lambda i, j, q=q, lx=lx, ly=ly: at((q["x"] - i * ly + j * lx, q["y"] + i * lx + j * ly))      # noqa: E731
            pen.line([put(i * a / 2, j * d / 2) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))], fill=c, width=1)
            pen.line([put(0, 0), put(0, .6)], fill=c, width=2)
            pen.polygon([put(-.09, .5), put(.09, .5), put(0, .72)], fill=c)
        pic.save(folder / f"{name} {level}.png")


def main(path, show=0, out=None, plan=None):
    things, cuts, panes, low = read(path)
    by = collections.defaultdict(list)
    for q in things:
        by[round(q["z"], 0)].append(q)

    def ray(q, d, far=6.0, side=0.0):
        """The free distance from the middle of a piece along d."""
        tree = cuts.get(round(q["z"], 1))
        ox, oy = q["x"] - d[1] * side, q["y"] + d[0] * side
        if tree is None:
            return far
        ln = LineString([(ox, oy), (ox + d[0] * far, oy + d[1] * far)])
        best = far
        for i in tree[0].query(ln, predicate="intersects"):
            best = min(best, Point(ox, oy).distance(ln.intersection(tree[1][i])))
        return best

    n, bad = collections.Counter(), collections.defaultdict(list)

    def glazed(q, look):
        """Glass close behind a tall unit, at more than one place of its width."""
        tree = panes.get(round(q["z"], 1))
        if tree is None:
            return False
        hits = 0
        for side in (-.3, 0, .3):
            ox, oy = q["x"] - look[1] * side, q["y"] + look[0] * side
            hits += len(tree[0].query(LineString([(ox, oy), (ox - look[0] * (q["d"] / 2 + .35), oy - look[1] * (q["d"] / 2 + .35))]), predicate="intersects")) > 0
        return hits > 1

    def hangs(q, look):
        """A solid wall behind both ends and the middle of a picture."""
        for side in (-.42 * q["w"], 0, .42 * q["w"]):
            ox, oy = q["x"] - look[1] * side + look[0] * .05, q["y"] + look[0] * side + look[1] * .05
            ln = LineString([(ox, oy), (ox - look[0] * .22, oy - look[1] * .22)])
            solid, glass = (t is not None and len(t[0].query(ln, predicate="intersects")) > 0 for t in (cuts.get(round(q["z"], 1)), low.get(round(q["z"], 1))))
            if not solid or glass:
                return False
        return True

    def check(rule, q, ok, why="", turn=0):
        """turn: the degrees that put it right (0: a turn does not help)."""
        n[rule] += 1
        if not ok:
            bad[rule].append({"turn": round(float(turn), 1), "tag": q["tag"], "storey": q["storey"], "at": [round(q["x"], 2), round(q["y"], 2), round(q["z"], 2)], "guid": q["guid"], "why": why})

    for q in things:
        tag, look = q["tag"], q["look"]
        near = [o for dz in (-1, 0, 1) for o in by[round(q["z"], 0) + dz] if o is not q and abs(o["x"] - q["x"]) < 4 and abs(o["y"] - q["y"]) < 4]
        if tag in CHAIRS:
            best = None
            for o in near:
                if o["tag"] in TABLES and abs(o["z"] - q["z"]) < .3:
                    w, d = A.FOOT.get(o["tag"], A.CAT[o["tag"]]["size"][:2])
                    dx, dy = q["x"] - o["x"], q["y"] - o["y"]
                    lx, ly = o["look"]
                    a, b = dx * -ly + dy * lx, dx * lx + dy * ly          # across and along the table
                    ca, cb = max(-w / 2, min(w / 2, a)), max(-d / 2, min(d / 2, b))
                    gap = math.hypot(a - ca, b - cb)
                    if gap < .75 and (best is None or gap < best[0]):
                        px, py = o["x"] + ca * -ly + cb * lx, o["y"] + ca * lx + cb * ly
                        tx, ty = (px - q["x"], py - q["y"]) if gap > .08 else (-dx, -dy)
                        best = (gap, (tx * look[0] + ty * look[1]) / (math.hypot(tx, ty) or 1), o["tag"],
                                math.degrees(math.atan2(look[0] * ty - look[1] * tx, tx * look[0] + ty * look[1])))
            if best is not None:
                check("table", q, best[1] > .5, f"looks {math.degrees(math.acos(max(-1, min(1, best[1])))):.0f} degrees away from the {best[2]}", best[3])
                continue
        if tag in CHAIRS or tag in SEATS:
            f, b = ray(q, look), ray(q, (-look[0], -look[1]))
            check("wall", q, f > .9 + q["d"] / 2 - .3 or f > b, f"{f:.1f} m to a wall in front")
            if tag in SEATS:
                check("view", q, not (f < 2.5 and b > f + 1.0), f"{f:.1f} m free in front, {b:.1f} m behind", 180)
        if tag in UNITS:
            back = min(ray(q, (-look[0], -look[1]), side=s) for s in (-.2, 0, .2)) - q["d"] / 2
            twin = any(o["tag"] == tag and math.hypot(o["x"] - q["x"], o["y"] - q["y"]) < q["d"] + .25 and o["look"][0] * look[0] + o["look"][1] * look[1] < -.9 for o in near)
            row = tag.startswith("kitchen") or tag in ("wc_cubicle", "shower_cubicle")
            f = ray(q, look) - q["d"] / 2
            check("back", q, back < .35 or twin or row and back < .6, f"{back:.1f} m behind it, {f:.1f} m in front", 180 * (f < .35 and back > UNITS[tag]))
            if A.CAT[tag]["size"][2] > 1.25 and not row:
                check("glass", q, not glazed(q, look), "in front of glass")
            check("front", q, f > UNITS[tag], f"{f:.1f} m in front of it")
        if tag in HUNG:
            check("art", q, hangs(q, look), "no solid wall behind it")
        if tag == "computerScreen":
            c = [o for o in near if o["tag"] in CHAIRS and math.hypot(o["x"] - q["x"], o["y"] - q["y"]) < 1.4]
            if c:
                check("screen", q, any((o["x"] - q["x"]) * look[0] + (o["y"] - q["y"]) * look[1] > .25 for o in c), "no chair in front of it", 180)
        if tag in ("cabinetTelevision", "televisionModern"):
            s = [o for o in near + [o for o in by[round(q["z"], 0)] if math.hypot(o["x"] - q["x"], o["y"] - q["y"]) < 6] if o["tag"] in SEATS | CHAIRS]
            ok = any((o["x"] - q["x"]) * look[0] + (o["y"] - q["y"]) * look[1] > .6
                     and (q["x"] - o["x"]) * o["look"][0] + (q["y"] - o["y"]) * o["look"][1] > .6 * math.hypot(o["x"] - q["x"], o["y"] - q["y"]) for o in s)
            check("sofa", q, ok, "no seat looks at it")
    total, wrong = sum(n.values()), sum(map(len, bad.values()))
    print(f"== {pathlib.Path(path).stem}: {len(things)} objects, {total} checks, {wrong} wrong ({wrong / max(total, 1):.1%})")
    for rule in ("table", "wall", "view", "back", "glass", "front", "screen", "sofa", "art"):
        if n[rule]:
            tags = collections.Counter(b["tag"] for b in bad[rule])
            print(f"  {rule:7s}{len(bad[rule]):5d} of {n[rule]:<6d}", dict(tags.most_common(6)) if tags else "")
    for rule in bad:
        for b in bad[rule][:show]:
            print("   ", rule, b["storey"], b["tag"], b["at"], b["why"], f"(turn it {b['turn']:.0f})" if b["turn"] else "")
    if out:
        pathlib.Path(out).write_text(json.dumps(bad, indent=1))
    if plan:
        draw(plan, pathlib.Path(path).stem, things, cuts, bad)
    return wrong / max(total, 1) > .01


if __name__ == "__main__":
    a = sys.argv[1:]
    sys.exit(main(a[0], int(a[a.index("--list") + 1]) if "--list" in a else 0, a[a.index("--json") + 1] if "--json" in a else None, a[a.index("--plan") + 1] if "--plan" in a else None))
