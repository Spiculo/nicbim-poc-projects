"""Club Neptuno, revision C2 (after the owner's review of concept-v1): five more NicBim versions.

    tools/nbkit/run projects/club-neptuno/scripts/build.py routes roof homes engineering documents2

routes       M6  separate routes for the public, the club, the residents and service; safe edges on the voids
roof         M7  level 4 becomes public commerce round the garden; the garden closes at night
homes        M8  homes on levels 1 and 3, balconies on Cuestas and the north side, fins by orientation
engineering  M9  transfer and roof trusses, columns under the splash pool, plant rooms, risers, pipes and ducts
documents2   M10 drawings and sheets for the revision

The review (docs/decisions.md, N11 to N20): homes on the roof gave a private use to the best public space,
and the public route to the roof crossed the club and the homes; the voids invited people to jump into the
water; the roof's weight, the services and the balconies were not designed.
"""
from __future__ import annotations

import json
import math

import ifcopenshell.util.element as E
import ifcopenshell.util.placement as P
from shapely.geometry import Polygon, box

import build as b

F, G, FR, FP, seg = b.F, b.G, b.FR, b.FP, b.seg
east_u, west_u, ANGLE = b.east_u, b.west_u, b.ANGLE

# ---------------------------------------------------------------- the revised plan (grid metres)

PUBLIC_CORE = (22.0, 0.4, 30.0, 9.0)       # public stair and two lifts, Piedras to the roof
GOODS_LIFT = (7.0, 66.0, 9.4, 68.4)        # service lift, plant room to the roof store
CLUB_LOBBY_EAST, CAFE_WEST = 16.0, 32.0    # ground floor on Piedras: club lobby | roof entrance | café
SHOP_LINE, NORTH_LINE = 41.0, 64.0         # level 4: shops east of this line and north of this one
SHOP_WALLS = (16, 24, 32, 40, 48, 56)      # café v 0-16, then six shops
NORTH_WALLS = (14, 24, 32.5)               # store | toilets | shop | shop
BAR = (10.0, 0.2, 22.0, 12.0)
SPLASH = (31.0, 2.0, 40.5, 12.0)           # 9.5 x 10 m, 0.4 m deep, over the Piedras strip (not the long spans)
GRILLE = [(10, 12), (10, 22), (31, 22), (31, 9), (30, 9)]   # closes the garden; core, lobby and bar stay open
L1_CORRIDOR = 42.2                         # level 1: residents' gallery inside the pool void, u 42.2-44
L3_CORRIDOR = 43.2                         # level 3: residents' gallery inside the sports void, u 43.2-45
EAST_HOMES = [(12 + 8.5 * k, 20.5 + 8.5 * k) for k in range(7)]      # v ranges, levels 1 and 3
NORTH_HOMES_L1 = [(15.8, 22.6), (22.6, 29.4), (29.4, 36.2), (36.2, 43.0)]
NORTH_HOMES_L3 = [(3.0, 11.0), (11.0, 19.0), (19.0, 27.0), (27.0, 35.0), (35.0, 43.0)]
HOME_FRONT = {"Level 1": 44.0, "Level 3": 45.0}    # the homes' corridor wall on the east side
FIN_DEPTH = {"Piedras": 0.6, "Cuestas": 0.9, "Monteverde": 1.2}     # deeper where the low sun comes from
SKIN = 1.5                                 # balcony depth on Cuestas, and the deep fins that frame it


# ---------------------------------------------------------------- model queries

def model():
    from kimbim import app_bridge as B
    return B._model


def status_of(e) -> str:
    from kimbim import renovation as R
    return R.status_of(e)


def storey_of(e):
    st = E.get_container(e)
    if st is None and e.is_a("IfcSpace"):            # rooms are aggregated into their storey
        st = E.get_aggregate(e)
    return st


def contained(level: str):
    out = []
    for e in model().by_type("IfcProduct"):
        st = storey_of(e)
        if st is not None and st.Name == level:
            out.append(e)
    return out


def hosted(wall):
    out = []
    for rel in wall.HasOpenings or ():
        for fill in rel.RelatedOpeningElement.HasFillings or ():
            out.append(fill.RelatedBuildingElement)
    return out


def host_of(e):
    for fill in getattr(e, "FillsVoids", None) or ():
        return fill.RelatingOpeningElement.VoidsElements[0].RelatingBuildingElement
    return None


def where(e):
    """World (x, y, z) in metres of an element's placement."""
    m = P.get_local_placement(e.ObjectPlacement)
    return m[0][3] / 1000.0, m[1][3] / 1000.0, m[2][3] / 1000.0


def axis(wall):
    """A wall's start point and unit direction in plan (world metres), from its placement."""
    m = P.get_local_placement(wall.ObjectPlacement)
    d = (m[0][0], m[1][0])
    n = math.hypot(*d) or 1.0
    return (m[0][3] / 1000.0, m[1][3] / 1000.0), (d[0] / n, d[1] / n)


def along(wall, x, y) -> float:
    (x0, y0), (dx, dy) = axis(wall)
    return (x - x0) * dx + (y - y0) * dy


def wall_through(s, walls, u, v):
    """The wall whose axis passes nearest the grid point (u, v), the point within its length; with the
    distance along it from its start (for openings)."""
    x, y = F(u, v)
    best = None
    for w in walls:
        (x0, y0), (dx, dy) = axis(w)
        t = (x - x0) * dx + (y - y0) * dy
        off = abs(-(x - x0) * dy + (y - y0) * dx)
        length = s.t("elements.get", elements=[w.GlobalId])["items"][0]["dimensions"]["values"].get("Length", 0)
        if -0.01 <= t <= length + 0.01 and (best is None or off < best[0]):
            best = (off, w, t)
    return (best[1], best[2]) if best else (None, None)


def delete(s, guids):
    guids = list(dict.fromkeys(guids))
    for i in range(0, len(guids), 200):
        s.t("elements.delete", elements=guids[i:i + 200])


def spaces(level: str, name: str = ""):
    return [e for e in contained(level) if e.is_a("IfcSpace") and (not name or e.Name == name or e.LongName == name)]


def space_at(level: str, u: float, v: float):
    """The room on a level whose footprint holds the grid point (u, v)."""
    from shapely.geometry import Point
    from kimbim import app_bridge as B

    x, y = F(u, v)
    for sp in spaces(level):
        r = json.loads(B.room_outline(sp.GlobalId)) if hasattr(B, "room_outline") else None
        pts = (r or {}).get("points")
        if pts and Polygon(pts).buffer(0.05).contains(Point(x, y)):
            return sp
    return None


def nearest(elements, u, v):
    x, y = F(u, v)
    return min(elements, key=lambda e: math.dist(where(e)[:2], (x, y))) if elements else None


def room(s, level, u, v, name):
    try:
        return s.room(level, F(u, v), name)
    except Exception as ex:  # noqa: BLE001
        print("room skipped:", level, name, str(ex)[:120], flush=True)


def wall_at(s, level, u, v, kind="wall", types=None, status=None):
    """The element of a kind on a level nearest a grid point (optionally of given types and status)."""
    cands = [e for e in contained(level) if e.is_a("IfcWall" if kind == "wall" else kind)]
    if types:
        cands = [e for e in cands if any((r.RelatingType.Name or "") in types for r in e.IsTypedBy or ())]
    if status:
        cands = [e for e in cands if status_of(e) == status]
    return nearest(cands, u, v)


def tagged(tag_ids):
    out = []
    for e in model().by_type("IfcProduct"):
        tag = next((r.RelatingType.Tag for r in e.IsTypedBy or () if r.RelatingType), None)
        if tag in tag_ids:
            out.append(e)
    return out


def balustrade(s, level, points, height=1.8):
    """A glass balustrade along a path: anti-climb, no rails to step on."""
    return s.walls(level, [F(*p) for p in points], height=height, type="Glass balustrade 20", closed=False,
                   join=False)


def LV(s, name: str) -> str:
    """A level's GlobalId: the MEP tools take the GlobalId, not the name."""
    return s.levels_by_name()[name]


def ids(r) -> list:
    """GlobalIds from a tool result, whether it gives `guids` or `guid`."""
    if isinstance(r, dict):
        if r.get("guids"):
            return list(r["guids"])
        if r.get("guid"):
            return [r["guid"]]
    return []


def crowd(s, level, zone, n, z=0.0, seated=False):
    ppl = [k for k, v in s.catalogue.items() if v["kind"] == "person" and "sitting" not in k]
    sitting = [k for k in s.catalogue if k.endswith("_sitting")]
    u0, v0, u1, v1 = zone
    for _ in range(n):
        s.place_at(b.rnd.choice(sitting if seated else ppl), level, *F(b.rnd.uniform(u0, u1), b.rnd.uniform(v0, v1)),
                   z, b.rnd.uniform(0, 360))


