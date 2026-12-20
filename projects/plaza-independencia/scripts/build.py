"""Plaza Independencia, "Plaza of shade": the NicBim model, milestone by milestone.

    tools/nbkit/run projects/plaza-independencia/scripts/build.py STAGE [STAGE...]

Stages: setup, existing, program, options, life, documents. Each stage is one NicBim version; the options stage
makes the design that was not chosen (one large canopy over the centre) as a NicBim design option.

Geometry: the plaza, its lawns, fountains, palms and the mausoleum come from OpenStreetMap (site/site.json), in
local metres round the anchor (UTM 21S, x east, y north). The plaza is designed in its own grid: u along the
main axis, from the Puerta de la Ciudadela (west) to Avenida 18 de Julio (east), v to the north; the origin is
the Artigas monument. F(u, v) maps grid metres to local metres.
"""
from __future__ import annotations

import json
import math
import pathlib
import random
import sys

from shapely.geometry import Point, Polygon

try:
    from nbkit import Studio
except ImportError:  # the tools environment (outputs.py finish/booklet) reads the geometry only
    Studio = None

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parent
SITE = PROJECT / "site"
IDENT = json.loads((PROJECT / "identity.json").read_text())
site = json.loads((SITE / "site.json").read_text())

ORIGIN = (-2.0, -4.0)                 # the Artigas monument, in the middle of the mausoleum
ANGLE = 4.658                         # the plaza's long sides, north of east
CA, SA = math.cos(math.radians(ANGLE)), math.sin(math.radians(ANGLE))
LEVELS = [("Mausoleum", -5.0), ("Ground", 0.0)]
AXIS = 11.0                           # the main axis stays open: nothing new within 11 m of v = 0
CROSS = 9.0                           # the cross axis (Ciudadela and Florida streets) stays open too
BAND_N = (37.6, 44.0)                 # the paved bands along the long sides: shade, benches and chairs
BAND_S = (-41.8, -35.4)
SPANS = [(-66.0, -CROSS - 3.0), (CROSS + 3.0, 66.0)]   # the shade structures, each side of the cross axis
GATE_U = -96.5                        # the Puerta de la Ciudadela, at the west end of the axis
rnd = random.Random(1837)


def F(u, v):
    return [round(ORIGIN[0] + u * CA - v * SA, 3), round(ORIGIN[1] + u * SA + v * CA, 3)]


def G(x, y):
    dx, dy = x - ORIGIN[0], y - ORIGIN[1]
    return dx * CA + dy * SA, -dx * SA + dy * CA


def FR(u0, v0, u1, v1):
    return [F(u0, v0), F(u1, v0), F(u1, v1), F(u0, v1)]


def area(name=None, kind=None):
    return [a["outline"] for a in site["areas"] if (name is None or a.get("name") == name)
            and (kind is None or a.get("kind") == kind)]


PLAZA = area("Plaza Independencia")[0]
PLAZA_G = Polygon([G(*p) for p in PLAZA]).buffer(0)
LAWNS = [o for o in area(kind="grass") if Polygon(o).area > 30
         and PLAZA_G.contains(Polygon([G(*p) for p in o]).buffer(0).centroid)]
FOUNTAINS = [Polygon(o).centroid.coords[0] for o in area(kind="water")]
MAUSOLEUM = area("Mausoleo a José Gervasio Artigas")[0][:-1]
PALMS = [t for t in site["trees"] if PLAZA_G.contains(Point(G(*t)))]     # Thays' palms (OpenStreetMap trees)


def ring(points, simplify=0.0):
    p = Polygon(points).buffer(0)
    if simplify:
        p = p.simplify(simplify)
    return [list(c) for c in list(p.exterior.coords)[:-1]]


def wall(s, level, a, b, height, type, name=None):
    g = s.wall(level, F(*a), F(*b), height=height, type=type, join=False)
    if name:
        s.t("elements.rename", elements=[g], name=name)
    return g


def box_walls(s, level, u0, v0, u1, v1, height, type, name=None):
    pts = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    return [wall(s, level, a, b, height, type, name) for a, b in zip(pts, pts[1:] + pts[:1])]


