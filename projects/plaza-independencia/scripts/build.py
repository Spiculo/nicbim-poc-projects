"""Plaza Independencia, "Plaza of shade", revision C2: the NicBim model, milestone by milestone.

    pixi run python -I projects/plaza-independencia/scripts/build.py context    # writes site/context.json
    tools/nbkit/run projects/plaza-independencia/scripts/build.py STAGE [STAGE...]

Stages: setup, existing, program, options, life, documents. Each stage is one NicBim version; the options stage makes the
design that was not chosen (one large canopy over the centre) as a NicBim design option.

Revision C2 starts again (decision I13). The plaza as it stands now follows the aerial photograph and the terrain model of
IDEuy (2017), OpenStreetMap and the published descriptions of the mausoleum: the sunken court with its two side stairs, the
crypt, the skylight pyramid, the shaped fountains, the two old kiosks, the paving pattern and the planted strips. The new
work is light and can be taken away: nothing is dug, because remains of the citadel lie under the paving.

Geometry: the plaza is designed in its own grid: u along the main axis, from the Puerta de la Ciudadela (west) to Avenida
18 de Julio (east), v to the north. F(u, v) maps grid metres to local metres (UTM 21S round the anchor). The project zero is
the paving, 21.00 m above sea level.
"""
from __future__ import annotations

import json
import math
import pathlib
import random
import subprocess
import sys

from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

try:
    from nbkit import Studio
except ImportError:  # the tools environment (context, outputs.py finish/booklet) reads the geometry only
    Studio = None

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parent
SITE = PROJECT / "site"
IDENT = json.loads((PROJECT / "identity.json").read_text())
site = json.loads((SITE / "site.json").read_text())

ORIGIN = (-2.0, -4.0)
ANGLE = 4.658                         # the plaza's long sides, north of east
CA, SA = math.cos(math.radians(ANGLE)), math.sin(math.radians(ANGLE))
ZERO = 21.0
COURT, TOILET = -7.0, -3.6            # the mausoleum's floor and the old toilets' floor
LEVELS = [("Mausoleum", COURT), ("Toilets", TOILET), ("Ground", 0.0)]
TOP = 0.03                            # the paving's surface

# the monument, from the photograph: a bank on three sides, a sunken court, two stairs, a platform (u0, v0, u1, v1)
SQUARE = (-17.0, -14.5, 14.3, 15.8)
PIT = (-14.2, -12.9, 14.3, 14.0)      # everything below the paving inside the banks
PLATFORM = (-7.3, -8.7, 14.3, 9.8)
STATUE = (3.6, 0.55)
CRYPT = (-45.0, -13.2, -16.0, 14.3)   # under the paving, west of the court: 29 x 27.5 m (published: 728 m2)
PYRAMID = (-38.9, -3.7, -31.6, 4.0)
LIFT = (-13.95, 12.0, -12.1, 13.85)   # new: a platform lift in the court's north-west corner
GATE = (-94.4, 7.3)                   # the Puerta de la Ciudadela
KIOSKS = [(-80.3, 12.6), (82.6, -9.6)]
WC_STAIR = (-78.2, -32.7, -71.5, -30.5)
WC_HALL = (-71.5, -34.6, -58.9, -26.0)
WC_NEW = (-71.8, -39.0, -67.0, -35.3)
# new: sixteen free-standing shade frames over the planted strips along the two long sides
FRAMES = [(u, -37.0) for u in (-57.0, -46.0, -35.0, -24.0, 27.0, 38.0, 49.0, 60.0)] + \
         [(u, 38.2) for u in (-62.0, -51.0, -40.0, -29.0, 27.0, 38.0, 49.0, 60.0)]
TREES = [(u, -37.0) for u in (-62.6, -51.5, -40.5, -29.5, 32.5, 43.5, 54.5, 66.0)] + \
        [(u, 38.2) for u in (-67.5, -56.5, -45.5, -34.5, 32.5, 43.5, 54.5, 66.0)]
CROSSINGS = [(9.5, -45.25, "S"), (12.5, 47.1, "N"), (-84.6, 5.5, "W"), (89.7, -11.0, "E")]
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
_grass = [o for o in area(kind="grass") if Polygon(o).area > 30 and PLAZA_G.contains(Polygon([G(*p) for p in o]).buffer(0).centroid)]
LAWNS = [o for o in _grass if Polygon(o).area > 200]
BEDS = [o for o in _grass if Polygon(o).area <= 200]                     # the two small flower squares on the axis
FOUNTAINS = [o for o in area(kind="water") if PLAZA_G.contains(Polygon([G(*p) for p in o]).buffer(0).centroid)]
TREES_NOW = [G(*t) for t in site["trees"] if PLAZA_G.contains(Point(G(*t)))]
BROADLEAF = [(-42.8, 34.4), (-35.0, 23.2), (-27.7, -31.3), (-45.4, -32.9), (29.0, -32.5), (37.6, 35.4), (34.4, -31.6)]


def context_config() -> dict:
    """The context choices: the plaza excluded; the ground lowered under the paving, the court, the crypt and the toilets."""
    under = [[list(F(*p)) for p in PLAZA_G.buffer(-2.5).exterior.coords][:-1], ZERO - 1.0, 2.0]
    pits = [[FR(CRYPT[0] - 3, -18, 18, 19), ZERO + COURT - 2.0, 1.0], [FR(-80.5, -37.5, -56, -23), ZERO + TOILET - 1.5, 1.0]]
    return {"radius": 340, "terrain_radius": 380, "exclude_buildings": [], "exclude_areas": [PLAZA], "zero": ZERO,
            "flatten": pits + [under], "cars": 2, "seed": 1837, "grade_step": 3.0}


if __name__ == "__main__" and sys.argv[1:] == ["context"]:
    (SITE / "context.json").write_text(json.dumps(context_config(), indent=1) + "\n")
    sys.exit()


# ---------------------------------------------------------------- helpers

def ring(points, simplify=0.0):
    p = Polygon(points).buffer(0)
    if simplify:
        p = p.simplify(simplify)
    return [list(c) for c in list(p.exterior.coords)[:-1]]


