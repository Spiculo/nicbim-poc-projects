"""Hotel Nacional, revision C2 (the integral review, decisions P34 to P36): one NicBim version for the model and one for
the drawings.

    tools/nbkit/run projects/hotel-nacional/scripts/build.py review documents2

review      the basement gets doors and a corridor to every store; each student room and studio flat has a layout that
            leaves its door, its window and its shower room free; the courtyard beds move to the middle, clear of the
            garden doors; the public rooms are furnished by use; no people
documents2  the drawings and sheets again, revision C2
"""
from __future__ import annotations

import build as b
import reviewkit as R       # tools/nbkit/reviewkit.py

F, W, D, SPINE, COURT, HALL = b.F, b.W, b.D, b.SPINE, b.COURT, b.HALL
A = b.ANGLE
SITE_AREA = [F(-0.3, -0.3), F(-0.3, -0.29), F(-0.29, -0.29)]       # every old tree goes: the new ones are placed here


def review(s):
    with s.milestone("M5 Integral review (revision C2)",
                     "The basement is usable: doors from the stair hall, the corridors and to each store. New layouts "
                     "for the 52 student rooms and 26 studio flats. The courtyard beds stand in the middle, so all the "
                     "garden doors open. Public rooms furnished by use. The blocks round the hotel come from the 2017 "
                     "survey. People are taken out."):
        g, base, made = "Ground", "Basement", []
        R.clean(s, SITE_AREA, plants=True)
        R.city(s, b.SITE / "context", "Street")
        gone = [x for n in ("Planting bed", "Basin") for x in b.named("IfcSlab", n)] \
            + [x for n in ("Planter", "Basin") for x in b.named("IfcWall", n)]
        R.delete(s, gone)

        def door(lv, u, v, w=1.0, h=2.1, **k):
            made.append(R.door(s, lv, F(u, v), w, h, **k))
        # ------------------------------------------------ the basement
        for v in (COURT, D - COURT):
            door(base, 27.25, v, 1.8, 2.3)
            door(base, 16.1, v, 1.4)
            door(base, 38.4, v, 1.4)
        for v in (SPINE, D - SPINE):
            for a, c in zip(b.CROSS_S, b.CROSS_S[1:]):
                door(base, (a + c) / 2, v, 1.2 if c - a > 5 else 1.0)
        for u in (SPINE, W - SPINE):
            for a, c in zip(b.CROSS_W, b.CROSS_W[1:]):
                door(base, u, (a + c) / 2, 1.2)
        made = [m for m in made if m]
        s.surface(made, "Timber")
        s.t("elements.rename", elements=made, name="D12 Basement door")
        for at, name in (((12.0, 43.6), "Store"), ((42.5, 43.6), "Store"), ((12.0, 3.4), "Bike store"), ((42.5, 3.4), "Store"),
                         ((27.25, 43.6), "Laundry store"), ((3.4, 13.8), "Store"), ((3.4, 33.0), "Store"), ((51.1, 13.8), "Workshop"),
                         ((51.1, 33.0), "Workshop"), ((27.25, 8.4), "Corridor")):
            try:
                s.room(base, F(*at), name)
            except Exception as ex:  # noqa: BLE001 - the room is there already
                print("room kept:", name, str(ex)[:80])
        # ------------------------------------------------ the courtyards: beds in the middle, paths on all sides
        P = lambda lv, items, z=0.0: R.put(s, lv, F, A, items, z)
        for k, (u0, u1) in enumerate(((13.9, 17.5), (37.0, 40.6))):
            for v0, v1 in ((13.6, 19.6), (25.4, 29.6)):
                made.append(b.slab(s, g, b.rect(u0 + .15, v0 + .15, u1 - .15, v1 - .15), "Planting 600", 0.42, "Planting bed"))
                made += b.box_walls(s, g, u0, v0, u1, v1, 0.5, "Planter wall 200", "Planter")
                um = (u0 + u1) / 2
                tree = "jacaranda_2" if k == 0 else "ceibo_1"
                P(g, [(tree, um, (v0 + v1) / 2, 40 * v0), ("bush_flowers", um - .8, v0 + .9, 0), ("bush_round", um + .8, v1 - .9, 60),
                      ("reeds", um + .9, v0 + 1.0, 0), ("bush_flowers", um - .8, v1 - 1.0, 90)], .42)
        made.append(b.slab(s, g, b.rect(14.2, 21.0, 17.2, 24.0), "Water 100", 0.25, "Basin"))
        made += b.box_walls(s, g, 14.0, 20.8, 17.4, 24.2, 0.45, "Planter wall 200", "Basin")
        P(g, [("timber_bench", 18.5, v, 90 + 180) for v in (15.2, 18.0, 27.4)] + [("timber_bench", 12.9, v, 90) for v in (17.6, 21.6, 25.4)]
          + [("timber_bench", 15.7, 32.6, 180)])
        tables = [(38.8, 21.4), (38.8, 23.6), (42.2, 13.7), (42.2, 17.7), (42.2, 21.5), (42.2, 25.4), (42.2, 29.3), (42.2, 33.2),
                  (35.3, 12.8), (35.3, 15.6), (35.3, 18.4), (35.3, 21.2), (35.3, 24.0), (38.8, 32.4)]
        P(g, [q for u, v in tables for q in (("tableRound", u, v, 0), ("chairModernCushion", u - .68, v, 90), ("chairModernCushion", u + .68, v, -90))])
        P(g, [("detail_parasol_b", 38.8, 22.5, 0)])
        # ------------------------------------------------ the rooms on the street
        for level in b.UPPER:
            flat = level == "Level 3"
            t = b.THICK[level]
            for side, x, y in b.street_modules():
                Q, turn = b.frame(side, x, y)
                Lr = y - x

                def at(asset, sd, dd, rot=0.0, z=0.0):
                    s.place_at(asset, level, *F(*Q(sd, dd)), z, A + turn + rot)
                if flat:
                    at("bedDouble", 1.18, t + 1.15, 90)
                    at("bookcaseClosedWide", Lr - .45, t + 1.08, -90)
                    at("kitchenFridgeLarge", .52, t + 2.55, 90)
                    for i, unit in enumerate(("kitchenCabinet", "kitchenSink", "kitchenStove")):
                        at(unit, .43, t + 3.28 + .6 * i, 90)
                    at("tableRound", Lr - .58, t + 2.58)
                    at("chairModernCushion", Lr - 1.12, t + 2.24, 60)
                    at("chairModernCushion", Lr - 1.12, t + 2.92, 120)
                else:
                    at("bedSingle", .66, t + 1.2, 0)
                    at("bookcaseClosedWide", .43, t + 3.35, 90)
                    at("desk", Lr - .48, t + .95, -90)
                    at("chairDesk", Lr - 1.12, t + .95, 90)
                    at("computerScreen", Lr - .33, t + .95, 90, .74)
                    at("bookcaseOpen", Lr - .3, t + 2.2, -90)
                    at("rugRound", Lr / 2 + .1, t + 2.3)
                at("shower", Lr - .66, SPINE - .25 - .60, 0)
                at("toilet", Lr - 1.42, SPINE - .25 - .40, 0)
                at("bathroomSink", Lr - .36, SPINE - .25 - 1.62, -90)
        for level in b.UPPER:
            for name, use in (("Shared kitchen", "kitchen"), ("Common room", "lounge"), ("Study room", "study"), ("Laundry", "laundry")):
                R.furnish(s, level, name, use)
        # ------------------------------------------------ the ground floor and the basement
        for name, use in (("Library", "library"), ("Study room", "study"), ("Café", "cafe"), ("Workshop", "workshop"),
                          ("Exhibition", "exhibition"), ("Reception", "reception")):
            R.furnish(s, g, name, use)
        for name, use in (("Bike store", "bikes"), ("Store", "store"), ("Workshop", "workshop"), ("Laundry store", "laundry")):
            R.furnish(s, base, name, use)
        P(g, [("loungeDesignSofa", 24.0, 2.6, 90), ("potted_plant", 23.2, 4.6, 0), ("loungeDesignSofa", 24.0, D - 2.6, 90), ("potted_plant", 23.2, D - 4.6, 0)])
        # chairs and plants on the balconies, against the wall between two doors; the walk by the railing is free
        for level in b.UPPER:
            for k, (u0, v0, u1, v1) in enumerate(b.COURTS):
                ub, rot = (u0 + .62, 90) if k == 0 else (u1 - .62, -90)
                P(level, [("chairModernCushion" if i % 2 else "potted_plant", ub, v, rot) for i, v in enumerate(b.W_MODS[1:-1])])
        # the roof terrace
        for v0 in (2.0, D - 8.2):
            for u in (12.5, 15.6, 39.0, 42.1):
                P("Roof", [("tableRound", u, v0 + 3.1, 0), ("chairModernCushion", u - .7, v0 + 3.1, 90), ("chairModernCushion", u + .7, v0 + 3.1, -90)])
            P("Roof", [("timber_bench", u, v0 + (3.6 if v0 < 20 else .1), 180 if v0 > 20 else 0) for u in (4.8, 7.8, 46.8, 49.8)])
            P("Roof", [("bush_flowers", u, v0 + 1.6, 30 * u, .6) for u in (3.9, 5.6, 7.2, 8.8, 45.8, 47.5, 49.2, 50.8)])
        for u in range(6, 52, 11):
            for v in (-2.3, D + 2.3):
                x, y = F(u, v)
                s.place_at("column_lamp", "Street", x, y, round(s.ground(x, y), 2) + .02, A)
        s.status([m for m in made if m], "new")