# ---------------------------------------------------------------- M6 routes and safe edges

def routes(s):
    with s.milestone("M6 Separate routes and safe edges (revision C2)",
                     "After the review: each user gets its own door and route. A public stair and two lifts go "
                     "from Piedras straight to the roof; the club keeps the corner core behind its lobby; the "
                     "residents get the north-east core and an entrance on Cuestas; a service lift runs from the "
                     "plant room to the roof store, with a service room and bins on Monteverde. First aid moves "
                     "next to the pools. Every edge of the pool and sports voids gets a 1.8 m glass balustrade "
                     "with no rails to climb, so nobody jumps into the water from the galleries."):
        s.identity(b.IDENT)                                  # the revised types and room colours
        made = []
        g = "Ground"
        # the ground floor on Piedras: club lobby | roof entrance | café on the corner
        old = [wall_at(s, g, 24, 6, types={"Glass wall 60"}, status="new")]
        old += spaces(g, "Café") + spaces(g, "Lobby")
        delete(s, [e.GlobalId for e in old if e is not None])
        made += s.walls(g, seg(CLUB_LOBBY_EAST, 0, CLUB_LOBBY_EAST, 12, "start"), height=3.4, type="Partition 150",
                        closed=False, join=False)
        made += s.walls(g, seg(CAFE_WEST, 0, CAFE_WEST, 12, "start"), height=3.4, type="Glass wall 60",
                        closed=False, join=False)
        # the public core, Piedras to the roof
        made += s.walls(g, FR(*PUBLIC_CORE), height=20.4, type="Core wall 250")
        u0, v0, u1, v1 = PUBLIC_CORE
        made += s.t("create.stair", level=g, start=F(u0 + 1.0, v0 + 0.8), end=F(u0 + 1.0, v1 - 0.8), width=1.4,
                    shape="U", turn="right", storeys=4)["guids"]
        for lv0 in (v0 + 0.5, v0 + 4.2):
            made += s.walls(g, FR(u1 - 2.9, lv0, u1 - 0.6, lv0 + 2.3), height=20.4, type="Shaft 100")
        core = [e for e in contained(g) if e.is_a("IfcWall")
                and any((r.RelatingType.Name or "") == "Core wall 250" for r in e.IsTypedBy or ())]
        wall, t = wall_through(s, core, u0, v0 + 6.5)
        made.append(s.opening("door", wall.GlobalId, t, 1.2, 2.2, sill=0.0))
        wall, t = wall_through(s, core, u0 + 2.0, v1)
        made.append(s.opening("door", wall.GlobalId, t, 1.2, 2.2, sill=16.8))
        # service: a room on Monteverde with the bins and the goods lift (plant room to roof)
        made += s.walls(g, seg(0, 64, 11, 64, "start"), height=3.4, type="Partition 150", closed=False, join=False)
        made += s.walls("Basin", FR(*GOODS_LIFT), height=22.6, type="Shaft 100")
        # first aid next to the pools; the north-east corner becomes the residents' entrance
        made += s.walls(g, seg(11, 72, 11, 80, "end"), height=3.4, type="Partition 150", closed=False, join=False)
        delete(s, [e.GlobalId for e in spaces(g, "Learner pool") + spaces(g, "First aid")])
        delete(s, [e.GlobalId for e in spaces(g, "Changing rooms")])
        for u, v, name in ((12, 8, "Club lobby"), (26, 10.6, "Roof entrance"), (40, 6, "Café"),
                           (5, 22, "Changing rooms"), (5, 42, "Changing rooms"), (5, 58, "Changing rooms"), (3.5, 70, "Service"), (6, 78, "First aid"),
                           (28, 78, "Learner pool"), (51, 73, "Residents' entrance")):
            room(s, g, u, v, name)
        # the voids: glass balustrades 1.8 m high in place of the 1.1 m rails
        rails = [e for lv in ("Level 1", "Level 3") for e in contained(lv) if e.is_a("IfcRailing")]
        delete(s, [e.GlobalId for e in rails])
        hu0, hv0, hu1, hv1 = b.HALL_VOID
        made += balustrade(s, "Level 1", [(hu1, hv0), (hu0, hv0), (hu0, hv1), (hu1, hv1), (hu1, hv0)])
        su0, sv0, su1, sv1 = b.SPORTS
        made += balustrade(s, "Level 3", [(su1, sv0), (su0, sv0), (su0, sv1), (su1, sv1), (su1, sv0)])
        s.status(made, "new")


# ---------------------------------------------------------------- M7 the roof