def typed(cls, type_name):
    """GlobalIds of the elements of a class whose type has this name."""
    from kimbim import app_bridge as B
    return [e.GlobalId for e in B._model.by_type(cls)
            if any((r.RelatingType.Name or "") == type_name for r in e.IsTypedBy or ())]


def horseman(s, level, base):
    """The bronze horseman on the pedestal, as simple masses: legs, body, neck, head, tail and the rider."""
    parts = [((-2.2, -0.75, -1.7, -0.25), 2.6, 2.6), ((-2.2, 0.25, -1.7, 0.75), 2.6, 2.6),
             ((1.7, -0.75, 2.2, -0.25), 2.6, 2.6), ((1.7, 0.25, 2.2, 0.75), 2.6, 2.6),
             ((-2.6, -0.9, 2.6, 0.9), 1.8, 4.4), ((2.2, -0.5, 3.4, 0.5), 1.6, 5.8),
             ((3.0, -0.4, 4.4, 0.4), 0.8, 6.2), ((-3.2, -0.2, -2.6, 0.2), 1.6, 4.0),
             ((-0.6, -1.1, 0.4, 1.1), 0.8, 5.2), ((-0.6, -0.6, 0.4, 0.6), 2.2, 6.6),
             ((-0.4, -0.35, 0.2, 0.35), 0.7, 7.3)]
    return [s.slab(level, FR(*r), type=f"Bronze {round(t * 1000)}", offset=round(base + top, 2))
            for r, t, top in parts]


def bench(s, level, u0, v0, u1, v1, top=0.45, type="Stone bench 450"):
    return s.slab(level, FR(u0, v0, u1, v1), type=type, offset=round(top, 3))


# ---------------------------------------------------------------- stages

def setup(s: Studio):
    with s.milestone("M0 Site, identity and levels",
                     "Georeferenced on the real plaza (UTM 21S), terrain from Copernicus heights graded round "
                     "the plaza, Ciudad Vieja and the Centro from OpenStreetMap: buildings, streets, sidewalks, "
                     "street trees, parked cars and people. The Civic calm identity: Cormorant Garamond and "
                     "Source Sans 3, Civic print pens, surfaces, materials, types."):
        s.info(number="PLZ-01", name="Plaza Independencia", client="Spiculo",
               address="Plaza Independencia, Ciudad Vieja, Montevideo")
        s.levels(LEVELS)
        s.identity(IDENT)
        s.settings(sheet_paper="A1", scales=[1000, 500, 250, 200, 100, 50, 20])
        ter = json.loads((SITE / "context" / "terrain.json").read_text())
        s.georeference(site, ter["zero"])
        t = s.terrain("Ground", ter["points"], name="Centro ground")
        s.surface([t], "Ground")
        s.context(SITE / "context", level="Ground")
        place = json.loads((SITE / "context" / "placements.json").read_text())
        for x, y, z in place["trees"]:
            s.place_at(rnd.choice(["plane_tree_1", "plane_tree_2", "plane_tree_3", "ash_1"]), "Ground", x, y, z,
                       rnd.uniform(0, 360))
        cars = ["sedan", "suv", "taxi", "hatchback_sports", "van", "taxi", "sedan"]
        for x, y, z, a in place["cars"]:
            s.place_at(rnd.choice(cars), "Ground", x, y, z, a - 90)


STAIRS = [(-16.2, -25.4), (16.2, 25.4)]        # the mausoleum's two stairs, west and east, along the axis
HALL = (-26.0, -9.0, 26.0, 9.0)                 # the mausoleum: a long hall under the monument and the axis
TOILETS = (68.0, -38.0, 82.0, -28.5)            # the old public toilets, under the south-east lawn


