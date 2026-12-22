"""Bahía Capurro, "Bay baths": the NicBim model, milestone by milestone.

    tools/nbkit/run projects/bahia-capurro/scripts/build.py STAGE [STAGE...]
    pixi run python -I projects/bahia-capurro/scripts/build.py context     # writes site/context.json

Stages: setup, existing, program, options, life, documents. Each stage is one NicBim version; the options stage
makes the design that was not chosen (a tidal pool on the beach) as a NicBim design option.

Geometry: the shore, the Rambla and the port fill come from OpenStreetMap (site/site.json), in local metres round
the anchor (UTM 21S, x east, y north). The beach is designed in its own grid: u along the shore, from the port
fill (west) towards the new port works (east), v inland; the origin is on the water's edge. F(u, v) maps grid
metres to local metres. Heights are metres above the project zero, 2.00 m above sea level; the bay is at -2.00.
"""
from __future__ import annotations

import json
import math
import pathlib
import random
import sys

from shapely.geometry import LineString, Point, Polygon, shape

try:
    from nbkit import Studio
except ImportError:  # the tools environment (outputs.py finish/booklet, context) reads the geometry only
    Studio = None

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parent
SITE = PROJECT / "site"
IDENT = json.loads((PROJECT / "identity.json").read_text())
site = json.loads((SITE / "site.json").read_text())

ORIGIN = (0.0, -237.0)                # on the water's edge, in front of the Rambla's bend
ANGLE = -35.7                         # the shore runs 35.7 degrees south of east
CA, SA = math.cos(math.radians(ANGLE)), math.sin(math.radians(ANGLE))
ZERO = 2.0                            # the project zero, metres above sea level
SEA = -ZERO                           # the bay's surface
LEVELS = [("Sea", SEA), ("Float", -1.3), ("Beach", 0.0), ("Bridge", 7.0)]
CERRO = (-0.558, -0.830)              # the direction of the Cerro de Montevideo, in grid units
rnd = random.Random(1900)


def F(u, v):
    return [round(ORIGIN[0] + u * CA - v * SA, 3), round(ORIGIN[1] + u * SA + v * CA, 3)]


def G(x, y):
    dx, dy = x - ORIGIN[0], y - ORIGIN[1]
    return dx * CA + dy * SA, -dx * SA + dy * CA


def FR(u0, v0, u1, v1):
    return [F(u0, v0), F(u1, v0), F(u1, v1), F(u0, v1)]


def interp(table, u):
    for (a, va), (b, vb) in zip(table, table[1:]):
        if a <= u <= b:
            return va + (vb - va) * (u - a) / (b - a)
    return table[0][1] if u < table[0][0] else table[-1][1]


# the water's edge and the Rambla's seaward kerb, in grid metres (from OpenStreetMap)
SHORE = [(-238, -41), (-153, -37), (0, 0), (147, -1), (202, -40), (292, -38)]
KERB = [(-238, -19), (-180, -17), (-110, -8), (-53, 6), (7, 25), (57, 39), (101, 49), (150, 56), (212, 58), (292, 60)]
U0, U1 = -236.0, 290.0                # the beach: from the port fill to the new port works


def vs(u):
    return interp(SHORE, u)


def vk(u):
    return interp(KERB, u)


