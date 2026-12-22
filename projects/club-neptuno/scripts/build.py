"""Club Neptuno, "Open water": the NicBim model, milestone by milestone.

    tools/nbkit/run projects/club-neptuno/scripts/build.py STAGE [STAGE...]

Stages: setup, existing, program, options, facade, life, documents. Each stage is one NicBim version; the
options stage makes the two facades that were not chosen as NicBim design options.

Geometry: the real lot from OpenStreetMap (site/site.json), in local metres around the anchor (UTM 21S,
x east, y north). The building is designed in its own grid: u along Piedras (22.97 deg), v towards the
port. F(u, v) maps grid metres to local metres.
"""
from __future__ import annotations

import json
import math
import pathlib
import random
import sys

from shapely.geometry import LineString, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

try:
    from nbkit import Studio
except ImportError:  # the tools environment (outputs.py finish/booklet) reads the geometry only
    Studio = None

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parent
SITE = PROJECT / "site"
IDENT = json.loads((PROJECT / "identity.json").read_text())
site = json.loads((SITE / "site.json").read_text())

ORIGIN = (-5.22, -56.35)
ANGLE = 22.97
CA, SA = math.cos(math.radians(ANGLE)), math.sin(math.radians(ANGLE))


def F(u, v):
    return [round(ORIGIN[0] + u * CA - v * SA, 3), round(ORIGIN[1] + u * SA + v * CA, 3)]


def G(x, y):
    dx, dy = x - ORIGIN[0], y - ORIGIN[1]
    return dx * CA + dy * SA, -dx * SA + dy * CA


def FR(u0, v0, u1, v1):
    return [F(u0, v0), F(u1, v0), F(u1, v1), F(u0, v1)]


def FP(points):
    return [F(u, v) for u, v in points]


LOT = [a for a in site["areas"] if a["name"] == "Club Neptuno"][0]["outline"]
LOT_G = Polygon([G(x, y) for x, y in LOT]).buffer(0)
MAIN_G = LOT_G.intersection(box(-5, -5, 60, 83.0))           # the five-storey club, straight on the north side
ANNEX_G = LOT_G.intersection(box(-5, 83.0, 15.8, 100))       # the two-storey annex on the north-west corner
LEVELS = [("Basin", -2.2), ("Ground", 0.0), ("Level 1", 4.8), ("Level 2", 9.0), ("Level 3", 13.2),
          ("Level 4", 16.8), ("Roof", 20.4)]
H = {"Ground": 4.8, "Level 1": 4.2, "Level 2": 4.2, "Level 3": 3.6, "Level 4": 3.6}
POOL = (15.0, 17.0, 36.0, 67.0)          # 21 m x 50 m, eight lanes
LEARNER = (22.0, 73.5, 34.0, 81.5)       # 12 m x 8 m
HALL_VOID = (13.0, 14.0, 44.0, 70.0)     # the pool hall: ground floor and level 1
SPORTS = (9.0, 16.0, 45.0, 60.0)         # the sports hall: levels 2 and 3
HOMES_EAST = 41.0                        # level 4 homes east of this line, along Cuestas
HOMES_NORTH = 64.0                       # and north of this line
NORTH_HOMES = (0, 7, 14, 21, 28, 35)     # the west ends of the six homes along the north side
rnd = random.Random(1945)


def ring_world(poly_g, inset=0.2):
    p = orient(poly_g.buffer(-inset, join_style=2).simplify(0.05), 1.0)  # counter-clockwise: outward is right   # no near-straight corners: wall joins run away there
    return [F(u, v) for u, v in list(p.exterior.coords)[:-1]]


INNER_G = MAIN_G.buffer(-0.2, join_style=2)   # the centreline of the outer walls


def seg(u0, v0, u1, v1, ext="both"):
    """A wall line in the grid; the ends named in `ext` ("start", "end", "both") run on to the outer wall."""
    du, dv = u1 - u0, v1 - v0
    n = math.hypot(du, dv)
    du, dv = du / n, dv / n
    a = (u0 - du * 200, v0 - dv * 200) if ext in ("start", "both") else (u0, v0)
    b = (u1 + du * 200, v1 + dv * 200) if ext in ("end", "both") else (u1, v1)
    piece = LineString([a, b]).intersection(INNER_G)
    parts = list(getattr(piece, "geoms", [piece]))
    mid = LineString([(u0, v0), (u1, v1)]).interpolate(0.5, normalized=True)
    part = min(parts, key=lambda g: g.distance(mid))
    (pu0, pv0), (pu1, pv1) = part.coords[0], part.coords[-1]
    return [F(pu0, pv0), F(pu1, pv1)]


def east_u(v):
    """The grid u of the outside face of the Cuestas wall at v."""
    piece = LineString([(30, v), (80, v)]).intersection(MAIN_G)
    return max(c[0] for g in getattr(piece, "geoms", [piece]) for c in g.coords)


def west_u(v):
    """The grid u of the outside face of the Monteverde wall at v."""
    piece = LineString([(-20, v), (20, v)]).intersection(MAIN_G)
    return min(c[0] for g in getattr(piece, "geoms", [piece]) for c in g.coords)