def roof(s):
    with s.milestone("M7 The roof becomes public commerce (revision C2)",
                     "Level 4 has no homes now. Round the public garden: six shops and a café on Cuestas, two "
                     "shops, public toilets and the store on the north side, a bar on Piedras next to the public "
                     "core, plant for the pool hall in the north-east corner. Heavy things stand on the "
                     "perimeter, not over the long spans: the splash pool on the Piedras strip, the tree planters "
                     "on Monteverde and the north side; the middle gets lawn and a light pergola. At night a "
                     "folding steel grille closes the garden, the splash pool gets its cover, and the core, the "
                     "lobby and the bar stay open. The 1945 windows of the demolished walls are demolished too."):
        l4, made = "Level 4", []
        # windows that stayed in demolished walls (they floated in the views)
        floating = [w.GlobalId for wall in model().by_type("IfcWall") if status_of(wall) == "demolish"
                    for w in hosted(wall) if status_of(w) != "demolish"]
        s.status(floating, "demolish")
        # clear the level 4 of concept-v1: homes, their walls, balconies, furniture, garden
        keep_hosts = {wall.id() for wall in contained(l4) if wall.is_a("IfcWall") and status_of(wall) != "new"}
        drop = []
        for e in contained(l4):
            if e.is_a("IfcOpeningElement") or e.is_a("IfcAnnotation") or status_of(e) in ("existing", "demolish"):
                continue
            if e.is_a("IfcWindow") or e.is_a("IfcDoor"):
                host = host_of(e)
                if host is not None and host.id() in keep_hosts:
                    continue
            drop.append(e.GlobalId)
        delete(s, drop)
        # the residents' stair stops at level 3
        top = [e for e in contained("Level 3") if e.is_a("IfcStair")]
        ne = nearest(top, 48, 78)
        if ne is not None and math.dist(where(ne)[:2], F(48, 74.5)) < 6:
            delete(s, [ne.GlobalId])
        # shops, café, toilets, store, plant
        h = 3.6
        made += s.walls(l4, seg(SHOP_LINE, 0, SHOP_LINE, NORTH_LINE, "start"), height=h, type="Glass wall 60",
                        closed=False, join=False)
        for v in SHOP_WALLS:
            made += s.walls(l4, seg(SHOP_LINE, v, 50, v, "end"), height=h, type="Partition 150", closed=False,
                            join=False)
        made += s.walls(l4, seg(0, NORTH_LINE, SHOP_LINE, NORTH_LINE, "start"), height=h, type="Glass wall 60",
                        closed=False, join=False)
        made += s.walls(l4, seg(SHOP_LINE, NORTH_LINE, 50, NORTH_LINE, "end"), height=h, type="Partition 150",
                        closed=False, join=False)
        for u in NORTH_WALLS + (SHOP_LINE,):
            made += s.walls(l4, seg(u, NORTH_LINE, u, 80, "end"), height=h, type="Partition 150", closed=False,
                            join=False)
        # the bar on Piedras, and the club core's enclosure next to it
        bu0, bv0, bu1, bv1 = BAR
        made += s.walls(l4, seg(bu0, 0, bu0, bv1, "start"), height=h, type="Partition 150", closed=False, join=False)
        made += s.walls(l4, [F(bu0, bv1), F(bu1 - 0.25, bv1)], height=h, type="Glass wall 60", closed=False,
                        join=False)
        made += s.walls(l4, seg(0, bv1, bu0, bv1, "start"), height=h, type="Partition 150", closed=False, join=False)
        # their outer walls, where the 1945 walls of level 4 were demolished: glass for the bar
        from shapely.geometry import LineString as _LS
        for (lo, hi), kind in (((-5, bu0), "Partition 150"), ((bu0, bu1), "Glass wall 60")):
            edge = b.INNER_G.exterior.intersection(box(lo, -5, hi, bv1))
            for part in getattr(edge, "geoms", [edge]):
                if isinstance(part, _LS) and part.length > 0.5:
                    made += s.walls(l4, [F(*c) for c in part.coords], height=h, type=kind, closed=False, join=False)
        made += s.walls(l4, seg(bu1 - 0.25, 0, bu1 - 0.25, bv1, "start"), height=h, type="Partition 150",
                        closed=False, join=False)              # the bar's own wall against the core (fire separation)
        made.append(s.slab("Roof", FR(bu0, bv0, bu1, bv1), type="Slab 300"))
        made.append(s.slab("Roof", FR(*PUBLIC_CORE), type="Slab 300"))
        club = b.INNER_G.intersection(box(-5, -5, bu0, bv1))
        made.append(s.slab("Roof", FP(list(club.exterior.coords)[:-1]), type="Slab 300"))
        # the garden: deck everywhere open, lawn over the long spans, planters on the perimeter
        garden = (b.INNER_G.buffer(-0.2, join_style=2).difference(box(SHOP_LINE, -5, 60, 90))
                  .difference(box(-5, NORTH_LINE, 60, 90)).difference(box(-5, -5, bu1, bv1))
                  .difference(box(*PUBLIC_CORE)).simplify(0.1))
        made.append(s.slab(l4, FP(list(garden.exterior.coords)[:-1]), type="Deck 80", offset=0.08))
        made.append(s.slab(l4, FR(12, 26, 38, 44), type="Lawn 150", offset=0.15))
        for u0, v0, u1, v1 in ((1.5, 16, 7.5, 38), (1.5, 42, 7.5, 62), (10, 60.4, 39, 63.4)):
            made.append(s.slab(l4, FR(u0, v0, u1, v1), type="Planting 600", offset=0.6))
            made += s.walls(l4, FR(u0, v0, u1, v1), height=0.6, type="Planter wall 250", join=False)
            long_v = v1 - v0 > u1 - u0
            n = int((max(u1 - u0, v1 - v0)) // 6)
            for k in range(n):
                t = (k + 0.5) / n
                u = (u0 + u1) / 2 if long_v else u0 + t * (u1 - u0)
                v = v0 + t * (v1 - v0) if long_v else (v0 + v1) / 2
                s.place_at(b.rnd.choice(["jacaranda_1", "jacaranda_2", "ceibo_1"]), l4, *F(u, v), 0.6,
                           b.rnd.uniform(0, 360))
        # the splash pool, its cover and the pool edge
        made.append(s.slab(l4, FR(*SPLASH), type="Pool slab 450", offset=0.08))
        made += s.walls(l4, FR(*SPLASH), height=0.55, type="Pool tank 300", join=False)
        su0, sv0, su1, sv1 = SPLASH
        made.append(s.slab(l4, FR(su0 + 0.3, sv0 + 0.3, su1 - 0.3, sv1 - 0.3), type="Water 100", offset=0.42))
        cover = s.slab(l4, FR(su0 - 0.7, sv0, su0 - 0.1, sv1), type="Cover box 600", offset=0.6)
        s.t("elements.rename", elements=[cover], name="Pool cover (rolled up by day, over the pool at night)")
        made.append(cover)
        # the pergola: light steel over the lawn's north edge
        pergola = []
        for v in (48, 51, 54, 57):
            for u in (14, 36):
                pergola.append(s.column(l4, F(u, v), 3.2))
            pergola.append(s.beam(l4, F(13, v), F(37, v), top=3.3))
        s.material(pergola, "Yellow steel")
        made += pergola
        # the night grille
        grille = s.walls(l4, [F(*p) for p in GRILLE], height=2.4, type="Night grille 60", closed=False, join=False)
        s.t("elements.rename", elements=grille, name="Night grille (folds open by day)")
        made += grille
        # the garden edge on Piedras and Monteverde: a low parapet and a 1.25 m glass balustrade behind it
        edge = [(a, bb) for a, bb, side in b._street_segments() if side in ("Piedras", "Monteverde")]
        for a, bb in edge:
            ga, gb = G(*a), G(*bb)
            if max(ga[1], gb[1]) < bv1 + 0.5 and max(ga[0], gb[0]) < bu1 + 0.5:
                continue                                    # behind the bar and the club core
            made.append(s.wall(l4, a, bb, height=0.45, type="Parapet 200", join=False))
            d = math.dist(a, bb)
            nx, ny = (bb[1] - a[1]) / d, -(bb[0] - a[0]) / d         # outward; the glass goes 0.15 m inside
            made.append(s.wall(l4, [a[0] - nx * 0.15, a[1] - ny * 0.15], [bb[0] - nx * 0.15, bb[1] - ny * 0.15],
                               height=1.25, type="Glass balustrade 20", join=False))
        # rooms
        for u, v, name in ((46, 8, "Café"), (19, 5, "Bar"), (5, 6, "Stair"), (26, 11.5, "Bar terrace"), (25, 35, "Roof garden"),
                           (7, 74, "Store"), (19, 74, "Public toilets"), (48, 70, "Plant")):
            room(s, l4, u, v, name)
        for v0, v1 in zip(SHOP_WALLS, SHOP_WALLS[1:] + (NORTH_LINE,)):
            room(s, l4, 46, (v0 + v1) / 2, "Shop")
        for u0, u1 in ((24, 32.5), (32.5, SHOP_LINE)):
            room(s, l4, (u0 + u1) / 2, 74, "Shop")
        # life: café and bar terraces, shop fittings, benches, people
        for u, v in ((44, 4), (47, 4), (50, 4), (44, 10), (47, 10), (35, 16), (38, 19), (35, 20)):
            s.place_at("outdoor_table_chair_set_01", l4, *F(u, v), 0.08, b.rnd.uniform(0, 90))
        for u, v in ((13, 15), (16, 18), (19, 15), (13, 20), (19, 20)):
            s.place_at("outdoor_table_chair_set_01", l4, *F(u, v), 0.08, b.rnd.uniform(0, 90))
        for u in (12, 14, 16, 18):
            s.place_at("stoolBar", l4, *F(u, 2.2), 0.0, ANGLE)
        s.place_at("kitchenBar", l4, *F(15, 1.2), 0.0, ANGLE)
        for u, v in ((16, 32), (24, 30), (30, 38)):
            s.place_at("detail_parasol_b", l4, *F(u, v), 0.15)
        for v0, v1 in zip(SHOP_WALLS, SHOP_WALLS[1:] + (NORTH_LINE,)):
            vm = (v0 + v1) / 2
            s.place_at(b.rnd.choice(["shelf_boxes", "display_fruit", "display_bread", "steel_frame_shelves_01"]), l4,
                       *F(east_u(vm) - 2.0, vm), 0.0, ANGLE + 90)
            s.place_at("cash_register", l4, *F(SHOP_LINE + 2.0, vm + 2), 0.0, ANGLE - 90)
        for u, v in ((16, 51), (22, 54), (28, 51), (33, 55)):
            s.place_at("outdoor_table_chair_set_01", l4, *F(u, v), 0.08, b.rnd.uniform(0, 90))
        for v0 in (18, 30, 44, 54):
            made.append(b.bench(s, l4, 8.0, v0, 8.6, v0 + 6, 0.53))
        crowd(s, l4, (12, 26, 38, 44), 14, z=0.15)
        crowd(s, l4, (12, 46, 38, 58), 10, z=0.08, seated=True)
        crowd(s, l4, (11, 13, 21, 21), 8, z=0.08, seated=True)
        crowd(s, l4, (32, 13, 40, 21), 6, z=0.08, seated=True)
        crowd(s, l4, (su0 + 1, sv0 + 1, su1 - 1, sv1 - 1), 6, z=0.42)
        crowd(s, l4, (42, 1, 50, 62), 10)
        s.status(made, "new")


# ---------------------------------------------------------------- M8 homes, balconies and fins

def _east_balcony_bay(v0, v1):
    vc = (v0 + v1) / 2
    return vc - 2.4, vc + 2.4


def homes(s):
    with s.milestone("M8 Homes on levels 1 and 3, balconies, fins by orientation (revision C2)",
                     "Twenty-three homes move to levels 1 and 3, along Cuestas and the north side, reached by "
                     "residents' galleries hung inside the pool and sports voids behind full-height glass. Each "
                     "home on Cuestas has a 1.5 m balcony between two deep fins that keep it private; the homes "
                     "on the north side have 1 m balconies over the side yard. The fins are rebuilt by "
                     "orientation: 1.2 m deep on Monteverde (afternoon sun), 0.9 m on Cuestas, 0.6 m on Piedras. "
                     "A ramp on Cuestas brings the residents' entrance to street level; laundry and bikes on "
                     "level 1."):
        made = []
        # the residents' galleries and the glass between them and the voids
        hu0, hv0, hu1, hv1 = b.HALL_VOID
        su0, sv0, su1, sv1 = b.SPORTS
        made.append(s.slab("Level 1", FR(L1_CORRIDOR, 12, hu1, 72), type="Slab 300"))
        made.append(s.slab("Level 3", FR(L3_CORRIDOR, 12, su1, 72), type="Slab 300"))
        old = [e for e in contained("Level 1") + contained("Level 3")
               if e.is_a("IfcWall") and any((r.RelatingType.Name or "") == "Glass balustrade 20" for r in e.IsTypedBy or ())]
        delete(s, [e.GlobalId for e in old])
        made += balustrade(s, "Level 1", [(L1_CORRIDOR, hv0), (hu0, hv0), (hu0, hv1)])
        made += s.walls("Level 1", [F(L1_CORRIDOR, hv0), F(L1_CORRIDOR, hv1), F(hu0, hv1)], height=4.2,
                        type="Glass wall 60", closed=False, join=False)
        made += balustrade(s, "Level 3", [(L3_CORRIDOR, sv0), (su0, sv0), (su0, sv1), (L3_CORRIDOR, sv1)])
        made += s.walls("Level 3", [F(L3_CORRIDOR, sv0 - 0.01), F(L3_CORRIDOR, sv1 + 0.01)], height=3.6,
                        type="Glass wall 60", closed=False, join=False)
        # the residents' galleries are sealed from the club's: walls where they run over solid floor
        made += s.walls("Level 1", [F(L1_CORRIDOR, hv0), F(L1_CORRIDOR, 12), F(hu1, 12)], height=4.2,
                        type="Home wall 200", closed=False, join=False)
        for v0, v1 in ((12, sv0), (sv1, 70)):
            made += s.walls("Level 3", [F(L3_CORRIDOR, v0), F(L3_CORRIDOR, v1)], height=3.6, type="Home wall 200",
                            closed=False, join=False)
        # walls of the homes
        for level, north in (("Level 1", NORTH_HOMES_L1), ("Level 3", NORTH_HOMES_L3)):
            h = b.H[level]
            front = HOME_FRONT[level]
            made += s.walls(level, seg(front, 12, front, 71.8), height=h, type="Home wall 200", closed=False,
                            join=False)
            made += s.walls(level, seg(front, 12, 50, 12, "end"), height=h, type="Home wall 200", closed=False,
                            join=False)
            for v0, v1 in EAST_HOMES[1:]:
                made += s.walls(level, seg(front, v0, 50, v0, "end"), height=h, type="Home wall 200", closed=False,
                                join=False)
            west = north[0][0] if level == "Level 1" else 0
            made += s.walls(level, seg(west, 71.8, 43, 71.8, "start" if level == "Level 3" else None), height=h,
                            type="Home wall 200", closed=False, join=False)
            made += s.walls(level, seg(43, 71.8, 43, 80, "end"), height=h, type="Home wall 200", closed=False,
                            join=False)
            made += s.walls(level, seg(front, 71.8, 50, 71.8, "end"), height=h, type="Home wall 200", closed=False,
                            join=False)
            for u0, u1 in north[1:]:
                made += s.walls(level, seg(u0, 71.8, u0, 80, "end"), height=h, type="Home wall 200", closed=False,
                                join=False)
            if level == "Level 1":                       # laundry and bikes face the annex wall
                made += s.walls(level, seg(north[0][0], 70, north[0][0], 80, "end"), height=h,
                                type="Home wall 200", closed=False, join=False)
                made += s.walls(level, seg(0, 70, hu0, 70, "start"), height=h, type="Partition 150", closed=False,
                                join=False)
            else:                                        # the club gallery north of the sports hall
                made += s.walls(level, seg(0, 70, L3_CORRIDOR, 70, "start"), height=h, type="Partition 150",
                                closed=False, join=False)
        # balconies, French windows and furniture
        cuestas = {lv: [w for w in contained(lv) if w.is_a("IfcWall") and (w.Name or "").startswith("Cuestas wall")]
                   for lv in ("Level 1", "Level 3")}
        for level in ("Level 1", "Level 3"):
            front = HOME_FRONT[level]
            for v0, v1 in EAST_HOMES:
                b0, b1 = _east_balcony_bay(v0, v1)
                e0, e1 = east_u(b0), east_u(b1)
                made.append(s.slab(level, FP([(e0, b0), (e0 + SKIN, b0), (e1 + SKIN, b1), (e1, b1)]),
                                   type="Balcony 200", offset=0.0))
                made += s.t("create.railing", level=level, points=[F(e0 + SKIN - 0.05, b0), F(e1 + SKIN - 0.05, b1)],
                            height=1.1)["guids"]
                vm = (v0 + v1) / 2
                wins = [w for wall in cuestas[level] if status_of(wall) != "demolish" for w in hosted(wall)]
                win = nearest(wins, east_u(vm), vm)
                if win is not None and math.dist(where(win)[:2], F(east_u(vm), vm)) < 3.0:
                    s.t("elements.set_dimensions", elements=[win.GlobalId], width=2.6, height=2.4, sill=0.0)
                room(s, level, (front + east_u(vm)) / 2, vm, "Home")
                depth = east_u(vm) - front
                s.place_at("loungeSofa", level, *F(east_u(vm) - 2.2, vm - 1.5), 0.0, ANGLE + 90)
                s.place_at("tableRound", level, *F(east_u(vm) - 2.0, vm + 2.2), 0.0)
                s.place_at("kitchenBar", level, *F(front + 1.0, vm + 2.6), 0.0, ANGLE - 90)
                if depth > 7:
                    s.place_at("bedDouble", level, *F(front + 2.2, vm - 2.0), 0.0, ANGLE + 90)
                else:
                    s.place_at("bedSingle", level, *F(front + 1.5, vm - 2.6), 0.0, ANGLE + 90)
                s.place_at("potted_plant", level, *F(e0 + 1.0, b0 + 0.6), 0.0)
            # north homes: French windows in the north wall and 1 m balconies
            norths = [w for w in contained(level) if w.is_a("IfcWall") and (w.Name or "").startswith("North wall")
                      and status_of(w) != "demolish"]
            for u0, u1 in (NORTH_HOMES_L1 if level == "Level 1" else NORTH_HOMES_L3):
                uc = (u0 + u1) / 2
                wall, t = wall_through(s, norths, uc, 82.8)
                if wall is not None:
                    made.append(s.opening("window", wall.GlobalId, t, 2.6, 2.4, sill=0.0))
                    if u1 - u0 > 7.5:
                        w2, t2 = wall_through(s, norths, uc + 2.6, 82.8)
                        made.append(s.opening("window", w2.GlobalId, t2, 1.2, 1.5, sill=0.9))
                made.append(s.slab(level, FR(uc - 1.8, 83.0, uc + 1.8, 84.0), type="Balcony 200", offset=0.0))
                made += s.t("create.railing", level=level, points=[F(uc - 1.8, 83.95), F(uc + 1.8, 83.95)],
                            height=1.1)["guids"]
                room(s, level, uc, 78, "Home")
                s.place_at("bedDouble", level, *F(uc - 1.0, 74.5), 0.0, ANGLE)
                s.place_at("loungeSofa", level, *F(uc, 81.0), 0.0, ANGLE + 180)
                s.place_at("kitchenBar", level, *F(u0 + 0.8, 77.5), 0.0, ANGLE + 90)
            room(s, level, 30, 70.9, "Corridor")
            room(s, level, 47, 80, "Stair")
        room(s, "Level 1", 8, 78, "Laundry and bikes")
        room(s, "Level 3", 25, 65, "Club gallery")
        for u in (3, 6, 9):
            s.place_at("washer", "Level 1", *F(u, 82.3), 0.0, ANGLE + 180)
        made = [m for m in made if m]
        # the fins, rebuilt by orientation, with deep fins framing the Cuestas balconies
        delete(s, [e.GlobalId for e in model().by_type("IfcWall")
                   if any((r.RelatingType.Name or "") == "Fin 150" for r in e.IsTypedBy or ())])
        bays = [_east_balcony_bay(v0, v1) for v0, v1 in EAST_HOMES]
        for a, bb, side in b._street_segments():
            L = math.dist(a, bb)
            dx, dy = (bb[0] - a[0]) / L, (bb[1] - a[1]) / L
            nx, ny = dy, -dx
            top = 15.6 if side == "Cuestas" else 13.2
            for i in range(1, int(L // 1.6)):
                px, py = a[0] + dx * 1.6 * i, a[1] + dy * 1.6 * i
                depth = FIN_DEPTH[side]
                if side == "Cuestas":
                    v = G(px, py)[1]
                    if any(b0 - 0.6 < v < b1 + 0.6 for b0, b1 in bays):
                        continue
                made.append(s.wall("Level 1", [px, py], [px + nx * depth, py + ny * depth], height=top,
                                   type="Fin 150", join=False))
        for b0, b1 in bays:                            # the deep fins at each balcony's sides
            for v in (b0 - 0.1, b1 + 0.1):
                e = east_u(v)
                made.append(s.wall("Level 1", F(e, v), F(e + SKIN + 0.1, v), height=15.6, type="Fin 150", join=False))
        # the residents' ramp on Cuestas: street level (falling north) up to the entrance
        e60, e73 = east_u(60), east_u(73)
        z60 = s.ground(*F(e60 + 1.0, 60))
        ramp = s.t("create.ramp", level="Ground", start=F(e60 + 1.0, 60), end=F(e73 + 1.0, 73), width=1.4,
                   height=round(-z60, 2), slope=round(-z60 / 13 * 100, 1))["guids"]
        s.t("elements.move", elements=ramp, dz=round(z60, 3))
        made += ramp
        made += s.t("create.railing", level="Ground", points=[F(e60 + 1.75, 60), F(e73 + 1.75, 73)],
                    height=1.0)["guids"]
        crowd(s, "Level 1", (HOME_FRONT["Level 1"] + 1, 14, 52, 70), 10)
        crowd(s, "Level 3", (HOME_FRONT["Level 3"] + 1, 14, 52, 70), 8, seated=True)
        crowd(s, "Level 3", (6, 61, 40, 69), 8)
        s.status(made, "new")


# ---------------------------------------------------------------- M9 structure and services

LOADS = {  # kN/m2, characteristic (docs/structure.md)
    "splash pool": {"water 0.40 m": 4.0, "pool slab 0.45 m": 11.3, "tank and tiles": 1.5, "people (wet)": 4.0},
    "planter 0.6 m": {"wet soil 0.60 m": 10.8, "drainage and walls": 1.5, "trees": 1.0, "people": 5.0},
    "lawn over the spans": {"substrate 0.15 m": 2.7, "deck and build-up": 1.0, "people (assembly)": 5.0},
    "shops": {"floors and finishes": 1.5, "partitions": 1.0, "people and goods": 5.0},
}


def engineering(s):
    with s.milestone("M9 Structure and services (revision C2)",
                     "Structure: steel trusses 2.4 m deep between the 1945 beams halve the spans over the pool "
                     "hall; 1.8 m trusses under the roof garden carry it over the 36 m sports hall; nine steel "
                     "columns on new pads carry the splash pool straight to the ground. Services: the pool plant "
                     "room (balance tank, filters, pumps, heat pumps) and the electrical room under the changing "
                     "rooms; risers next to the cores; pool supply and return round the 50 m pool and up to the "
                     "splash pool; two air handling units on the roof dry and heat the pool hall through ducts "
                     "under level 2; cold water and drainage stacks for the homes, the toilets and the café."):
        made = []
        hu0, hv0, hu1, hv1 = b.HALL_VOID
        su0, sv0, su1, sv1 = b.SPORTS
        trusses = []
        for k in range(8):                                     # between the 1945 beams, every 7 m
            v = hv0 + 3.5 + 7 * k
            trusses += s.t("truss.create", level="Level 1", start=F(hu0, v), end=F(hu1, v), height="2.4m", panels=12,
                           width="20cm")["guids"]
        s.t("elements.move", elements=trusses, dz=1.5)          # top chord under the level 2 slab (8.7 m)
        roof_t = []
        for k in range(6):
            v = sv0 + 3.65 + 7.3 * k
            roof_t += s.t("truss.create", level="Level 3", start=F(su0, v), end=F(su1, v), height="1.8m", panels=12,
                          width="20cm")["guids"]
        s.t("elements.move", elements=roof_t, dz=1.5)           # top chord under the level 4 slab (16.5 m)
        made += trusses + roof_t
        su0p, sv0p, su1p, sv1p = SPLASH
        for u in (su0p, (su0p + su1p) / 2, su1p):
            for v in (sv0p, (sv0p + sv1p) / 2, sv1p):
                made.append(s.column("Ground", F(u, v), 16.8))
                made += ids(s.t("foundation.pad", level="Ground", at=F(u, v), width="2.2m", depth="2.2m",
                            thickness="60cm"))
        # plant rooms under the changing rooms (floor 3.2 m below the ground floor)
        plant = s.walls("Basin", FR(0.8, 14, 10.6, 46), height=3.2, type="Core wall 250")
        elec = s.walls("Basin", FR(0.8, 46, 10.6, 56), height=3.2, type="Core wall 250")
        floor = [s.slab("Basin", FR(0.8, 14, 10.6, 56), type="Slab 300")]
        tank = [s.slab("Basin", FR(1.6, 15, 9.6, 21), type="Equipment 1500", offset=1.5)]
        s.t("elements.rename", elements=tank, name="Balance tank (90 m3)")
        s.t("elements.move", elements=plant + elec + floor + tank, dz=-1.0)
        made += plant + elec + floor + tank
        systems = {}
        for name, kind in (("Pool circulation", "cold_water"), ("Domestic cold water", "cold_water"),
                           ("Domestic hot water", "hot_water"), ("Sanitary drainage", "sanitary"),
                           ("Pool hall supply air", "supply_air"), ("Pool hall return air", "return_air"),
                           ("Power", "power")):
            r = s.t("mep.create_system", name=name, kind=kind)
            systems[name] = r.get("guid") or r.get("system") or name
        for i, v in enumerate((24, 28, 32, 36)):                 # filters and pumps, then heat pumps
            x, y = F(5.5, v)
            made += ids(s.t("mep.place", kind="pump", level=LV(s, "Basin"), x=x, y=y, z=-1.0,
                            system=systems["Pool circulation"]))
        for v in (40, 43):
            x, y = F(5.5, v)
            made += ids(s.t("mep.place", kind="water_heater", level=LV(s, "Basin"), x=x, y=y, z=-1.0,
                            system=systems["Domestic hot water"]))
        for v in (48.5, 51, 53.5):
            x, y = F(2.0, v)
            made += ids(s.t("mep.place", kind="board", level=LV(s, "Basin"), x=x, y=y, z=-1.0, rotation=ANGLE + 90,
                            system=systems["Power"]))
        # pool supply and return round the 50 m pool, under the deck
        pu0, pv0, pu1, pv1 = b.POOL
        ring = [(pu0 - 0.6, pv0 - 0.6), (pu1 + 0.6, pv0 - 0.6), (pu1 + 0.6, pv1 + 0.6), (pu0 - 0.6, pv1 + 0.6)]
        sup = [F(10.6, 26) + [-0.6], F(pu0 - 0.6, 26) + [-0.6]] + [F(*p) + [-0.6] for p in ring[3::-1]]
        made += ids(s.t("mep.run", level=LV(s, "Ground"), kind="pipe", points=sup, width=0.2,
                    system=systems["Pool circulation"]))
        ret = [F(10.6, 30) + [-1.0], F(pu0 - 1.2, 30) + [-1.0], F(pu0 - 1.2, pv0 - 1.2) + [-1.0],
               F(pu1 + 1.2, pv0 - 1.2) + [-1.0], F(pu1 + 1.2, pv1 + 1.2) + [-1.0]]
        made += ids(s.t("mep.run", level=LV(s, "Ground"), kind="pipe", points=ret, width=0.2,
                    system=systems["Pool circulation"]))
        # risers: R1 homes (north-east), R2 roof (goods lift), R3 electrical (public core), R4 homes (east)
        risers = {"R1": (41.6, 72.4), "R2": (9.8, 66.2), "R3": (30.4, 1.4), "R4": (HOME_FRONT["Level 3"] + 0.2, 37.0)}
        for name, (u, v) in risers.items():
            shaft = s.walls("Basin", FR(u, v, u + 1.2, v + 1.2), height=22.6, type="Shaft 100")
            s.t("elements.rename", elements=shaft, name=f"Riser {name}")
            made += shaft
            x, y = F(u + 0.6, v + 0.6)
            if name == "R3":
                made += ids(s.t("mep.run", level=LV(s, "Basin"), kind="cable_tray", points=[[x, y, -0.5], [x, y, 22.0]],
                            width=0.3, height=0.1, system=systems["Power"]))
                continue
            made += ids(s.t("mep.run", level=LV(s, "Basin"), kind="pipe", points=[[x - 0.25, y, -0.5], [x - 0.25, y, 21.0]],
                        width=0.08, system=systems["Domestic cold water"]))
            made += ids(s.t("mep.run", level=LV(s, "Basin"), kind="pipe", points=[[x + 0.25, y, 21.0], [x + 0.25, y, -0.5]],
                        width=0.11, system=systems["Sanitary drainage"]))
        x, y = F(9.8 + 0.6, 66.8)                                  # pool water up R2 to the splash pool
        made += ids(s.t("mep.run", level=LV(s, "Basin"), kind="pipe", points=[[x, y - 0.3, -0.6], [x, y - 0.3, 19.0]], width=0.1,
                    system=systems["Pool circulation"]))
        # the roof's toilets, café and bar
        for u in (15.5, 17.5, 19.5, 21.5):
            x, y = F(u, 81.5)
            made += ids(s.t("mep.place", kind="wc", level=LV(s, "Level 4"), x=x, y=y, rotation=ANGLE + 180,
                            system=systems["Sanitary drainage"]))
        for u in (16, 19, 22):
            x, y = F(u, 66.0)
            made += ids(s.t("mep.place", kind="basin", level=LV(s, "Level 4"), x=x, y=y, rotation=ANGLE,
                            system=systems["Sanitary drainage"]))
        for u, v in ((51, 2.0), (21, 1.2)):
            x, y = F(u, v)
            made += ids(s.t("mep.place", kind="sink", level=LV(s, "Level 4"), x=x, y=y, rotation=ANGLE,
                            system=systems["Sanitary drainage"]))
        # the homes: a kitchen sink, a shower, a WC and a basin each
        for level in ("Level 1", "Level 3"):
            front = HOME_FRONT[level]
            for v0, v1 in EAST_HOMES:
                vm = (v0 + v1) / 2
                for kind, u, v, rot in (("sink", front + 0.5, vm + 2.6, ANGLE - 90), ("shower", front + 0.8, v0 + 0.8, 0),
                                        ("wc", front + 2.2, v0 + 0.5, ANGLE), ("basin", front + 3.2, v0 + 0.4, ANGLE)):
                    x, y = F(u, v)
                    made += ids(s.t("mep.place", kind=kind, level=LV(s, level), x=x, y=y, rotation=rot,
                                    system=systems["Sanitary drainage"]))
            for u0, u1 in (NORTH_HOMES_L1 if level == "Level 1" else NORTH_HOMES_L3):
                for kind, u, v, rot in (("sink", u0 + 0.5, 77.5, ANGLE + 90), ("shower", u1 - 0.8, 72.8, 0),
                                        ("wc", u1 - 2.2, 72.5, ANGLE), ("basin", u1 - 3.2, 72.4, ANGLE)):
                    x, y = F(u, v)
                    made += ids(s.t("mep.place", kind=kind, level=LV(s, level), x=x, y=y, rotation=rot,
                                    system=systems["Sanitary drainage"]))
        # pool hall air: two units on the roof, a shaft by the residents' core, ducts under level 2
        for u in (47.0, 50.0):
            x, y = F(u, 70)
            made += ids(s.t("mep.place", kind="ahu", level=LV(s, "Roof"), x=x, y=y, rotation=ANGLE,
                            system=systems["Pool hall supply air"]))
        shaft = s.walls("Ground", FR(44.2, 63.0, 47.0, 64.8), height=20.4, type="Shaft 100")
        s.t("elements.rename", elements=shaft, name="Air shaft A1")
        made += shaft
        xs, ys = F(45.6, 63.9)
        made += ids(s.t("mep.run", level=LV(s, "Ground"), kind="duct", points=[[xs, ys, 21.0], [xs, ys, 8.0],
                    F(40.0, 63.9) + [8.0], F(40.0, 16.0) + [8.0]], width=2.4, height=1.2,
                    system=systems["Pool hall supply air"]))
        made += ids(s.t("mep.run", level=LV(s, "Ground"), kind="duct", points=[F(16.0, 64.0) + [8.0], F(16.0, 16.0) + [8.0]],
                    width=2.4, height=1.2, system=systems["Pool hall return air"]))
        for v in range(20, 64, 7):
            for u, kind, sysname in ((40.0, "supply_diffuser", "Pool hall supply air"),
                                     (16.0, "return_grille", "Pool hall return air")):
                x, y = F(u, v)
                made += ids(s.t("mep.place", kind=kind, level=LV(s, "Ground"), x=x, y=y, z=7.35,
                                system=systems[sysname]))
        try:
            r = s.t("mep.connect")
            print("connected:", json.dumps(r)[:200], flush=True)
        except Exception as ex:  # noqa: BLE001
            print("connect skipped:", str(ex)[:160], flush=True)
        s.status(made, "new")
        loads = {k: round(sum(v.values()), 1) for k, v in LOADS.items()}
        print("loads kN/m2:", loads, flush=True)


# ---------------------------------------------------------------- M10 drawings and sheets

def documents2(s):
    with s.milestone("M10 Drawings and sheets for revision C2",
                     "A section through a Cuestas balcony at 1:50, the plant and roof plans with the services, "
                     "revision C2 on every title block."):
        from kimbim import app_bridge as B

        context = [e.GlobalId for e in B._model.by_type("IfcBuildingElementProxy")
                   if (e.Name or "").startswith("Context ")]
        terrain = [e.GlobalId for e in B._model.by_type("IfcGeographicElement")]
        sea = [e.GlobalId for e in B._model.by_type("IfcSlab") if (e.Name or "").startswith("Sea")]
        cars = [e.GlobalId for e in tagged(b.VEHICLES)]
        v0, v1 = EAST_HOMES[2]
        vb = (v0 + v1) / 2
        name = "Balcony section"
        s.section(name, [F(36, vb), F(62, vb)], scale=50, depth=1.0)
        s.hide_in([name], context + terrain + sea + cars)
        s.crop_world(name, [F(40, vb) + [-1.5], F(east_u(vb) + 2.5, vb) + [b.TOP + 0.6]], margin=4)
        for plan in ("Basin Floor Plan",):
            s.t("drawings.set_scale", drawing=plan, scale=250)
            s.hide_in([plan], context + terrain + sea + cars)
            s.crop_world(plan, b._box(-4, -5, 59, 99), margin=3)
        # re-crop every drawing: a crop is kept in paper mm from the drawing's extents, and the revision moved
        # the extents (plant rooms below, units on the roof), so the concept-v1 crops pointed elsewhere (F27)
        for level, _ in b.PLANS:
            s.crop_world(f"{level} Floor Plan", b._box(-4, -5, 59, 99), margin=3)
        for sec, (a0, a1, _d, (z0, z1)) in b.SECTIONS.items():
            s.crop_world(sec, [F(*a0) + [z0], F(*a1) + [z1]], margin=4)
        for ele, (a0, a1, _d) in b.ELEVATIONS.items():
            s.crop_world(ele, [F(*a0) + [-3], F(*a1) + [b.TOP + 2]], margin=4)
        dname, a0, a1, _d = b.DETAIL
        s.crop_world(dname, [F(*a0) + [-2.6], F(*a1) + [b.TOP + 0.8]], margin=4)
        b._sheet(s, "A-502", "Balcony section")
        s.put("A-502", name, (20, 20), 50)
        b._sheet(s, "A-601", "Plant room and roof services")
        s.put("A-601", "Basin Floor Plan", (22, 22), 250)
        s.put("A-601", "Roof Floor Plan", (422, 22), 250)
        for sheet in s.t("sheets.list")["sheets"]:
            s.title_block(sheet["number"], revision="C2", date="December 2026", issued="Concept design, revision C2")


STAGES = {"routes": routes, "roof": roof, "homes": homes, "engineering": engineering, "documents2": documents2}


# ---------------------------------------------------------------- revision C3: no homes (owner, 2026-12-20)

L2_HALL = (b.SPORTS[0] - 0.4, b.SPORTS[1] - 0.4, b.SPORTS[2] + 0.4, b.SPORTS[3] + 0.4)   # the court's glass walls
L2_CORRIDOR = 1.8
L2_NORTH_ROOMS = (2.0, 11.0, 20.0, 29.0, 38.0, 43.0)    # team changing x4, referees
L2_EAST_WALLS = (24.0, 32.0, 40.0)                       # store | first aid | toilets | lockers and showers
C3_ROOMS = {
    "Level 1": {"east": ["Staff room", "Physiotherapy", None, "Consulting room", "Consulting room", "Consulting room",
                         "Health centre reception"],
                "north": ["Library and study room", None, "Swim school classroom", "Club office"],
                "merge_east": (29.0,), "merge_north": (22.6,)},
    "Level 3": {"east": ["Spin studio", None, "Dance studio", None, "Yoga studio", None, "Studio changing rooms"],
                "north": ["Community classroom", None, "Community classroom", "Club room", None],
                "merge_east": (20.5, 37.5, 54.5), "merge_north": (11.0, 35.0)},
}


def wall_ends(s, w):
    """A wall's two ends in grid coordinates (u, v)."""
    (x0, y0), (dx, dy) = axis(w)
    length = s.t("elements.get", elements=[w.GlobalId])["items"][0]["dimensions"]["values"].get("Length", 0)
    return G(x0, y0), G(x0 + dx * length, y0 + dy * length)


def walls_on_line(s, level, types, u=None, v=None, span=None, tol=0.35):
    """Walls of the given types whose both ends lie on the grid line u = const (or v = const), within a span
    of the other coordinate."""
    out = []
    for w in contained(level):
        if not w.is_a("IfcWall") or not any((r.RelatingType.Name or "") in types for r in w.IsTypedBy or ()):
            continue
        a, bb = wall_ends(s, w)
        if u is not None and abs(a[0] - u) < tol and abs(bb[0] - u) < tol:
            lo, hi = sorted((a[1], bb[1]))
        elif v is not None and abs(a[1] - v) < tol and abs(bb[1] - v) < tol:
            lo, hi = sorted((a[0], bb[0]))
        else:
            continue
        if span is None or (lo > span[0] - tol and hi < span[1] + tol):
            out.append(w)
    return out


def _door(s, level, u, v, width=1.0, height=2.1, kinds=("IfcWall",), sill=0.0):
    walls = [e for e in contained(level) if any(e.is_a(k) for k in kinds)]
    wall, t = wall_through(s, walls, u, v)
    if wall is None:
        print("door skipped:", level, u, v, flush=True)
        return None
    try:
        return s.opening("door", wall.GlobalId, t, width, height, sill=sill)
    except Exception as ex:  # noqa: BLE001
        print("door skipped:", level, u, v, str(ex)[:100], flush=True)
        return None


def _place(s, level, asset, u, v, z=0.0, angle=0.0):
    return s.place_at(asset, level, *F(u, v), z, angle)


def _fixture(s, level, kind, u, v, rot=0.0):
    x, y = F(u, v)
    return ids(s.t("mep.place", kind=kind, level=LV(s, level), x=x, y=y, rotation=rot))


def rooms_c3(s):
    with s.milestone("M11 No homes: health, club and sports rooms (revision C3)",
                     "After the second review there are no homes. Level 1, round the pool: a sports health "
                     "centre on Cuestas (reception, consulting rooms, physiotherapy) entered from Cuestas, and "
                     "the library, a swim-school classroom and the club office on the north side, away from the "
                     "roof. Level 2, at court level: the sports hall's changing rooms (four team rooms with "
                     "lockers and showers, referees, public lockers and showers, toilets, first aid, equipment "
                     "store) on a corridor round the court, with doors onto it. Level 3: spin, dance and yoga "
                     "studios on Cuestas, community classrooms and a club room on the north side; studios in "
                     "place of the library under the roof bar. Doors on the main routes, toilets for the bar."):
        made = []
        # out: the homes' rooms, furniture, fixtures and people on levels 1 and 3; the library on level 3
        drop = []
        for lv in ("Level 1", "Level 3"):
            for e in contained(lv):
                if e.is_a("IfcSpace") and (e.Name in ("Home", "Library", "Laundry and bikes")
                                           or e.LongName in ("Home", "Library", "Laundry and bikes")):
                    drop.append(e.GlobalId)
                elif any(e.is_a(k) for k in ("IfcFurniture", "IfcBuildingElementProxy", "IfcSanitaryTerminal",
                                             "IfcElectricAppliance", "IfcFlowTerminal")) and status_of(e) == "new":
                    drop.append(e.GlobalId)
        drop += [e.GlobalId for e in spaces("Ground", "Residents' entrance")]
        delete(s, drop)
        # merge bays where a room takes two or three of the homes' widths
        for lv, spec in C3_ROOMS.items():
            front = HOME_FRONT[lv]
            for v in spec["merge_east"]:
                ws = walls_on_line(s, lv, {"Home wall 200"}, v=v, span=(front - 0.5, 60))
                delete(s, [w.GlobalId for w in ws])
                print("merged", lv, "v", v, len(ws), flush=True)
            for u in spec["merge_north"]:
                ws = walls_on_line(s, lv, {"Home wall 200"}, u=u, span=(71.0, 90))
                delete(s, [w.GlobalId for w in ws])
                print("merged", lv, "u", u, len(ws), flush=True)
        # rooms on levels 1 and 3
        for lv, spec in C3_ROOMS.items():
            front = HOME_FRONT[lv]
            for (v0, v1), name in zip(EAST_HOMES, spec["east"]):
                if name:
                    room(s, lv, (front + east_u(v0 + 2)) / 2, v0 + 2.5, name)
            north = NORTH_HOMES_L1 if lv == "Level 1" else NORTH_HOMES_L3
            for (u0, u1), name in zip(north, spec["north"]):
                if name:
                    room(s, lv, u0 + 2.5, 78, name)
        room(s, "Level 1", 8, 78, "Towel laundry")
        room(s, "Level 3", 39, 6, "Studio")
        room(s, "Ground", 51, 73, "Health centre entrance")
        # level 2: a corridor round the court and the sports changing rooms
        l2, h2 = "Level 2", 4.2
        hu0, hv0, hu1, hv1 = L2_HALL
        made += s.walls(l2, seg(10, hv0 - 2.8, hu1 + L2_CORRIDOR, hv0 - 2.8, None), height=h2, type="Partition 150",
                        closed=False, join=False)
        made += s.walls(l2, seg(hu1 + L2_CORRIDOR, hv0 - 2.8, hu1 + L2_CORRIDOR, hv1 + L2_CORRIDOR, None),
                        height=h2, type="Partition 150", closed=False, join=False)
        made += s.walls(l2, seg(hu1 + L2_CORRIDOR, hv0 - 2.8, 52, hv0 - 2.8, "end"), height=h2,
                        type="Partition 150", closed=False, join=False)          # the store's south side
        made += s.walls(l2, seg(10, 0, 10, hv0 - 2.8, "start"), height=h2, type="Partition 150", closed=False,
                        join=False)                                              # the gym's west side
        for v in L2_EAST_WALLS:
            made += s.walls(l2, seg(hu1 + L2_CORRIDOR, v, 52, v, "end"), height=h2, type="Partition 150",
                            closed=False, join=False)
        made += s.walls(l2, seg(0, hv1 + L2_CORRIDOR, hu1 + L2_CORRIDOR, hv1 + L2_CORRIDOR, "start"), height=h2,
                        type="Partition 150", closed=False, join=False)
        made += s.walls(l2, seg(hu1 + L2_CORRIDOR, hv1 + L2_CORRIDOR, 52, hv1 + L2_CORRIDOR, "end"), height=h2,
                        type="Partition 150", closed=False, join=False)
        for u in L2_NORTH_ROOMS[1:]:
            made += s.walls(l2, seg(u, hv1 + L2_CORRIDOR, u, 80, "end"), height=h2, type="Partition 150",
                            closed=False, join=False)
        made += s.walls(l2, seg(43, 71.8, 52, 71.8, "end"), height=h2, type="Partition 150", closed=False, join=False)
        names = ["Team changing room"] * 4 + ["Referees' room"]
        for (u0, u1), name in zip(zip(L2_NORTH_ROOMS, L2_NORTH_ROOMS[1:]), names):
            room(s, l2, (u0 + u1) / 2, 72, name)
        for (v0, v1), name in zip(zip((hv0 - 2.8,) + L2_EAST_WALLS, L2_EAST_WALLS + (hv1 + L2_CORRIDOR,)),
                                  ("Equipment store", "Sports first aid", "Toilets", "Lockers and showers")):
            room(s, l2, (hu1 + L2_CORRIDOR + east_u((v0 + v1) / 2)) / 2, (v0 + v1) / 2, name)
        room(s, l2, 47, 66, "Lockers and showers")
        room(s, l2, 30, hv0 - 1.4, "Corridor")
        room(s, l2, 20, 6, "Fitness gym")
        made.append(_door(s, l2, 10.0, 11.0, 1.6))                   # the gym off the corridor
        # doors: onto the court, along the routes, the day centre and service on Monteverde
        for u in (16, 24, 33):
            made.append(_door(s, l2, u, hv1, 1.6, 2.4))
        for v in (28, 44):
            made.append(_door(s, l2, hu1, v, 1.6, 2.4))
        for (u0, u1) in zip(L2_NORTH_ROOMS, L2_NORTH_ROOMS[1:]):
            made.append(_door(s, l2, (u0 + u1) / 2, hv1 + L2_CORRIDOR))
        for v0, v1 in zip((hv0 - 2.8,) + L2_EAST_WALLS, L2_EAST_WALLS + (hv1 + L2_CORRIDOR,)):
            made.append(_door(s, l2, hu1 + L2_CORRIDOR, (v0 + v1) / 2))
        g = "Ground"
        made.append(_door(s, g, 6.0, 12.0, 1.6))                     # club lobby to the changing rooms
        for v in (22.0, 42.0, 58.0):
            made.append(_door(s, g, 11.0, v, 1.2))                   # changing rooms to the pool deck
        made.append(_door(s, g, 11.0, 77.0, 1.2))                    # first aid to the pool deck
        made.append(_door(s, g, west_u(68) + 0.2, 68.0, 1.6, 2.4))  # service, bins, on Monteverde
        made.append(_door(s, g, 3.2, 89.0, 1.2, 2.2))                # the day centre's own door
        for lv, spec in C3_ROOMS.items():                            # every room onto its gallery
            front = HOME_FRONT[lv]
            for (v0, v1), name in zip(EAST_HOMES, spec["east"]):
                if name:
                    made.append(_door(s, lv, front, v0 + 2.0))
            north = NORTH_HOMES_L1 if lv == "Level 1" else NORTH_HOMES_L3
            for (u0, u1), name in zip(north, spec["north"]):
                if name:
                    made.append(_door(s, lv, u0 + 2.0, 71.8))
        made.append(_door(s, "Level 1", 8.0, 70.0))                  # towel laundry onto the gallery
        # the bar gets its own toilets, against the club core
        l4 = "Level 4"
        made += s.walls(l4, [F(BAR[0], 6.0), F(13.6, 6.0), F(13.6, 0.0)], height=3.6, type="Partition 150",
                        closed=False, join=False)
        room(s, l4, 11.8, 3.0, "Bar toilets")
        for u in (10.8, 12.6):
            made += _fixture(s, l4, "wc", u, 0.9, ANGLE)
        made += _fixture(s, l4, "basin", 12.0, 5.4, ANGLE + 180)
        made.append(_door(s, l4, 12.6, 6.0))
        # fixtures: sports changing, studio changing, health centre
        for u0, u1 in list(zip(L2_NORTH_ROOMS, L2_NORTH_ROOMS[1:]))[:4]:
            for k in range(4):
                made += _fixture(s, l2, "shower", u0 + 1.0 + 1.6 * k, 81.6)
            made += _fixture(s, l2, "wc", u1 - 1.0, 77.0, ANGLE - 90)
            made += _fixture(s, l2, "basin", u1 - 0.5, 74.5, ANGLE - 90)
            made.append(b.bench(s, l2, u0 + 0.8, 64.5, u1 - 0.8, 65.1))
            for k in range(3):
                _place(s, l2, "bookcaseClosedWide", u0 + 1.4 + 2.2 * k, 63.0, 0.0, ANGLE + 180)
        for k in range(6):
            made += _fixture(s, l2, "shower", east_u(55) - 0.8, 42.0 + 2.0 * k, ANGLE + 90)
            _place(s, l2, "bookcaseClosedWide", hu1 + L2_CORRIDOR + 0.5, 42.0 + 3.0 * k, 0.0, ANGLE - 90)
        for k in range(4):
            made += _fixture(s, l2, "wc", east_u(36) - 0.8, 33.0 + 1.6 * k, ANGLE + 90)
        _place(s, l2, "bedSingle", hu1 + L2_CORRIDOR + 2.0, 28.0, 0.0, ANGLE)
        for k in range(4):
            _place(s, l2, "steel_frame_shelves_01", east_u(18) - 0.8, 15.0 + 2.2 * k, 0.0, ANGLE + 90)
        v0, v1 = EAST_HOMES[6]
        for k in range(4):
            made += _fixture(s, "Level 3", "shower", east_u(v1) - 0.8, v0 + 1.0 + 1.6 * k, ANGLE + 90)
        for v0, v1 in EAST_HOMES[3:6]:
            made += _fixture(s, "Level 1", "basin", HOME_FRONT["Level 1"] + 0.5, v0 + 1.0, ANGLE - 90)
        # furniture and people
        f1, f3 = HOME_FRONT["Level 1"], HOME_FRONT["Level 3"]
        for v0, v1 in EAST_HOMES[3:6]:                                # consulting rooms
            _place(s, "Level 1", "desk", f1 + 2.5, (v0 + v1) / 2 - 1.5, 0.0, ANGLE + 90)
            _place(s, "Level 1", "chairDesk", f1 + 3.4, (v0 + v1) / 2 - 1.5, 0.0, ANGLE + 90)
            _place(s, "Level 1", "bedSingle", east_u(v0) - 2.0, (v0 + v1) / 2 + 1.0, 0.0, ANGLE)
        for k in range(4):                                            # physiotherapy
            _place(s, "Level 1", "bedSingle", f1 + 2.5 + 2.4 * (k % 2), 22 + 7 * (k // 2), 0.0, ANGLE)
        _place(s, "Level 1", "desk", f1 + 3.0, 67.0, 0.0, ANGLE - 90)
        _place(s, "Level 1", "loungeDesignSofa", east_u(67) - 1.5, 66.0, 0.0, ANGLE + 90)
        _place(s, "Level 1", "table", f1 + 3.5, 16.0, 0.0, ANGLE)
        for k in range(5):                                            # library
            _place(s, "Level 1", "bookcaseOpen", 16.8 + 2.2 * k, 82.4, 0.0, ANGLE + 180)
        for u in (18.5, 23.5):
            for v in (75.5, 78.5):
                _place(s, "Level 1", "table", u, v, 0.0, ANGLE)
        for u in (31.0, 34.0):                                        # classroom
            for v in (74.5, 77.0, 79.5):
                _place(s, "Level 1", "desk", u, v, 0.0, ANGLE)
        _place(s, "Level 1", "desk", 39.5, 76.0, 0.0, ANGLE)
        _place(s, "Level 1", "computerScreen", 39.5, 76.0, 0.73, ANGLE)
        for u in (3.0, 5.0, 7.0, 9.0):
            _place(s, "Level 1", "washer", u, 82.3, 0.0, ANGLE + 180)
        for v0, v1 in ((12, 29), (29, 46), (46, 63)):                 # studios
            for k in range(6):
                _place(s, "Level 3", "rugRectangle", f3 + 2.0 + 2.6 * (k % 2), v0 + 2.0 + 2.6 * (k // 2), 0.0, ANGLE)
        for u0, u1 in ((3, 19), (19, 27)):                            # classrooms
            for k in range(int((u1 - u0) // 3)):
                _place(s, "Level 3", "desk", u0 + 1.5 + 3 * k, 76.0, 0.0, ANGLE)
                _place(s, "Level 3", "desk", u0 + 1.5 + 3 * k, 79.0, 0.0, ANGLE)
        for u in (30.0, 36.0):
            _place(s, "Level 3", "loungeSofaCorner", u, 79.0, 0.0, ANGLE + 180)
            _place(s, "Level 3", "tableCoffee", u, 76.5, 0.0, ANGLE)
        for k in range(4):
            _place(s, "Level 3", "rugRound", 30 + 4 * k, 6.0, 0.0)
        crowd(s, "Level 1", (f1 + 1, 14, 52, 70), 10)
        crowd(s, "Level 1", (17, 73, 42, 82), 8, seated=True)
        crowd(s, "Level 2", (hu1 + 2.5, 14, 52, 60), 8)
        crowd(s, "Level 2", (3, 64, 42, 82), 10)
        crowd(s, "Level 3", (f3 + 1, 13, 52, 62), 12)
        crowd(s, "Level 3", (4, 73, 40, 82), 10, seated=True)
        s.status([m for m in made if m], "new")


def recrop(s):
    for level, _ in b.PLANS + [("Basin", "")]:
        s.crop_world(f"{level} Floor Plan", b._box(-4, -5, 59, 99), margin=3)
    for sec, (a0, a1, _d, (z0, z1)) in b.SECTIONS.items():
        s.crop_world(sec, [F(*a0) + [z0], F(*a1) + [z1]], margin=4)
    for ele, (a0, a1, _d) in b.ELEVATIONS.items():
        s.crop_world(ele, [F(*a0) + [-3], F(*a1) + [b.TOP + 2]], margin=4)
    dname, a0, a1, _d = b.DETAIL
    s.crop_world(dname, [F(*a0) + [-2.6], F(*a1) + [b.TOP + 0.8]], margin=4)
    v0, v1 = EAST_HOMES[2]
    vb = (v0 + v1) / 2
    if "Balcony section" in s.drawings():
        s.crop_world("Balcony section", [F(40, vb) + [-1.5], F(east_u(vb) + 2.5, vb) + [b.TOP + 0.6]], margin=4)


def documents3(s):
    with s.milestone("M12 Drawings and sheets for revision C3",
                     "Every drawing re-cropped, revision C3 on every title block."):
        recrop(s)
        for sheet in s.t("sheets.list")["sheets"]:
            s.title_block(sheet["number"], revision="C3", date="December 2026", issued="Concept design, revision C3")


STAGES.update({"rooms_c3": rooms_c3, "documents3": documents3})