def band(u0, u1, f0, f1, step=6.0):
    """A polygon in grid metres between two edges v = f0(u) and v = f1(u)."""
    us = [u0 + step * k for k in range(int((u1 - u0) // step) + 1)] + [u1]
    return [(u, f0(u)) for u in us] + [(u, f1(u)) for u in reversed(us)]


def strip(a, b, w):
    """A straight strip `w` wide from grid point a to b, as four grid points."""
    du, dv = b[0] - a[0], b[1] - a[1]
    n = math.hypot(du, dv)
    pu, pv = -dv / n * w / 2, du / n * w / 2
    return [(a[0] + pu, a[1] + pv), (b[0] + pu, b[1] + pv), (b[0] - pu, b[1] - pv), (a[0] - pu, a[1] - pv)]


def world(pts):
    return [F(*p) for p in pts]


BEACH = band(U0, U1, lambda u: vs(u) - 4.0, lambda u: vk(u) - 1.0)
LAWN = band(48.0, 172.0, lambda u: vs(u) + 16.0, lambda u: vk(u) - 9.0)
STAGE_U = 165.0                       # the stage, at the lawn's east end, facing west along it
HOUSE = (176.0, 36.0, 258.0, 50.0)     # the bath house, on its pad behind the beach
POOL_DECK = (66.0, -96.0, 144.0, -58.0)   # the floating bath, 60 m out in the bay
POOLS = [(74.0, -90.0, 104.0, -70.0), (114.0, -86.0, 134.0, -72.0)]   # the main pool and the children's pool
WALKWAY = ((105.0, 2.0), (105.0, -58.0))
PIER = ((-34.0, 9.0), (-34.0 + 150 * CERRO[0], 9.0 + 150 * CERRO[1]))
REEDS = [(-234, -46), (-190, -43), (-150, -42), (-118, -50), (-114, -66), (-140, -84), (-185, -96), (-232, -98)]
BOOM = [(-236, -122), (-190, -118), (-140, -104), (-104, -82), (-92, -56), (-90, -30)]
WETWALK = [(-150, -12), (-160, -40), (-176, -62), (-204, -74), (-222, -62), (-214, -44)]
BRIDGE = ((-196.0, 86.0), (-196.0, -21.0))


# revision C2: what the 2017 aerial photograph shows (decision B12). The land from u 213 is a truck depot; sand and
# shingle lie only from u 0 to 172; west of u 0 the shore is rock armour. The model above is the one of revision C1.
SITE_U1 = 211.0                       # the depot's wall is at 213
HOUSE2 = (146.0, 34.3, 210.0, 48.3)
LAWN2 = band(48.0, 140.0, lambda u: vs(u) + 16.0, lambda u: vk(u) - 9.0)
STAGE2 = (126.0, 22.7, 136.0, 36.7)
EAST2 = 0.65                          # the level of the boardwalk and the bath house floor
SITE2 = band(U0, SITE_U1, lambda u: vs(u) - 4.0, lambda u: vk(u) - 1.0)


def context_config() -> dict:
    """The context choices: the project's site excluded, the beach graded from the shore, two level pads."""
    pads = [[world(LAWN2), 2.5, 8], [world(band(HOUSE2[0] - 5, SITE_U1, lambda u: HOUSE2[1] - 10, lambda u: vk(u) - 1)),
                                     2.6, 6]]
    beach = Polygon(world(SITE2)).buffer(1)
    roads = [world(band(-300.0, -110.0, lambda u: vk(u) - 1.0, lambda u: 58.0)), 3.0, 18]   # the motorway, at grade
    return {"radius": 560, "terrain_radius": 600, "exclude_buildings": [],
            "exclude_areas": [world(SITE2)], "zero": ZERO,
            "flatten": pads + [roads] + [[[list(c) for c in beach.exterior.coords][:-1], {"shore": [0.4, 0.07, 2.6]}, 20]],
            "trees": 26, "cars": 0.5, "people": 50, "people_radius": 260, "seed": 1910}


if __name__ == "__main__" and sys.argv[1:] == ["context"]:
    (SITE / "context.json").write_text(json.dumps(context_config(), indent=1) + "\n")
    sys.exit()


# ---------------------------------------------------------------- helpers

def ground(s, u, v):
    return round(s.ground(*F(u, v)), 3)


def wall(s, level, a, b, height, type, name=None, z=0.0):
    g = s.wall(level, F(*a), F(*b), height=height, type=type, join=False)
    if abs(z) > 0.005:
        s.t("elements.move", elements=[g], dz=round(z, 3))
    if name:
        s.t("elements.rename", elements=[g], name=name)
    return g


def walls(s, level, pts, height, type, name=None, z=0.0, closed=True):
    pairs = list(zip(pts, pts[1:] + (pts[:1] if closed else [])))
    return [wall(s, level, a, b, height, type, name, z) for a, b in pairs if math.dist(a, b) > 0.05]


def box_walls(s, level, u0, v0, u1, v1, height, type, name=None, z=0.0):
    return walls(s, level, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], height, type, name, z)


def slab(s, level, pts, type, top=None, name=None):
    g = s.slab(level, world(pts), type=type, offset=None if top is None else round(top, 3))
    if name:
        s.t("elements.rename", elements=[g], name=name)
    return g


def typed(cls, type_name):
    """GlobalIds of the elements of a class whose type has this name."""
    from kimbim import app_bridge as B
    return [e.GlobalId for e in B._model.by_type(cls)
            if any((r.RelatingType.Name or "") == type_name for r in e.IsTypedBy or ())]


def path(s, pts, width, top, type="Deck 250", level="Beach", name=None, rails=False):
    """A deck along a polyline of grid points: one straight strip per leg, with square joints."""
    made = []
    for a, b in zip(pts, pts[1:]):
        made.append(slab(s, level, strip(a, b, width), type, top, name))
        made.append(slab(s, level, [(b[0] - width / 2, b[1] - width / 2), (b[0] + width / 2, b[1] - width / 2),
                                    (b[0] + width / 2, b[1] + width / 2), (b[0] - width / 2, b[1] + width / 2)],
                         type, top, name))
        if rails:
            q = strip(a, b, width - 0.1)
            for e0, e1 in ((q[0], q[1]), (q[3], q[2])):
                made += railing(s, level, [e0, e1], top)
    return made


def railing(s, level, pts, z=0.0, height=1.1):
    g = s.t("create.railing", level=level, points=world(pts), height=height)["guids"]
    if abs(z) > 0.005:
        s.t("elements.move", elements=g, dz=round(z, 3))
    return g


def posts(s, level, pts, every, height, z=0.0):
    """Timber posts along a polyline, every `every` m."""
    out = []
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a, b) // every))
        for k in range(n):
            t = k / n
            out.append(s.column(level, F(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), height))
            if abs(z) > 0.005:
                s.t("elements.move", elements=[out[-1]], dz=round(z, 3))
    return out


# ---------------------------------------------------------------- stages

def setup(s: Studio):
    with s.milestone("M0 Site, identity and levels",
                     "Georeferenced on the real shore (UTM 21S), terrain from Copernicus heights graded as a beach "
                     "and a level road corridor, Capurro, Bella Vista and the port from OpenStreetMap: buildings, "
                     "streets, the Rambla and the motorway, street trees, cars and people; the bay at sea level. The "
                     "Estuary identity: Bricolage Grotesque and Work Sans, Estuary print pens, surfaces, materials, "
                     "types."):
        s.info(number="CAP-01", name="Bahía Capurro", client="Spiculo", address="Playa Capurro, Montevideo")
        s.levels(LEVELS)
        s.identity(IDENT)
        s.settings(sheet_paper="A1", scales=[2000, 1000, 500, 250, 200, 100, 50, 20])
        ter = json.loads((SITE / "context" / "terrain.json").read_text())
        s.georeference(site, ter["zero"])
        t = s.terrain("Beach", ter["points"], name="Capurro ground")
        s.surface([t], "Ground")
        s.context(SITE / "context", level="Beach")
        place = json.loads((SITE / "context" / "placements.json").read_text())
        for x, y, z in place["trees"]:
            s.place_at(rnd.choice(["plane_tree_1", "plane_tree_2", "ash_1", "ash_3", "ceibo_1"]), "Beach", x, y, z,
                       rnd.uniform(0, 360))
        cars = ["sedan", "suv", "taxi", "van", "delivery", "truck", "sedan"]
        for x, y, z, a in place["cars"]:
            s.place_at(rnd.choice(cars), "Beach", x, y, z, a - 90)


def existing(s: Studio):
    with s.milestone("M1 The beach as it stands (existing)",
                     "The narrow beach today: the sand graded from the water's edge, the concrete sea wall along the "
                     "Rambla, an old stair down from the Rambla, the riprap where the port fill meets the beach, "
                     "and the waste the streams bring in. Status: existing."):
        b, sea, made = "Beach", "Sea", []
        for u0 in range(int(U0), int(U1), 14):                  # the sea wall: under the kerb, down into the sand
            u1 = min(u0 + 14, U1)
            made.append(wall(s, sea, (u0, vk(u0) - 1.0), (u1, vk(u1) - 1.0), 3.1, "Sea wall 600", "Sea wall"))
        for u in (-60.0, 60.0, 170.0):                          # old concrete stairs from the Rambla down to the sand
            v1 = vk(u) - 1.4
            made += s.t("create.stair", level=b, start=F(u, v1 - 7.0), end=F(u, v1), width=2.0,
                        height=round(1.0 - ground(s, u, v1 - 7.0), 2))["guids"]
            s.t("elements.move", elements=made[-1:], dz=ground(s, u, v1 - 7.0))
        s.status(made, "existing")
        rocks = []
        for k in range(46):                                     # riprap along the fill's edge
            t = rnd.random()
            u = -238.0 + rnd.uniform(-2, 3)
            v = -40.0 - 70.0 * t
            rocks.append(s.place_at(rnd.choice(["rock_1", "rock_2"]), b, *F(u, v), SEA + rnd.uniform(-0.4, 0.4),
                                    rnd.uniform(0, 360)))
        s.status(rocks, "existing")


def program(s: Studio):
    with s.milestone("M2 Bay baths",
                     "A timber boardwalk along the whole beach; a planted reed edge with a floating boom at the "
                     "west corner, where the waste lands, and a sorting hut for the cooperatives; a pier towards the "
                     "Cerro; a floating harbour bath with filtered pools, reached by a floating walkway; the bath "
                     "house with changing rooms, showers, toilets, first aid and three cooperative kiosks; an open "
                     "lawn with a stage; shade frames on the sand; a footbridge with a lift from Parque Capurro "
                     "over the motorway. New work: status new."):
        b, sea, fl, made = "Beach", "Sea", "Float", []
        # the boardwalk: 5 m wide along the sea wall, each 12 m leg just above the sand under it
        u = U0 + 2.0
        while u < U1 - 2.0:
            u1 = min(u + 12.0, U1 - 2.0)
            top = max(ground(s, u, vk(u) - 4.0), ground(s, u1, vk(u1) - 4.0)) + 0.3
            made.append(slab(s, b, [(u, vk(u) - 6.5), (u1, vk(u1) - 6.5), (u1, vk(u1) - 1.5), (u, vk(u) - 1.5)],
                             "Deck 250", top, "Boardwalk"))
            u = u1
        # the reed edge: a gabion ring in the water, filled and planted, and the boom that steers waste into it
        made += walls(s, sea, REEDS, 0.5, "Gabion 600", "Reed bed edge")
        made.append(slab(s, sea, REEDS, "Reed bed 400", 0.25, "Reed bed"))
        made += walls(s, sea, BOOM, 0.4, "Boom 400", "Floating boom", z=-0.15, closed=False)
        made += path(s, WETWALK, 2.4, -0.9, name="Wetland walk", rails=True)
        made += posts(s, sea, WETWALK, 4.0, 0.85)
        u0, u1 = -146.0, -134.0                                  # the sorting hut, by the walk's start
        z = ground(s, -140, -18) + 0.2
        made.append(slab(s, b, [(u0, -22), (u1, -22), (u1, -15), (u0, -15)], "Floor 250", z))
        made += box_walls(s, b, u0, -22, u1, -15, 3.0, "Timber wall 200", "Sorting hut", z=z)
        made.append(slab(s, b, [(u0 - 1, -23.5), (u1 + 1, -23.5), (u1 + 1, -14), (u0 - 1, -14)], "Roof 250", z + 3.25))
        # the pier towards the Cerro: 150 m, 4 m wide, a T head with a shade frame and benches
        a, e = PIER
        made += path(s, [a, e], 4.0, 0.3, name="Pier", rails=True)
        made += posts(s, sea, [a, e], 6.0, 2.05)
        head = strip((e[0] - 9 * CERRO[1], e[1] + 9 * CERRO[0]), (e[0] + 9 * CERRO[1], e[1] - 9 * CERRO[0]), 9.0)
        made.append(slab(s, b, head, "Deck 250", 0.3, "Pier head"))
        made.append(slab(s, b, strip((e[0] - 6 * CERRO[1], e[1] + 6 * CERRO[0]),
                                     (e[0] + 6 * CERRO[1], e[1] - 6 * CERRO[0]), 5.0), "Canopy 200", 3.6, "Pier canopy"))
        for k in (-5, -1.5, 1.5, 5):
            for side in (-2.0, 2.0):
                c = (e[0] + k * CERRO[1] + side * CERRO[0], e[1] - k * CERRO[0] + side * CERRO[1])
                made.append(s.column(b, F(*c), 3.4))
                s.t("elements.move", elements=made[-1:], dz=0.3)
        # the harbour bath: a timber pontoon round two filtered pools, on the Float level
        u0, v0, u1, v1 = POOL_DECK
        deck = slab(s, fl, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], "Pontoon 500", 0.0, "Harbour bath")
        made.append(deck)
        for pu0, pv0, pu1, pv1 in POOLS:
            s.t("create.slab_opening", slab=deck, points=FR(pu0, pv0, pu1, pv1))
            made += box_walls(s, fl, pu0, pv0, pu1, pv1, 2.0, "Basin wall 200", "Pool wall", z=-2.0)
            made.append(slab(s, fl, [(pu0, pv0), (pu1, pv0), (pu1, pv1), (pu0, pv1)], "Pool floor 300",
                             -2.0 if pu1 - pu0 > 25 else -1.0))
            made.append(slab(s, fl, [(pu0, pv0), (pu1, pv0), (pu1, pv1), (pu0, pv1)], "Pool water 50", -0.2,
                             "Pool water"))
        made += railing(s, fl, [(u0, v0), (u1, v0), (u1, v1), (u0, v1), (u0, v0)])
        made += box_walls(s, fl, 136.0, -94.0, 142.5, -82.0, 2.8, "Timber wall 200", "Lifeguard cabin")
        made.append(slab(s, fl, [(135.5, -94.5), (143.0, -94.5), (143.0, -81.5), (135.5, -81.5)], "Roof 250", 3.05))
        for su in (108.0, 140.0):                               # shade sails on the deck
            made.append(slab(s, fl, [(su - 3.5, -70), (su + 3.5, -70), (su + 3.5, -62), (su - 3.5, -62)], "Canvas 30", 3.2))
            for cu, cv in ((su - 3.3, -69.8), (su + 3.3, -69.8), (su - 3.3, -62.2), (su + 3.3, -62.2)):
                made.append(s.column(fl, F(cu, cv), 3.2))
        (wa, wb) = WALKWAY
        made += path(s, [wa, wb], 3.0, 0.0, "Pontoon 500", fl, "Floating walkway", rails=True)
        # the bath house: a long timber shed on its pad, kiosks to the beach, changing rooms behind
        u0, v0, u1, v1 = HOUSE
        z = 0.6
        made.append(slab(s, b, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], "Floor 250", z, "Bath house floor"))
        shell = box_walls(s, b, u0, v0, u1, v1, 3.2, "Timber wall 200", "Bath house", z=z)
        made += shell
        bay = (u1 - u0) / 8
        for k in range(8):                                       # a door to the beach in every bay; hatches at the kiosks
            s.opening("door", shell[0], round((k + 0.5) * bay - (2.0 if k >= 5 else 0.0), 2), 1.8, 2.4, sill=0.0)
            if k >= 5:
                s.opening("window", shell[0], round((k + 0.5) * bay + 1.6, 2), 4.0, 1.3, sill=1.0)
        for k in range(1, 8):                                    # cross walls every ~10 m
            uu = u0 + k * (u1 - u0) / 8
            made.append(wall(s, b, (uu, v0), (uu, v1), 3.2, "Partition 120", z=z))
        made.append(wall(s, b, (u0, v0 + 6.0), (u0 + 5 * bay, v0 + 6.0), 3.2, "Partition 120", z=z))
        made.append(slab(s, b, [(u0 - 1.0, v0 - 4.0), (u1 + 1.0, v0 - 4.0), (u1 + 1.0, v1 + 1.0), (u0 - 1.0, v1 + 1.0)],
                         "Canopy 200", z + 3.4, "Bath house roof"))
        for k in range(9):                                       # posts under the roof's overhang on the beach side
            made.append(s.column(b, F(u0 + k * (u1 - u0) / 8, v0 - 3.5), 3.2))
            s.t("elements.move", elements=made[-1:], dz=z)
        # the lawn and its stage
        made.append(slab(s, b, LAWN, "Lawn 200", 0.55, "Event lawn"))
        lu = STAGE_U
        lv = (vs(lu) + 16 + vk(lu) - 9) / 2
        made.append(slab(s, b, [(lu - 4, lv - 7), (lu + 6, lv - 7), (lu + 6, lv + 7), (lu - 4, lv + 7)], "Stage 900", 1.45,
                         "Stage"))
        made.append(slab(s, b, [(lu - 3, lv - 8), (lu + 7, lv - 8), (lu + 7, lv + 8), (lu - 3, lv + 8)], "Canopy 200", 6.2,
                         "Stage canopy"))
        for cu, cv in ((lu - 2.5, lv - 7.5), (lu - 2.5, lv + 7.5), (lu + 6.5, lv - 7.5), (lu + 6.5, lv + 7.5)):
            made.append(s.column(b, F(cu, cv), 5.6))
            s.t("elements.move", elements=made[-1:], dz=0.55)
        # shade frames on the sand: timber posts and slats, in a loose line along the beach
        for cu in (-80.0, -20.0, 20.0, 66.0, 186.0, 226.0, 262.0):
            cv = vs(cu) + 12.0 + rnd.uniform(-2, 2)
            z = ground(s, cu, cv)
            for pu, pv in ((cu - 4, cv - 3), (cu + 4, cv - 3), (cu - 4, cv + 3), (cu + 4, cv + 3)):
                made.append(s.column(b, F(pu, pv), 3.0))
                s.t("elements.move", elements=made[-1:], dz=z)
            k = -4.3
            while k < 4.3:
                made.append(slab(s, b, [(cu + k, cv - 3.6), (cu + k + 0.18, cv - 3.6), (cu + k + 0.18, cv + 3.6),
                                        (cu + k, cv + 3.6)], "Shade slat 50", z + 3.1, "Shade frame"))
                k += 0.6
        # the footbridge: from the park's bank over the motorway to a stair and lift tower on the beach
        (ba, bb) = BRIDGE
        made.append(slab(s, "Bridge", strip(ba, bb, 4.0), "Bridge deck 600", 0.0, "Footbridge"))
        made += [wall(s, "Bridge", q0, q1, 1.2, "Glass wall 60", "Bridge parapet") for q0, q1 in
                 ((strip(ba, bb, 3.9)[0], strip(ba, bb, 3.9)[1]), (strip(ba, bb, 3.9)[3], strip(ba, bb, 3.9)[2]))]
        for v in (-10.0, 12.0, 34.0, 56.0):
            made.append(s.column(b, F(ba[0], v), round(6.4 - ground(s, ba[0], v), 2)))
            s.t("elements.move", elements=made[-1:], dz=ground(s, ba[0], v))
        bu, bv = bb
        made += box_walls(s, b, bu - 1.6, bv - 3.2, bu + 1.6, bv, 7.0 + 3.0 + 0.4, "Glass wall 60", "Bridge lift",
                          z=ground(s, bu, bv - 2))
        made += s.t("create.stair", level=b, start=F(bu + 1.8 + 13.0, bv - 1.6), end=F(bu + 1.8, bv - 1.6), width=2.4,
                    height=round(7.0 - ground(s, bu + 8, bv - 1.6), 2))["guids"]
        s.t("elements.move", elements=made[-1:], dz=ground(s, bu + 8, bv - 1.6))
        made.append(slab(s, "Bridge", [(bu - 2.0, bv - 3.6), (bu + 3.0, bv - 3.6), (bu + 3.0, bv), (bu - 2.0, bv)],
                         "Bridge deck 600", 0.0))
        u0, v0, u1, v1 = HOUSE
        names = [("Lifeguards", "Changing room"), ("Store", "Changing room"), ("Showers", "Showers"),
                 ("Toilets", "Toilets"), ("First aid", "Store")]
        rooms = [((u0 + (k + 0.5) * bay, v0 + 3), front) for k, (front, _) in enumerate(names)]
        rooms += [((u0 + (k + 0.5) * bay, v1 - 3), back) for k, (_, back) in enumerate(names)]
        rooms += [((u0 + (k + 0.5) * bay, (v0 + v1) / 2), "Kiosk") for k in (5, 6, 7)]
        for at, name in rooms:
            try:
                s.room(b, F(*at), name)
            except Exception as ex:  # noqa: BLE001
                print("room skipped:", name, str(ex)[:100])
        s.status(made, "new")