def bench(s, level, u0, v0, u1, v1, top=0.45):
    """A built-in oak bench (type Bench 450) with its seat at `top` above the level."""
    return s.slab(level, FR(u0, v0, u1, v1), type="Bench 450", offset=round(top, 3))


def side_of(a, b):
    """Which street a wall segment faces (grid coordinates of its ends)."""
    (ua, va), (ub, vb) = G(*a), G(*b)
    um, vm = (ua + ub) / 2, (va + vb) / 2
    if vm < 2.5 and abs(vb - va) < abs(ub - ua):
        return "Piedras"
    if um > 45:
        return "Cuestas"
    if um < 6:
        return "Monteverde"
    return "North"


# ---------------------------------------------------------------- stages

def setup(s: Studio):
    with s.milestone("M0 Site, identity and levels",
                     "Georeferenced on the real block (UTM 21S), terrain from Copernicus heights, Ciudad Vieja "
                     "from OpenStreetMap: buildings, streets, sidewalks, the port and the bay, trees, parked cars "
                     "and people. The Pool identity: Archivo fonts, Pool print pens, surfaces, materials, types."):
        s.info(number="NEP-01", name="Club Neptuno", client="Spiculo",
               address="Juan Lindolfo Cuestas and Piedras, Ciudad Vieja, Montevideo")
        s.levels(LEVELS)
        s.identity(IDENT)
        s.settings(sheet_paper="A1", scales=[1000, 500, 200, 100, 50, 20])
        ter = json.loads((SITE / "context" / "terrain.json").read_text())
        s.georeference(site, ter["zero"])
        t = s.terrain("Ground", ter["points"], name="Ciudad Vieja ground")
        s.surface([t], "Ground")
        s.t("elements.set_layer", elements=[t], layer="C-CONTEXT") if False else None
        s.context(SITE / "context", level="Ground")
        place = json.loads((SITE / "context" / "placements.json").read_text())
        for x, y, z in place["trees"]:
            s.place_at(rnd.choice(["plane_tree_1", "plane_tree_2", "plane_tree_3", "ash_1", "ash_3"]), "Ground",
                       x, y, z, rnd.uniform(0, 360))
        cars = ["sedan", "suv", "taxi", "hatchback_sports", "van", "suv_luxury", "sedan", "taxi"]
        for x, y, z, a in place["cars"]:
            s.place_at(rnd.choice(cars), "Ground", x, y, z, a - 90)


