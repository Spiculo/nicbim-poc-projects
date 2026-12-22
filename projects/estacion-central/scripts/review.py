"""Estación Central, revision C2 (integral review, decision E-R in docs/decisions.md). Two NicBim versions:

    tools/nbkit/run projects/estacion-central/scripts/build.py review documents2

review      M6  every room has a way in: doors to the stair halls and lifts on every floor, a gallery along the tech
                studios, a corridor on level 2; market stalls in aisles; furniture by use; no people
documents2  M7  the drawings and sheets again, revision C2
"""
from __future__ import annotations

import json

from shapely.geometry import Point, Polygon

import build as b
import reviewkit as R       # tools/nbkit/reviewkit.py

F, W, L, HEAD, TOWER, ARC, BAYS = b.F, b.W, b.L, b.HEAD, b.TOWER, b.ARC, b.BAYS
A = b.ANGLE
GALLERY = 16.0                       # the studios' gallery on level 1: u 16.0 to 18.2, along the shed
BACK = 15.3                          # level 2: the corridor behind the studios, v 15.3 to 17.7
SITE_AREA = json.loads((b.SITE / "context.json").read_text())["exclude_areas"][0]


def review(s):
    with s.milestone("M6 Integral review (revision C2)",
                     "Every room can be reached. The stair halls and lifts get doors on every floor; a gallery along "
                     "the shed links the tech studios on level 1 to both stairs; level 2 gets a corridor behind its "
                     "studios; the toilets get doors. The market is a hall with stalls in aisles. Rooms are furnished "
                     "by use. The blocks round the station come from the 2017 survey. People are taken out."):
        g, made = "Ground", []
        R.clean(s, SITE_AREA)
        R.city(s, b.SITE / "context", g)
        # out: the brick walls that doubled the concourse wall, the counters that filled the market and the café
        gone = [w.GlobalId for lv in ("Ground", "Level 1") for w in R.on(lv, "IfcWall")
                if R.status(w) == "new" and _on_line(w, HEAD) and _type(w) == "Brick wall 300"]
        gone += [e.GlobalId for e in R.model().by_type("IfcSlab") if _type(e) in ("Stall counter 900", "Awning 80")]
        gone += [e.GlobalId for lv in ("Ground", "Level 1", "Level 2") for e in R.on(lv, "IfcSpace", live=False)]
        R.delete(s, gone)

        def door(lv, u, v, w=1.2, h=2.3, **k):
            made.append(R.door(s, lv, F(u, v), w, h, **k))
        # stair halls: from the arcade, the café, the yard and Paraguay; on the floors above, from the landings
        east = W - TOWER
        door(g, TOWER, 2.4, 1.6, 2.6)
        door(g, TOWER, 9.5, 1.2)
        door(g, east, 1.9, 1.6, 2.6)
        door(g, 0, L - TOWER + 1.2, 1.2, 2.6)
        door(g, W, L - TOWER + 1.2, 1.2, 2.6)
        for p, q in (((TOWER, .4), (TOWER, TOWER)), ((TOWER, TOWER), (.4, TOWER)), ((east, .4), (east, TOWER)), ((east, TOWER), (W - .4, TOWER))):
            made.append(b.wall(s, "Level 2", p, q, 3.3, "Partition 150", "Stair wall"))   # the stairs were open to the rooms
        for lv in ("Level 1", "Level 2"):
            door(lv, TOWER, 9.5, 1.4)
            door(lv, east, 9.5, 1.4)
        door("Level 1", TOWER, L - 3.4, 1.4)
        door("Level 1", east, L - 3.4, 1.4)
        # lifts: a door on each floor, towards the middle of the stair hall
        z = dict(b.LEVELS)
        for (u0, v0) in b.TOWERS.values():
            west, south = u0 == 0, v0 == 0
            u = u0 + (8.0 if west else 4.0)
            for lv in ("Ground", "Level 1", "Level 2")[:3 if south else 2]:
                door(lv, u, v0 + 4.3, 1.1, 2.1, tall=g, sill=z[lv], near=.4)
        # toilets
        door(g, 64.0, 14.5, 1.2, 2.2)
        door(g, 76.0, 24.0, 1.4, 2.2)
        door(g, 0.0, 168.0, 1.6, 2.6, near=.6)                                      # the kiosk on the plaza
        # level 1: the gallery along the shed, u 16.0 to 18.2, from the headhouse to the north stair
        l1 = "Level 1"
        door(l1, 17.1, HEAD, 1.6, 2.6, hole=True)
        for v in BAYS[1:-1]:
            made.append(R.door(s, l1, F(17.1, v), 1.8, 2.7, hole=True))
        made.append(b.wall(s, l1, (GALLERY, HEAD + .3), (GALLERY, L - TOWER), 4.8, "Glass wall 60", "Studio gallery"))
        made.append(b.wall(s, l1, (TOWER + .2, L - TOWER), (GALLERY, L - TOWER), 4.8, "Partition 150"))
        for v0, v1 in zip(BAYS, BAYS[1:]):
            door(l1, GALLERY, v0 + 3.0, 1.4, 2.4, near=.3)
        door(l1, 21.0, 3.0, 1.4, 2.4)
        door(l1, 21.0, 15.0, 1.4, 2.4)
        door(l1, 63.0, 3.0, 1.4, 2.4)
        # level 2: a corridor behind the studios
        l2 = "Level 2"
        made.append(b.wall(s, l2, (21.0, BACK), (63.0, BACK), 3.2, "Glass wall 60", "Studio corridor"))
        for u in (21.0, 42.0, 63.0):
            made.append(R.door(s, l2, F(u, 16.5), 1.6, 2.4, hole=True))
        for u in (25.0, 38.0, 46.0, 59.0):
            door(l2, u, BACK, 1.2, 2.3, near=.3)
        made = [m for m in made if m]
        # the civic hall rises through level 1: the floor over it was never cut
        x, y = F(42.0, 11.0)
        for e in R.on(l1, "IfcSlab"):
            pts = json.loads((s.t("elements.get", elements=[e.GlobalId])["items"][0].get("properties", {}).get("KIMBIM_Slab") or {}).get("Points", "[]"))
            if len(pts) > 2 and Polygon(pts).contains(Point(x, y)):
                s.t("create.slab_opening", slab=e.GlobalId, points=b.FR(30.4, 5.4, 53.6, 17.6))
                print("civic hall opened", flush=True)
        # rooms again, on the new plan
        rooms = [(g, (42, 2.5), "Arcade"), (g, (42, 11), "Civic hall"), (g, (25, 11), "Café"), (g, (59, 11), "Bike hub"),
                 (g, (68, 14), "Toilets"), (g, (68, 8), "First aid"), (g, (74, 60), "Market hall"), (g, (74, 21), "Toilets"),
                 (g, (69, 134), "Store"), (g, (0, 172), "Kiosk"), (l1, (16, 9), "Reading room"), (l1, (26, 3), "Gallery"),
                 (l1, (68, 9), "Co-working"), (l1, (17.1, 60), "Studio gallery"), (l1, (74, 24), "Market kitchen"),
                 (l1, (69, 130), "Producers' office"), (l2, (30, 9), "Tech studio"), (l2, (54, 9), "Tech studio"),
                 (l2, (30, 16.5), "Corridor"), (l2, (16, 9), "Events room"), (l2, (68, 9), "Training room"), (l2, (6, 1.2), "Stair"), (l2, (W - 6, 1.2), "Stair")]
        rooms += [(lv, (u0 + 6, v0 + 1.2), "Stair") for (u0, v0) in b.TOWERS.values() for lv in (g, l1)]
        for v0, v1 in zip(BAYS, BAYS[1:]):
            rooms += [(g, (9, (v0 + v1) / 2), "Workshop"), (l1, (9, (v0 + v1) / 2), "Tech studio")]
        for lv, at, name in rooms:
            try:
                s.room(lv, F(*at), name)
            except Exception as ex:  # noqa: BLE001
                print("room skipped:", lv, name, str(ex)[:100])
        # ------------------------------------------------ furniture by use
        for lv, name, use in ((g, "Café", "cafe"), (g, "Bike hub", "bikes"), (g, "Toilets", "toilets"), (g, "First aid", "consult"),
                              (g, "Store", "store"), (g, "Kiosk", "cafe"), (g, "Workshop", "workshop"), (l1, "Reading room", "library"),
                              (l1, "Co-working", "office"), (l1, "Tech studio", "office"), (l1, "Market kitchen", "kitchen"),
                              (l1, "Producers' office", "office"), (l2, "Tech studio", "office"), (l2, "Events room", "study"),
                              (l2, "Training room", "classroom")):
            R.furnish(s, lv, name, use)
        P = lambda lv, items, z_=0.0: R.put(s, lv, F, A, items, z_)
        # the civic hall: rows with a middle aisle, looking at the speaker by the garden windows
        P(g, [("chair", 35.0 + .62 * i + (1.6 if i > 10 else 0), 7.6 + 1.05 * k, 180) for k in range(7) for i in range(22)])
        P(g, [("tableCross", 42.0, 16.0, 180), ("chairCushion", 41.4, 16.75, 0), ("chairCushion", 42.6, 16.75, 0)])
        P(l1, [("loungeDesignSofa", 24.5 + 9.0 * k, 1.1, 180) for k in range(4)] + [("potted_plant", 29.0 + 9.0 * k, .9, 0) for k in range(4)])
        # the market: two aisles; stalls on both walls and back to back in the middle, free at the doors
        gates = (40.0, 64.0, 88.0, 112.0)
        v = 32.6
        while v < 124:
            if all(abs(v - q) > 3.4 for q in gates):
                P(g, [("market_stall", ARC[1] + 1.5, v, 90), ("market_stall", W - 1.5, v, -90), ("market_stall", 73.8, v, -90), ("market_stall", 75.7, v, 90)])
            v += 3.15
        P(g, [("tableCross", 75.0, v_, 90) for v_ in (27.5,)] + [("flat_bench", 71.0, 27.5, 90), ("flat_bench", 79.0, 27.5, 90)])
        # under the arch: tables on the old track 7, benches on the platforms facing the gardens, play on the deck
        for v in range(33, 146, 9):
            if v % 18:
                P(g, [("tableRound", 63.2, v, 0), ("chairModernCushion", 63.2, v + .72, 0), ("chairModernCushion", 63.2, v - .72, 180)])
        P(g, [("timber_bench", 35.4, v, -90 + 180) for v in range(33, 146, 12)] + [("timber_bench", 44.4, v, -90) for v in range(39, 146, 12)])
        P(g, [("play_tower", 52.0, 50.5, 0), ("swing", 52.5, 58.0, 0), ("play_tower", 53.0, 66.5, 180), ("swing", 52.5, 73.0, 0)])
        P(g, [("timber_bench", 49.4, v, 90) for v in (47.0, 55.0, 63.0, 71.0)])
        for k in range(4):                                   # rows of loose chairs before the stage
            P(g, [("chair", 47.6 + .75 * i, 119.6 + 1.1 * k, 180) for i in range(12)])
        # a commuter train at platform 1
        c = sum(b.strip("T1")) / 2
        P(g, [("train_car", c, 136.0, 0), ("train_car_end", c, 113.7, 0)], -.6)
        # the arcade: café tables on the west half, bicycle racks on the east half
        P(g, [q for u in range(15, 32, 4) for q in (("tableRound", u, 1.9, 0), ("chairModernCushion", u - .72, 1.9, 90), ("chairModernCushion", u + .72, 1.9, -90))])
        P(g, [("bike_rack", u, 1.7, 0) for u in (56.0, 61.0, 66.0)])
        # the plazas: column lamps, benches, tables at the kiosk
        P(g, [("column_lamp", u, -16.5, 0) for u in range(0, 90, 14)] + [("column_lamp", -8.6, v, 0) for v in range(8, 150, 16)]
          + [("column_lamp", u, v, 0) for u in (10.0, 45.0, 72.0) for v in (157.0, 171.0, 185.0, 199.0)], .02)
        P(g, [("timber_bench", u, -9.0, 0) for u in (6, 12, 18, 24, 60, 66, 72, 78)] + [("bike_rack", 57.0 + 5.0 * k, -5.0, 0) for k in range(2)], .02)
        P(g, [q for u in (-4.0, 0.0, 4.0) for v in (164.6,) for q in
              (("tableRound", u, v, 0), ("chairModernCushion", u, v + .72, 0), ("chairModernCushion", u, v - .72, 180))], .02)
        s.status(made, "new")
        faces = [m for m in made if R.model().by_guid(m).is_a("IfcDoor")]
        inside = [m for m in faces if R.storey(R.model().by_guid(m)) != g]
        s.surface([m for m in faces if m not in inside], "Clear glass")
        s.surface(inside, "Timber")
        s.t("elements.rename", elements=[m for m in faces if m not in inside], name="Glazed door")
        s.t("elements.rename", elements=inside, name="Timber door")