OPTIONS = {"seapool": "Option B - a sea pool at the shore"}


def on_level(level: str) -> list:
    """GlobalIds of the elements contained in a level."""
    import ifcopenshell.util.element as E
    from kimbim import app_bridge as B
    return [e.GlobalId for e in B._model.by_type("IfcElement") if (c := E.get_container(e)) is not None
            and c.Name == level]


SEAPOOL = (70.0, -34.0, 140.0, -2.0)


def options(s: Studio):
    with s.option(OPTIONS["seapool"]):
        with s.milestone(f"M2 {OPTIONS['seapool']}",
                         "No floating bath: a concrete sea pool 70 x 32 m at the water's edge, its walls a metre "
                         "above the water, filled by the bay at each tide (docs/options.md)."):
            s.t("elements.delete", elements=on_level("Float"))
            u0, v0, u1, v1 = SEAPOOL
            made = box_walls(s, "Sea", u0, v0, u1, v1, 3.0, "Sea wall 600", "Sea pool wall")
            made.append(slab(s, "Sea", [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], "Pool water 50", 2.0 - 0.1,
                             "Sea pool water"))
            made.append(slab(s, "Beach", [(u0 - 1, v0 - 1), (u1 + 1, v0 - 1), (u1 + 1, v0 + 0.6), (u0 - 1, v0 + 0.6)],
                             "Deck 250", -1.0, "Sea pool edge"))
            for v in (v0 + 0.6, v1):
                made.append(slab(s, "Beach", [(u0 - 1, v - 0.6), (u0 + 0.3, v - 0.6), (u0 + 0.3, v), (u0 - 1, v)], "Deck 250",
                                 -1.0))
            s.status(made, "new")