def wall(s, level, a, b, height, type, name=None, z=0.0):
    g = s.wall(level, F(*a), F(*b), height=round(height, 3), type=type, join=False)
    if abs(z) > .004:
        s.t("elements.move", elements=[g], dz=round(z, 3))
    if name:
        s.t("elements.rename", elements=[g], name=name)
    return g


def box_walls(s, level, u0, v0, u1, v1, height, type, name=None, z=0.0):
    pts = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    return [wall(s, level, a, b, height, type, name, z) for a, b in zip(pts, pts[1:] + pts[:1])]


def slab(s, level, pts, type, top=0.0, name=None):
    g = s.slab(level, [F(*p) for p in pts], type=type, offset=round(top, 3))
    if name:
        s.t("elements.rename", elements=[g], name=name)
    return g


def rect(u0, v0, u1, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def rail(s, level, pts, z=0.0, height=1.05):
    g = s.t("create.railing", level=level, points=[F(*p) for p in pts], height=height)["guids"]
    if abs(z) > .004:
        s.t("elements.move", elements=g, dz=round(z, 3))
    return g


def solid(s, level, name, surface, faces):
    """A closed shape that slabs and walls cannot make (sloped stone, a pyramid): faces as lists of (u, v, z), as one mesh."""
    v, f = [], []
    for face in faces:
        n = len(v)
        v += [(*F(p[0], p[1]), p[2]) for p in face]
        f += [(n + 1, n + k + 1, n + k + 2) for k in range(1, len(face) - 1)]
    path = SITE / "context" / (name.lower().replace(" ", "-") + ".obj")
    path.write_text("".join(f"v {x:.3f} {y:.3f} {z:.3f}\n" for x, y, z in v) + "".join(f"f {a} {b} {c}\n" for a, b, c in f))
    return s.mesh(level, path, name, surface)


def frustum(low, z0, high, z1):
    """The six faces of a block with a rectangle below and another above."""
    a, b = [(*p, z0) for p in rect(*low)], [(*p, z1) for p in rect(*high)]
    return [a[::-1], b] + [[a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]] for k in range(4)]