def documents2(s):
    with s.milestone("M6 Drawings and sheets for revision C2", "Every drawing again; revision C2 on every title block."):
        context, cars, people, terrain, sea, trees = b.hidden_sets(s)
        outside = context + cars + terrain + sea
        for level, _ in b.PLANS:
            s.hide_in([f"{level} Floor Plan"], outside + trees)
            s.crop_world(f"{level} Floor Plan", b._box(-3.5, -3.5, W + 3.5, D + 3.5), margin=3)
        for name in b.SURVEY.values():
            s.hide_in([name], outside + trees)
            s.crop_world(name, b._box(-3.5, -3.5, W + 3.5, D + 3.5), margin=3)
        for name, (p, q, _d, (z0, z1)) in b.SECTIONS.items():
            s.hide_in([name], outside)
            s.crop_world(name, [F(*p) + [z0], F(*q) + [z1]], margin=4)
        for name, (p, q, _d) in b.ELEVATIONS.items():
            s.hide_in([name], outside + trees)
            s.crop_world(name, [F(*p) + [-2.0], F(*q) + [b.TOP]], margin=4)
        for sheet in s.t("sheets.list")["sheets"]:
            s.title_block(sheet["number"], revision="C2", date="December 2026", issued="Concept design, revision C2")


def finishes(s):
    R.finishes(s, ['Ground'], title="Floor finishes and walls (revision C2)")