# ---------------------------------------------------------------- life

def life(s: Studio):
    with s.milestone("M3 Life on the beach",
                     "People on the sand, under the shade frames and on the boardwalk; swimmers and loungers at the "
                     "harbour bath; anglers on the pier; reeds in the wetland; boats in the bay; trees round the "
                     "lawn; tables at the kiosks; lamps along the boardwalk; buoys round the bath."):
        b, fl, sea = "Beach", "Float", "Sea"
        sitting = [k for k in s.catalogue if k.endswith("_sitting")]
        ppl = [k for k, v in s.catalogue.items() if v["kind"] == "person" and "sitting" not in k]
        kids = ["child_casual", "child_hoodie"]

        def crowd(zone, n, who=None, level=b, z=None):
            u0, v0, u1, v1 = zone
            for _ in range(n):
                u, v = rnd.uniform(u0, u1), rnd.uniform(v0, v1)
                zz = ground(s, u, v) if z is None else z
                s.place_at(rnd.choice(who or ppl), level, *F(u, v), zz, rnd.uniform(0, 360))

        # the sand: people sitting and standing, parasols, children at the water
        for u in range(-120, 280, 9):
            v = vs(u) + rnd.uniform(5, 11)
            if 66 < u < 144:                                    # keep the walkway clear
                continue
            if rnd.random() < 0.55:
                s.place_at(rnd.choice(["detail_parasol_a", "detail_parasol_b"]), b, *F(u, v), ground(s, u, v), rnd.uniform(0, 360))
                crowd((u - 1.5, v - 1.5, u + 1.5, v + 1.5), rnd.choice((1, 2)), sitting)
            crowd((u - 3, vs(u) + 1, u + 3, vs(u) + 4), rnd.choice((0, 1, 1)), kids + ppl[:6])
        crowd((-230, -16, 286, 40), 30)                          # on the boardwalk (zone clipped by the beach)
        for cu in (-80.0, -20.0, 20.0, 66.0, 186.0, 226.0, 262.0):
            crowd((cu - 3, vs(cu) + 9, cu + 3, vs(cu) + 15), 4, sitting)
        # the lawn and the stage
        crowd((60, 20, 160, 40), 26)
        crowd((70, 22, 150, 38), 22, sitting)
        for u, v in ((52, 30), (62, 38), (90, 42), (120, 46), (150, 50), (170, 12), (54, 18), (100, 16)):
            s.place_at(rnd.choice(["ceibo_1", "ceibo_2", "ash_2", "pine_2"]), b, *F(u, v), 0.55, rnd.uniform(0, 360))
        # the harbour bath: swimmers half in the water, loungers and people on the deck
        u0, v0, u1, v1 = POOL_DECK
        for pu0, pv0, pu1, pv1 in POOLS:
            for _ in range(int((pu1 - pu0) * (pv1 - pv0) / 28)):
                s.place_at(rnd.choice(ppl), fl, *F(rnd.uniform(pu0 + 1, pu1 - 1), rnd.uniform(pv0 + 1, pv1 - 1)), -1.35,
                           rnd.uniform(0, 360))
        for k in range(14):
            s.place_at("loungeChair", fl, *F(u0 + 3 + k * 4.6, v1 - 2.0), 0.0, ANGLE + 180)
        crowd((u0 + 1, v1 - 5, u1 - 1, v1 - 1), 10, sitting, fl, 0.0)
        crowd((u0 + 1, v0 + 1, u1 - 1, v0 + 5), 12, None, fl, 0.0)
        crowd((103.8, -55, 106.2, 0), 8, None, fl, 0.0)
        for u, v in ((60, -100), (150, -100), (60, -54), (150, -54), (105, -104)):
            s.place_at("buoy", sea, *F(u, v), 0.0)
        # the pier: anglers along the rails, people at the head
        a, e = PIER
        for k in range(12):
            t = 0.15 + 0.07 * k
            side = rnd.choice((-1.6, 1.6))
            s.place_at(rnd.choice(ppl), b, *F(a[0] + (e[0] - a[0]) * t + side * -CERRO[1], a[1] + (e[1] - a[1]) * t
                                               + side * CERRO[0]), 0.3, rnd.uniform(0, 360))
        crowd((e[0] - 4, e[1] - 4, e[0] + 4, e[1] + 4), 6, None, b, 0.3)
        # the wetland: reeds on the bed, people on the walk
        bed = Polygon(REEDS)
        n = 0
        while n < 160:
            u, v = rnd.uniform(-234, -114), rnd.uniform(-98, -42)
            if bed.buffer(-1.0).contains(Point(u, v)):
                s.place_at("reeds", sea, *F(u, v), 0.25, rnd.uniform(0, 360))
                n += 1
        for u, v in WETWALK[1:-1]:
            crowd((u - 1, v - 1, u + 1, v + 1), 2, None, b, -0.9)
        # boats in the bay; a cargo ship towards the port
        for asset, u, v, ang in (("boat_sail_a", 40, -220, 20), ("boat_sail_b", -60, -300, 160), ("boat_row_small", 10, -60, 70),
                                 ("boat_row_large", 180, -80, 200), ("boat_fishing_small", 230, -160, 120),
                                 ("ship_cargo_a", 520, -420, 145)):
            s.place_at(asset, sea, *F(u, v), 0.0, ang + ANGLE)
        # the kiosks: tables in front; lamps along the boardwalk
        hu0, hv0, hu1, hv1 = HOUSE
        for k in range(10):
            s.place_at("outdoor_table_chair_set_01", b, *F(hu0 + 54 + k * 2.7, hv0 - 6.5 - (k % 2) * 3), ground(s, hu0 + 54, hv0 - 7),
                       rnd.uniform(0, 90))
        crowd((hu0 + 52, hv0 - 10, hu1, hv0 - 4), 14, sitting)
        crowd((hu0, hv0 - 9, hu1, hv0 - 4), 12)
        for u in range(int(U0) + 8, int(U1), 24):
            s.place_at("street_lamp_02", b, *F(u, vk(u) - 2.0), ground(s, u, vk(u) - 4.0) + 0.3, ANGLE)
        place = json.loads((SITE / "context" / "placements.json").read_text())
        for x, y, z, a in place["people"]:
            s.place_at(rnd.choice(ppl), b, x, y, z, a)


