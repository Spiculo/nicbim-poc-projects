"""Torre Aguada, revision C2 (the integral review, decisions P34 to P36): one NicBim version for the model and one for
the drawings.

    tools/nbkit/run projects/torre-aguada/scripts/build.py review documents2

review      every home gets a glass door to its balcony; the west core opens on the cooperatives' roof garden; the
            school gets its own stair from its entrance hall to the playground on the roof; doors to the schoolyard and
            the childcare garden, gates on Paraguay; the rooms of the base get their real uses, toilets and furniture
base_rooms  the health centre, the lobbies and the shops get rooms of a real size
documents2  the drawings and sheets again, revision C2
"""
from __future__ import annotations

import json

import build as b
import reviewkit as R       # tools/nbkit/reviewkit.py

F, FR, FAC, COR, APTS, SHOW = b.F, b.FR, b.FAC, b.COR, b.APTS, b.SHOW
A = b.ANGLE
SITE_AREA = json.loads((b.SITE / "context.json").read_text())["exclude_areas"][0]
STAIR = (-52.5, 40.2, -43.9, 45.0)           # the school's stair, u0, v0, u1, v1: from the entrance hall to the roof
BASE = {  # (level, bar): names and uses of the outer rooms, then of the inner rooms, in the order of build.BAR_ROOMS
    ("Ground", "west"): ([("Health centre reception", "reception"), ("Vaccination", "physio"), ("Bike store", "bikes")],
                         [("Café", "cafe"), ("Bakery", "shop"), ("Bookshop", "shop"), ("Pharmacy", "shop"), ("Greengrocer", "shop"),
                          ("Residents' lobby", "waiting"), ("Bicycle repair", "workshop")]),
    ("Ground", "east"): ([("Childcare", "childcare"), ("Childcare", "childcare"), ("School dining room", "kitchen"), ("School workshop", "workshop")],
                         [("Childcare reception", "reception"), ("Stationery shop", "shop"), ("School entrance", None), ("Residents' lobby", "waiting"),
                          ("Laundry", "laundry")]),
    ("Level 1", "west"): ([("Physiotherapy", "physio"), ("Waiting room", "waiting"), ("Health classroom", "study"), ("Staff room", "kitchen")],
                          [("Consulting room", "consult")] * 4 + [("Toilets", "toilets")] + [("Consulting room", "consult")] * 4
                          + [("Health office", "office"), ("Meeting room", "meeting")]),
    ("Level 2", "west"): ([("Assembly hall", "hall"), ("Homework club", "homework"), ("Workshop", "workshop")],
                          [("Cooperative office", "office"), ("Meeting room", "meeting"), ("Co-working", "office"), ("Toy library", "childcare"),
                           ("Toilets", "toilets"), ("Laundry", "laundry"), ("Shared kitchen", "kitchen"), ("Reading room", "library"),
                           ("Music room", "mats"), ("Craft room", "workshop"), ("Tool library", "store")]),
    ("Level 1", "east"): ([("Classroom", "classroom")] * 7 + [("Classroom", "classroom")] * 2,
                          [("Staff room", "kitchen"), ("Classroom", "classroom"), ("Library", "library"), ("Library", "library"), ("School stair", None),
                           ("Toilets", "toilets"), ("Classroom", "classroom"), ("Classroom", "classroom"), ("Head's office", "office"),
                           ("Classroom", "classroom"), ("Classroom", "classroom")]),
    ("Level 2", "east"): ([("Classroom", "classroom")] * 7 + [("Classroom", "classroom")] * 2,
                          [("Art room", "workshop"), ("Classroom", "classroom"), ("Science room", "workshop"), ("Music room", "mats"), ("School stair", None),
                           ("Toilets", "toilets"), ("Classroom", "classroom"), ("Classroom", "classroom"), ("Computer room", "office"),
                           ("Classroom", "classroom"), ("Classroom", "classroom")]),
}