def existing(s: Studio):
    with s.milestone("M1 The plaza as it stands (existing)",
                     "The plaza today: granite paving on its real outline, Thays' four lawns with their palms, the "
                     "four fountains, the Artigas monument on its granite base, the mausoleum under it with its "
                     "two stairs, the old public toilets (closed) and the Puerta de la Ciudadela. Status: existing."):
        g, m, made = "Ground", "Mausoleum", []
        paving = s.slab(g, PLAZA[:-1] if PLAZA[0] == PLAZA[-1] else PLAZA, type="Granite paving 150",
                        offset=0.03)                  # just above the graded terrain, which is flat at 0
        made.append(paving)
        for o in LAWNS:
            made.append(s.slab(g, ring(o), type="Lawn 300", offset=0.12))
        for x, y in FOUNTAINS:                       # round basins, 6 m across
            c = G(x, y)
            pts = [(c[0] + 3.0 * math.cos(math.radians(a)), c[1] + 3.0 * math.sin(math.radians(a))) for a in range(0, 360, 30)]
            made += [wall(s, g, a, b, 0.55, "Basin wall 300", "Fountain basin") for a, b in zip(pts, pts[1:] + pts[:1])]
            made.append(s.slab(g, [F(*p) for p in pts], type="Water 50", offset=0.4))
        # the monument: a granite square, raised 0.6 m, with the base and the bronze horseman in the middle
        sq = [G(x, y) for x, y in MAUSOLEUM]
        us, vs = [p[0] for p in sq], [p[1] for p in sq]
        u0, v0, u1, v1 = min(us), min(vs), max(us), max(vs)
        made.append(s.slab(g, FR(u0, v0, u1, v1), type="Plinth 600", offset=0.6))
        for (a, b) in (((u0, v0), (u1, v0)), ((u1, v1), (u0, v1))):     # parapets on the north and south sides
            made.append(wall(s, g, (a[0], a[1]), (b[0], b[1]), 1.5, "Parapet 400", "Monument parapet"))
        for k, (hu, hv) in enumerate(((7.5, 5.5), (6.0, 4.2))):        # two granite steps under the base
            made.append(s.slab(g, FR(-hu, -hv, hu, hv), type="Plinth 600", offset=round(1.2 + 0.6 * k, 2)))
        made += box_walls(s, g, -4.0, -2.6, 4.0, 2.6, 10.0, "Granite wall 600", "Monument base")
        made.append(s.slab(g, FR(-4.6, -3.2, 4.6, 3.2), type="Pedestal cap 800", offset=10.8))
        made += horseman(s, g, 10.8)
        # the mausoleum under it: a hall 24 x 18 m, 4.6 m high, reached by two stairs along the axis
        made.append(s.slab(m, FR(*HALL), type="Floor 300"))
        made += box_walls(s, m, *HALL, 4.7, "Stone wall 600", "Mausoleum wall")
        made.append(s.slab(m, FR(-1.5, -1.0, 1.5, 1.0), type="Plinth 600", offset=1.0))   # the urn
        for u in (-20.0, -11.0, 5.0, 14.0):                 # stone benches along the long walls
            for v in (-8.3, 7.7):
                made.append(bench(s, m, u, v, u + 6.0, v + 0.6))
        for a, b in STAIRS:
            made += s.t("create.stair", level=m, start=F(a, -1.6), end=F(b, -1.6), width=3.2,
                        height=5.0)["guids"]
            lo, hi = sorted((a, b))
            s.t("create.slab_opening", slab=paving, points=FR(lo - 0.2, -3.4, hi + 0.2, 0.2))
            made += s.t("create.railing", level=g, points=[F(lo, 0.4), F(hi, 0.4)], height=1.1)["guids"]
            made += s.t("create.railing", level=g, points=[F(lo, -3.6), F(hi, -3.6)], height=1.1)["guids"]
        # the old public toilets, under the south-east lawn, closed today; their stair stays
        u0, v0, u1, v1 = TOILETS
        made.append(s.slab(m, FR(*TOILETS), type="Floor 300", offset=1.4))
        made += box_walls(s, m, *TOILETS, 3.2, "Stone wall 600", "Toilets wall")
        made += s.t("create.stair", level=m, start=F(u0 + 1.4, v1 - 1.0), end=F(u0 + 1.4, v0 + 1.0), width=1.8,
                    height=3.6)["guids"]
        for slab in [paving] + typed("IfcSlab", "Lawn 300"):
            try:
                s.t("create.slab_opening", slab=slab, points=FR(u0 + 0.3, v0 + 0.5, u0 + 2.6, v1 - 0.5))
            except Exception:  # noqa: BLE001 - the stair is under one of them only
                pass
        # the Puerta de la Ciudadela: the 1746 gate, all that is left of the citadel's walls
        u = GATE_U
        for v0, v1 in ((-8.0, -2.1), (2.1, 8.0)):        # two stone piers each side of the 4.2 m passage
            made.append(wall(s, g, (u, v0), (u, v1), 9.0, "Stone wall 1200", "Puerta de la Ciudadela"))
        made.append(s.slab(g, FR(u - 0.6, -2.1, u + 0.6, 2.1), type="Lintel 2800", offset=9.0))
        for v in (-6.6, -3.0, 3.0, 6.6):                 # pilasters on both faces
            for d in (-1, 1):
                made.append(wall(s, g, (u + d * 0.6, v), (u + d * 1.0, v), 8.6, "Stone wall 1200", "Gate pilaster"))
        made.append(s.slab(g, FR(u - 1.4, -8.6, u + 1.4, 8.6), type="Cornice 400", offset=9.4))
        made.append(s.slab(g, FR(u - 0.8, -4.6, u + 0.8, 4.6), type="Cornice 400", offset=10.0))
        made.append(s.slab(g, FR(u - 0.8, -2.6, u + 0.8, 2.6), type="Cornice 400", offset=10.6))
        s.status(made, "existing")
        palms = [s.place_at(rnd.choice(["palm_tall", "palm_1", "palm_2", "palm_tall"]), g, x, y, 0.12, rnd.uniform(0, 360))
                 for x, y in PALMS]
        s.status(palms, "existing")