# ---------------------------------------------------------------- documents

VEHICLES = {"sedan", "suv", "taxi", "hatchback_sports", "van", "suv_luxury", "delivery", "truck", "garbage_truck"}
SECTIONS = {  # name: (grid line start, end, depth m, z range)
    "Section A-A": ((-196, -60), (-196, 92), 0.6, (-3, 12)),
    "Section B-B": ((105, -104), (105, 64), 0.6, (-4, 8)),
    "Section C-C": ((PIER[1][0] - 6 * CERRO[0], PIER[1][1] - 6 * CERRO[1]), (PIER[0][0] - 12 * CERRO[0],
                                                                              PIER[0][1] - 12 * CERRO[1]), 0.6, (-4, 6)),
}
DETAIL = ("Pool edge", (100, -100), (100, -84), 1.0)     # through the pontoon, the main pool's edge, at 1:50


def _box(u0, v0, u1, v1, z0=0.0, z1=0.0):
    return [F(u, v) + [z] for u in (u0, u1) for v in (v0, v1) for z in (z0, z1)]


def _sheet(s, number, title, purpose="Estuary presentation", paper="A1"):
    s.sheet(number, title, paper=paper, purpose=purpose)
    s.title_block(number, project="Bahía Capurro: bay baths", project_number="CAP-01",
                  client="Spiculo", address="Playa Capurro, Montevideo",
                  date="December 2026", issued="Concept design", revision="C1")
    return number


