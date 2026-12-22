"""Club Neptuno, revision C4 (the integral review, decisions P34 to P36): one NicBim version for the model and one for
the drawings.

    tools/nbkit/run projects/club-neptuno/scripts/build.py review extras finishes court documents4

review      M13  the club gets doors: four entrances on the street, a dry corridor to the changing rooms, doors to the
                 stairs, the lifts, the pools, every room of levels 1 to 3 and every shop on the roof; a stair to the
                 plant rooms; the balconies left from the homes go and the fins follow a wave; rooms furnished by use
extras, finishes  more in the big rooms; oak floors; nothing hangs on glass
court            the sports hall's oak floor and its lines
documents4  M14  the drawings and sheets again, revision C4
"""
from __future__ import annotations

import json
import math

from shapely.geometry import Point, Polygon

import build as b
import revision as V
import reviewkit as R       # tools/nbkit/reviewkit.py

F, FR, east_u, west_u = b.F, b.FR, b.east_u, b.west_u
A = b.ANGLE
SITE_AREA = json.loads((b.SITE / "context.json").read_text())["exclude_areas"][0]
FIN = {"Piedras": (0.35, 0.75), "Cuestas": (0.45, 1.15), "Monteverde": (0.6, 1.25)}     # least and most depth of the fins


def type_of(e):
    return next((r.RelatingType.Name or "" for r in e.IsTypedBy or () if r.RelatingType), "")