def octagon(c, r):
    return [(c[0] + r * math.cos(math.radians(22.5 + 45 * k)), c[1] + r * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]


def cut(s, slabs, pts):
    for g in slabs:
        try:
            s.t("create.slab_opening", slab=g, points=[F(*p) for p in pts])
        except Exception:  # noqa: BLE001 - the opening is under some of the slabs only
            pass


# ---------------------------------------------------------------- stages

def setup(s: Studio):
    with s.milestone("M0 Site, identity and levels",
                     "Georeferenced on the real plaza (UTM 21S). Terrain, buildings, roofs and trees round the plaza from the "
                     "national survey of 2017 (IDEuy), streets from OpenStreetMap. The Civic calm identity."):
        s.info(number="PLZ-01", name="Plaza Independencia", client="Spiculo",
               address="Plaza Independencia, Ciudad Vieja, Montevideo")
        s.levels(LEVELS)
        s.identity(IDENT)
        s.settings(sheet_paper="A1", scales=[1000, 500, 250, 200, 100, 50, 20])
        ter = json.loads((SITE / "context" / "terrain.json").read_text())
        s.georeference(site, ter["zero"])
        s.surface([s.terrain("Ground", ter["points"], name="Centro ground")], "Ground")
        s.context(SITE / "context", level="Ground")


def existing(s: Studio):
    with s.milestone("M1 The plaza as it stands (existing)",
                     "From the aerial photograph of 2017: the paving in light bands and dark fields, Thays' four lawns, the four "
                     "shaped fountains, 41 palms and trees, the planted strips along the long sides, two octagonal kiosks and two "
                     "flower squares. The mausoleum of 1977: granite banks on three sides, a sunken court reached by a stair on "
                     "each side of the monument, ten bronze doors, the crypt and its skylight pyramid. The old toilets under "
                     "the south-west lawn. The Puerta de la Ciudadela. Status: existing."):
        g, m, t, made = "Ground", "Mausoleum", "Toilets", []
        # paving: light granite on the whole plaza, dark fields 6 x 6 m between bands 2.1 m wide
        paving = slab(s, g, [G(*p) for p in PLAZA[:-1]], "Pale paving 150", TOP, "Paving")
        made.append(paving)
        green = unary_union([Polygon([G(*p) for p in o]).buffer(0) for o in LAWNS + BEDS])
        strips = [box(-67.0, -39.0, -18.6, -34.95), box(21.6, -39.0, 72.0, -34.95), box(-70.5, 36.0, -18.0, 40.4), box(21.6, 36.0, 74.0, 40.4)]
        out = unary_union([green, box(*SQUARE).buffer(.6), box(*PYRAMID).buffer(.3), box(*WC_STAIR).buffer(.6)] + strips + [Polygon(octagon(k, 3.0)) for k in KIOSKS])
        for i in range(-13, 12):
            for j in range(-6, 6):
                q = box(16.3 + 8.1 * i, 1.6 + 8.2 * j, 22.3 + 8.1 * i, 7.6 + 8.2 * j).intersection(PLAZA_G.buffer(-.9)).difference(out)
                for p in getattr(q, "geoms", [q]):
                    if p.geom_type == "Polygon" and p.area > 1.5:
                        made.append(slab(s, g, list(p.exterior.coords)[:-1], "Dark paving 20", TOP + .012, "Paving field"))
        pts = [G(*p) for p in PLAZA[:-1]]                                    # the kerb round the plaza
        made += [wall(s, g, a, b, 1.0, "Kerb 300", "Kerb", TOP - 1.0) for a, b in zip(pts, pts[1:] + pts[:1]) if math.dist(a, b) > .3]
        import reviewkit as R                                              # tools/nbkit/reviewkit.py
        R.ground_sheet(s, g, SITE / "context", "Street along the kerb", "Asphalt", PLAZA_G.buffer(5.0).difference(PLAZA_G.buffer(.14)), F, up=.05, step=3.0)
        for q in strips:
            made.append(slab(s, g, list(q.exterior.coords)[:-1], "Gravel 120", TOP + .015, "Planted strip"))
        lawns = [slab(s, g, [G(*p) for p in ring(o)], "Lawn 300", 0.14, "Lawn") for o in LAWNS]
        made += lawns + [slab(s, g, [G(*p) for p in ring(o)], "Lawn 300", 0.16, "Flower square") for o in BEDS]
        # the fountains, on their real outline
        for o in FOUNTAINS:
            q = Polygon([G(*p) for p in o]).buffer(0).simplify(.12)
            pts, c = list(q.exterior.coords)[:-1], q.centroid
            made += [wall(s, g, a, b, 0.62, "Basin wall 300", "Fountain basin", .1) for a, b in zip(pts, pts[1:] + pts[:1])]
            made += [slab(s, g, pts, "Fountain floor 200", 0.2), slab(s, g, pts, "Water 50", 0.5, "Fountain water")]
            for du, r, z in ((0, .8, .9), (0, .34, 1.45), (0, 1.0, 1.6), (0, .22, 2.1), (0, .55, 2.2), (-2.6, .5, .75), (-2.6, .75, .87), (2.6, .5, .75), (2.6, .75, .87)):
                made.append(slab(s, g, octagon((c.x + du, c.y), r), "Fountain stone 700" if r < .6 or z == .9 else "Fountain bowl 120", z, "Fountain bowls"))
        # ------------------------------------------------ the monument: banks, court, stairs, platform
        cut(s, [paving], rect(*SQUARE))
        u0, v0, u1, v1 = SQUARE
        pu0, pv0, pu1, pv1 = PIT
        lu0, lv0, lu1, lv1 = LIFT
        banks = frustum((u0, v0, pu0, v1), -.1, (u0 + 1.3, v0 + 1.0, pu0, v1 - 1.0), 1.1)                               # west
        banks += frustum((pu0, v0, u1, pv0), -.1, (pu0, v0 + 1.0, u1 - .5, pv0), 1.1)                                    # south
        banks += frustum((lu1 + .1, pv1, u1, v1), -.1, (lu1 + .1, pv1, u1 - .5, v1 - 1.0), 1.1)                          # north, east of the lift
        solid(s, g, "Monument banks", "Granite", banks)
        s.status([solid(s, g, "Bank stones taken down", "Granite", frustum((pu0, pv1, lu1 + .1, v1), -.1, (pu0, pv1, lu1 + .1, v1 - 1.0), 1.1))], "demolish")
        w = "Granite wall 600"
        a0, b0, a1, b1 = PLATFORM
        made += [wall(s, m, (a0 + .3, b0), (a0 + .3, b1), 8.3, w, "Court wall"), wall(s, m, (a0, b1 - .3), (a1, b1 - .3), 8.3, w, "Stair wall"),
                 wall(s, m, (a0, b0 + .3), (a1, b0 + .3), 8.3, w, "Stair wall"), wall(s, m, (a1 - .3, b0), (a1 - .3, b1), 8.3, w, "Platform wall"),
                 wall(s, m, (pu0, pv1 + .3), (pu1, pv1 + .3), 6.95, w, "Stair wall"), wall(s, m, (pu0, pv0 - .3), (pu1, pv0 - .3), 6.95, w, "Stair wall")]
        for p, q in (((pu1 + .3, pv0), (pu1 + .3, b0)), ((pu1 + .3, b1), (pu1 + .3, pv1))):
            made.append(wall(s, m, p, q, 6.9, w, "Stair wall"))
        made.append(slab(s, g, rect(a0, b0, a1, b1), "Dark granite 300", 1.3, "Monument platform"))
        made.append(slab(s, m, rect(pu0 - 1.8, pv0, a0, pv1), "Granite floor 300", 0.0, "Court"))
        made.append(slab(s, m, rect(a0, b1, a0 + 1.6, pv1), "Granite floor 300", 0.0, "Court"))
        made.append(slab(s, m, rect(a0, pv0, a0 + 1.6, b0), "Granite floor 300", 0.0, "Court"))
        for lo, hi in ((b1, pv1), (pv0, b0)):                              # each stair: 28 risers, a landing, 14 risers
            c = (lo + hi) / 2
            st = s.t("create.stair", level=m, start=F(-5.7, c), end=F(-0.2, c), width=hi - lo - .1, height=2.3333, riser=.1667, tread=.42, cut_slab=False)["guids"]
            made += st
            made.append(slab(s, m, rect(-.25, lo, 2.75, hi), "Granite floor 300", 2.3333, "Stair landing"))
            st = s.t("create.stair", level=m, start=F(2.7, c), end=F(14.2, c), width=hi - lo - .1, height=4.6967, riser=.1677, tread=.42, cut_slab=False)["guids"]
            s.t("elements.move", elements=st, dz=2.3333)
            made += st
        made += rail(s, g, [(a1 - .2, b1 - .15), (a0 + .15, b1 - .15), (a0 + .15, b0 + .15), (a1 - .2, b0 + .15)], 1.3)
        for v in (pv1 - .12, pv0 + .12):                                   # hand rails down the stairs, in short level lengths
            for k in range(8):
                made += rail(s, m, [(2.7 + 1.43 * k, v), (2.7 + 1.43 * (k + 1), v)], 2.33 + 4.7 * (k + .35) / 8, .95)
            for k in range(4):
                made += rail(s, m, [(-5.7 + 1.38 * k, v), (-5.7 + 1.38 * (k + 1), v)], 2.33 * (k + .35) / 4, .95)
        # the pedestal and the rider
        cu, cv = STATUE
        made += [slab(s, g, rect(cu - 6.6, cv - 4.6, cu + 6.6, cv + 4.6), "Dark granite 300", 1.6), slab(s, g, rect(cu - 6.0, cv - 4.0, cu + 6.0, cv + 4.0), "Dark granite 300", 1.9)]
        ped = frustum((cu - 4.6, cv - 2.9, cu + 4.6, cv + 2.9), 1.9, (cu - 4.3, cv - 2.6, cu + 4.3, cv + 2.6), 3.6)
        ped += frustum((cu - 4.0, cv - 2.35, cu + 4.0, cv + 2.35), 3.6, (cu - 3.6, cv - 1.95, cu + 3.6, cv + 1.95), 10.6)
        ped += frustum((cu - 4.0, cv - 2.3, cu + 4.0, cv + 2.3), 10.6, (cu - 4.1, cv - 2.4, cu + 4.1, cv + 2.4), 11.1)
        ped += frustum((cu - 3.5, cv - 1.7, cu + 3.5, cv + 1.7), 11.1, (cu - 3.4, cv - 1.6, cu + 3.4, cv + 1.6), 11.5)
        solids = [solid(s, g, "Monument pedestal", "Granite", ped)]
        reliefs = [((cu - 3.5, cv - 2.36, cu + 3.5, cv - 2.0), 4.6, 6.4), ((cu - 3.5, cv + 2.0, cu + 3.5, cv + 2.36), 4.6, 6.4)]
        solids.append(solid(s, g, "Monument reliefs", "Bronze", [f for r, z0, z1 in reliefs for f in frustum(r, z0, r, z1)]))
        horse = SITE / "context" / "horseman.obj"
        if not horse.exists():
            blender = pathlib.Path.home() / "poc-downloads/blender/Blender.app/Contents/MacOS/Blender"
            subprocess.run([str(blender), "-b", "--python", str(PROJECT.parents[1] / "tools/entourage/horseman.py"), "--", str(horse), "6.6"], check=True, capture_output=True)
        placed = SITE / "context" / "monument-rider.obj"
        placed.write_text("".join("v {:.3f} {:.3f} {:.3f}\n".format(*F(cu + float(l[1]), cv + float(l[2])), 11.5 + float(l[3])) if l[0] == "v" else " ".join(l) + "\n"
                                  for l in (q.split() for q in horse.read_text().splitlines())))
        solids.append(s.mesh(g, placed, "Artigas monument", "Bronze"))
        # ------------------------------------------------ the crypt: bronze doors, coffered ceiling, five steps down to the urn
        c0, d0, c1, d1 = CRYPT
        front = wall(s, m, (pu0 - .2, pv0), (pu0 - .2, pv1), 8.0, "Concrete wall 400", "Mausoleum front")
        L = pv1 - pv0
        s.t("create.wall_opening", wall=front, along=round(L / 2, 2), width=21.0, height=2.9, sill=0.0)
        for k in range(11):                                                # ten doors between bronze posts, the two in the middle open
            v = pv0 + L / 2 - 10.5 + 2.1 * k
            made.append(wall(s, m, (pu0 - .32, v), (pu0 - .08, v), 2.9, "Bronze post 120", "Bronze door frame"))
            if k < 10 and k not in (4, 5):
                made.append(wall(s, m, (pu0 - .2, v + .07), (pu0 - .2, v + 2.03), 2.9, "Bronze leaf 60", "Bronze door"))
            elif k < 10:
                e = v if k == 4 else v + 2.1
                made.append(wall(s, m, (pu0 - .25, e), (pu0 - 2.2, e), 2.9, "Bronze leaf 60", "Bronze door, open"))
        made.append(front)
        made += [wall(s, m, p, q, 6.5, "Concrete wall 400", "Crypt wall") for p, q in (((pu0 - .4, d1), (c0, d1)), ((c0, d1), (c0, d0)), ((c0, d0), (pu0 - .4, d0)))]
        mid = ((PYRAMID[0] + PYRAMID[2]) / 2, (PYRAMID[1] + PYRAMID[3]) / 2)
        sq = lambda r: rect(mid[0] - r, mid[1] - r, mid[0] + r, mid[1] + r)
        floor = slab(s, m, rect(c0, d0, pu0 - 1.8, d1), "Black granite 300", 0.0, "Crypt floor")
        made.append(floor)
        cut(s, [floor], sq(5.2))
        for k in range(1, 6):
            st = slab(s, m, sq(5.2 - .38 * (k - 1)), "Black granite 300", -.16 * k, "Steps to the urn")
            made.append(st)
            if k < 5:
                cut(s, [st], sq(5.2 - .38 * k))
        made += [slab(s, m, rect(mid[0] - 1.3, mid[1] - 1.3, mid[0] + 1.3, mid[1] + 1.3), "Plinth 600", -.2, "Urn plinth"), slab(s, m, rect(mid[0] - .7, mid[1] - .5, mid[0] + .7, mid[1] + .5), "Plinth 600", .4, "Urn plinth"),
                 slab(s, m, rect(mid[0] - .42, mid[1] - .28, mid[0] + .42, mid[1] + .28), "Bronze 500", .9, "Urn")]
        roof = slab(s, g, rect(c0 - .2, d0 - .2, pu0 - .4, d1 + .2), "Concrete slab 350", -.13, "Crypt roof")
        made.append(roof)
        cut(s, [roof, paving], sq(2.45))
        for k in range(10):                                               # coffers: ribs 0.9 m deep every 2.9 m, open under the skylight
            u = c0 + 2.9 * k + .1
            v = d0 + 2.75 * k + .1
            for a, b, c, d in ((u, d0, u, d1), (c0, v, pu0 - .4, v)):
                near = abs((a if a == c else b) - mid[0 if a == c else 1]) < 2.45
                segs = [((a, b), (c, d))] if not near else ([((a, b), (a, mid[1] - 2.45)), ((a, mid[1] + 2.45), (a, d))] if a == c else [((a, b), (mid[0] - 2.45, b)), ((mid[0] + 2.45, b), (c, b))])
                made += [wall(s, g, p, q, .9, "Concrete rib 250", "Coffered ceiling", -1.37) for p, q in segs]
        # the skylight pyramid: sloped granite round a shaft, glass on top
        a, b, c, d = PYRAMID
        top = (mid[0] - 2.75, mid[1] - 2.75, mid[0] + 2.75, mid[1] + 2.75)
        hole = (mid[0] - 2.4, mid[1] - 2.4, mid[0] + 2.4, mid[1] + 2.4)
        lo, hi, inn = rect(a, b, c, d), rect(*top), rect(*hole)
        f = []
        for k in range(4):
            n = (k + 1) % 4
            f += [[(*lo[k], 0), (*lo[n], 0), (*hi[n], 3.1), (*hi[k], 3.1)], [(*hi[k], 3.1), (*hi[n], 3.1), (*inn[n], 3.1), (*inn[k], 3.1)], [(*inn[k], 3.1), (*inn[n], 3.1), (*inn[n], -.5), (*inn[k], -.5)]]
        solids.append(solid(s, g, "Skylight pyramid", "Granite", f))
        made.append(slab(s, g, rect(*hole), "Skylight glass 40", 3.0, "Skylight"))
        # ------------------------------------------------ the old toilets under the south-west lawn, closed for years
        u0, v0, u1, v1 = WC_HALL
        a, b, c, d = WC_STAIR
        made += [slab(s, t, rect(u0, v0, u1, v1), "Floor 300", 0.0, "Toilets floor"), slab(s, g, rect(u0, v0, u1, v1), "Floor 300", -.32, "Toilets roof")]
        made += box_walls(s, t, u0, v0, u1, v1, 3.0, "Stone wall 400", "Toilets wall")
        cut(s, [paving, *lawns], rect(a, b, c, d))
        made += s.t("create.stair", level=t, start=F(c - .1, (b + d) / 2), end=F(a + .1, (b + d) / 2), width=2.0, height=3.63, riser=.173, tread=.3, cut_slab=False)["guids"]
        made += [wall(s, t, p, q, 3.63, "Stone wall 250", "Stair wall") for p, q in (((a, b), (c, b)), ((a, d), (c, d)))]
        made += rail(s, g, [(a, b - .05), (c + .1, b - .05), (c + .1, d + .05), (a, d + .05)], .1)
        # ------------------------------------------------ the two old kiosks, octagons with a copper roof
        for c in KIOSKS:
            o = octagon(c, 2.35)
            made.append(slab(s, g, octagon(c, 2.75), "Dark granite 300", .16, "Kiosk base"))
            for k, (p, q) in enumerate(zip(o, o[1:] + o[:1])):
                made.append(wall(s, g, p, q, 1.0, "Kiosk wall 100", "Kiosk", .16))
                made.append(wall(s, g, p, q, 1.75, "Glass wall 60", "Kiosk", 1.16))
                made.append(s.column(g, F(*p), 2.9))
            r3, r0, r1 = octagon(c, 3.1), octagon(c, 1.2), octagon(c, .5)
            f = [[(*r3[k], 3.05), (*r3[(k + 1) % 8], 3.05), (*r0[(k + 1) % 8], 3.95), (*r0[k], 3.95)] for k in range(8)]
            f += [[(*r0[k], 3.95), (*r0[(k + 1) % 8], 3.95), (*r1[(k + 1) % 8], 4.7), (*r1[k], 4.7)] for k in range(8)] + [[(*p, 4.7) for p in r1], [(*p, 3.05) for p in r3[::-1]]]
            solids.append(solid(s, g, f"Kiosk roof {'west' if c[0] < 0 else 'east'}", "Old copper", f))
        # ------------------------------------------------ the Puerta de la Ciudadela, on its island west of the plaza
        gu, gv = GATE
        z = min(s.ground(*F(gu, gv)), 0) - .1
        for a, b in ((gv - 5.6, gv - 2.0), (gv + 2.0, gv + 5.6)):
            made.append(wall(s, g, (gu, a), (gu, b), 7.4, "Stone wall 1200", "Puerta de la Ciudadela", z))
        made.append(slab(s, g, rect(gu - .6, gv - 2.0, gu + .6, gv + 2.0), "Lintel 2800", z + 7.4, "Puerta de la Ciudadela"))
        for v in (-5.2, -2.6, 2.6, 5.2):
            for d in (-1, 1):
                made.append(wall(s, g, (gu + d * .6, gv + v), (gu + d * .85, gv + v), 6.2, "Stone wall 600", "Gate pilaster", z))
        for (w_, h_, t_) in ((1.15, 5.9, 6.6), (1.0, 5.75, 7.8), (.75, 3.0, 8.2), (.7, 1.9, 8.6)):
            made.append(slab(s, g, rect(gu - w_, gv - h_, gu + w_, gv + h_), "Cornice 400", z + t_, "Gate cornice"))
        s.status([q for q in made + solids if q], "existing")
        kinds = {True: ["ash_1", "ash_2", "plane_tree_3"], False: ["palm_1", "palm_2", "palm_1"]}
        palms = [s.place_at(rnd.choice(kinds[any(math.dist(p, q) < 1.0 for q in BROADLEAF)]), g, *F(*p), 0.12, rnd.uniform(0, 360)) for p in TREES_NOW]
        s.status(palms, "existing")


def frame(s, u, v, side):
    """One shade frame, 6 x 4.4 m: four posts on two granite benches that hold it down by their weight; timber slats."""
    g, made = "Ground", []
    z = TOP + .015
    for d in (-1.95, 1.95):
        made.append(slab(s, g, rect(u - 2.95, v + d - .3, u + 2.95, v + d + .3), "Stone bench 450", z + .45, "Bench base"))
        made.append(slab(s, g, rect(u - 2.45, v + d - .27, u + 2.45, v + d + .27), "Oak seat 60", z + .51, "Bench seat"))
        for e in (-2.75, 2.75):
            made.append(wall(s, g, (u + e - .05, v + d), (u + e + .05, v + d), 2.75, "Ochre post 100", "Shade frame", z + .45))
        made.append(slab(s, g, rect(u - 3.1, v + d - .05, u + 3.1, v + d + .05), "Ochre beam 160", z + 3.36, "Shade frame"))
    for e in (-2.75, 2.75):
        made.append(slab(s, g, rect(u + e - .05, v - 1.9, u + e + .05, v + 1.9), "Ochre beam 160", z + 3.36, "Shade frame"))
    for k in range(21):
        x = u - 3.05 + 6.1 * k / 20
        made.append(slab(s, g, rect(x - .025, v - 2.55, x + .025, v + 2.55), "Timber slat 140", z + 3.5, "Shade slat"))
    return made


def program(s: Studio):
    with s.milestone("M2 Shade, seats and access",
                     "Sixteen free-standing shade frames along the two long sides, over the planted strips: ochre steel and "
                     "timber slats on granite benches that hold them down by weight, with no foundations. Jacarandas and ceibos "
                     "between them. A platform lift in the corner of the mausoleum's court. The old toilets open again, and a small "
                     "pavilion at street level has two accessible ones. Ramps at the four crossings. The fountains run again. The "
                     "axis, the monument, the lawns and the palms stay as they are. New work: status new."):
        g, m, t, made = "Ground", "Mausoleum", "Toilets", []
        for u, v in FRAMES:
            made += frame(s, u, v, 1 if v > 0 else -1)
        # the platform lift: glass from the court to 1.2 m above the paving, a bridge where the bank opened
        a, b, c, d = LIFT
        made += box_walls(s, m, a, b, c, d, 8.2, "Glass wall 60", "Platform lift")
        made.append(slab(s, m, rect(a + .1, b + .1, c - .1, d - .1), "Steel plate 60", .1, "Lift platform"))
        made.append(slab(s, g, rect(PIT[0], PIT[3] - .1, LIFT[2] + .1, SQUARE[3] + .05), "Dark granite 300", TOP + .02, "Lift landing"))
        made += rail(s, g, [(LIFT[2] + .12, PIT[3]), (LIFT[2] + .12, SQUARE[3] - .2)], TOP)
        for lv, p, sill in ((m, ((a + c) / 2, b), 0.0), (m, ((a + c) / 2, d), 7.05)):
            wl = [q for q in made if s_name(q) == "Platform lift" and _touch(q, p)][0]
            made.append(s.opening("door", wl, .92, 1.0, 1.1 if sill else 2.1, sill=sill))
        # the old toilets: a lobby, women, men
        u0, v0, u1, v1 = WC_HALL
        made += [wall(s, t, (u0 + 3.4, v0), (u0 + 3.4, v1), 2.9, "Partition 150"), wall(s, t, (u0 + 3.4, (v0 + v1) / 2), (u1, (v0 + v1) / 2), 2.9, "Partition 150")]
        # the pavilion with two accessible toilets
        u0, v0, u1, v1 = WC_NEW
        made.append(slab(s, g, rect(u0, v0, u1, v1), "Dark granite 300", TOP + .02, "Pavilion floor"))
        made += box_walls(s, g, u0, v0, u1, v1, 2.7, "Timber wall 150", "Toilet pavilion", TOP)
        made.append(wall(s, g, ((u0 + u1) / 2, v0), ((u0 + u1) / 2, v1), 2.7, "Partition 150", "Toilet pavilion", TOP))
        made.append(slab(s, g, rect(u0 - .5, v0 - .9, u1 + .5, v1 + .3), "Roof 120", TOP + 2.84, "Pavilion roof"))
        for k in range(int((u1 - u0) / .16) + 1):                          # upright ochre slats round it, open at the two doors
            u = u0 + .16 * k
            for v, d in ((v0, -1), (v1, 1)):
                if d > 0 or min(abs(u - u0 - 1.2), abs(u - u1 + 1.2)) > .62:
                    made.append(wall(s, g, (u, v + d * .11), (u, v + d * .21), 2.7, "Ochre slat 40", "Pavilion slat", TOP))
        for k in range(int((v1 - v0) / .16) + 1):
            for u, d in ((u0, -1), (u1, 1)):
                made.append(wall(s, g, (u + d * .11, v0 + .16 * k), (u + d * .21, v0 + .16 * k), 2.7, "Ochre slat 40", "Pavilion slat", TOP))
        # ramps from the crossings, tactile paving at their top
        for u, v, side in CROSSINGS:
            du, dv = {"S": (0, -1), "N": (0, 1), "W": (-1, 0), "E": (1, 0)}[side]
            low = min(s.ground(*F(u + 2.5 * du, v + 2.5 * dv)) + .07, -.06)
            run = max(1.0, (TOP - low) * 11)
            r = s.t("create.ramp", level=g, start=F(u + du * run, v + dv * run), end=F(u, v), width=4.0, height=round(TOP - low, 3), slope=round(100 * (TOP - low) / run, 3))["guids"]
            s.t("elements.move", elements=r, dz=round(low, 3))
            s.t("elements.rename", elements=r, name="Crossing ramp")
            made += r
            p = (u - du * .75, v - dv * .75)
            e = (2.0, .4) if dv else (.4, 2.0)
            made.append(slab(s, g, rect(p[0] - e[0], p[1] - e[1], p[0] + e[0], p[1] + e[1]), "Tactile paving 20", TOP + .02, "Tactile paving"))
        s.status([q for q in made if q], "new")
        import reviewkit as R
        u0, v0, u1, v1 = WC_HALL
        doors = [R.door(s, t, F(u0, -31.6), 1.8, 2.3, hole=True, near=.4), R.door(s, t, F(u0 + 3.4, v1 - 1.3), 1.0, near=.3), R.door(s, t, F(u0 + 3.4, v0 + 1.3), 1.0, near=.3)]
        u0, v0, u1, v1 = WC_NEW
        doors += [R.door(s, g, F(u, v0), 1.0, 2.1, near=.3) for u in (u0 + 1.2, u1 - 1.2)]
        for c in KIOSKS:
            k = (c[0], c[1] - 2.35 * math.cos(math.radians(22.5)))
            for z, h in ((.16, 1.0), (1.16, 1.05)):
                for w in [w for w in R.on(g, "IfcWall") if (w.Name or "") == "Kiosk"]:
                    ax, d = R._axis(w)
                    import numpy as np
                    r = np.array(F(*k)) - ax
                    if abs(-r[0] * d[1] + r[1] * d[0]) < .12 and .4 < float(r @ d) < 1.5 and abs(R.xyz(w)[2] - z) < .1:
                        s.t("create.wall_opening", wall=w.GlobalId, along=round(float(r @ d), 3), width=1.0, height=h, sill=0.0)
        s.status([q for q in doors if q], "new")
        for level, at, name in ((m, (-28, 9), "Crypt"), (m, (-11, 0), "Court"), (t, (WC_HALL[0] + 1.6, -30), "Lobby"), (t, (-62, -28), "Women's toilets"), (t, (-62, -32.5), "Men's toilets"),
                                (g, (WC_NEW[0] + 1.2, -37), "Accessible toilet"), (g, (WC_NEW[2] - 1.2, -37), "Accessible toilet")):
            try:
                s.room(level, F(*at), name)
            except Exception as ex:  # noqa: BLE001
                print("ROOM SKIPPED:", level, name, str(ex)[:140], flush=True)


def s_name(guid):
    from kimbim import app_bridge as B
    return B._model.by_guid(guid).Name or ""


def _touch(guid, p):
    import numpy as np
    import reviewkit as R
    from kimbim import app_bridge as B
    a, d = R._axis(B._model.by_guid(guid))
    r = np.array(F(*p)) - a
    return abs(-r[0] * d[1] + r[1] * d[0]) < .15 and 0 < float(r @ d) < 2.2


OPTIONS = {"canopy": "Option B - one canopy over the centre"}


def options(s: Studio):
    with s.option(OPTIONS["canopy"]):
        with s.milestone(f"M2 {OPTIONS['canopy']}",
                         "One large light canopy, 64 x 44 m, on eight columns over the monument and the "
                         "middle of the plaza, 11 m high (docs/options.md)."):
            import reviewkit as R
            R.delete(s, [e.GlobalId for e in R.on("Ground", "IfcElement") if (e.Name or "") in ("Shade frame", "Shade slat", "Bench base", "Bench seat")])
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
    with s.milestone("M3 Furniture and planting",
                     "Tables and chairs that can be moved under the frames; timber benches along the lawns, looking at the axis "
                     "and the fountains; plain column lamps that light the ground only; jacarandas and ceibos in the strips; "
                     "flowers in the two squares; hedges at the round corners."):
        import reviewkit as R
        g = "Ground"
        P = lambda lv, items, z=0.0: R.put(s, lv, F, ANGLE, items, z)
        for k, (u, v) in enumerate(TREES):
            P(g, [(("jacaranda_1", "ceibo_1", "jacaranda_2", "ceibo_2")[k % 4], u, v, 47 * k)], .03)
        for k, (u, v) in enumerate(FRAMES):
            for e in (-1.35, 1.35) if k % 3 else (0.0,):
                P(g, [("tableRound", u + e, v, 0), ("chairModernCushion", u + e - .68, v, 90), ("chairModernCushion", u + e + .68, v, -90)] + ([] if k % 3 else [("chairModernCushion", u, v + .68, 0), ("chairModernCushion", u, v - .68, 180)]), TOP + .02)
        # benches: along the axis (between the palms, looking at it), and round the fountains on the cross paths
        for u in (-70.5, -62.6, -52.6, -42.0, 48.4, 58.0, 66.8):
            P(g, [("timber_bench", u, 9.1, 0), ("timber_bench", u, -7.8, 180)], TOP + .01)
        for u in (-66.0, -53.0, -40.0, -27.0, 30.0, 43.0, 56.0, 69.0):
            P(g, [("timber_bench", u, -42.9, 180), ("timber_bench", u, 44.6, 0)], TOP + .01)
        for side, vs in ((-1, (-40.6,)), (1, (41.6,))):
            P(g, [("column_lamp", u, v, 0) for v in vs for u in (-73, -62.6, -51.5, -40.5, -29.5, -18.5, 21.5, 32.5, 43.5, 54.5, 66.0, 77)], TOP)
        P(g, [("column_lamp", u, v, 0) for v in (8.4, -7.0) for u in (-75.0, -57.6, -47.6, -28.0, 22.0, 38.0, 53.0, 63.0, 76.0)], TOP)
        P(g, [("column_lamp", u, v, 90) for u in (-81.6, 86.6) for v in (-30, -18, 22, 32)], TOP)
        P(g, [("bike_rack", u, v, t) for u, v, t in ((16.5, -43.4, 0), (20.0, -43.4, 0), (-4.0, 45.2, 0), (-7.5, 45.2, 0))], TOP)
        for o in BEDS:
            q = Polygon([G(*p) for p in ring(o)]).centroid
            P(g, [("bush_flowers", q.x + du, q.y + dv, 37 * (du + dv)) for du in (-2.7, -.9, .9, 2.7) for dv in (-2.6, -.9, .9, 2.6)], .15)
        edge = PLAZA_G.buffer(-1.0).exterior                                 # hedges at the round corners, as today
        n = int(edge.length // 1.7)
        for k in range(n):
            p = edge.interpolate(k * edge.length / n)
            if (abs(p.y) > 30 and (p.x < -68.5 or p.x > 74)) and not any(math.dist((p.x, p.y), c[:2]) < 5 for c in CROSSINGS):
                P(g, [("bush_round", p.x, p.y, 61 * k)], TOP)
        # rooms
        R.furnish(s, "Toilets", "Women's toilets", "toilets")
        R.furnish(s, "Toilets", "Men's toilets", "toilets")
        P("Toilets", [("timber_bench", -69.8, -26.7, 0)])
        for u in (WC_NEW[0] + .55, WC_NEW[2] - .55):
            P(g, [("toilet", u, WC_NEW[3] - .55, 0), ("bathroomSink", u + (1.15 if u < -69.4 else -1.15), WC_NEW[3] - .4, 0)], TOP + .02)
        for c in KIOSKS:
            P(g, [("kitchenBar", c[0], c[1] + 1.2, 0), ("stoolBar", c[0], c[1] + .2, 0), ("bookcaseOpen", c[0] - 1.3, c[1] + .1, 90)], .16)


# ---------------------------------------------------------------- documents

VEHICLES = {"sedan", "suv", "taxi", "hatchback_sports", "van", "suv_luxury", "delivery", "truck"}
PLANS = [("Ground", "Ground", 300, (-100, -52, 95, 52)), ("Mausoleum", "Mausoleum", 100, (-47, -16, 17, 18)), ("Toilets", "Toilets", 100, (-80, -40, -57, -24))]
SECTIONS = {  # name: (grid line start, end, depth m, z range)
    "Section A-A": ((-104, 0.4), (98, 0.4), 9, (-9, 19)),
    "Section B-B": ((-10.8, -56), (-10.8, 56), 25, (-9, 19)),
}
ELEVATIONS = {"South elevation": ((-104, -60), (98, -60), 120)}
DETAIL = ("Shade section", (49, -41.6), (49, -32.4), 3.4)     # through a frame of the south side, at 1:20


def _box(u0, v0, u1, v1, z0=0.0, z1=0.0):
    return [F(u, v) + [z] for u in (u0, u1) for v in (v0, v1) for z in (z0, z1)]


def _sheet(s, number, title, purpose="Civic presentation", paper="A1"):
    s.sheet(number, title, paper=paper, purpose=purpose)
    s.title_block(number, project="Plaza Independencia: plaza of shade", project_number="PLZ-01",
                  client="Spiculo", address="Plaza Independencia, Ciudad Vieja, Montevideo",
                  date="December 2026", issued="Concept design, revision C2", revision="C2")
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
    terrain += [e.GlobalId for e in B._model.by_type("IfcProduct") if (e.Name or "") == "Street along the kerb"]     # a mesh: its facets would show
    return context, cars, people, terrain


def documents(s: Studio):
    with s.milestone("M4 Drawings and sheets",
                     "The plaza plan at 1:300, the mausoleum and the toilets at 1:100, the long and cross sections and the south "
                     "elevation at 1:300, the site plan at 1:1000, the existing and demolition plan, the shade "
                     "section at 1:20 and the surface schedule, on A1 sheets in the Civic print pen set."):
        s.t("project.set_settings", changes={"sun": IDENT["sun"]})
        for name, d in s.drawings().items():
            if d["kind"] == "elevation" and d.get("auto"):
                s.t("drawings.delete", drawing=name)
        context, cars, people, terrain = hidden_sets(s)
        for level, _, scale, zone in PLANS:
            name = f"{level} Floor Plan"
            s.t("drawings.set_scale", drawing=name, scale=scale)
            s.hide_in([name], terrain + context + cars)
            s.crop_world(name, _box(*zone), margin=3)
        for name, (a, b, depth, (z0, z1)) in SECTIONS.items():
            s.section(name, [F(*a), F(*b)], scale=300, depth=depth)
            s.hide_in([name], context + cars + terrain)
            s.crop_world(name, [F(*a) + [z0], F(*b) + [z1]], margin=4)
        for name, (a, b, depth) in ELEVATIONS.items():
            s.elevation(name, [F(*a), F(*b)], scale=300, depth=depth)
            s.hide_in([name], context + cars + people + terrain)
            s.crop_world(name, [F(*a) + [-1], F(*b) + [19]], margin=4)
        name, a, b, depth = DETAIL
        s.section(name, [F(*a), F(*b)], scale=20, depth=depth)
        s.hide_in([name], context + cars + terrain)
        s.crop_world(name, [F(*a) + [-0.8], F(*b) + [4.4]], margin=4)
        s.t("drawings.detail", drawing=name, level="fine")
        surfaces = s.t("schedules.save", name="Surfaces", classes=["IfcSlab"],
            fields=[{"source": "info", "name": "type", "label": "Surface"},
                    {"source": "quantity", "name": "area", "label": "Area m²"}],
            group_by=["info:type"], sort=[{"field": {"source": "info", "name": "type"}}])["id"]

        _sheet(s, "A-100", "Site plan")
        s.t("sheets.place_picture", sheet="A-100", path=str(site_plan_png()), at=[20, 20], width=800)
        _sheet(s, "A-101", "Plaza plan")
        s.put("A-101", "Ground Floor Plan", (40, 30), 300)
        s.t("sheets.place_symbol", sheet="A-101", kind="north", at=[800, 40])
        s.t("sheets.place_symbol", sheet="A-101", kind="scalebar", at=[620, 500], drawing="Ground Floor Plan")
        _sheet(s, "A-102", "Mausoleum")
        s.put("A-102", "Mausoleum Floor Plan", (40, 60), 100)
        s.t("sheets.place_symbol", sheet="A-102", kind="north", at=[800, 40])
        s.t("sheets.place_symbol", sheet="A-102", kind="scalebar", at=[620, 500], drawing="Mausoleum Floor Plan")
        _sheet(s, "A-103", "Public toilets")
        s.put("A-103", "Toilets Floor Plan", (120, 120), 100)
        s.t("sheets.place_symbol", sheet="A-103", kind="north", at=[800, 40])
        _sheet(s, "A-201", "Sections and elevation")
        s.put("A-201", "Section A-A", (40, 30), 300)
        s.put("A-201", "South elevation", (40, 180), 300)
        s.put("A-201", "Section B-B", (40, 330), 300)
        s.t("sheets.place_symbol", sheet="A-201", kind="scalebar", at=[620, 520], drawing="Section A-A")
        _sheet(s, "A-401", "Existing and demolition", purpose="Civic renovation")
        s.put("A-401", "Ground Floor Plan", (40, 30), 300)
        s.t("sheets.place_legend", sheet="A-401")
        _sheet(s, "A-501", "Shade section")
        s.put("A-501", name, (120, 70), 20)
        s.t("sheets.place_symbol", sheet="A-501", kind="scalebar", at=[660, 470], drawing=name)
        _sheet(s, "A-601", "Surfaces")
        from kimbim import sheets as SH         # the tool cannot merge equal rows yet (root finding F32)
        json.loads(SH.place_schedule("A-601", surfaces, 30, 30, 200.0, "true"))


def facing(s):
    import reviewkit as R                                                      # tools/nbkit/reviewkit.py
    R.facing(s, "plaza-independencia", drop=("front",), keep=("bookcaseOpen",))      # the kiosks are round: a shelf stands 0.6 m from the wall


STAGES = {"facing": facing, "setup": setup, "existing": existing, "program": program, "options": options, "life": life,
          "documents": documents}

if __name__ == "__main__":
    with Studio("plaza-independencia", "Plaza Independencia") as studio:
        studio.load_grid(SITE / "context") if (SITE / "context" / "terrain.json").exists() else None
        for stage in sys.argv[1:]:
            STAGES[stage](studio)