def shade(s, side):
    """A light shade structure on one long side: ochre steel frames every 6 m, slats across."""
    v0, v1 = BAND_N if side > 0 else BAND_S
    made, slats = [], []
    for a, b in SPANS:
        us = [a + 6.0 * k for k in range(int((b - a) // 6) + 1)]
        for u in us:
            for v in (v0 + 0.6, v1 - 0.6):
                made.append(s.column("Ground", F(u, v), 4.2))
            made.append(s.beam("Ground", F(u, v0 + 0.3), F(u, v1 - 0.3), top=4.2))
        for v in (v0 + 0.6, v1 - 0.6):
            made.append(s.beam("Ground", F(a, v), F(us[-1], v), top=4.0))
        u = a + 0.2
        while u < us[-1] - 0.1:
            slats.append(s.slab("Ground", FR(u, v0, u + 0.14, v1), type="Shade slat 60", offset=4.3))
            u += 0.55
    s.material(made, "Ochre steel")
    return made + slats


def program(s: Studio):
    with s.milestone("M2 Shade, water and seats",
                     "Light ochre shade structures and long granite benches along the two long sides, outside "
                     "the axis; rows of jacarandas and tipas at the edges; a shallow water plate with mist rings "
                     "round each fountain; ramps and a lift down to the mausoleum; the old toilets reopened with "
                     "a glass lift pavilion; a kiosk. The view from 18 de Julio to the Puerta stays open. New "
                     "work: status new."):
        g, m, made = "Ground", "Mausoleum", []
        for side in (1, -1):
            made += shade(s, side)
            v0, v1 = BAND_N if side > 0 else BAND_S
            vb = v0 + 0.4 if side > 0 else v1 - 1.0                  # benches on the lawn side, under the shade
            for a, b in SPANS:
                for k in range(int((b - a) // 12)):
                    made.append(bench(s, g, a + 12 * k + 1.0, vb, a + 12 * k + 11.0, vb + 0.6))
        # water plates round the fountains: the lawn opens, a film of water flush with the paving, mist rings
        lawns = typed("IfcSlab", "Lawn 300")
        for x, y in FOUNTAINS:
            c = G(x, y)
            plate = [(c[0] + 8.0 * math.cos(math.radians(a)), c[1] + 6.0 * math.sin(math.radians(a))) for a in range(0, 360, 20)]
            for lg in lawns:
                try:
                    s.t("create.slab_opening", slab=lg, points=[F(*p) for p in plate])
                except Exception:  # noqa: BLE001 - the plate is in one lawn only
                    pass
            made.append(s.slab(g, [F(*p) for p in plate], type="Water 50", offset=0.03))
            mist = [(c[0] + 5.4 * math.cos(math.radians(a)), c[1] + 4.2 * math.sin(math.radians(a))) for a in range(0, 360, 30)]
            made += [wall(s, g, a, b, 0.25, "Mist rail 100", "Mist ring") for a, b in zip(mist, mist[1:] + mist[:1])]
        # step-free: ramps up to the monument square on its north and south sides, a lift to the mausoleum
        sq = [G(x, y) for x, y in MAUSOLEUM]
        vs = [p[1] for p in sq]
        for v, d in ((max(vs), 1), (min(vs), -1)):
            made += s.t("create.ramp", level=g, start=F(-6.0, v + d * 10.6), end=F(-6.0, v + d * 0.6), width=2.0,
                        height=0.6, slope=6)["guids"]
        made += box_walls(s, m, 17.0, 3.0, 19.4, 5.4, 5.0, "Core wall 250", "Mausoleum lift")
        made += box_walls(s, g, 16.6, 2.6, 19.8, 5.8, 3.0, "Glass wall 60", "Mausoleum lift")
        made.append(s.slab(g, FR(16.3, 2.3, 20.1, 6.1), type="Roof 200", offset=3.0))
        # the toilets reopen: a glass pavilion over a new lift, beside the old stair
        u0, v0, u1, v1 = TOILETS
        made += box_walls(s, m, u1 - 4.0, v1 - 4.0, u1 - 1.0, v1 - 1.0, 5.0, "Core wall 250", "Toilets lift")
        made += box_walls(s, g, u1 - 4.6, v1 - 4.6, u1 - 0.4, v1 - 0.4, 3.0, "Glass wall 60", "Toilets pavilion")
        made.append(s.slab(g, FR(u0 - 0.6, v1 - 5.2, u1 + 0.2, v1 + 0.2), type="Roof 200", offset=3.0))
        made.append(wall(s, m, (u0 + 3.0, (v0 + v1) / 2), (u1 - 5.0, (v0 + v1) / 2), 2.6, "Partition 150"))
        # a kiosk under the north shade, at the west end, with tables round it
        made += box_walls(s, g, -72.0, 38.6, -66.0, 42.6, 2.8, "Glass wall 60", "Kiosk")
        made.append(s.slab(g, FR(-73.0, 37.6, -65.0, 43.6), type="Canopy 300", offset=3.0))
        rooms = [(m, (0, 4), "Mausoleum"), (m, (74, -36), "Toilets")]
        for level, at, name in rooms:
            try:
                s.room(level, F(*at), name)
            except Exception as ex:  # noqa: BLE001
                print("room skipped:", level, name, str(ex)[:100])
        s.status(made, "new")


OPTIONS = {"canopy": "Option B - one canopy over the centre"}


def options(s: Studio):
    with s.option(OPTIONS["canopy"]):
        with s.milestone(f"M2 {OPTIONS['canopy']}",
                         "One large light canopy, 64 x 44 m, on twelve slim columns over the monument and the "
                         "middle of the plaza, 11 m high (docs/options.md)."):
            made = []
            for u in (-32.0, -10.7, 10.7, 32.0):
                for v in (-22.0, 0.0, 22.0):
                    if v != 0.0:
                        made.append(s.column("Ground", F(u, v), 11.0))
            for v in (-22.0, 22.0):
                made.append(s.beam("Ground", F(-32.0, v), F(32.0, v), top=11.0))
            for u in (-32.0, -10.7, 10.7, 32.0):
                made.append(s.beam("Ground", F(u, -22.0), F(u, 22.0), top=11.0))
            u = -32.0
            while u < 32.0:
                made.append(s.slab("Ground", FR(u, -22.0, u + 0.2, 22.0), type="Shade slat 60", offset=11.2))
                u += 0.8
            s.material(made[:-1], "Ochre steel")
            s.status(made, "new")


# ---------------------------------------------------------------- life

def life(s: Studio):
    with s.milestone("M3 Life in the plaza",
                     "Jacarandas and tipas along the edges; movable chairs and small tables under the shade and "
                     "the palms; children at the water plates; people on the benches, round the monument and on "
                     "the axis; low lamps along the paths; café tables at the kiosk."):
        g = "Ground"
        sitting = [k for k in s.catalogue if k.endswith("_sitting")]
        ppl = [k for k, v in s.catalogue.items() if v["kind"] == "person" and "sitting" not in k]
        kids = ["child_casual", "child_hoodie"]

        def crowd(zone, n, z=0.0, who=None):
            u0, v0, u1, v1 = zone
            for _ in range(n):
                s.place_at(rnd.choice(who or ppl), g, *F(rnd.uniform(u0, u1), rnd.uniform(v0, v1)), z, rnd.uniform(0, 360))
        # trees: a row along each edge, outside the shade, none on the axes
        for side, v in ((1, BAND_N[1] + 1.6), (-1, BAND_S[0] - 1.4)):
            for u in range(-78, 80, 8):
                if abs(u) < CROSS:
                    continue
                if PLAZA_G.buffer(-0.8).contains(Point(u, v)):
                    s.place_at(rnd.choice(["jacaranda_1", "jacaranda_2", "ash_2"]), g, *F(u, v), 0.0, rnd.uniform(0, 360))
        for u, v in ((-80, 30), (-80, -30), (80, 30), (80, -30), (-82, 20), (-82, -22), (82, 20), (83, -22)):
            s.place_at(rnd.choice(["jacaranda_1", "ceibo_1", "ceibo_2"]), g, *F(u, v), 0.0, rnd.uniform(0, 360))
        # movable chairs and tables under the shade and the palms
        for side in (1, -1):
            v0, v1 = BAND_N if side > 0 else BAND_S
            for a, b in SPANS:
                u = a + 3.0
                while u < b - 2:
                    vm = (v0 + v1) / 2 + rnd.uniform(-1.0, 1.0)
                    s.place_at("tableRound", g, *F(u, vm), 0.0)
                    for k in range(rnd.choice((2, 3))):
                        ang = rnd.uniform(0, 360)
                        s.place_at("chair", g, *F(u + 0.8 * math.cos(math.radians(ang)), vm + 0.8 * math.sin(math.radians(ang))),
                                   0.0, ang + ANGLE + 90)
                    u += rnd.uniform(4.5, 7.0)
            crowd((SPANS[0][0], v0, SPANS[0][1], v1), 10, who=sitting)
            crowd((SPANS[1][0], v0, SPANS[1][1], v1), 10, who=sitting)
            crowd((-80, v0, 80, v1), 10)
        for x, y in PALMS[::3]:                       # a few chairs moved under the palms
            u, v = G(x, y)
            for k in range(2):
                s.place_at("chair", g, *F(u + 1.2 + k, v + 0.8), 0.12, rnd.uniform(0, 360))
        # children at the water, people round the monument and on the axis
        for x, y in FOUNTAINS:
            u, v = G(x, y)
            crowd((u - 6, v - 4, u + 6, v + 4), 5, who=kids)
            crowd((u - 8, v - 6, u + 8, v + 6), 3)
        crowd((-30, -AXIS + 2, 30, AXIS - 2), 24)
        crowd((-90, -AXIS, -30, AXIS), 18)
        crowd((30, -AXIS, 92, AXIS), 22)
        crowd((-AXIS, -36, AXIS, 36), 14)
        crowd((-80, -34, 80, 34), 20)
        # benches on the axis edges, round the lawns: the old ones stay; lamps along the paths
        for u in range(-84, 88, 14):
            for v in (-AXIS - 1.0, AXIS + 1.0):
                if abs(u) > 18:
                    s.place_at("street_lamp_01", g, *F(u, v), 0.0, ANGLE)
        for side in (1, -1):
            v0, v1 = BAND_N if side > 0 else BAND_S
            for u in range(-60, 64, 12):
                s.place_at("street_lamp_01", g, *F(u + 3.0, v1 + 0.8 if side > 0 else v0 - 0.8), 0.0, ANGLE)
        for u, v in ((-74, 36.6), (-64, 36.8), (-69, 35.8), (-62, 41.0)):
            s.place_at("outdoor_table_chair_set_01", g, *F(u, v), 0.0, rnd.uniform(0, 90))
        crowd((-74, 35.5, -62, 42.0), 6, who=sitting)
        for _ in range(14):                                 # visitors in the mausoleum
            s.place_at(rnd.choice(ppl), "Mausoleum", *F(rnd.uniform(-22, 22), rnd.uniform(-6, 6)), 0.0,
                       rnd.uniform(0, 360))
        place = json.loads((SITE / "context" / "placements.json").read_text())
        for x, y, z, a in place["people"]:
            s.place_at(rnd.choice(ppl), g, x, y, z, a)


# ---------------------------------------------------------------- documents

VEHICLES = {"sedan", "suv", "taxi", "hatchback_sports", "van", "suv_luxury", "delivery", "truck"}
PLANS = [("Ground", "Ground"), ("Mausoleum", "Mausoleum")]
SECTIONS = {  # name: (grid line start, end, depth m, z range)
    "Section A-A": ((-104, -1.2), (98, -1.2), 4, (-6, 17)),
    "Section B-B": ((52, -56), (52, 56), 4, (-6, 10)),
}
ELEVATIONS = {"South elevation": ((-104, -60), (98, -60), 120)}
DETAIL = ("Shade section", (42, -46), (42, -31), 1.0)       # through a frame of the south shade, at 1:50


def _box(u0, v0, u1, v1, z0=0.0, z1=0.0):
    return [F(u, v) + [z] for u in (u0, u1) for v in (v0, v1) for z in (z0, z1)]


def _sheet(s, number, title, purpose="Civic presentation", paper="A1"):
    s.sheet(number, title, paper=paper, purpose=purpose)
    s.title_block(number, project="Plaza Independencia: plaza of shade", project_number="PLZ-01",
                  client="Intendencia de Montevideo", address="Plaza Independencia, Ciudad Vieja, Montevideo",
                  date="December 2026", issued="Concept design", revision="C1")
    return number


def site_plan_png():
    sys.path.insert(0, str(PROJECT.parents[1] / "tools" / "geo"))
    import map as M

    style = {**json.loads((SITE / "map-style.json").read_text()), "size_mm": [800, 500],
             "extent": [-400, -250, 400, 250], "scale_bar": 50}
    return M.to_png(M.render(site, style), SITE / "context" / "site-plan-1000.png", dpi=200, font="Source Sans 3")


def hidden_sets(s):
    from kimbim import app_bridge as B
    context = [e.GlobalId for e in B._model.by_type("IfcBuildingElementProxy") if (e.Name or "").startswith("Context ")]
    cars = [e.GlobalId for e in B._model.by_type("IfcProduct") if e.IsTypedBy and any(
        (r.RelatingType.Tag or "") in VEHICLES for r in e.IsTypedBy)]
    people = [e.GlobalId for e in B._model.by_type("IfcProduct") if e.IsTypedBy and any(
        (r.RelatingType.Tag or "") in s.catalogue and s.catalogue[r.RelatingType.Tag]["kind"] == "person"
        for r in e.IsTypedBy)]
    terrain = [e.GlobalId for e in B._model.by_type("IfcGeographicElement")]
    return context, cars, people, terrain


def documents(s: Studio):
    with s.milestone("M4 Drawings and sheets",
                     "The plaza plan and the mausoleum level at 1:250, the long and cross sections and the south "
                     "elevation at 1:250, the site plan at 1:1000, the existing and demolition plan, the shade "
                     "section at 1:50 and the surface schedule, on A1 sheets in the Civic print pen set."):
        s.t("project.set_settings", changes={"sun": IDENT["sun"]})
        for name, d in s.drawings().items():
            if d["kind"] == "elevation" and d.get("auto"):
                s.t("drawings.delete", drawing=name)
        context, cars, people, terrain = hidden_sets(s)
        for level, _ in PLANS:
            name = f"{level} Floor Plan"
            s.t("drawings.set_scale", drawing=name, scale=250 if level == "Ground" else 200)
            s.hide_in([name], terrain + context + cars)
            s.crop_world(name, _box(-100, -52, 95, 52) if level == "Ground" else _box(-30, -42, 86, 12), margin=3)
        for name, (a, b, depth, (z0, z1)) in SECTIONS.items():
            s.section(name, [F(*a), F(*b)], scale=250, depth=depth)
            s.hide_in([name], context + cars + terrain)
            s.crop_world(name, [F(*a) + [z0], F(*b) + [z1]], margin=4)
        for name, (a, b, depth) in ELEVATIONS.items():
            s.elevation(name, [F(*a), F(*b)], scale=250, depth=depth)
            s.hide_in([name], context + cars + people + terrain)
            s.crop_world(name, [F(*a) + [-1], F(*b) + [17]], margin=4)
        name, a, b, depth = DETAIL
        s.section(name, [F(*a), F(*b)], scale=50, depth=depth)
        s.hide_in([name], context + cars + terrain)
        s.crop_world(name, [F(*a) + [-1.0], F(*b) + [5.5]], margin=4)
        s.t("drawings.detail", drawing=name, level="fine")
        surfaces = s.t("schedules.save", name="Surfaces", classes=["IfcSlab"],
            fields=[{"source": "info", "name": "type", "label": "Surface"},
                    {"source": "quantity", "name": "area", "label": "Area m²"}],
            group_by=["info:type"], sort=[{"field": {"source": "info", "name": "type"}}])["id"]

        _sheet(s, "A-100", "Site plan")
        s.t("sheets.place_picture", sheet="A-100", path=str(site_plan_png()), at=[20, 20], width=800)
        _sheet(s, "A-101", "Plaza plan")
        s.put("A-101", "Ground Floor Plan", (20, 20), 250)
        s.t("sheets.place_symbol", sheet="A-101", kind="north", at=[800, 40])
        s.t("sheets.place_symbol", sheet="A-101", kind="scalebar", at=[620, 500], drawing="Ground Floor Plan")
        _sheet(s, "A-102", "Mausoleum and toilets")
        s.put("A-102", "Mausoleum Floor Plan", (80, 90), 200)
        s.t("sheets.place_symbol", sheet="A-102", kind="north", at=[800, 40])
        _sheet(s, "A-201", "Sections and elevation")
        s.put("A-201", "Section A-A", (20, 20), 250)
        s.put("A-201", "South elevation", (20, 170), 250)
        s.put("A-201", "Section B-B", (20, 320), 250)
        s.t("sheets.place_symbol", sheet="A-201", kind="scalebar", at=[620, 520], drawing="Section A-A")
        _sheet(s, "A-401", "Existing and demolition", purpose="Civic renovation")
        s.put("A-401", "Ground Floor Plan", (20, 20), 250)
        s.t("sheets.place_legend", sheet="A-401")
        _sheet(s, "A-501", "Shade section")
        s.put("A-501", name, (140, 60), 50)
        s.t("sheets.place_symbol", sheet="A-501", kind="scalebar", at=[660, 470], drawing=name)
        _sheet(s, "A-601", "Surfaces")
        from kimbim import sheets as SH         # the tool cannot merge equal rows yet (root finding F32)
        json.loads(SH.place_schedule("A-601", surfaces, 30, 30, 200.0, "true"))


STAGES = {"setup": setup, "existing": existing, "program": program, "options": options, "life": life,
          "documents": documents}

if __name__ == "__main__":
    with Studio("plaza-independencia", "Plaza Independencia") as studio:
        studio.load_grid(SITE / "context") if (SITE / "context" / "terrain.json").exists() else None
        for stage in sys.argv[1:]:
            STAGES[stage](studio)