def site_plan_png():
    sys.path.insert(0, str(PROJECT.parents[1] / "tools" / "geo"))
    import map as M

    style = {**json.loads((SITE / "map-style.json").read_text()), "size_mm": [800, 500],
             "extent": [-600, -375, 600, 375], "scale_bar": 100}
    return M.to_png(M.render(site, style), SITE / "context" / "site-plan-1500.png", dpi=200, font="Work Sans")


def hidden_sets(s):
    from kimbim import app_bridge as B
    context = [e.GlobalId for e in B._model.by_type("IfcBuildingElementProxy") if (e.Name or "").startswith("Context ")]
    cars = [e.GlobalId for e in B._model.by_type("IfcProduct") if e.IsTypedBy and any(
        (r.RelatingType.Tag or "") in VEHICLES for r in e.IsTypedBy)]
    terrain = [e.GlobalId for e in B._model.by_type("IfcGeographicElement")]
    sea = [e.GlobalId for e in B._model.by_type("IfcSlab") if (e.Name or "").startswith("Sea")]
    people = [e.GlobalId for e in B._model.by_type("IfcProduct") if e.IsTypedBy and any(
        (r.RelatingType.Tag or "") in s.catalogue and s.catalogue[r.RelatingType.Tag]["kind"] == "person"
        for r in e.IsTypedBy)]
    return context, cars, terrain, sea, people