def review(s):
    with s.milestone("M13 Integral review (revision C4)",
                     "People can walk through the whole club. Doors: the club lobby, the roof entrance and the café on "
                     "Piedras, the health centre on Cuestas, the lifts and the stairs on every floor, the learner pool, "
                     "each shop and the café on the roof. A dry corridor along Monteverde leads to the three changing "
                     "rooms, so street shoes and bare feet do not cross. The ground floor on level 1 becomes the club "
                     "lounge. The balconies left from the homes go; the fins follow a wave along the three streets. A "
                     "stair reaches the plant rooms. Rooms furnished by use; no people."):
        g, l1, l2, l3, l4 = "Ground", "Level 1", "Level 2", "Level 3", "Level 4"
        made = []
        R.clean(s, SITE_AREA, plants=True)
        R.city(s, b.SITE / "context", g)

        def wall(lv, *pts, h, type="Partition 150"):
            out = s.walls(lv, [F(*p) for p in pts], height=h, type=type, closed=False, join=False)
            made.extend(out)
            return out

        def door(lv, u, v, w=1.2, h=2.2, **k):
            q = R.door(s, lv, F(u, v), w, h, **k)
            made.append(q)
            return q
        # ------------------------------------------------ out: what the homes left, loose built-in benches, old rooms
        gone = [e.GlobalId for e in R.model().by_type("IfcSanitaryTerminal") if R.storey(e) in (l1, l2, l3, l4)]
        gone += [e.GlobalId for lv in (g, l1, l2, l3) for e in R.on(lv, "IfcSlab") if type_of(e) in ("Balcony 200", "Bench 450")
                 and (lv != g or 12.5 < _uv(e)[1] < 71)]
        gone += [e.GlobalId for lv in (l1, l3) for e in R.on(lv, "IfcRailing") if _uv(e)[0] > 47 or _uv(e)[1] > 82.5]
        gone += [e.GlobalId for e in R.model().by_type("IfcWall") if type_of(e) == "Fin 150"]
        gone += [e.GlobalId for lv, names in ((l1, ("Towel laundry", "Corridor")), (l3, ("Studio", "Corridor", "Spin studio", "Dance studio", "Yoga studio")), (l2, ("Corridor",)),
                                              (g, ("Changing rooms", "Service")), (l4, ("Store", "Public toilets"))) for e in R.on(lv, "IfcSpace", live=False)
                 if (e.LongName or e.Name) in names]
        gone += [w.GlobalId for w in V.walls_on_line(s, l3, {"Glass wall 60"}, u=28, span=(-1, 13))]       # it cut the lifts in two
        # the planter that stood 0.6 m from the north shops, with its trees; the shop that becomes a service room
        for e in R.on(l4, "IfcSlab") + R.on(l4, "IfcWall"):
            u, v = _uv(e)
            if type_of(e) == "Planter wall 250" and 60 < v < 64 and 9 < u < 40 or \
                    type_of(e) == "Planting 600" and R.slab_outline(s, e).contains(Point(*F(25, 62))):
                gone.append(e.GlobalId)
        gone += [e.GlobalId for e in R.model().by_type("IfcProduct") if s.catalogue.get(R.tag_of(e), {}).get("kind") == "tree" and R.storey(e) == l4 and _uv(e)[1] > 59]
        gone += [e.GlobalId for e, poly in R.rooms(l4, "Shop") if poly.contains(Point(*F(47, 60)))]
        # the pool hall trusses left 1.5 m of headroom on the gallery: they become 1.6 m deep (docs/structure.md)
        old = [e for e in R.model().by_type("IfcElementAssembly") if R.storey(e) == l1]
        # deleting an assembly leaves its members in the model (root finding F40): name them too
        old = [q.GlobalId for e in old for r in e.IsDecomposedBy or () for q in r.RelatedObjects] + [e.GlobalId for e in old]
        print("truss parts on level 1:", len(old), flush=True)
        R.delete(s, gone + old)
        hu0, hv0, hu1, hv1 = b.HALL_VOID
        truss = []
        for k in range(8):
            truss += s.t("truss.create", level=l1, start=F(hu0, hv0 + 3.5 + 7 * k), end=F(hu1, hv0 + 3.5 + 7 * k), height="1.6m", panels=16, width="25cm")["guids"]
        s.t("elements.move", elements=truss, dz=2.3)            # the bottom chord 2.30 m above the gallery floor
        made += truss
        # ------------------------------------------------ the street: four entrances
        for u in (13.2, 19.2, 36.5):
            made += R.curtain_door(s, g, F(u, 0.2), 4.8)
        made += R.curtain_door(s, g, F(east_u(75) - .2, 75.0), 4.8)
        # the club: the lobby, the dry corridor along Monteverde, the changing rooms, the pools
        w0, w1 = west_u(12.2) + 2.5, west_u(63.8) + 2.5
        wall(g, (w0, 12.1), (w1, 63.9), h=3.4)
        door(g, w0 - 1.1, 12.0, 1.4)
        for v in (18.0, 38.0, 58.0):
            door(g, w0 + (w1 - w0) * (v - 12) / 52, v, 1.1, near=.4)
        for v in (32.0, 52.0):                              # the corridor crosses the walls between the changing rooms
            door(g, (w0 + w1) / 2 - 1.15, v, 1.5, 2.6, hole=True)
        for u in (14.0, 38.0):
            door(g, u, 72.0, 1.6, 2.4)
        door(g, 13.6, 12.0, 1.6, 2.4)                          # lobby to the stands: visitors
        # lifts: a door on every floor they serve
        z = {k: q for k, q in b.LEVELS}
        for lv in (g, l1, l2, l3, l4):
            door(lv, 8.7, 5.4, 1.1, 2.1, tall=g, sill=z[lv], near=.3)
            door(lv, 44.75, 76.0, 0.95, 2.1, tall=g, sill=z[lv], near=.3)
        for lv in (g, l4):
            for v in (2.05, 5.75):
                door(lv, 27.1, v, 1.1, 2.1, tall=g, sill=z[lv], near=.3)
        for lv, sill in ((g, 2.2), (l4, 19.0)):
            door(lv, 7.0, 67.2, 1.6, 2.2, tall="Basin", sill=sill, near=.3)
        # the plant rooms: a stair from the service room
        low = wall("Basin", (3.8, 56), (3.8, 71.8), (6.6, 71.8), (6.6, 56), h=3.2, type="Core wall 250")
        fl = s.slab("Basin", FR(3.8, 56, 6.6, 71.8), type="Slab 300")
        s.t("elements.move", elements=low + [fl], dz=-1.0)
        made.append(fl)
        st = s.t("create.stair", level="Basin", start=F(5.2, 71.0), end=F(5.2, 65.4), width=1.2, height=3.2, cut_slab=False)["guids"]
        s.t("elements.move", elements=st, dz=-1.0)
        made += st
        print("ground floor cut:", R.cut_floor(s, g, F(5.2, 68.5), FR(4.5, 65.6, 5.9, 71.2)))
        made += s.t("create.railing", level=g, points=[F(4.45, 65.6), F(4.45, 71.25), F(5.95, 71.25), F(5.95, 65.6)], height=1.05)["guids"]
        for p in ((5.2, 56.0), (8.0, 46.0)):
            door("Basin", *p, 1.4, sill=0.0)
        # ------------------------------------------------ level 1
        wall(l1, (west_u(71.8) + .3, 71.8), (15.8, 71.8), h=4.2)        # the laundry gives its south strip to the corridor
        door(l1, 8.0, 71.8, 1.0)
        door(l1, 15.8, 70.9, 1.4, 2.4, hole=True)
        door(l1, 43.1, 12.0, 1.4)
        door(l1, 44.0, 6.0, 1.2)
        door(l1, 48.0, 71.8, 1.4)
        door(l1, 44.0, 69.0, 1.2)
        # ------------------------------------------------ level 2
        door(l2, 48.0, 71.8, 1.2)
        # ------------------------------------------------ level 3
        # the roof trusses cross the gallery on level 3 too low: the way to the studios runs inside, behind glass
        wall(l3, (46.8, 12.1), (46.8, 63.0), h=3.6, type="Glass wall 60")
        for v in (29.0, 46.0):
            door(l3, 45.95, v, 1.5, 2.6, hole=True)
        for v in (15.5, 32.0, 49.0):
            door(l3, 46.8, v, 1.2, 2.3)
        door(l3, 45.0, 59.0, 1.4)
        for p in ((5.0, 12.0), (14.0, 10.6), (44.2, 12.0), (5.0, 70.0), (45.2, 6.0)):
            door(l3, *p, 1.4)
        door(l3, 48.0, 71.8, 1.2)
        door(l3, 45.0, 69.0, 1.2)
        # ------------------------------------------------ level 4: every shop opens on the garden
        for v in (13.6, 20, 28, 36, 44, 52, 60):
            door(l4, 41.0, v, 1.8, 2.4)
        for u in (7.0, 19.0, 28.2, 36.8):
            door(l4, u, 64.0, 1.6 if u > 20 else 1.2, 2.4)
        door(l4, 49.6, 64.0, 1.2)
        wall(l4, (14.1, 72.0), (23.9, 72.0), h=3.6)          # the toilets keep half of the room; the rest is store
        door(l4, 14.0, 77.0, 1.4)
        for u0, u1 in ((11.0, 20.0), (30.0, 39.0)):          # two shorter planters, 3.4 m in front of the shops
            made.append(s.slab(l4, FR(u0 + .2, 58.9, u1 - .2, 60.4), type="Planting 600", offset=0.55))
            made += s.walls(l4, FR(u0, 58.7, u1, 60.6), height=0.6, type="Planter wall 250", join=False)
        for v in (82.8, 83.2):                               # the annex's upper floor, from the laundry's corner
            door(l1, 12.5, v, 1.2, 2.1, near=.25)
        door(l4, 5.0, 12.0, 1.2)
        door(l4, 18.0, 12.0, 1.8, 2.4)
        grille = [w.GlobalId for w in R.on(l4, "IfcWall") if (w.Name or "").startswith("Night grille")]
        for w in grille:                                    # by day the grille is folded: three wide ways through
            n = s.t("elements.get", elements=[w])["items"][0]["dimensions"]["values"]["Length"]
            for t in ([n * .25, n * .7] if n > 15 else [n / 2] if n > 5 else []):
                s.t("create.wall_opening", wall=w, along=round(t, 2), width=3.6, height=2.35, sill=0)
        doors = [m for m in made if m and R.model().by_guid(m).is_a("IfcDoor")]
        glazed = [m for m in doors if R.storey(R.model().by_guid(m)) in (g, l4)]
        s.surface(glazed, "Clear glass")
        s.t("elements.rename", elements=glazed, name="Glazed door")
        rest = [m for m in doors if m not in glazed]
        s.surface(rest, "Oak")
        s.t("elements.rename", elements=rest, name="Oak door")
        # ------------------------------------------------ the facade: fins in a wave, all windows as ribbons
        s0 = 0.0
        for p, q, side in b._street_segments():
            n = math.dist(p, q)
            dx, dy = (q[0] - p[0]) / n, (q[1] - p[1]) / n
            lo, hi = FIN[side]
            for i in range(1, int(n // 1.6)):
                t = 1.6 * i
                depth = lo + (hi - lo) * (.5 + .5 * math.sin(2 * math.pi * (s0 + t) / 22.4))
                x, y = p[0] + dx * t, p[1] + dy * t
                made.append(s.wall(l1, [x, y], [x + dy * depth, y - dx * depth], height=15.6 if side == "Cuestas" else 13.2, type="Fin 150", join=False))
            s0 += n
        tall = [w.GlobalId for w in R.model().by_type("IfcWindow") if R.storey(w) in (l1, l3) and float(w.OverallHeight or 0) > 2300
                and float(w.OverallWidth or 0) > 2500 and R.status(w) != "demolish"]
        s.t("elements.set_dimensions", elements=tall, width=2.6, height=2.1, sill=0.9)
        print("windows back to ribbons:", len(tall), flush=True)
        # ------------------------------------------------ rooms on the new plan
        for lv, u, v, name in ((g, 6, 20, "Changing rooms"), (g, 6, 40, "Changing rooms"), (g, 6, 60, "Changing rooms"),
                               (g, west_u(24) + 1.4, 24, "Dry corridor"), (g, 2.5, 66, "Service"), (l1, 8, 77, "Towel laundry"), (l1, 8, 92, "Day centre workshop"), (l4, 7, 74, "Store"), (l4, 19, 68, "Public toilets"), (l4, 19, 76, "Store"),
                               (l4, 47, 60, "Service room"), (l3, 45.9, 38, "Studio corridor"), (l3, 49, 20, "Spin studio"), (l3, 49, 38, "Dance studio"), (l3, 49, 55, "Yoga studio"), (l1, 48, 6, "Meeting room"),
                               (l1, 30, 70.9, "Corridor"), (l1, 5, 40, "Club gallery"), (l2, 30, 14.2, "Corridor"), (l2, 48, 77, "Stair"), (l3, 6, 10.5, "Studio lobby"),
                               (l3, 34, 10.8, "Multipurpose studio"), (l3, 30, 70.9, "Corridor"), (l3, 5, 40, "Club gallery"), (l3, 49, 6, "Studio store")):
            V.room(s, lv, u, v, name)
        for lv, name, use in ((g, "Club lobby", "reception"), (g, "Roof entrance", "waiting"), (g, "Café", "cafe"), (g, "Changing rooms", "showers"),
                              (g, "First aid", "consult"), (g, "Health centre entrance", "waiting"), (g, "Day centre", "lounge"), (g, "Service", "store"),
                              (l1, "Staff room", "kitchen"), (l1, "Physiotherapy", "physio"), (l1, "Consulting room", "consult"),
                              (l1, "Health centre reception", "reception"), (l1, "Library and study room", "library"),
                              (l1, "Swim school classroom", "classroom"), (l1, "Club office", "office"), (l1, "Towel laundry", "laundry"),
                              (l1, "Meeting room", "meeting"), (l1, "Day centre workshop", "homework"),
                              (l2, "Team changing room", "showers"), (l2, "Referees' room", "changing"), (l2, "Sports first aid", "consult"),
                              (l2, "Equipment store", "store"), (l2, "Toilets", "toilets"), (l2, "Lockers and showers", "showers"), (l2, "Fitness gym", "gym"),
                              (l3, "Spin studio", "spin"), (l3, "Dance studio", "mats"), (l3, "Yoga studio", "mats"), (l3, "Studio changing rooms", "showers"),
                              (l3, "Community classroom", "classroom"), (l3, "Club room", "lounge"),                               (l3, "Studio store", "store"), (l3, "Studio lobby", "waiting"),
                              (l4, "Café", "cafe"), (l4, "Bar", "bar"), (l4, "Shop", "shop"), (l4, "Store", "store"), (l4, "Public toilets", "toilets"),
                              (l4, "Bar toilets", "toilets"), (l4, "Service room", "store")):
            R.furnish(s, lv, name, use)
        R.furnish(s, l3, "Multipurpose studio", "mats", keep=[Polygon(FR(*V.PUBLIC_CORE)).buffer(.2)])
        R.furnish_box(s, l1, FR(11, .6, 21.5, 11.5), "lounge", 2)
        R.furnish_box(s, l1, FR(31, .6, 43.6, 11.5), "homework", 6)
        R.furnish_box(s, l2, FR(31, .6, 51, 12.4), "gym")
        R.furnish_box(s, l4, FR(10.6, 13, 21.5, 21.5), "terrace", 7, z=.08)
        R.furnish_box(s, l4, FR(31.6, 13.4, 39.6, 24.5), "terrace", 7, z=.08)
        R.furnish_box(s, l4, FR(14.5, 47.5, 35.5, 58.5), "terrace", 14, z=.08)
        P = lambda lv, items, z_=0.0: R.put(s, lv, F, A, items, z_)
        P(l4, [("detail_parasol_a", u, v, 0) for u, v in ((16, 32), (24, 38), (32, 33))]
          + [("sun_lounger", u + d, v, 20) for u, v in ((16, 32), (24, 38), (32, 33)) for d in (-1.0, 1.0)], .15)
        P(l4, [("bush_flowers" if k % 3 else "bush_round", 4.5 + (1.6 if k % 2 else -1.6), v, 40 * k) for k, v in enumerate(range(17, 62, 3)) if not 37 < v < 43], .6)
        P(l4, [(("bush_flowers", "reeds", "bush_round")[k % 3], u, 59.6, 50 * k) for k, u in enumerate((12.5, 14.5, 16.5, 18.5, 31.5, 33.5, 35.5, 37.5))], .55)
        P(l4, [("jacaranda_2", 15.5, 59.6, 20), ("ceibo_1", 34.5, 59.6, 80)], .55)
        P(g, [("sun_lounger", 39.6, v, 90) for v in range(20, 64, 4)])
        P(l1, [("timber_bench", west_u(v) + 1.2, v, 90) for v in range(18, 66, 8)])
        P(l3, [("timber_bench", west_u(v) + 1.2, v, 90) for v in range(18, 66, 8)])
        for v in (6, 24, 42, 57, 80):                        # Cuestas: lamps, benches and bicycle racks on the sidewalk
            q = F(east_u(v) + 3.3, v)
            s.place_at("column_lamp", g, *q, round(s.ground(*q), 2) + .16, A)
        for v in (11, 30, 48):
            q = F(east_u(v) + 1.3, v)
            s.place_at("timber_bench", g, *q, round(s.ground(*q), 2) + .16, A + 90)
        for u in (4.0, 8.4):
            q = F(u, -2.0)
            s.place_at("bike_rack", g, *q, round(s.ground(*q), 2) + .16, A)
        s.status([m for m in made if m], "new")


def _uv(e):
    return b.G(*R.xyz(e)[:2])


def documents4(s):
    with s.milestone("M14 Drawings and sheets for revision C4", "Every drawing again; revision C4 on every title block."):
        if "Balcony section" in s.drawings():               # the balconies went with revision C4
            s.t("drawings.delete", drawing="Balcony section")
            if any(x["number"] == "A-502" for x in s.t("sheets.list")["sheets"]):
                s.t("sheets.delete", sheet="A-502")
        V.recrop(s)
        for sheet in s.t("sheets.list")["sheets"]:
            s.title_block(sheet["number"], revision="C4", date="December 2026", issued="Concept design, revision C4")


def extras(s):
    with s.milestone("More to use in the big rooms", "The gym, the lobby and the gallery get what their size asks for."):
        R.more(s, "Level 2", "Fitness gym", "spin", 14)
        R.more(s, "Level 2", "Fitness gym", "mats", 5)
        R.more(s, "Ground", "Club lobby", "lounge", 2)
        R.more(s, "Level 3", "Studio lobby", "lounge", 1)


def finishes(s):
    R.finishes(s, ['Ground', 'Level 1', 'Level 2', 'Level 3', 'Level 4'], title="Floor finishes and walls (revision C4)")


def court(s):
    """The sports hall gets its floor: oak boards and the lines of a 40 x 20 m futsal court with a basketball court in it."""
    lines = {"materials": [{"name": "White line paint", "category": "Paint", "surface": "Tile white"}],
             "composites": [{"name": "Court line 20", "type": "IfcSlabType", "layers": [{"material": "White line paint", "thickness": .02, "core": True}]}]}
    with s.milestone("The sports hall's floor and lines", "A sprung oak floor with a futsal court of 40 x 20 m, and basketball inside it."):
        s.materials({"materials": lines})
        u0, v0, u1, v1 = b.SPORTS
        cu, cv, z = (u0 + u1) / 2, (v0 + v1) / 2, .085
        made = [s.slab("Level 2", b.FR(u0 + .05, v0 + .05, u1 - .05, v1 - .05), type="Oak finish 20", offset=.07)]
        put = lambda pts: made.append(s.slab("Level 2", pts, type="Court line 20", offset=z))  # noqa: E731

        def box(hu, hv, w=.08):
            for a, c, d, e in ((-hu, -hv, hu, -hv + w), (-hu, hv - w, hu, hv), (-hu, -hv + w, -hu + w, hv - w), (hu - w, -hv + w, hu, hv - w)):
                put(b.FR(cu + a, cv + c, cu + d, cv + e))

        def arc(u, v, r, a0, a1, w=.08):
            n = max(6, round(abs(a1 - a0) / 9))
            t = [math.radians(a0 + (a1 - a0) * k / n) for k in range(n + 1)]
            for p, q in zip(t, t[1:]):
                put([b.F(u + rr * math.cos(x), v + rr * math.sin(x)) for rr, x in ((r, p), (r, q), (r - w, q), (r - w, p))])
        box(10, 20)
        put(b.FR(cu - 9.92, cv - .04, cu + 9.92, cv + .04))
        arc(cu, cv, 3, 0, 360)
        for k in (-1, 1):
            arc(cu - 1.5, cv + 20 * k, 6, 90 if k < 0 else 180, 180 if k < 0 else 270)      # the 6 m areas
            arc(cu + 1.5, cv + 20 * k, 6, 0 if k < 0 else 270, 90 if k < 0 else 360)
            put(b.FR(cu - 1.5, cv + 14 * k - .04, cu + 1.5, cv + 14 * k + .04))
        s.status(made, "new")
        print("court:", len(made), flush=True)


def titles(s):
    with s.milestone("The client on every title block", "The study is independent: the title blocks name Spiculo."):
        for sheet in s.t("sheets.list")["sheets"]:
            s.title_block(sheet["number"], client="Spiculo")
        R.site_plan(s, b)
        context = [e.GlobalId for e in R.model().by_type("IfcBuildingElementProxy") if (e.Name or "").startswith("Context ")]
        context += [e.GlobalId for e in R.model().by_type("IfcGeographicElement")]
        for name, d in s.drawings().items():                # the measured blocks are new elements: hide them again
            s.hide_in([name], context)
        V.recrop(s)


def desk(s):
    """The reception desk of the club lobby stood across the lift door: it goes to the timber wall, near the street door."""
    import numpy as np
    with s.milestone("The way to the club lift is free", "The reception desk and its two chairs move from the lift door to the timber wall of the lobby."):
        old = np.array([-.64, -47.72])
        near = [e for e in R.on("Ground", "IfcFurniture") if np.linalg.norm(np.array(R.xyz(e)[:2]) - old) < 1.4 and e.Name in ("Reception desk", "Desk chair")]
        if sum(e.Name == "Reception desk" for e in near) == 1:
            ids = [e.GlobalId for e in near]
            s.t("elements.rotate", elements=ids, angle=90, center=old.tolist())
            s.t("elements.move", elements=ids, dx=6.04, dy=2.62)
        print("reception desk and chairs moved:", len(near), [(e.Name, [round(c, 2) for c in R.xyz(e)]) for e in near], flush=True)


STAGES = {"desk": desk, "mend": lambda s: R.mend(s, "club-neptuno"), "facing": lambda s: R.facing(s, "club-neptuno"), "titles": titles, "court": court, "review": review, "extras": extras, "finishes": finishes, "documents4": documents4}