def roomtable(s):
    """One row for each kind of room on a floor: 154 rows did not fit the sheet."""
    import json
    from kimbim import sheets as SH                      # the tool cannot merge equal rows yet (root finding F32)
    with s.milestone("The room table fits its sheet", "A-601 lists each kind of room on each floor once, with the number of rooms and their area together."):
        old = s.t("schedules.list")["schedules"]
        i = next(q["id"] for q in old if q["name"] == "Room areas")
        s.t("schedules.save", id=i, name="Room areas", classes=["IfcSpace"],
            fields=[{"source": "info", "name": "level", "label": "Level"}, {"source": "attribute", "name": "LongName", "label": "Room"},
                    {"source": "quantity", "name": "count", "label": "Rooms"}, {"source": "quantity", "name": "area", "label": "Area m²"}],
            group_by=["info:level", "attribute:LongName"],
            sort=[{"field": {"source": "info", "name": "level"}}, {"field": {"source": "attribute", "name": "LongName"}}])
        s.t("sheets.remove_item", sheet="A-601", item="schedule", index=0)
        print(json.loads(SH.place_schedule("A-601", i, 25, 30, 230.0, "true")), flush=True)
        print(s.t("sheets.get", sheet="A-601")["schedules"], flush=True)


def sitemap(s):
    with s.milestone("The site plan fills its sheet", "The map on A-100 is drawn again for the whole width of the A1 sheet."):
        R.site_plan(s, b)
        for level, name in b.SURVEY.items():                # the model's extents moved, and with them the crop
            s.crop_world(name, b._box(-3.5, -3.5, W + 3.5, D + 3.5), margin=3)


def openings(s):
    with s.milestone("One door in the hall opening", "A small door stood inside the wide opening to the stair hall. It comes off."):
        wall = next(w for w in R.on("Ground", "IfcWall") if w.Name == "Corridor wall east")
        doors = R.fills(wall)
        print("taken out:", R.delete(s, [e.GlobalId for e, (a, b, *_) in doors for q, (c, d, *_) in doors if e != q and min(b, d) - max(a, c) > .05 and b - a < d - c]))


STAGES = {"openings": openings, "mend": lambda s: R.mend(s, "hotel-nacional"), "facing": lambda s: R.facing(s, "hotel-nacional"), "roomtable": roomtable, "sitemap": sitemap, "review": review, "finishes": finishes, "documents2": documents2}