def review(s):
    with s.milestone("M5 Integral review (revision C2)",
                     "Every home opens on its balcony through a glass door. The residents reach the roof garden from the "
                     "west core; the school has its own stair to the playground on the roof, and doors to the schoolyard "
                     "and the childcare garden, so pupils and residents do not share a route. The base has real rooms: "
                     "consulting rooms, classrooms, shops, halls, toilets. People are taken out."):
        g, l2, l3 = "Ground", "Level 2", "Level 3"
        made = []
        R.clean(s, SITE_AREA)
        R.city(s, b.SITE / "context", g)
        P = lambda lv, items, z=0.0: R.put(s, lv, F, A, items, z)

        def door(lv, u, v, w=1.2, h=2.3, **k):
            q = R.door(s, lv, F(u, v), w, h, **k)
            made.append(q)
            return q
        # ------------------------------------------------ the homes: a glass door to every balcony
        first, whole = b.HOMES[0], []
        bays = [int((u0 + (4.0 if n == 3 else 2.0) + 80) // 2) for u0, _, n in APTS]      # the bay of the living room
        for level in b.HOMES:
            for w in [e for e in R.on(level, "IfcCurtainWall") if (e.Name or "") == "Tower facade"]:
                x, y = s.t("create.curtain_wall_info", curtain_wall=w.GlobalId)["axis"][:2]
                south = b.G(x, y)[1] < 70
                s.bridge("update_curtain_wall", w.GlobalId, json.dumps({"panels": {str(k if south else 19 - k): {"kind": "open"} for k in bays}}))
        h = b.FLOOR_H - 0.3
        for v in FAC:
            for k in bays:
                u0 = -80.0 + 2 * k
                q = b.wall(s, first, (u0 + .03, v), (u0 + 1.97, v), h, "Glass wall 60", "Balcony door")
                whole += [q]
                s.opening("door", q, .97, 1.7, 2.35, sill=0.0)
        s.t("elements.rename", elements=[d.GlobalId for d in R.on(first, "IfcDoor") if abs(b.G(*R.xyz(d)[:2])[1] - 72.4) > 9.5
                                         and -80 < b.G(*R.xyz(d)[:2])[0] < -40], name="D9 Balcony door")
        for level in b.HOMES[1:]:
            whole += b.copy_to(s, whole[:8], level)
        made += whole
        print("balcony doors:", len(whole), flush=True)
        # ------------------------------------------------ level 3: the roof garden from the west core
        gone = [e.GlobalId for e in R.on(l3, "IfcSlab") if (e.Name or "") == "Balcony planter" and b.G(*R.xyz(e)[:2])[1] < 70]
        R.delete(s, gone)
        made.append(b.slab(s, l3, b.rect(-79.5, 60.2, -40.5, 60.7), "Planting 600", 0.5, "Balcony planter"))
        door(l3, -81.6, FAC[0], 1.1, 2.1, near=.4)
        door(l3, -84.0, b.TV[0] + .1, 1.6, 1.08, near=.3, hole=True)
        # ------------------------------------------------ the school's own stair, from its hall to the playground
        u0, v0, u1, v1 = STAIR
        st = s.t("create.stair", level=g, start=F(u0 + .4, v0 + 1.0), end=F(u1 - .4, v0 + 1.0), width=1.6, shape="U", turn="left", storeys=3, cut_slab=False)["guids"]
        made += st
        hole = FR(u0 + .68, v0 + .1, u1, v1 - .2)               # the floor meets the last step
        for lv in ("Level 1", l2, l3):
            print(lv, "floors cut:", R.cut_floor(s, lv, F((u0 + u1) / 2, (v0 + v1) / 2), hole))
        for lv in ("Level 1", l2):
            made += s.t("create.railing", level=lv, points=[F(u1, v0 + 2.4), F(u1, v1 - .2), F(u0 + .2, v1 - .2)], height=1.1)["guids"]
        box = b.rect(u0 - 1.35, v0 - .3, u1 + .3, v1 + .2)
        for p, q in zip(box, box[1:] + box[:1]):
            made.append(b.wall(s, l3, p, q, 2.7, "Glass wall 60", "School stair head"))
        made.append(b.slab(s, l3, b.rect(u0 - 1.5, v0 - .6, u1 + .6, v1 + .5), "Fin slab 200", 2.9, "School stair head"))
        door(l3, u0 - .55, v0 - .3, 1.2, near=.3)                    # south, onto the playground
        # ------------------------------------------------ the yards: doors from the rooms, gates on Paraguay
        for v in (15.77, 31.32, 46.86, 54.63, 89.2):
            door(g, b.BARS["east"]["out"], v, 1.2, 2.4)
        for v in (30.0, 74.0):
            door(g, -9.5, v, 1.6, 1.35, near=.3)
        door(g, -20.0, 52.0, 1.2, 1.35, near=.3)
        made = [m for m in made if m]
        doors = [m for m in made if R.model().by_guid(m).is_a("IfcDoor")]
        s.surface(doors, "Clear glass")
        s.t("elements.rename", elements=doors, name="D10 Garden door")
        # ------------------------------------------------ the base: real rooms
        names = {"Health centre", "Cooperative hall", "School", "Childcare", "Shop", "Lobby", "Café", "Bike store"}
        R.delete(s, [e.GlobalId for lv in ("Ground", "Level 1", l2) for e in R.on(lv, "IfcSpace", live=False) if (e.LongName or e.Name) in names])
        for (lv, side), (outer, inner) in BASE.items():
            q = b.BARS[side]
            for zone, spec, um in ((b.BAR_ROOMS[(side, lv)][0], outer, (q["out"] + q["cor_out"]) / 2),
                                   (b.BAR_ROOMS[(side, lv)][1], inner, (q["cor_in"] + q["inn"]) / 2)):
                if len(zone) != len(spec):
                    print("ROOM LIST", lv, side, len(zone), len(spec), flush=True)
                for (a, c, _), (name, use) in zip(zone, spec):
                    b.room(s, lv, F(um, (a + c) / 2), name)
        uses = {}
        for (lv, side), (outer, inner) in BASE.items():
            for name, use in outer + inner:
                uses[(lv, name)] = use
        for (lv, name), use in uses.items():
            if use == "hall":
                P(lv, [("chair", -88.4 + .62 * i, 12.0 + 1.1 * k, 0) for k in range(14) for i in range(12) if not 5 <= i < 7]
                  + [("tableCross", -85.0, 34.5, 0), ("chairCushion", -85.6, 35.3, 0), ("chairCushion", -84.4, 35.3, 0)])
            elif use:
                R.furnish(s, lv, name, use)
        P(g, [("reception_desk", -52.0, 53.6, 0), ("chairDesk", -52.0, 54.4, 0), ("lockers", -45.0, 53.0, 0), ("timber_bench", -50.0, 48.8, 0), ("timber_bench", -46.6, 48.8, 0)])
        # ------------------------------------------------ the homes of level 30 furnished, one layout for each kind
        for side in ("S", "N"):
            f0, sg = (FAC[0], 1) if side == "S" else (FAC[1], -1)
            for a0, a1, n in APTS:
                cells = [((.12, .06, 3.33, 5.13), "bedroom"), ((3.47, .06, 8.53, 8.98), "living"), ((8.67, .06, 11.88, 5.13), "bedroom"),
                         ((8.67, 5.27, 11.88, 8.98), "bedroom"), ((.12, 5.27, 3.33, 8.98), "bath")] if n == 3 else \
                    [((.12, .06, 4.53, 6.63), "living"), ((4.67, .06, 7.88, 5.13), "bedroom"), ((4.67, 5.27, 7.88, 8.98), "bedroom"), ((.12, 6.77, 2.33, 8.98), "bath")]
                for (x0, d0, x1, d1), use in cells:
                    R.furnish_box(s, SHOW, FR(a0 + x0, f0 + sg * d0, a0 + x1, f0 + sg * d1), use, dress=use != "bath")
                x = a0 + (6.3 if n == 3 else 1.2)
                P(SHOW, [("tableRound", x, f0 - sg * 1.0, 0), ("chairModernCushion", x - .68, f0 - sg * 1.0, 90), ("chairModernCushion", x + .68, f0 - sg * 1.0, -90)])
        # ------------------------------------------------ the sky gardens and the viewpoint
        for lv in b.GARDENS:
            R.furnish(s, lv, "Sky garden", "kitchen")
            P(lv, [("timber_bench", u, v, t) for u, v, t in ((-72.0, 65.3, 180), (-76.0, 65.3, 180), (-48.0, 65.3, 180), (-44.0, 65.3, 180), (-72.0, 79.8, 0), (-76.0, 79.8, 0), (-48.0, 79.8, 0), (-44.0, 79.8, 0))])
            P(lv, [("play_tower", -74.0, 72.4, 0)], .05)
            P(lv, [q for u, v in ((-64.0, 63.6), (-60.0, 63.6), (-56.0, 63.6), (-64.0, 81.4), (-60.0, 81.4), (-56.0, 81.4))
                   for q in (("tableRound", u, v, 0), ("chairModernCushion", u - .68, v, 90), ("chairModernCushion", u + .68, v, -90))])
        P("Viewpoint", [("timber_bench", u, v, t) for u in (-76, -70, -64, -56, -50, -44) for v, t in ((63.6, 0), (81.2, 180))] + [("potted_plant", u, 72.4, 0) for u in (-70, -60, -50)])
        # ------------------------------------------------ the ground and the roofs
        P(g, [("timber_bench", -60.0 + d, v, 90 if d < 0 else -90) for v in (14, 26, 38, 50, 90) for d in (-.5, .5)]
          + [("planter", -60.0, v, 90) for v in (18, 22, 30, 34, 42, 46, 94)] + [("bush_flowers", -60.0, v, 0) for v in ()], .03)
        P(g, [q for v in (12.0, 15.0, 18.0, 21.0) for q in (("tableRound", -64.4, v, 0), ("chairModernCushion", -64.4, v - .68, 180), ("chairModernCushion", -64.4, v + .68, 0))], .03)
        P(g, [("column_lamp", u, v, 0) for v in (-40.0, -10.0) for u in range(-108, -8, 14)] + [("column_lamp", u, v, 0) for u in (-68.0, -52.0) for v in (-32.0, -20.0)]
          + [("column_lamp", -112.0, v, 0) for v in range(6, 104, 14)] + [("column_lamp", -6.5, v, 0) for v in range(6, 104, 14)], .02)
        P(g, [("timber_bench", -66.0, v, -90) for v in (-34, -28, -22, -16)] + [("timber_bench", -54.0, v, 90) for v in (-34, -28, -22, -16)]
          + [("bike_rack", u, 2.0, 0) for u in (-86, -81, -40, -35)], .02)
        P(g, [("play_tower", -20.0, 66.0, 0), ("swing", -20.0, 76.0, 0), ("timber_bench", -26.8, 60.0, 90), ("timber_bench", -26.8, 70.0, 90)], .06)
        P(g, [("play_tower", -20.0, 22.0, 90), ("timber_bench", -26.0, 27.0, 90)], .08)
        P(l3, [q for v in (14.5, 20.0, 28.5, 33.5, 42.5, 47.5) for q in (("table", -78.0, v, 0), ("chair", -78.5, v + .62, 0), ("chair", -77.5, v + .62, 0), ("chair", -78.5, v - .62, 180), ("chair", -77.5, v - .62, 180))])
        P(l3, [("timber_bench", -74.0, v, -90) for v in (17, 31, 45, 54)] + [(("bush_round", "bush_flowers", "reeds")[k % 3], u, v, 40 * k, .6)
              for u in (-86.8, -84.4, -70.8, -68.6) for k, v in enumerate((13.5, 16.0, 18.5, 21.0, 27.5, 30.0, 32.5, 35.0, 41.5, 44.0, 46.5, 49.0))])
        P(l3, [("play_tower", -48.0, 20.0, 0), ("swing", -37.0, 20.0, 0), ("play_tower", -36.0, 34.0, 90), ("timber_bench", -31.2, 28.0, -90), ("timber_bench", -31.2, 44.0, -90), ("timber_bench", -42.0, 9.2, 0)])
        s.status(made, "new")


def homes(s):
    """The furnished floor again, each kind of home laid out by hand. The inner room has no window, so it is a study."""
    with s.milestone("The homes of level 30, laid out again", "One kitchen wall and an island, a table for four, a sofa that looks at the "
                     "television by the balcony, beds with the head on a wall. The room without a window is a study."):
        gone = []
        for e in R.on(SHOW, "IfcProduct"):
            kind = s.catalogue.get(R.tag_of(e), {}).get("kind")
            if kind in ("furniture", "street", "plant"):
                gone.append(e.GlobalId)
        R.delete(s, gone)

        def pair(x):                                          # a bed for two with its head on the wall at x, and a wardrobe
            k = 1 if x < 5 else -1
            return [("bedDouble", x + k * 1.08, 1.9, 90 * k), ("sideTable", x + k * .24, .72, 90 * k), ("sideTable", x + k * .24, 3.08, 90 * k),
                    ("picture_a", x + k * .035, 1.9, 90 * k), ("bookcaseClosedWide", x + k * 1.12, 4.80, 0), ("potted_plant", x + k * 2.85, .45, 0)]

        def study(x):                                         # x: the outer wall
            return [("loungeDesignSofa", x - 1.95, 5.70, 180), ("desk", x - .42, 7.85, -90), ("chairDesk", x - 1.05, 7.85, 90), ("computerScreen", x - .30, 7.85, -90, .74),
                    ("bookcaseOpen", x - 2.55, 8.79, 0), ("bookcaseOpen", x - 1.62, 8.79, 0), ("picture_b", x - .035, 6.4, -90)]
        three = [*[(a, 3.80, 5.0 + .6 * k, 90) for k, a in enumerate(("kitchenCabinet", "kitchenSink", "kitchenStove", "kitchenCabinet"))],
                 ("kitchenFridgeLarge", 3.93, 8.58, 0), ("kitchenBar", 5.50, 6.10, -90), ("stoolBar", 6.22, 5.65, -90), ("stoolBar", 6.22, 6.55, -90),
                 ("bookcaseOpen", 8.33, 5.25, -90), ("bookcaseOpen", 8.33, 6.18, -90),
                 ("table", 6.0, 3.70, 0), ("chair", 5.55, 3.05, 180), ("chair", 6.45, 3.05, 180), ("chair", 5.55, 4.35, 0), ("chair", 6.45, 4.35, 0),
                 ("rugRectangle", 5.0, 1.50, 90), ("loungeSofa", 3.95, 1.50, 90), ("tableCoffee", 5.0, 1.50, 90), ("lampRoundFloor", 3.75, .24, 0),
                 ("cabinetTelevision", 8.25, 1.50, -90), ("televisionModern", 8.33, 1.50, -90, .5), ("potted_plant", 8.12, 2.75, 0),
                 ("picture_a", 3.505, 1.50, 90), ("picture_b", 7.45, 8.945, 0), *pair(.12), *pair(11.88), *study(11.88)]
        two = [("kitchenFridgeLarge", .52, 3.45, 90), *[(a, .45, 4.2 + .6 * k, 90) for k, a in enumerate(("kitchenCabinet", "kitchenSink", "kitchenStove", "kitchenCabinet"))],
               ("table", 2.65, 5.0, 90), ("chair", 2.0, 4.55, 90), ("chair", 2.0, 5.45, 90), ("chair", 3.3, 4.55, -90), ("chair", 3.3, 5.45, -90),
               ("rugRectangle", 1.7, 1.50, 90), ("loungeSofa", .60, 1.50, 90), ("tableCoffee", 1.7, 1.50, 90), ("lampRoundFloor", .36, .24, 0),
               ("cabinetTelevision", 4.25, 1.50, -90), ("televisionModern", 4.33, 1.50, -90, .5), ("potted_plant", 4.1, 2.75, 0), ("picture_a", .155, 1.50, 90),
               ("bookcaseOpen", 2.66, 8.0, 90), *pair(7.88), *study(7.88)]
        n = 0
        for side in ("S", "N"):
            f0, sg = (FAC[0], 1) if side == "S" else (FAC[1], -1)
            for a0, a1, beds in APTS:
                items = [(q[0], a0 + q[1], f0 + sg * q[2], q[3] if sg > 0 else 180 - q[3], *q[4:]) for q in (three if beds == 3 else two)]
                x = a0 + (6.3 if beds == 3 else 1.2)
                items += [("tableRound", x, f0 - sg * 1.0, 0), ("chairModernCushion", x - .68, f0 - sg * 1.0, 90), ("chairModernCushion", x + .68, f0 - sg * 1.0, -90)]
                R.put(s, SHOW, F, A, items)
                x0, d0, x1, d1 = (.12, 5.27, 3.33, 8.98) if beds == 3 else (.12, 6.77, 2.33, 8.98)
                n += len(items) + R.furnish_box(s, SHOW, FR(a0 + x0, f0 + sg * d0, a0 + x1, f0 + sg * d1), "bath")
        print("homes: out", len(gone), "in", n, flush=True)


def documents2(s):
    with s.milestone("M6 Drawings and sheets for revision C2", "Every drawing again; revision C2 on every title block."):
        context, cars, people, terrain, sea, trees = b.hidden_sets(s)
        outside = context + cars + terrain + sea
        tower = [lv for lv, _ in b.LEVELS if b.ELEV[lv] >= b.ELEV[b.HOMES[0]]]
        inside = b.products(["Ground", "Level 1", "Level 2"], None, ("IfcFurniture", "IfcFurnishingElement", "IfcSpace", "IfcStair"))
        inside += b.products(tower, None, ("IfcFurniture", "IfcFurnishingElement", "IfcBuildingElementProxy", "IfcSpace", "IfcStair"))
        # walls and doors inside the homes and the cores: they do not show outside, and they cost most of the time
        inside += b.products(tower, ("Home wall", "Party wall", "Corridor wall", "Lift wall", "Stair wall", "Stair", "Flight 1", "Flight 2", "Landing 1", "D2 Room door",
                                     "D1 Home door", "D3 Core door", "D4 Stair door", "D5 Lift door"), ("IfcWall", "IfcDoor", "IfcSlab", "IfcStairFlight"))
        for level, kind in b.PLANS.items():
            name = f"{level} Floor Plan"
            s.hide_in([name], outside + trees)
            box = b._box(-93.0, 4.0, -27.0, 100.0) if kind == "base" else b._box(-93.0, 57.0, -27.0, 87.8)
            s.crop_world(name, box, margin=3)
        for name, (p, q, _d) in b.SECTIONS.items():
            s.hide_in([name], outside + trees)
            s.crop_world(name, [F(*p) + [-2.0], F(*q) + [b.TOP + 2]], margin=6)
        for name, (p, q, _d) in b.ELEVATIONS.items():
            s.hide_in([name], outside + trees + inside)
            s.t("drawings.set_view", drawing=name, depth=_d)
            s.crop_world(name, [F(*p) + [-2.0], F(*q) + [b.TOP + 2]], margin=6)
        for name, (p, q, _d, (z0, z1), _s) in b.DETAILS.items():
            s.hide_in([name], outside + trees)
            s.crop_world(name, [F(*p) + [z0], F(*q) + [z1]], margin=2)
        for sheet in s.t("sheets.list")["sheets"]:
            s.title_block(sheet["number"], revision="C2", date="December 2026", issued="Concept design, revision C2")


def trim(s):
    """The floors stop at the cores: the four ledges beside them had no door and no use on 51 floors. The sky gardens get
    furniture where people sit, not all over."""
    with s.milestone("Floors stop at the cores, sky gardens laid out again", "The floors beside the two cores end at the core wall, "
                     "so the cores stand clear on the facade. In the sky gardens the kitchen and its tables stand in the glass room."):
        u0, u1, (v0, v1), (c0, c1) = b.TW[0], b.TW[1], b.TV, b.FAC
        cross = [(-80.15, v0), (-39.85, v0), (-39.85, c0 - .1), (u1, c0 - .1), (u1, c1 + .1), (-39.85, c1 + .1), (-39.85, v1), (-80.15, v1), (-80.15, c1 + .1),
                 (u0, c1 + .1), (u0, c0 - .1), (-80.15, c0 - .1)]
        floors, screens, new = 0, [], []
        for level in [*b.HOMES, *b.GARDENS]:
            # a new slab for each floor: a floor copied to other levels shares its shape with them, and a change to the
            # outline of one takes the shape of the others away (root finding F42)
            old = [e for e in R.on(level, "IfcSlab") if e.Name in ("Tower floor", "Garden floor")]
            name = old[0].Name
            R.delete(s, [e.GlobalId for e in old])
            # level 3 keeps its corners: the west core opens to the roof garden there
            new.append(b.slab(s, level, b.rect(u0, v0, u1, v1) if level == b.HOMES[0] else cross, "Floor 300", 0.0, name))
            floors += 1
            if level != b.HOMES[0]:
                screens += [e.GlobalId for e in R.on(level, "IfcWall") if e.Name == "Balcony screen"]
        R.delete(s, screens)
        first = [b.wall(s, b.HOMES[1], (-80.0, v), (-40.0, v), 1.1, "Glass wall 60", "Balcony screen") for v in (v0 + .1, v1 - .1)]
        for level in b.HOMES[2:]:
            first += b.copy_to(s, first[:2], level)
        s.status(first + new, "new")
        print("floors cut back:", floors, "screens:", len(first), flush=True)
        gone = [e.GlobalId for lv in b.GARDENS for e in R.on(lv, "IfcFurnishingElement")]
        print("garden furniture out:", R.delete(s, gone), flush=True)
        P = lambda lv, items, z=0.0: R.put(s, lv, F, A, items, z)  # noqa: E731
        for lv in b.GARDENS:
            P(lv, [(k, -65.0 + .62 * i, 76.62, 0) for i, k in enumerate(("kitchenFridgeLarge", "kitchenCabinet", "kitchenSink", "kitchenCabinet", "kitchenStove", "kitchenCabinet"))]
              + [q for u in (-63.4, -59.6, -56.4) for q in (("table", u, 72.2, 90), *(("chair", u + d, 72.2 + e, 90 if d > 0 else -90) for d in (-.62, .62) for e in (-.42, .42)))]
              + [("potted_plant", -54.8, 76.2, 0), ("potted_plant", -65.2, 68.8, 0)])
            P(lv, [("timber_bench", u, v, t) for u in (-76.0, -72.0, -48.0, -44.0) for v, t in ((65.6, 180), (79.2, 0))])
            P(lv, [("play_tower", -73.5, 72.4, 0)], .05)
            P(lv, [q for u in (-64.0, -60.0, -56.0) for v in (63.8, 81.2) for q in (("tableRound", u, v, 0), ("chairModernCushion", u - .68, v, 90), ("chairModernCushion", u + .68, v, -90))])


def base_rooms(s):
    """Rooms of a real size in the base: the health centre's 85 m2 bays become clinics of four rooms round a short passage,
    and the big halls are cut to what they need."""
    with s.milestone("Rooms of a real size in the base", "Each bay of the health centre is a small clinic: two consulting rooms at the windows, a "
                     "treatment room and a nurses' room behind them. The ground floor gets an administration office, blood tests and emergency "
                     "care. The two lobbies are half as large, with a room for post and parcels, a lounge and a pram store beside them."):
        g, l1, l2, made = "Ground", "Level 1", "Level 2", []
        w, e = b.BARS["west"], b.BARS["east"]

        def empty(level, u0, v0, u1, v1, names=()):
            """Take the old rooms and their furniture out of a part of a floor."""
            inside = lambda q: min(u0, u1) < b.G(*R.xyz(q)[:2])[0] < max(u0, u1) and v0 < b.G(*R.xyz(q)[:2])[1] < v1  # noqa: E731
            out = [q.GlobalId for q in R.on(level, "IfcElement") if R.tag_of(q) and inside(q)]
            out += [sp.GlobalId for sp, poly in R.rooms(level) if (sp.LongName or sp.Name) in names
                    and min(u0, u1) < b.G(poly.centroid.x, poly.centroid.y)[0] < max(u0, u1) and v0 < b.G(poly.centroid.x, poly.centroid.y)[1] < v1]
            R.delete(s, out)

        def wall(level, p, q, h):
            made.append(b.wall(s, level, p, q, h, "Partition 100", "Room wall"))

        def door(level, u, v, width=1.0):
            made.append(R.door(s, level, F(u, v), width, 2.1, near=.3))
        # the clinics on level 1
        ci, inn, h = w["cor_in"], w["inn"], b.BASE_H[l1]
        mid = inn - 4.5
        for a in (8, 16, 24, 32, 48, 56, 64, 72):
            c = a + 4.0
            empty(l1, ci, a, inn, a + 8, ("Consulting room",))
            wall(l1, (mid, a), (mid, a + 8), h)
            wall(l1, (mid, c), (inn, c), h)
            for v in (c - 1, c + 1):
                wall(l1, (ci, v), (mid, v), h)
                door(l1, ci + 3.0, v, .95)
            for v in (c - .53, c + .53):
                door(l1, mid, v, .86)
            for u, v, name in ((inn - 2.2, a + 2, "Consulting room"), (inn - 2.2, a + 6, "Consulting room"), (ci + 3.2, a + 1.5, "Treatment room"),
                               (ci + 3.2, a + 6.5, "Nurses' room"), (ci + 3.2, c, "Clinic passage")):
                b.room(s, l1, F(u, v), name)
        # the ground floor of the health centre
        co, out, h = w["cor_out"], w["out"], b.BASE_H[g]
        empty(g, out, 8, co, 62.4, ("Health centre reception", "Vaccination"))
        for v in (16, 48, 56):
            wall(g, (out, v), (co, v), h)
        for v in (12, 44, 59.2):
            door(g, co, v)
        for v, name in ((12, "Health administration"), (28, "Health centre reception"), (44, "Vaccination"), (52, "Blood tests"), (59.2, "Emergency care")):
            b.room(s, g, F((out + co) / 2, v), name)
        # the lobbies
        for q, side in ((w, ("Post and parcels", "Residents' lounge")), (e, ("Post and parcels", "Pram store"))):
            u0, u1 = q["cor_in"], q["inn"]
            empty(g, u0, 56, u1, 88, ("Residents' lobby",))
            for v in (64, 80):
                wall(g, (u0, v), (u1, v), h)
                door(g, (u0 + u1) / 2, v, 1.2)
            for v, name in ((60, side[0]), (72, "Residents' lobby"), (84, side[1])):
                b.room(s, g, F((u0 + u1) / 2, v), name)
        # what these and the shops hold
        empty(g, ci, 24, inn, 32)
        empty(g, ci, 48, inn, 56)
        empty(g, e["out"], 8, e["cor_out"], 62.4)
        empty(l1, out, 24, co, 40)
        for level, name, use in ((l1, "Consulting room", "consult"), (l1, "Treatment room", "treatment"), (l1, "Nurses' room", "nurse"), (l1, "Waiting room", "seats"),
                                 (g, "Health administration", "office"), (g, "Health centre reception", "seats"), (g, "Vaccination", "treatment"),
                                 (g, "Blood tests", "treatment"), (g, "Emergency care", "physio"), (g, "Residents' lobby", "lobby"), (g, "Post and parcels", "post"),
                                 (g, "Residents' lounge", "lounge"), (g, "Pram store", "bikes"), (g, "Childcare", "childcare"), (g, "School dining room", "dining")):
            R.furnish(s, level, name, use)
        R.more(s, g, "Vaccination", "physio", 4)
        R.more(s, g, "Blood tests", "physio", 4)
        for name, use in (("Bakery", "bakery"), ("Greengrocer", "market"), ("Bookshop", "library"), ("Pharmacy", "shop")):
            R.furnish(s, g, name, use) if name in empty_rooms(g) else None
        s.t("elements.rename", elements=[sp.GlobalId for sp, _ in R.rooms(l1, "Head's office")], name="School office")
        s.status([m for m in made if m], "new")


def pergola(s):
    with s.milestone("Posts and beams for the roof pergola", "The red beams over the cooperatives' garden stand on two long beams and fourteen posts."):
        l3, w, made = "Level 3", b.BARS["west"], []
        s.materials({"materials": {"composites": [{"name": "Pergola post 200", "type": "IfcWallType", "layers": [{"material": "Red steel", "thickness": .2, "core": True}]}]}})
        for u in (w["out"] + 8.4, w["inn"] - 7.4):
            made.append(b.slab(s, l3, b.rect(u - .1, 13.6, u + .1, 53.6), "Pergola 200", 2.6, "Pergola beam"))
            made += [b.wall(s, l3, (u - .1, v), (u + .1, v), 2.4, "Pergola post 200", "Pergola post") for v in (14.1, 20.6, 27.1, 33.6, 40.1, 46.6, 53.1)]
        s.status([m for m in made if m], "new")


def greengrocer(s):
    with s.milestone("The greengrocer's stalls", "Stalls in the middle of the shop."):
        for sp, poly in R.rooms("Ground", "Greengrocer"):
            from shapely.geometry import Point
            R.delete(s, [q.GlobalId for q in R.on("Ground", "IfcElement") if R.tag_of(q) and poly.contains(Point(*R.xyz(q)[:2]))])
        R.furnish(s, "Ground", "Greengrocer", "market")


def empty_rooms(level):
    """The shops with no furniture in them."""
    from shapely.geometry import Point
    things = [Point(*R.xyz(q)[:2]) for q in R.on(level, "IfcFurnishingElement")]
    return {(sp.LongName or sp.Name) for sp, poly in R.rooms(level) if not any(poly.contains(t) for t in things)}


def finishes(s):
    R.finishes(s, ['Ground', 'Level 1', 'Level 2'], title="Floor finishes and walls (revision C2)")


def sitemap(s):
    with s.milestone("The site plan fills its sheet", "The map on A-100 is drawn again for the whole width of the A1 sheet."):
        context, cars, people, terrain, sea, trees = b.hidden_sets(s)
        for name, (p, q, _d, (z0, z1), _s) in b.DETAILS.items():
            s.hide_in([name], context + cars + terrain + sea + trees)      # the new city blocks stood behind the details
            s.crop_world(name, [F(*p) + [z0], F(*q) + [z1]], margin=2)
        R.site_plan(s, b)


def openings(s):
    with s.milestone("A garden door between its two windows", "The door was 1.2 m wide in a pier of 1.0 m. It is 0.9 m wide now."):
        tight = [(w.GlobalId, e.GlobalId, (a + b_) / 2) for w in R.on("Ground", "IfcWall") if w.Name == "Base facade" for all_ in [R.fills(w)] for e, (a, b_, *_) in all_
                 if e.is_a("IfcDoor") and any(q.is_a("IfcWindow") and min(b_, d) - max(a, c) > .05 for q, (c, d, *_) in all_)]
        if not tight:
            return
        R.delete(s, [e for _, e, _ in tight])
        made = [s.opening("door", w, round(at, 3), .9, 2.4, sill=0.0) for w, _, at in tight]
        s.surface(made, "Clear glass")
        s.t("elements.rename", elements=made, name="D10 Garden door")
        s.status(made, "new")


def facades(s):
    """The glass of each floor at its own height, and the way from the west core to the cooperatives' garden."""
    import ifcopenshell.api.pset
    from kimbim import app_bridge as B
    with s.milestone("The glass of each floor at its own height", "The tower's glass walls were copied from floor to floor and kept the base of level 3 (root finding F54). "
                     "Each stands on its own floor again. The balcony screen of level 3 has a real gap in front of the west core."):
        f, wrong = R.model(), []
        for w in f.by_type("IfcCurtainWall"):
            z = R.P.get_local_placement(R.E.get_container(w).ObjectPlacement)[2][3] / 1000.0
            if abs(R.xyz(w)[2] - z) > .01:
                wrong.append((w, z))

        def action():
            for w, z in wrong:
                ps = next(d.RelatingPropertyDefinition for d in w.IsDefinedBy if getattr(d.RelatingPropertyDefinition, "Name", "") == "KIMBIM_CurtainWall")
                if len(f.get_inverse(ps)) > 1:
                    raise ValueError("two glass walls share their data")
                ifcopenshell.api.pset.edit_pset(f, pset=ps, properties={"Base": z})
            return len(wrong), [], []
        if wrong:
            B._run(action)
            for w, _ in wrong:
                s.bridge("update_curtain_wall", w.GlobalId, "{}")
        off = [w for w, z in wrong if abs(R.xyz(w)[2] - z) > .01]
        print("glass walls moved to their floor:", len(wrong), "still wrong:", len(off), flush=True)
        l3, v = b.HOMES[0], b.TV[0] + .1
        old = [e.GlobalId for e in R.on(l3, "IfcWall") if e.Name == "Balcony screen" and e.HasOpenings]
        if old:                       # a hole 1.08 m high in a screen of 1.10 m left a bar across the way
            R.delete(s, old)
            s.status([b.wall(s, l3, (p, v), (q, v), 1.1, "Glass wall 60", "Balcony screen") for p, q in ((b.TW[0], -84.8), (-83.2, b.TW[1]))], "new")
        print("balcony screen of level 3:", "two parts" if old else "as it was", "| without a shape:", len(R.bare(f)), flush=True)


def sheetfit(s):
    with s.milestone("The base plans stay clear of the title block", "The plans on A-101 and A-102 go up 18 mm."):
        for num, pair in (("A-101", ("Ground", "Level 1")), ("A-102", ("Level 2", "Level 3"))):
            for i, level in enumerate(pair):
                s.t("sheets.set_drawing", sheet=num, drawing=f"{level} Floor Plan", at=[30 + 380 * i, 12], scale=200)


STAGES = {"sheetfit": sheetfit, "facades": facades, "openings": openings, "mend": lambda s: R.mend(s, "torre-aguada"), "homes": homes, "facing": lambda s: R.facing(s, "torre-aguada"), "sitemap": sitemap, "review": review, "trim": trim, "finishes": finishes, "base_rooms": base_rooms, "greengrocer": greengrocer, "pergola": pergola, "documents2": documents2}