def existing(s: Studio):
    with s.milestone("M1 The club as it stands (existing)",
                     "The 1945 club on its real lot: five floors of 400 mm masonry on the block, the pool hall "
                     "over two floors with its frame, the 50 m pool tank, slabs and the two-storey annex. "
                     "Status: existing."):
        made = []
        main = ring_world(MAIN_G)
        annex = ring_world(ANNEX_G)
        for level, h in H.items():
            ws = s.walls(level, main, height=h, type="Existing wall 400")
            for guid, (a, b) in zip(ws, zip(main, main[1:] + main[:1])):
                s.t("elements.rename", elements=[guid], name=f"{side_of(a, b)} wall {level}")
            made += ws
            if level in ("Ground", "Level 1"):
                made += s.walls(level, annex, height=h, type="Existing wall 400")
        made += s.walls("Basin", main, height=2.2, type="Existing wall 400")   # the plinth: the street falls north
        made += s.walls("Basin", annex, height=2.2, type="Existing wall 400")
        ground = s.slab("Ground", FP(MAIN_G.exterior.coords[:-1]), type="Slab 300")
        s.t("create.slab_opening", slab=ground, points=FR(*POOL))
        s.t("create.slab_opening", slab=ground, points=FR(*LEARNER))
        l1 = s.slab("Level 1", FP(MAIN_G.exterior.coords[:-1]), type="Slab 300")
        s.t("create.slab_opening", slab=l1, points=FR(*HALL_VOID))
        l3 = s.slab("Level 3", FP(MAIN_G.exterior.coords[:-1]), type="Slab 300")
        s.t("create.slab_opening", slab=l3, points=FR(*SPORTS))
        slabs = [ground, l1, l3, s.slab("Level 2", FP(MAIN_G.exterior.coords[:-1]), type="Slab 300"),
                 s.slab("Level 4", FP(MAIN_G.exterior.coords[:-1]), type="Slab 300"),
                 s.slab("Roof", FP(MAIN_G.exterior.coords[:-1]), type="Slab 300"),
                 s.slab("Ground", FP(ANNEX_G.exterior.coords[:-1]), type="Slab 300"),
                 s.slab("Level 1", FP(ANNEX_G.exterior.coords[:-1]), type="Slab 300"),
                 s.slab("Level 2", FP(ANNEX_G.exterior.coords[:-1]), type="Slab 300")]
        frame = []
        for v in [14 + 7 * i for i in range(9)]:
            for u in (HALL_VOID[0], HALL_VOID[2]):
                frame.append(s.column("Ground", F(u, v), 9.0))
            frame.append(s.beam("Level 1", F(HALL_VOID[0], v), F(HALL_VOID[2], v), top=4.2))
        for v in [16 + 7.3 * i for i in range(7)]:
            for u in (SPORTS[0], SPORTS[2]):
                frame.append(s.column("Level 2", F(u, v), 7.8))
            frame.append(s.beam("Level 3", F(SPORTS[0], v), F(SPORTS[2], v), top=3.6))
        tank = s.walls("Basin", FR(*POOL), height=2.2, type="Pool tank 300")
        tank += s.walls("Basin", FR(*LEARNER), height=2.2, type="Pool tank 300")
        floor = [s.slab("Basin", FR(*POOL), type="Pool floor 200"), s.slab("Basin", FR(*LEARNER), type="Pool floor 200",
                                                                           offset=1.2)]
        # the 1945 windows: small, 4 m apart, on every street wall
        windows = []
        for level in ("Level 1", "Level 2", "Level 3", "Level 4"):
            for side in ("Piedras", "Cuestas", "Monteverde"):
                for guid in s.find(kind="wall", level=level, name=f"{side} wall {level}"):
                    length = s.t("elements.get", elements=[guid])["items"][0]["dimensions"]["values"]["Length"]
                    for i in range(int((length - 2) // 4)):
                        windows.append(s.opening("window", guid, 3.0 + 4 * i, 1.4, 1.5, sill=1.0))
        s.status(made + slabs + frame + tank + floor + windows, "existing")
        s.surface(windows, "Clear glass")


def program(s: Studio):
    with s.milestone("M2 Open water: the program",
                     "The pool reopens: water in the 50 m pool and a learner pool, lobby and cafe on Piedras, "
                     "changing rooms on Monteverde, two stair cores with lifts, gyms and a gallery round the "
                     "pool, a sports hall over it, studios and a library, fifteen homes on level 4 round a "
                     "public roof garden, and a day centre in the annex. New work: status new."):
        made = []
        made.append(s.slab("Ground", FR(*POOL), type="Water 100", offset=-0.25))
        made.append(s.slab("Ground", FR(*LEARNER), type="Water 100", offset=-0.25))
        # lane lines on the pool floor
        for k in range(1, 8):
            u = POOL[0] + 0.5 + 2.5 * k
            made.append(s.slab("Basin", FR(u - 0.1, POOL[1] + 2, u + 0.1, POOL[3] - 2), type="Court 50", offset=0.25))
        # ground floor: cafe and lobby on Piedras, changing rooms on Monteverde, the hall, the learner pool
        g = "Ground"
        made += s.walls(g, seg(0, 12, 11, 12, "start"), height=3.4, type="Partition 150", closed=False, join=False)
        made += s.walls(g, seg(11, 12, 44, 12, "end"), height=3.4, type="Glass wall 60", closed=False, join=False)
        made += s.walls(g, seg(24, 0, 24, 12, "start"), height=3.4, type="Glass wall 60", closed=False, join=False)
        made += s.walls(g, [F(11, 12), F(11, 72)], height=3.4, type="Blue partition 150", closed=False, join=False)
        for v in (32, 52):
            made += s.walls(g, seg(0, v, 11, v, "start"), height=3.4, type="Partition 150", closed=False, join=False)
        made += s.walls(g, seg(0, 72, 44, 72, "start"), height=3.4, type="Glass wall 60", closed=False, join=False)
        made += s.walls(g, seg(44, 72, 50, 72, "end"), height=3.4, type="Partition 150", closed=False, join=False)
        made += s.walls(g, seg(44, 72, 44, 80, "end"), height=3.4, type="Partition 150", closed=False, join=False)
        # stair cores, Ground to Level 4
        for start, end, turn in (((3.0, 2.5), (3.0, 9.5), "right"), ((48.0, 74.5), (48.0, 81.5), "left")):
            r = s.t("create.stair", level=g, start=F(*start), end=F(*end), width=1.5, shape="U", turn=turn, storeys=4)
            made += r["guids"]
        for u, v in ((7.5, 3.0), (43.0, 76.0)):
            made += s.walls(g, FR(u, v, u + 2.4, v + 2.4), height=20.4, type="Partition 150")
        # bleachers on the west side of the pool hall
        for k in range(4):
            made.append(s.slab(g, FR(11.4 + 0.9 * k, 20, 12.3 + 0.9 * k, 64), type="Step 400", offset=0.45 * (k + 1)))
        # level 1: gallery round the void, gyms
        rail = FP([(HALL_VOID[0], HALL_VOID[1]), (HALL_VOID[2], HALL_VOID[1]), (HALL_VOID[2], HALL_VOID[3]),
                   (HALL_VOID[0], HALL_VOID[3]), (HALL_VOID[0], HALL_VOID[1])])
        made += s.t("create.railing", level="Level 1", points=rail, height=1.1)["guids"]
        made.append(s.slab("Level 1", FR(0.4, 0.4, 44, 12), type="Gym 40", offset=0.04))
        made += s.walls("Level 1", [F(0.2, 12), F(13, 12)], height=3.2, type="Glass wall 60", closed=False, join=False)
        # level 2 and 3: the sports hall, its glass walls, the gallery and the studios
        made.append(s.slab("Level 2", FR(SPORTS[0] + 1, SPORTS[1] + 1, SPORTS[2] - 1, SPORTS[3] - 1),
                           type="Court 50", offset=0.05))
        made += s.walls("Level 2", FR(SPORTS[0] - 0.4, SPORTS[1] - 0.4, SPORTS[2] + 0.4, SPORTS[3] + 0.4), height=4.2,
                        type="Glass wall 60")
        rail3 = FP([(SPORTS[0], SPORTS[1]), (SPORTS[2], SPORTS[1]), (SPORTS[2], SPORTS[3]), (SPORTS[0], SPORTS[3]),
                    (SPORTS[0], SPORTS[1])])
        made += s.t("create.railing", level="Level 3", points=rail3, height=1.1)["guids"]
        for v in (5, 9):
            pass
        made += s.walls("Level 3", seg(0, 12, 50, 12), height=3.6, type="Partition 150", closed=False, join=False)
        for u in (14, 28):
            made += s.walls("Level 3", seg(u, 0, u, 12, "start"), height=3.6, type="Glass wall 60", closed=False, join=False)
        # level 4: fifteen homes round the roof garden
        l4 = "Level 4"
        made += s.walls(l4, seg(HOMES_EAST, 0, HOMES_EAST, 84, "both"), height=3.6, type="Partition 150",
                        closed=False, join=False)
        made += s.walls(l4, seg(0, HOMES_NORTH, HOMES_EAST, HOMES_NORTH, "start"), height=3.6, type="Partition 150",
                        closed=False, join=False)
        made += s.walls(l4, seg(HOMES_EAST, HOMES_NORTH, 50, HOMES_NORTH, "end"), height=3.6, type="Partition 150",
                        closed=False, join=False)
        for v in [8 * i for i in range(1, 8)]:
            made += s.walls(l4, seg(HOMES_EAST, v, 50, v, "end"), height=3.6, type="Partition 150", closed=False, join=False)
        made += s.walls(l4, seg(HOMES_EAST, 72.5, 50, 72.5, "end"), height=3.6, type="Partition 150", closed=False, join=False)
        for u in NORTH_HOMES[1:]:
            made += s.walls(l4, seg(u, HOMES_NORTH, u, 80, "end"), height=3.6, type="Partition 150", closed=False, join=False)
        # rooms
        rooms = [("Ground", (25, 40), "Pool hall"), ("Ground", (16, 6), "Café"), ("Ground", (34, 6), "Lobby"),
                 ("Ground", (5, 22), "Changing rooms"), ("Ground", (5, 42), "Changing rooms"),
                 ("Ground", (5, 62), "Changing rooms"), ("Ground", (28, 78), "Learner pool"),
                 ("Ground", (49, 80), "First aid"), ("Ground", (9, 90), "Day centre"),
                 ("Level 2", (27, 38), "Sports hall"), ("Level 3", (7, 6), "Studio"), ("Level 3", (21, 6), "Studio"),
                 ("Level 3", (39, 6), "Library")]
        rooms += [("Level 4", (48, v + 4), "Home") for v in range(0, 64, 8)]
        rooms += [("Level 4", (u + 3.5, 74), "Home") for u in NORTH_HOMES] + [("Level 4", (46, 68), "Home"), ("Level 4", (50, 73.5), "Stair")]
        for level, at, name in rooms:
            try:
                s.room(level, F(*at), name)
            except Exception as ex:  # noqa: BLE001
                print("room skipped:", level, name, str(ex)[:100])
        s.status(made, "new")


def _street_walls(levels, sides):
    return [(lv, sd) for lv in levels for sd in sides]


def _ground_glass(s: Studio):
    """The ground floor opens to Piedras and Cuestas: the old walls go, glass comes in."""
    made = []
    for side in ("Piedras", "Cuestas"):
        for level in ("Ground", "Level 1") if side == "Cuestas" else ("Ground",):
            for guid in s.find(kind="wall", level=level, name=f"{side} wall {level}"):
                item = s.t("elements.get", elements=[guid])["items"][0]
                s.status([guid], "demolish")
    main = ring_world(MAIN_G)
    for a, b in zip(main, main[1:] + main[:1]):
        side = side_of(a, b)
        if side == "Piedras":
            made.append(s.curtain("Ground", a, b, 4.8, spacing=1.6))
        elif side == "Cuestas":
            made.append(s.curtain("Ground", a, b, 4.8, spacing=1.6))
            made.append(s.curtain("Level 1", a, b, 4.2, spacing=1.6))
    s.surface(made, "Clear glass")
    return made


def _street_segments():
    main = ring_world(MAIN_G, inset=0.0)
    return [(a, b, side_of(a, b)) for a, b in zip(main, main[1:] + main[:1]) if side_of(a, b) != "North"]


def facade_fins(s: Studio):
    made = _ground_glass(s)
    for a, b, side in _street_segments():
        L = math.dist(a, b)
        n = int(L // 1.6)
        dx, dy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, ny = dy, -dx  # outward (the ring runs counter-clockwise)
        top = 15.6 if side == "Cuestas" else 13.2   # to the roof over the homes, to the garden parapet elsewhere
        for i in range(1, n):
            px, py = a[0] + dx * 1.6 * i, a[1] + dy * 1.6 * i
            made.append(s.wall("Level 1", [px, py], [px + nx * 0.9, py + ny * 0.9], height=top, type="Fin 150",
                               join=False))
    # the yellow canopy along Piedras and round the corner
    made.append(s.slab("Ground", FP([(-1, -3.2), (51, -3.2), (54.5, 0), (55.5, 20), (52, 20), (51, 3.2), (-1, 0.2)]),
                       type="Canopy 250", offset=4.2))
    return made


def facade_glass(s: Studio):
    made = _ground_glass(s)
    for a, b, side in _street_segments():
        for level in ("Level 2", "Level 3", "Level 4"):
            made.append(s.curtain(level, a, b, H[level], spacing=1.6))
    s.surface(made, "Clear glass")
    return made


def facade_screen(s: Studio):
    made = _ground_glass(s)
    for a, b, side in _street_segments():
        L = math.dist(a, b)
        dx, dy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, ny = dy, -dx
        a2 = [a[0] + nx * 0.6, a[1] + ny * 0.6]
        b2 = [b[0] + nx * 0.6, b[1] + ny * 0.6]
        for level in ("Level 1", "Level 2", "Level 3"):
            cw = s.curtain(level, a2, b2, H[level], spacing=0.8, panel_thickness=0.06)
            s.t("curtain.pattern", wall=cw, pattern="checker", options={"thickness": 0.06})
            made.append(cw)
    return made


OPTIONS = {"glass": "Facade A - glass skin", "screen": "Facade C - tile screen"}


def options(s: Studio):
    for key, name in OPTIONS.items():
        with s.option(name):
            with s.milestone(f"M3 {name}", f"{name}, tried against the fins (docs/options.md)."):
                made = facade_glass(s) if key == "glass" else facade_screen(s)
                s.status(made, "new")


def facade(s: Studio):
    with s.milestone("M3 Facade B: ceramic fins on a glass base (chosen)",
                     "Piedras and Cuestas open at street level: the 1945 walls go (status demolish) and glass "
                     "comes in, two floors high on Cuestas, so the street sees the pool. White ceramic fins every "
                     "1.6 m shade the upper floors and keep the swimmers' privacy; the 1945 windows become "
                     "2.4 m ribbon windows. A yellow canopy along Piedras and round the corner."):
        made = facade_fins(s)
        names = {f"{side} wall {lv}" for side in ("Piedras", "Cuestas", "Monteverde") for lv in ("Level 2", "Level 3", "Level 4")}
        from kimbim import app_bridge as B
        wins = []
        for w in B._model.by_type("IfcWindow"):
            for fill in w.FillsVoids or ():
                for void in fill.RelatingOpeningElement.VoidsElements or ():
                    if (void.RelatingBuildingElement.Name or "") in names:
                        wins.append(w.GlobalId)
        s.t("elements.set_dimensions", elements=wins, width=2.6, height=2.1, sill=0.9)
        s.status(wins, "new")
        for wall in [g for n in names for g in s.find(kind="wall", name=n)]:
            for side in ("Reference side", "Opposite side"):
                s.surface([wall], "Tile white", side=side)
        s.status(made, "new")


def life(s: Studio):
    with s.milestone("M4 The roof garden, the homes and life in the building",
                     "Level 4 opens to the sky on the port side: the old roof over the garden goes, the garden "
                     "gets decks, planting, a splash pool, a yellow pergola, jacarandas and benches. Homes "
                     "furnished, cafe, lobby, changing rooms, gyms, studios and library fitted out; swimmers, "
                     "players and neighbours in every space; benches, trees and parasols on the street."):
        l4, made = "Level 4", []
        garden = Polygon([G(*p) for p in ring_world(MAIN_G, 0.4)]).difference(
            box(HOMES_EAST, -5, 60, 90)).difference(box(-5, HOMES_NORTH, 60, 90)).simplify(0.1)
        # the roof over the garden goes; the homes keep theirs
        roof = s.find(kind="slab", level="Roof")
        s.status(roof, "demolish")
        made.append(s.slab("Roof", FP(MAIN_G.intersection(box(HOMES_EAST, -5, 60, 90)).union(
            MAIN_G.intersection(box(-5, HOMES_NORTH, 60, 90))).buffer(0).exterior.coords[:-1]), type="Slab 300"))
        for side in ("Piedras", "Monteverde"):
            for guid in s.find(kind="wall", level=l4, name=f"{side} wall {l4}"):
                s.status([guid], "demolish")
        g_ring = [F(*p) for p in list(garden.exterior.coords)[:-1]]
        made += s.walls(l4, g_ring, height=1.15, type="Parapet 200", join=False)
        made.append(s.slab(l4, FP(garden.buffer(-0.3).exterior.coords[:-1]), type="Deck 80", offset=0.08))
        # planters with jacarandas, the splash pool, the pergola
        for u0, v0, u1, v1 in ((2, 2, 8, 30), (2, 38, 8, 62), (14, 2, 36, 6), (16, 54, 36, 60)):
            made.append(s.slab(l4, FR(u0, v0, u1, v1), type="Planting 600", offset=0.6))
            for k in range(int((max(u1 - u0, v1 - v0)) // 9) + 1):
                u = u0 + (u1 - u0) / 2 if u1 - u0 < 8 else u0 + 3 + 9 * k
                v = v0 + 3 + 9 * k if v1 - v0 >= 8 else v0 + (v1 - v0) / 2
                if u <= u1 and v <= v1:
                    s.place_at(rnd.choice(["jacaranda_1", "jacaranda_2", "ash_2"]), l4, *F(u, v), 0.6, rnd.uniform(0, 360))
        made.append(s.slab(l4, FR(14, 20, 30, 30), type="Water 100", offset=0.25))
        made += s.walls(l4, FR(14, 20, 30, 30), height=0.35, type="Pool tank 300")
        pergola = []
        for v in (36, 39, 42, 45, 48):
            for u in (13, 33):
                pergola.append(s.column(l4, F(u, v), 3.2))
            pergola.append(s.beam(l4, F(12, v), F(34, v), top=3.3))
        s.material(pergola, "Yellow steel")
        made += pergola
        for u, v in ((16, 40), (22, 44), (28, 40)):
            s.place_at("outdoor_table_chair_set_01", l4, *F(u, v), 0.08, rnd.uniform(0, 90))
        for v0, v1 in ((9, 15), (18, 26)):               # oak benches along the planters
            made.append(bench(s, l4, 8.3, v0, 8.9, v1, 0.53))
        made.append(bench(s, l4, 16, 31.6, 30, 32.2, 0.53))
        for u, v in ((20, 14), (26, 12)):
            s.place_at("detail_parasol_a", l4, *F(u, v), 0.08)
        # homes: living to Cuestas, bedroom to the garden, a balcony each
        for i in range(8):
            v = 8 * i
            e0, e1 = east_u(v + 0.8), east_u(v + 7.2)
            made.append(s.slab(l4, FP([(e0, v + 0.8), (e0 + 1.8, v + 0.8), (e1 + 1.8, v + 7.2), (e1, v + 7.2)]),
                               type="Slab 300"))
            s.place_at("loungeSofa", l4, *F(51, v + 4), 0.0, ANGLE + 90)
            s.place_at("tableRound", l4, *F(48.5, v + 2.5), 0.0)
            s.place_at("kitchenBar", l4, *F(46, v + 6), 0.0, ANGLE)
            s.place_at("bedDouble", l4, *F(43.5, v + 3.5), 0.0, ANGLE - 90)
            s.place_at("kitchenStove", l4, *F(45.2, v + 7.4), 0.0, ANGLE + 180)
            s.place_at("kitchenFridgeLarge", l4, *F(46.4, v + 7.4), 0.0, ANGLE + 180)
        for u in NORTH_HOMES:
            s.place_at("loungeSofa", l4, *F(u + 3.5, 68), 0.0, ANGLE + 180)
            s.place_at("tableRound", l4, *F(u + 3.5, 72), 0.0)
            s.place_at("kitchenBar", l4, *F(u + 3.5, 76), 0.0, ANGLE)
            s.place_at("bedDouble", l4, *F(u + 3.5, 80.5), 0.0, ANGLE)
        # ground floor: cafe, lobby, changing rooms, pool deck
        g = "Ground"
        for u in (10, 14, 18, 22):
            for v in (4, 8):
                s.place_at("outdoor_table_chair_set_01", g, *F(u, v), 0.0, rnd.uniform(0, 90))
        s.place_at("desk", g, *F(33, 9), 0.0, ANGLE)
        s.place_at("loungeDesignSofa", g, *F(38, 4), 0.0, ANGLE)
        for u, v in ((42, 2), (26, 2), (26, 10.5)):
            s.place_at("potted_plant", g, *F(u, v), 0.0)
        for u in (2.5, 5.0, 7.5):
            s.place_at("stoolBar", g, *F(u + 9, 10.6), 0.0, ANGLE)
        s.place_at("cash_register", g, *F(20, 10.8), 0.0, ANGLE + 180)
        for v in range(14, 70, 3):  # showers along the changing rooms' glass, lockers on the wall
            s.place_at("shower", g, *F(10.2, v), 0.0, ANGLE + 90)
            s.place_at("shelf_boxes", g, *F(west_u(v + 1) + 1.3, v + 1), 0.0, ANGLE - 90)
        for v0 in (14.5, 34.5, 54.5):                   # a bench down each changing room
            made.append(bench(s, g, 4.5, v0, 5.1, v0 + 15))
        for k in range(5):
            s.place_at("bookcaseClosedWide", g, *F(9.5, 16 + 3 * k), 0.0, ANGLE - 90)
        # day centre in the annex
        for u, v in ((6, 88), (10, 88), (6, 93), (10, 93)):
            s.place_at("bedSingle", g, *F(u, v), 0.0, ANGLE)
        s.place_at("table", g, *F(13, 90), 0.0, ANGLE + 90)
        # level 1 gyms, level 3 studios and library
        for u in range(3, 42, 5):
            s.place_at("rugRectangle", "Level 1", *F(u, 6), 0.04, ANGLE)
        for u in range(30, 49, 4):
            s.place_at("wooden_bookshelf_worn", "Level 3", *F(u, 1.2), 0.0, ANGLE)
            s.place_at("table", "Level 3", *F(u, 7), 0.0, ANGLE)
        for u in range(2, 26, 4):
            s.place_at("rugRound", "Level 3", *F(u, 6), 0.0)
        # people: swimmers on the deck, spectators, players, readers, residents, street life
        ppl = [k for k, v in s.catalogue.items() if v["kind"] == "person" and "sitting" not in k]
        sitting = [k for k in s.catalogue if k.endswith("_sitting")]
        def crowd(level, zone, n, z=0.0, seated=False):
            u0, v0, u1, v1 = zone
            for _ in range(n):
                s.place_at(rnd.choice(sitting if seated else ppl), level, *F(rnd.uniform(u0, u1), rnd.uniform(v0, v1)),
                           z, rnd.uniform(0, 360))
        crowd(g, (13.5, 13, 14.6, 68), 10)
        crowd(g, (37, 14, 43, 68), 12)
        crowd(g, (12.2, 22, 14.0, 62), 10, z=1.8, seated=True)
        crowd(g, (26, 1.5, 43, 11), 10)
        crowd(g, (9, 1.5, 23, 11), 10, seated=True)
        crowd("Level 1", (44.5, 16, 50, 68), 8)
        crowd("Level 2", (12, 20, 42, 56), 12, z=0.05)
        crowd("Level 3", (29, 2, 49, 11), 6, seated=True)
        crowd(l4, (3, 32, 12, 50), 8, z=0.08)
        crowd(l4, (14, 32, 34, 50), 8, z=0.08, seated=True)
        crowd(l4, (15, 21, 29, 29), 5, z=0.0)
        crowd(l4, (44, 2, 53, 60), 8)
        place = json.loads((SITE / "context" / "placements.json").read_text())
        for x, y, z, a in place["people"]:
            s.place_at(rnd.choice(ppl), g, x, y, z, a)
        for v in (8, 30, 52, 74):
            p = F(east_u(v) + 3.0, v)
            s.place_at("street_lamp_02", g, *p, s.ground(*p) + 0.16, ANGLE + 90)
        # the street: benches and trees along Cuestas, under the canopy on Piedras
        for v in (10, 22, 34, 46, 58, 70):
            p = F(east_u(v) + 2.2, v)
            s.place_at("jacaranda_1" if v % 24 == 10 else "jacaranda_2", g, *p, s.ground(*p) + 0.16, rnd.uniform(0, 360))
            q = F(east_u(v + 5) + 1.0, v + 5)
            e = east_u(v + 5) + 0.8
            made.append(bench(s, g, e, v + 3, e + 0.5, v + 7, s.ground(*q) + 0.16 + 0.45))
        for u in (4, 16, 28, 40):                      # under the canopy: long benches against the glass
            made.append(bench(s, g, u, -1.3, u + 7, -0.75, s.ground(*F(u + 3.5, -1)) + 0.16 + 0.45))
        s.status(made, "new")


# ---------------------------------------------------------------- documents

VEHICLES = {"sedan", "suv", "taxi", "hatchback_sports", "van", "suv_luxury", "delivery", "truck"}
TOP = 21.6                                     # the parapets over the roof
PLANS = [("Ground", "Ground floor"), ("Level 1", "Level 1"), ("Level 2", "Level 2"), ("Level 3", "Level 3"),
         ("Level 4", "Level 4 and roof garden"), ("Roof", "Roof")]
SECTIONS = {  # name: (grid line start, end, depth m, z range)
    "Section A-A": ((26, -14), (26, 104), 6, (-4, TOP + 1)),
    "Section B-B": ((-12, 42), (70, 42), 6, (-4, TOP + 1)),
}
ELEVATIONS = {
    "Piedras elevation": ((-6, -7), (60, -7), 10),
    "Cuestas elevation": ((61, -6), (61, 100), 9),
    "Monteverde elevation": ((-10, 100), (-10, -6), 13),
}
DETAIL = ("Facade section", (33, -6), (33, 9), 1.2)     # through a fin bay on Piedras, at 1:50


def _box(u0, v0, u1, v1, z0=0.0, z1=0.0):
    return [F(u, v) + [z] for u in (u0, u1) for v in (v0, v1) for z in (z0, z1)]


def _sheet(s, number, title, purpose="Pool presentation", paper="A1"):
    s.sheet(number, title, paper=paper, purpose=purpose)
    s.title_block(number, project="Club Neptuno: open water", project_number="NEP-01",
                  client="Spiculo", address="Juan L. Cuestas and Piedras, Ciudad Vieja, Montevideo",
                  date="December 2026", issued="Concept design", revision="C1")
    return number


def site_plan_png():
    """The site map at 1:1000 as a PNG for the A-100 sheet (made in site/context/, which git ignores)."""
    sys.path.insert(0, str(PROJECT.parents[1] / "tools" / "geo"))
    import map as M

    style = {**json.loads((SITE / "map-style.json").read_text()), "size_mm": [800, 500],
             "extent": [-395, -260, 405, 240], "scale_bar": 50}
    return M.to_png(M.render(site, style), SITE / "context" / "site-plan-1000.png", dpi=200, font="Archivo")


def documents(s: Studio):
    with s.milestone("M5 Drawings and sheets",
                     "Plans of every floor at 1:250, sections A-A and B-B and the three street elevations at "
                     "1:200, the site plan at 1:1000, the existing and demolition plans, and the facade section "
                     "at 1:50, on A1 sheets in the Pool print pen set."):
        for name, d in s.drawings().items():
            if d["kind"] == "elevation" and d.get("auto"):
                s.t("drawings.delete", drawing=name)
        from kimbim import app_bridge as B
        context = [e.GlobalId for e in B._model.by_type("IfcBuildingElementProxy")
                   if (e.Name or "").startswith("Context ")]
        cars = [e.GlobalId for e in B._model.by_type("IfcProduct") if e.IsTypedBy and any(
            (r.RelatingType.Tag or "") in VEHICLES for r in e.IsTypedBy)]
        people = [e.GlobalId for e in B._model.by_type("IfcProduct") if e.IsTypedBy and any(
            (r.RelatingType.Tag or "") in s.catalogue and s.catalogue[r.RelatingType.Tag]["kind"] == "person"
            for r in e.IsTypedBy)]
        terrain = [e.GlobalId for e in B._model.by_type("IfcGeographicElement")]
        sea = [e.GlobalId for e in B._model.by_type("IfcSlab") if (e.Name or "").startswith("Sea")]
        # floor plans: the building, its pavements and street trees; no terrain, no city, no cars
        for level, _ in PLANS:
            name = f"{level} Floor Plan"
            s.t("drawings.set_scale", drawing=name, scale=250)
            s.hide_in([name], terrain + context + sea + cars)
            s.crop_world(name, _box(-4, -5, 59, 99), margin=3)
        for name, (a, b, depth, (z0, z1)) in SECTIONS.items():
            s.section(name, [F(*a), F(*b)], scale=200, depth=depth)
            s.hide_in([name], context + cars + terrain + sea)
            (ua, va), (ub, vb) = a, b
            s.crop_world(name, [F(ua, va) + [z0], F(ub, vb) + [z1]], margin=4)
        for name, (a, b, depth) in ELEVATIONS.items():
            s.elevation(name, [F(*a), F(*b)], scale=200, depth=depth)
            s.hide_in([name], context + cars + people + terrain)
            s.crop_world(name, [F(*a) + [-3], F(*b) + [TOP + 2]], margin=4)
        name, a, b, depth = DETAIL
        s.section(name, [F(*a), F(*b)], scale=50, depth=depth)
        s.hide_in([name], context + cars + terrain + sea)
        s.crop_world(name, [F(*a) + [-2.6], F(*b) + [TOP + 0.8]], margin=4)
        s.t("drawings.detail", drawing=name, level="fine")
        s.t("drawings.detail", drawing="Section A-A", level="medium")

        # sheets: A1, the title block in the bottom right corner (180 x 50 mm)
        # the site plan: the OpenStreetMap map in the Pool colours, at 1:1000 (440 x 440 m on 440 x 440 mm);
        # the city's meshes draw every triangle in a plan, the map draws the blocks and streets
        _sheet(s, "A-100", "Site plan")
        s.t("sheets.place_picture", sheet="A-100", path=str(site_plan_png()), at=[20, 20], width=800)
        for pair, num, title in ((PLANS[0:2], "A-101", "Ground floor and level 1"),
                                 (PLANS[2:4], "A-102", "Levels 2 and 3"),
                                 (PLANS[4:6], "A-103", "Level 4, roof garden and roof")):
            _sheet(s, num, title)
            for i, (level, _) in enumerate(pair):
                s.put(num, f"{level} Floor Plan", (22 + 400 * i, 22), 250)
            s.t("sheets.place_symbol", sheet=num, kind="north", at=[790, 30])
            s.t("sheets.place_symbol", sheet=num, kind="scalebar", at=[600, 500], drawing=f"{pair[0][0]} Floor Plan")
        _sheet(s, "A-201", "Sections")
        s.put("A-201", "Section A-A", (20, 20), 200)
        s.put("A-201", "Section B-B", (20, 230), 200)
        s.t("sheets.place_symbol", sheet="A-201", kind="scalebar", at=[600, 470], drawing="Section A-A")
        _sheet(s, "A-301", "Street elevations")
        s.put("A-301", "Cuestas elevation", (20, 20), 200)
        s.put("A-301", "Monteverde elevation", (20, 200), 200)
        s.put("A-301", "Piedras elevation", (20, 380), 200)
        s.t("sheets.place_symbol", sheet="A-301", kind="scalebar", at=[600, 470], drawing="Piedras elevation")
        _sheet(s, "A-401", "Existing and demolition", purpose="Pool renovation")
        s.put("A-401", "Ground Floor Plan", (22, 22), 250)    # the sheet's purpose shows the demolition
        s.put("A-401", "Level 4 Floor Plan", (422, 22), 250)
        s.t("sheets.place_legend", sheet="A-401")
        _sheet(s, "A-501", "Facade section")
        s.put("A-501", name, (20, 20), 50)
        s.t("sheets.place_symbol", sheet="A-501", kind="scalebar", at=[600, 470], drawing=name)


STAGES = {"setup": setup, "existing": existing, "program": program, "options": options, "facade": facade,
          "life": life, "documents": documents}

if __name__ == "__main__":
    sys.modules["build"] = sys.modules["__main__"]           # the revision stages import this file as "build"
    import revision  # revision C2, after the review of concept-v1 (scripts/revision.py)

    import review    # revision C4, the integral review (scripts/review.py)

    STAGES.update(revision.STAGES)
    STAGES.update(review.STAGES)
    with Studio("club-neptuno", "Club Neptuno") as studio:
        studio.load_grid(SITE / "context")
        for stage in sys.argv[1:]:
            STAGES[stage](studio)