def _type(e):
    return next((r.RelatingType.Name or "" for r in e.IsTypedBy or () if r.RelatingType), "")


def _on_line(w, v):
    x, y, _ = R.xyz(w)
    return abs(b.G(x, y)[1] - v) < .3


def documents2(s):
    with s.milestone("M7 Drawings and sheets for revision C2", "Every drawing cropped again; revision C2 on every title block."):
        for level, _ in b.PLANS:
            s.hide_in([f"{level} Floor Plan"], [e.GlobalId for e in R.model().by_type("IfcBuildingElementProxy") if (e.Name or "").startswith("Context ")])
            s.crop_world(f"{level} Floor Plan", b._box(-11, -9, 85, b.L + 1.5), margin=3)
        for name, (p, q, _d, (z0, z1)) in b.SECTIONS.items():
            s.hide_in([name], b.hidden_sets(s)[0])
            s.crop_world(name, [F(*p) + [z0], F(*q) + [z1]], margin=4)
        for name, (p, q, _d) in b.ELEVATIONS.items():
            s.hide_in([name], b.hidden_sets(s)[0])
            s.crop_world(name, [F(*p) + [-2], F(*q) + [b.TOP + 1]], margin=4)
        for sheet in s.t("sheets.list")["sheets"]:
            s.title_block(sheet["number"], revision="C2", date="December 2026", issued="Concept design, revision C2")