def documents(s: Studio):
    with s.milestone("M4 Drawings and sheets",
                     "The beach plan at 1:1000, the harbour bath at 1:250, the bath house at 1:200, sections "
                     "through the footbridge, the bath and the pier at 1:250, the site plan at 1:1500, the existing "
                     "and demolition plan, the pool edge at 1:50 and the room schedule, on A1 sheets in the Estuary "
                     "print pen set."):
        s.t("project.set_settings", changes={"sun": IDENT["sun"]})
        for name, d in s.drawings().items():
            if d["kind"] == "elevation" and d.get("auto"):
                s.t("drawings.delete", drawing=name)
        context, cars, terrain, sea, people = hidden_sets(s)
        s.t("drawings.set_scale", drawing="Beach Floor Plan", scale=1000)
        s.hide_in(["Beach Floor Plan"], context + cars + terrain)
        s.crop_world("Beach Floor Plan", _box(-245, -140, 296, 96), margin=3)
        s.t("drawings.set_scale", drawing="Float Floor Plan", scale=250)
        s.hide_in(["Float Floor Plan"], context + cars + terrain + sea)
        s.crop_world("Float Floor Plan", _box(64, -98, 146, 4), margin=3)
        guid = s.t("drawings.create", kind="plan", level="Beach")["guid"]   # a second plan of the beach level
        s.t("drawings.rename", drawing=guid, name="Bath house plan")
        s.t("drawings.set_scale", drawing="Bath house plan", scale=200)
        s.hide_in(["Bath house plan"], context + cars + terrain + sea)
        s.crop_world("Bath house plan", _box(172, 28, 262, 54), margin=3)
        for name in ("Sea Floor Plan", "Bridge Floor Plan"):
            if name in s.drawings():
                s.t("drawings.delete", drawing=name)
        for name, (a, b, depth, (z0, z1)) in SECTIONS.items():
            s.section(name, [F(*a), F(*b)], scale=250, depth=depth)
            s.hide_in([name], context + cars + terrain)      # the terrain is one mesh: it would fill the view
            s.crop_world(name, [F(*a) + [z0], F(*b) + [z1]], margin=4)
        name, a, b, depth = DETAIL
        s.section(name, [F(*a), F(*b)], scale=50, depth=depth)
        s.hide_in([name], context + cars + people + terrain)
        s.crop_world(name, [F(*a) + [-4.0], F(*b) + [2.5]], margin=4)
        s.t("drawings.detail", drawing=name, level="fine")
        rooms = s.t("schedules.save", name="Rooms", classes=["IfcSpace"],
                    fields=[{"source": "attribute", "name": "LongName", "label": "Room"},
                            {"source": "quantity", "name": "area", "label": "Area m²"}],
                    group_by=["attribute:LongName"], sort=[{"field": {"source": "attribute", "name": "LongName"}}])["id"]

        _sheet(s, "A-100", "Site plan")
        s.t("sheets.place_picture", sheet="A-100", path=str(site_plan_png()), at=[20, 20], width=800)
        _sheet(s, "A-101", "Beach plan")
        s.put("A-101", "Beach Floor Plan", (20, 40), 1000)
        s.t("sheets.place_symbol", sheet="A-101", kind="north", at=[800, 40])
        s.t("sheets.place_symbol", sheet="A-101", kind="scalebar", at=[620, 500], drawing="Beach Floor Plan")
        _sheet(s, "A-102", "Harbour bath")
        s.put("A-102", "Float Floor Plan", (20, 20), 250)
        s.t("sheets.place_symbol", sheet="A-102", kind="north", at=[800, 40])
        s.t("sheets.place_symbol", sheet="A-102", kind="scalebar", at=[620, 470], drawing="Float Floor Plan")
        _sheet(s, "A-103", "Bath house")
        s.put("A-103", "Bath house plan", (20, 20), 200)
        s.t("sheets.place_symbol", sheet="A-103", kind="north", at=[800, 40])
        s.t("sheets.place_symbol", sheet="A-103", kind="scalebar", at=[620, 470], drawing="Bath house plan")
        _sheet(s, "A-201", "Sections")
        s.put("A-201", "Section B-B", (20, 20), 250)
        s.put("A-201", "Section A-A", (20, 190), 250)
        s.put("A-201", "Section C-C", (20, 360), 250)
        s.t("sheets.place_symbol", sheet="A-201", kind="scalebar", at=[620, 520], drawing="Section B-B")
        _sheet(s, "A-401", "Existing and demolition", purpose="Estuary renovation")
        s.put("A-401", "Beach Floor Plan", (20, 40), 1000)
        s.t("sheets.place_legend", sheet="A-401")
        _sheet(s, "A-501", "Pool edge")
        s.put("A-501", name, (140, 60), 50)
        s.t("sheets.place_symbol", sheet="A-501", kind="scalebar", at=[660, 470], drawing=name)
        _sheet(s, "A-601", "Rooms")
        from kimbim import sheets as SH         # the tool cannot merge equal rows yet (root finding F32)
        json.loads(SH.place_schedule("A-601", rooms, 30, 30, 200.0, "true"))


STAGES = {"setup": setup, "existing": existing, "program": program, "options": options, "life": life,
          "documents": documents}

if __name__ == "__main__":
    sys.modules["build"] = sys.modules["__main__"]           # the revision stages import this file as "build"
    import importlib.util as _u
    _spec = _u.spec_from_file_location("revision_stages", HERE / "review.py")
    _mod = _u.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
    STAGES.update(_mod.STAGES)
    with Studio("bahia-capurro", "Bahía Capurro") as studio:
        studio.load_grid(SITE / "context")
        for stage in sys.argv[1:]:
            STAGES[stage](studio)