def gables(s):
    """The two nave roofs end at the north towers without a wall: the sky showed over the rooms of level 1."""
    import math
    with s.milestone("Gable walls at the north towers", "The nave roofs are closed at their north end."):
        for k, (u0, u1) in enumerate(((0, b.ARC[0]), (b.ARC[1], b.W))):
            z, t, v1 = dict(b.LEVELS)["Level 2"], math.tan(math.radians(24)), b.L - b.TOWER
            ring = [(u0, z), (u1, z), (u1, z + .5 * t), ((u0 + u1) / 2, z + ((u1 - u0) / 2 + .5) * t), (u0, z + .5 * t)]
            P = [(*b.F(u, v), h) for v in (v1 - .25, v1 + .02) for u, h in ring]
            f = [(1, 2, 3), (1, 3, 4), (1, 4, 5), (8, 7, 6), (9, 8, 6), (10, 9, 6)]
            for i in range(5):
                j = (i + 1) % 5
                f += [(i + 1, i + 6, j + 6), (i + 1, j + 6, j + 1)]
            path = b.SITE / "context" / f"gable-{k}.obj"
            path.write_text("".join("v {:.3f} {:.3f} {:.3f}\n".format(*q) for q in P) + "".join("f {} {} {}\n".format(*q) for q in f))
            s.mesh("Level 2", path, "Gable wall", "Stucco cream")


def finishes(s):
    R.finishes(s, ['Ground', 'Level 1', 'Level 2'], title="Floor finishes and walls (revision C2)")


def titles(s):
    with s.milestone("The client on every title block", "The study is independent: the title blocks name Spiculo."):
        for sheet in s.t("sheets.list")["sheets"]:
            s.title_block(sheet["number"], client="Spiculo")
        R.site_plan(s, b)


def fit(s):
    with s.milestone("The plans fit their sheets", "The plans at 1:400 stay inside the frame, and the bay section shows the bay without the city behind it."):
        for num, pair in (("A-101", b.PLANS[0:2]), ("A-102", b.PLANS[2:4]), ("A-401", b.PLANS[0:2])):
            for i, (level, _) in enumerate(pair):
                s.t("drawings.set_scale", drawing=f"{level} Floor Plan", scale=400)
                s.crop_world(f"{level} Floor Plan", b._box(-11, -9, 85, b.L + 1.5), margin=3)
                s.put(num, f"{level} Floor Plan", (60 + 370 * i, 30), 400)
        name, p, q, _d = b.DETAIL
        s.hide_in([name], [g for part in b.hidden_sets(s) for g in part] + [e.GlobalId for e in R.model().by_type("IfcGeographicElement")])
        s.crop_world(name, [F(*p) + [-1.5], F(*q) + [20.5]], margin=4)


def openings(s):
    """Doors on the axis of the old windows, and no window behind a door."""
    with s.milestone("Doors on the axis of the old windows", "The workshop doors on Rio Negro and the market doors on Paraguay take the place of a window, so the "
                     "masonry between two windows stays whole. The windows drawn twice, or behind an arcade door, come off."):
        g = "Ground"
        _, at = R.on_axis(s, g, "Rambla wall Ground", [round(L - (p + q) / 2, 2) for p, q in zip(BAYS, BAYS[1:])], 2.4, 5.0)
        print("Rio Negro doors, v:", [round(L - x, 2) for x in at], "walls:", BAYS)
        _, gates = R.on_axis(s, g, "Paraguay wall Ground", [40.0, 64.0, 88.0, 113.0], 3.0, 5.0)
        print("Paraguay doors, v:", gates)
        gone = []
        for lv, name in ((g, "Arcade wall Ground"), ("Level 1", "La Paz wall Level 1")):
            w = next(e for e in R.on(lv, "IfcWall") if e.Name == name)
            fills = [(f.RelatedBuildingElement, R.span(f.RelatedBuildingElement)) for r in w.HasOpenings for f in r.RelatedOpeningElement.HasFillings]
            for e, (a0, a1, z0, z1) in fills:
                for q, (c0, c1, y0, y1) in fills:
                    if e != q and e.is_a("IfcWindow") and min(a1, c1) - max(a0, c0) > .05 and (q.is_a("IfcDoor") or z1 - z0 < y1 - y0):
                        gone.append(e.GlobalId)
        # nothing stands in the way of a street door
        for e in R.model().by_type("IfcFurniture"):
            if R.storey(e) != g:
                continue
            u, v = b.G(*R.xyz(e)[:2])
            wide = 3.1 if "stall" in (e.Name + R.tag_of(e)).lower() else 1.9
            if (W - 3.2 < u < W and any(abs(v - q) < wide for q in gates)) or (0 < u < 1.6 and any(abs(v - (L - q)) < 1.6 for q in at)):
                print("out of the way of a door:", e.Name, round(u, 1), round(v, 1))
                gone.append(e.GlobalId)
        print("taken out:", R.delete(s, gone))
        for name, depth in (("La Paz elevation", 62), ("Paraguay elevation", 54)):          # so that the arch is in the drawing
            s.t("drawings.set_view", drawing=name, depth=depth)


STAGES = {"openings": openings, "mend": lambda s: R.mend(s, "estacion-central"), "facing": lambda s: R.facing(s, "estacion-central"), "fit": fit, "titles": titles, "review": review, "gables": gables, "finishes": finishes, "documents2": documents2}
