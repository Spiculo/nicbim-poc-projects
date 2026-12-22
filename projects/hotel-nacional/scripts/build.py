"""Hotel Nacional, "Open house": the NicBim model, milestone by milestone.

    pixi run python -I projects/hotel-nacional/scripts/build.py context      # writes site/context.json
    tools/nbkit/run projects/hotel-nacional/scripts/build.py STAGE [STAGE...]

Stages: setup, existing, program, options, life, documents. Each stage is one NicBim version; the options stage
makes the design that was not chosen (the mansards rebuilt) as a NicBim design option.

Geometry: the block's outline from OpenStreetMap (relation 11291065), in local metres round the anchor (UTM 21S,
x east, y north). The building is designed in its own grid: u along Cerrito (22.4 deg north of east), v towards
Piedras; the origin is the corner of Cerrito and Monteverde. F(u, v) maps grid metres to local metres. The 1888
building is modelled from public sources: a raised basement and four floors round a courtyard that the marble
stair hall divides in two; chamfered corners; a rusticated base, balconies on the upper floors, a cornice and a
balustrade (the mansards went in 1912). Room sizes, floor heights and wall thicknesses are estimates
(docs/brief.md).
"""
from __future__ import annotations

import json
import math
import pathlib
import random
import sys

try:
    from nbkit import Studio
except ImportError:  # the tools environment (outputs.py finish/booklet, build.py context) reads the geometry only
    Studio = None

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parent
SITE = PROJECT / "site"
IDENT = json.loads((PROJECT / "identity.json").read_text())
site = json.loads((SITE / "site.json").read_text())

ORIGIN = (-38.248, -32.302)             # the corner of Cerrito and Monteverde (the lines of the facades meet here)
ANGLE = 22.4                            # Cerrito and Piedras, north of east
CA, SA = math.cos(math.radians(ANGLE)), math.sin(math.radians(ANGLE))
W, D, CH = 54.5, 47.0, 2.5              # along Cerrito, along Monteverde; the chamfered corners (ochavas)
SPINE, COURT = 6.8, 10.0                # the corridor wall and the courtyard wall, from the street face
HALL = (22.25, 32.25)                   # the stair hall between the two courtyards
LEVELS = [("Basement", -1.6), ("Street", 0.0), ("Ground", 1.6), ("Level 1", 6.8), ("Level 2", 11.5), ("Level 3", 16.0),
          ("Roof", 20.2)]
ELEV = dict(LEVELS)
H = {"Basement": 3.2, "Ground": 5.2, "Level 1": 4.7, "Level 2": 4.5, "Level 3": 4.2}
STOREYS = ["Basement", "Ground", "Level 1", "Level 2", "Level 3"]
UPPER = ["Level 1", "Level 2", "Level 3"]
THICK = {"Basement": 0.9, "Ground": 0.9, "Level 1": 0.7, "Level 2": 0.7, "Level 3": 0.5}
EXT = {0.9: "Existing wall 900", 0.7: "Existing wall 700", 0.5: "Existing wall 500"}
ZERO = 7.60                             # the street at the middle of the block, metres above sea
PLANE = [7.7046, 0.004683, -0.011049]   # the street grade (z0, gx, gy), the same plane as at the Club Neptuno
OCT = [(CH, 0), (W - CH, 0), (W, CH), (W, D - CH), (W - CH, D), (CH, D), (0, D - CH), (0, CH)]
EDGES = ["Cerrito", "Cerrito and Cuestas", "Cuestas", "Cuestas and Piedras", "Piedras", "Piedras and Monteverde",
         "Monteverde", "Monteverde and Cerrito"]
rnd = random.Random(1888)


def F(u, v):
    return [round(ORIGIN[0] + u * CA - v * SA, 3), round(ORIGIN[1] + u * SA + v * CA, 3)]


def G(x, y):
    dx, dy = x - ORIGIN[0], y - ORIGIN[1]
    return dx * CA + dy * SA, -dx * SA + dy * CA


def FR(u0, v0, u1, v1):
    return [F(u0, v0), F(u1, v0), F(u1, v1), F(u0, v1)]


def world(pts):
    return [F(*p) for p in pts]


def offset(poly, d):
    """The polygon (counter-clockwise, grid) with every edge moved inwards by d (outwards when d < 0)."""
    lines = []
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        L = math.hypot(x1 - x0, y1 - y0)
        nx, ny = -(y1 - y0) / L, (x1 - x0) / L                 # the left normal points inwards
        lines.append(((x0 + nx * d, y0 + ny * d), (x1 + nx * d, y1 + ny * d)))
    out = []
    for i in range(len(lines)):
        (a, b), (c, e) = lines[i - 1], lines[i]
        out.append(_cross(a, b, c, e))
    return out


def _cross(p1, p2, p3, p4):
    (x1, y1), (x2, y2), (x3, y3), (x4, y4) = p1, p2, p3, p4
    den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
    return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))


def modules(a, b, n):
    return [a + (b - a) * k / n for k in range(n + 1)]


def centres(bounds):
    return [(x + y) / 2 for x, y in zip(bounds, bounds[1:])]


S_MODS = [modules(COURT, HALL[0], 3), modules(HALL[1], W - COURT, 3)]     # rooms on Cerrito and on Piedras
W_MODS = modules(COURT, D - COURT, 7)                                       # rooms on Monteverde and on Cuestas
LONG_AXES = [4.5, 7.9] + centres(S_MODS[0]) + [HALL[0] + 10 / 6, 27.25, HALL[1] - 10 / 6] + centres(S_MODS[1]) \
    + [W - 7.9, W - 4.5]
SHORT_AXES = [4.5, 7.9] + centres(W_MODS) + [D - 7.9, D - 4.5]
PORTALS = {0: 27.25, 4: 27.25, 2: 23.5}            # Cerrito (the main door), Piedras, Cuestas: facade axis
CROSS_S = [COURT, S_MODS[0][1], HALL[0], HALL[1], S_MODS[1][2], W - COURT]  # the 1888 cross walls
CROSS_W = [COURT, W_MODS[2], W_MODS[5], D - COURT]
PART_S = [S_MODS[0][2], S_MODS[1][1]]              # new partitions: one room per window
PART_W = [W_MODS[1], W_MODS[3], W_MODS[4], W_MODS[6]]
WIN = {"Basement": (1.2, 0.9, 1.75), "Ground": (1.5, 3.4, 0.6), "Level 1": (1.4, 3.1, 0.15),
       "Level 2": (1.3, 2.8, 0.6), "Level 3": (1.2, 2.4, 0.8)}
MARK = {"Basement": "W1 Basement window", "Ground": "W2 Ground floor window", "Level 1": "W3 Level 1 French window",
        "Level 2": "W4 Level 2 French window", "Level 3": "W5 Level 3 window"}
COURTS = [(COURT, COURT, HALL[0], D - COURT), (HALL[1], COURT, W - COURT, D - COURT)]
WELL = (24.6, 15.5, 29.9, 29.9)                    # the light well over the marble stair
LIFTS = [(23.2, 31.6, 25.6, 34.0), (28.9, 31.6, 31.3, 34.0)]
BALC = 1.6                                         # the new courtyard balconies


def edge_point(i, a):
    """A point on facade edge i: `a` is u on Cerrito and Piedras, v on Cuestas and Monteverde; chamfers: middle."""
    if i == 0:
        return (a, 0.0)
    if i == 4:
        return (a, D)
    if i == 2:
        return (W, a)
    if i == 6:
        return (0.0, a)
    (x0, y0), (x1, y1) = OCT[i], OCT[(i + 1) % 8]
    return ((x0 + x1) / 2, (y0 + y1) / 2)


def axes(i):
    return LONG_AXES if i in (0, 4) else SHORT_AXES if i in (2, 6) else [None]


def along(a, b, p):
    L = math.dist(a, b)
    return ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / L


def frame(side, a, b):
    """A street room between a and b on one side: P(s, d) -> grid, s along the street, d in from the street
    face; and the angle (degrees) of the inward direction from +v."""
    if side == "S":
        return (lambda s, d: (a + s, d)), 0.0
    if side == "N":
        return (lambda s, d: (b - s, D - d)), 180.0
    if side == "W":
        return (lambda s, d: (d, b - s)), -90.0
    return (lambda s, d: (W - d, a + s)), 90.0


def street_modules():
    """(side, a, b) of every room on the street between the corners and the stair hall."""
    out = []
    for side in ("S", "N"):
        for mods in S_MODS:
            out += [(side, x, y) for x, y in zip(mods, mods[1:])]
    for side in ("W", "E"):
        out += [(side, x, y) for x, y in zip(W_MODS, W_MODS[1:])]
    return out


def context_config() -> dict:
    """The context choices: the hotel itself excluded, the streets round the block graded on one plane."""
    pad = world([(-90, -90), (W + 90, -90), (W + 90, D + 90), (-90, D + 90)])
    return {"radius": 320, "terrain_radius": 360, "exclude_buildings": [11291065], "exclude_areas": [],
            "zero": ZERO, "flatten": [[pad, PLANE, 40]], "trees": 20, "cars": 3, "people": 70,
            "people_radius": 140, "seed": 1888}


if __name__ == "__main__" and sys.argv[1:] == ["context"]:
    (SITE / "context.json").write_text(json.dumps(context_config(), indent=1) + "\n")
    sys.exit()


# ---------------------------------------------------------------- helpers

def wall(s, level, a, b, height, type, name=None, z=0.0):
    g = s.wall(level, F(*a), F(*b), height=height, type=type, join=False)
    if abs(z) > 0.005:
        s.t("elements.move", elements=[g], dz=round(z, 3))
    if name:
        s.t("elements.rename", elements=[g], name=name)
    return g


def box_walls(s, level, u0, v0, u1, v1, height, type, name=None, z=0.0):
    pts = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    return [wall(s, level, a, b, height, type, name, z) for a, b in zip(pts, pts[1:] + pts[:1])]


def slab(s, level, pts, type, top=None, name=None):
    g = s.slab(level, world(pts), type=type, offset=None if top is None else round(top, 3))
    if name:
        s.t("elements.rename", elements=[g], name=name)
    return g


def rect(u0, v0, u1, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def typed(cls, type_name):
    """GlobalIds of the elements of a class whose type has this name."""
    from kimbim import app_bridge as B
    return [e.GlobalId for e in B._model.by_type(cls)
            if any((r.RelatingType.Name or "") == type_name for r in e.IsTypedBy or ())]


def parts(guids):
    """The elements and everything they are made of (a stair's flights and landings, a railing's posts)."""
    from kimbim import app_bridge as B
    out, todo = [], list(guids)
    while todo:
        g = todo.pop()
        out.append(g)
        e = B._model.by_guid(g)
        for rel in getattr(e, "IsDecomposedBy", None) or ():
            todo += [x.GlobalId for x in rel.RelatedObjects]
    return out


def tint(s, guids, surface):
    """Colour elements and their parts (the material does not reach a stair's flights in renders)."""
    for g in parts(guids):
        try:
            s.surface([g], surface)
        except Exception:  # noqa: BLE001 - a slab-like part takes its top only
            try:
                s.surface([g], surface, side="Top")
            except Exception:  # noqa: BLE001
                pass


def named(cls, name, level=None):
    from kimbim import app_bridge as B
    import ifcopenshell.util.element as E
    return [e.GlobalId for e in B._model.by_type(cls) if (e.Name or "") == name
            and (level is None or (E.get_container(e) is not None and E.get_container(e).Name == level))]


class Marks:
    """Doors and windows by mark: the schedules group them by name."""

    def __init__(self):
        self.by = {}

    def open(self, s, mark, kind, host, at, width, height, sill):
        g = s.opening(kind, host, round(at, 3), width, height, sill=round(sill, 3))
        self.by.setdefault(mark, []).append(g)
        return g

    def name(self, s):
        for mark, gs in self.by.items():
            s.t("elements.rename", elements=gs, name=mark)
        return [g for gs in self.by.values() for g in gs]


def ring(s, level, d, height, type, name, z=0.0):
    """Walls on the octagon moved in by d (their axis), each stretched past the corner so the outer faces
    meet; returns [(guid, start, end)] in edge order."""
    pts = offset(OCT, d)
    ext = d * math.tan(math.radians(22.5))
    out = []
    for i in range(8):
        a, b = pts[i], pts[(i + 1) % 8]
        L = math.dist(a, b)
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        a2, b2 = (a[0] - ux * ext, a[1] - uy * ext), (b[0] + ux * ext, b[1] + uy * ext)
        out.append((wall(s, level, a2, b2, height, type, f"{name} {EDGES[i]}", z), a2, b2))
    return out


def strips(s, level, out, inn, type, top, name):
    """A cornice: one strip per facade edge, from `out` beyond the face to `inn` inside it."""
    po, pi = offset(OCT, -out), offset(OCT, inn)
    made = [slab(s, level, [po[i], po[(i + 1) % 8], pi[(i + 1) % 8], pi[i]], type, top) for i in range(8)]
    s.t("elements.rename", elements=made, name=name)
    return made


def wing_polys(e=0.15):
    """The floors of the four wings, kept e inside the street face so their edges do not show on it."""
    V = offset(OCT, e)
    south = [V[0], V[1], V[2], (W - e, COURT), (e, COURT), V[7]]
    north = [(e, D - COURT), (W - e, D - COURT), V[3], V[4], V[5], V[6]]
    return {"south": south, "north": north, "west": rect(e, COURT, COURT, D - COURT),
            "east": rect(W - COURT, COURT, W - e, D - COURT)}


def court_walls():
    """The courtyard and stair hall walls: name -> (start, end)."""
    return {"south": ((COURT, COURT), (W - COURT, COURT)), "north": ((COURT, D - COURT), (W - COURT, D - COURT)),
            "west": ((COURT, COURT), (COURT, D - COURT)), "hall west": ((HALL[0], COURT), (HALL[0], D - COURT)),
            "hall east": ((HALL[1], COURT), (HALL[1], D - COURT)), "east": ((W - COURT, COURT), (W - COURT, D - COURT))}


def court_axes(name):
    """Where the corridor windows (later the balcony doors) are on a courtyard wall: grid points."""
    if name in ("south", "north"):
        v = COURT if name == "south" else D - COURT
        return [(u, v) for mods in S_MODS for u in centres(mods)]
    if name in ("west", "east"):
        u = COURT if name == "west" else W - COURT
        return [(u, v) for v in centres(W_MODS)]
    return []


# ---------------------------------------------------------------- stages

def setup(s: Studio):
    with s.milestone("M0 Site, identity and levels",
                     "Georeferenced on the real block (UTM 21S), the streets round it graded on the plane used at "
                     "the Club Neptuno, Ciudad Vieja from OpenStreetMap: buildings, streets, sidewalks, the port "
                     "and the bay, parked cars and people. The Restored identity: Playfair Display and IBM Plex "
                     "Sans, Restored print pens, survey and renovation purposes, surfaces, layered wall types."):
        s.info(number="HNA-01", name="Hotel Nacional", client="Spiculo",
               address="Cerrito, Piedras, Monteverde and Juan Lindolfo Cuestas, Ciudad Vieja, Montevideo")
        s.levels(LEVELS)
        s.identity(IDENT)
        s.settings(sheet_paper="A1", scales=[1000, 500, 200, 100, 50, 20])
        ter = json.loads((SITE / "context" / "terrain.json").read_text())
        s.georeference(site, ter["zero"])
        t = s.terrain("Street", ter["points"], name="Ciudad Vieja ground")     # the street level is the zero
        s.surface([t], "Ground")
        s.context(SITE / "context", level="Street")
        place = json.loads((SITE / "context" / "placements.json").read_text())
        for x, y, z in place.get("trees", []):
            s.place_at(rnd.choice(["plane_tree_1", "plane_tree_2", "ash_1", "young_tree"]), "Street", x, y, z,
                       rnd.uniform(0, 360))
        cars = ["sedan", "suv", "taxi", "hatchback_sports", "van", "taxi", "sedan"]
        for x, y, z, a in place["cars"]:
            s.place_at(rnd.choice(cars), "Street", x, y, z, a - 90)


def portal_sill(s, i):
    """The street height at a portal, metres above the project zero."""
    return round(s.ground(*F(*edge_point(i, PORTALS[i]))), 3) if i in PORTALS else 0.0


def existing(s: Studio):
    with s.milestone("M1 The building as it stands (existing)",
                     "The survey model of the 1888 hotel: the raised basement and four floors on the real block, "
                     "chamfered corners, the street walls in layers (stucco, masonry, lime plaster), 13 and 11 "
                     "window bays, iron balconies on levels 1 and 2, pilasters and an attic on the central bays, "
                     "cornices and the roof balustrade; inside, the corridor and courtyard walls, the two "
                     "courtyards, the stair hall and its Carrara marble stair under a skylight, vaulted floors, "
                     "the roof terrace and a later water tank house. Status: existing."):
        made, mk = [], Marks()
        streets = {i: portal_sill(s, i) for i in PORTALS}
        for level in STOREYS:
            t = THICK[level]
            h = H[level]
            ww, wh, ws = WIN[level]
            for i, (g, a, b) in enumerate(ring(s, level, t / 2, h, EXT[t], f"Street wall {level}")):
                made.append(g)
                for ax in axes(i):
                    p = edge_point(i, ax) if ax is not None else edge_point(i, 0)
                    if i in PORTALS and ax is not None and abs(ax - PORTALS[i]) < 0.1 and level in ("Basement", "Ground"):
                        if level == "Basement":     # the portal opens from the street up through the basement wall
                            sill = 1.6 + streets[i]
                            mk.open(s, "D1 Street portal", "door", g, along(a, b, p), 3.0, round(3.2 - sill - 0.02, 3), sill)
                        else:
                            mk.open(s, "D1 Street portal", "door", g, along(a, b, p), 3.0, 4.4, 0.0)
                        continue
                    mk.open(s, MARK[level], "window", g, along(a, b, p), ww, wh, ws)
            # the corridor walls, the courtyard and stair hall walls
            spines = {"south": ((COURT, SPINE), (W - COURT, SPINE)), "north": ((COURT, D - SPINE), (W - COURT, D - SPINE)),
                      "west": ((SPINE, COURT), (SPINE, D - COURT)), "east": ((W - SPINE, COURT), (W - SPINE, D - COURT))}
            for name, (a, b) in spines.items():
                g = wall(s, level, a, b, h, "Existing wall 500", f"Corridor wall {name}")
                made.append(g)
                if level == "Basement":
                    continue
                for side, x, y in street_modules():
                    if side[0].lower() != name[0]:
                        continue
                    P, _ = frame(side, x, y)
                    mk.open(s, "D2 Room door", "door", g, along(a, b, P(0.75, SPINE)), 0.9, 2.4, 0.0)
                if name in ("south", "north"):          # the middle rooms over the portals
                    mid = (27.25, SPINE if name == "south" else D - SPINE)
                    if level == "Ground":
                        mk.open(s, "D3 Hall door", "door", g, along(a, b, mid), 3.0, 4.0, 0.0)
                    else:
                        mk.open(s, "D4 Double door", "door", g, along(a, b, mid), 1.6, 2.6, 0.0)
                if name == "east" and level == "Ground":
                    mk.open(s, "D3 Hall door", "door", g, along(a, b, (W - SPINE, 23.5)), 3.0, 4.0, 0.0)
            for name, (a, b) in court_walls().items():
                g = wall(s, level, a, b, h, "Existing wall 500", f"Courtyard wall {name}")
                made.append(g)
                if level == "Basement":
                    continue
                for p in court_axes(name):
                    if level == "Ground":
                        mk.open(s, "W6 Courtyard window", "window", g, along(a, b, p), 1.4, 3.0, 0.9)
                    else:
                        mk.open(s, "W6 Courtyard window", "window", g, along(a, b, p), 1.2, 2.4, 0.9)
                if name.startswith("hall"):             # the stair hall takes its light from both courtyards
                    for v in (14.5, 20.5, 26.5, 32.5):
                        mk.open(s, "W7 Stair hall window", "window", g, along(a, b, (a[0], v)), 1.8,
                                3.4 if level == "Ground" else 3.0, 0.6)
                if name in ("south", "north"):          # from the corridors into the stair hall
                    mk.open(s, "D5 Stair hall door", "door", g, along(a, b, (27.25, a[1])), 3.0, 3.6, 0.0)
            # the 1888 cross walls between the rooms (the ballroom on Monteverde has none on the ground floor)
            for u in CROSS_S:
                made.append(wall(s, level, (u, t), (u, SPINE), h, "Existing wall 300", "Cross wall"))
                made.append(wall(s, level, (u, D - t), (u, D - SPINE), h, "Existing wall 300", "Cross wall"))
            for v in CROSS_W:
                if level != "Ground" or v in (COURT, D - COURT):
                    made.append(wall(s, level, (t, v), (SPINE, v), h, "Existing wall 300", "Cross wall"))
                made.append(wall(s, level, (W - t, v), (W - SPINE, v), h, "Existing wall 300", "Cross wall"))
        # the street face: pilasters on the middle bays, cornices, the balustrade and the attics
        for u in (HALL[0], 25.21, 29.29, HALL[1]):
            made.append(wall(s, "Ground", (u - 0.35, -0.1), (u + 0.35, -0.1), 18.6, "Pilaster 200", "Pilaster"))
            made.append(wall(s, "Ground", (u + 0.35, D + 0.1), (u - 0.35, D + 0.1), 18.6, "Pilaster 200", "Pilaster"))
        for v in (21.4, 25.6):
            made.append(wall(s, "Ground", (W + 0.1, v - 0.35), (W + 0.1, v + 0.35), 18.6, "Pilaster 200", "Pilaster"))
            made.append(wall(s, "Ground", (-0.1, v + 0.35), (-0.1, v - 0.35), 18.6, "Pilaster 200", "Pilaster"))
        made += strips(s, "Ground", 0.15, 0.3, "Cornice 250", 0.15, "Base cornice")
        made += strips(s, "Level 1", 0.3, 0.3, "Cornice 250", 0.1, "Belt cornice")
        made += strips(s, "Level 3", 0.2, 0.3, "Cornice 250", 0.05, "Belt cornice")
        made += strips(s, "Roof", 0.85, 0.3, "Cornice 500", 0.15, "Main cornice")
        made += [g for g, _, _ in ring(s, "Roof", 0.25, 1.1, "Balustrade 250", "Balustrade", z=0.15)]
        made.append(wall(s, "Roof", (HALL[0], 0.25), (HALL[1], 0.25), 2.8, "Parapet 300", "Attic", z=0.15))
        made.append(wall(s, "Roof", (HALL[1], D - 0.25), (HALL[0], D - 0.25), 2.8, "Parapet 300", "Attic", z=0.15))
        # iron balconies on levels 1 and 2, one to each window; a stone balcony over the main door
        for level in ("Level 1", "Level 2"):
            ww = WIN[level][0] / 2 + 0.25
            top = WIN[level][2]
            for i in range(8):
                (x0, y0), (x1, y1) = OCT[i], OCT[(i + 1) % 8]
                L = math.dist((x0, y0), (x1, y1))
                ux, uy = (x1 - x0) / L, (y1 - y0) / L
                nx, ny = uy, -ux                                    # outwards
                for ax in axes(i):
                    if i == 0 and level == "Level 1" and ax is not None and HALL[0] < ax < HALL[1]:
                        continue
                    cx, cy = edge_point(i, ax) if ax is not None else edge_point(i, 0)
                    pts = [(cx - ux * ww, cy - uy * ww), (cx + ux * ww, cy + uy * ww),
                           (cx + ux * ww + nx * 0.5, cy + uy * ww + ny * 0.5),
                           (cx - ux * ww + nx * 0.5, cy - uy * ww + ny * 0.5)]
                    made.append(slab(s, level, pts, "Iron balcony 150", top, "Iron balcony"))
                    made += s.t("create.railing", level=level, points=world([pts[1], pts[2], pts[3], pts[0]]),
                                height=round(top + 1.0, 2))["guids"]
        made.append(slab(s, "Level 1", rect(HALL[0] + 0.35, -1.1, HALL[1] - 0.35, 0.0), "Cornice 250", 0.15,
                         "Stone balcony"))
        pts = [(HALL[0] + 0.5, 0.0), (HALL[0] + 0.5, -0.95), (HALL[1] - 0.5, -0.95), (HALL[1] - 0.5, 0.0)]
        made += [wall(s, "Level 1", a, b, 1.0, "Balustrade 250", "Stone balcony", z=0.15)
                 for a, b in zip(pts, pts[1:])]
        # floors: vaulted floors on iron beams, the marble stair hall, the courtyards, the roof terrace
        slabs = [slab(s, "Basement", offset(OCT, 0.15), "Floor 300", name="Basement floor")]
        finish = {}                                     # renders colour a slab by its core: show the finish
        for level in ("Ground",) + tuple(UPPER) + ("Roof",):
            kind = {"Ground": "Vaulted floor 450", "Roof": "Roof terrace 500"}.get(level, "Oak floor 400")
            for name, pts in wing_polys().items():
                slabs.append(slab(s, level, pts, kind, name=f"Floor {name} {level}"))
                finish.setdefault("Oak" if kind == "Oak floor 400" else "Terrazzo", []).append(slabs[-1])
            hall = slab(s, level, rect(HALL[0], COURT, HALL[1], D - COURT),
                        "Roof terrace 500" if level == "Roof" else "Marble floor 450", name=f"Stair hall floor {level}")
            slabs.append(hall)
            finish.setdefault("Terrazzo" if level == "Roof" else "Marble", []).append(hall)
            if level != "Ground":
                s.t("create.slab_opening", slab=hall, points=FR(*WELL))
                if level != "Roof":
                    made += s.t("create.railing", level=level, points=[F(WELL[0], WELL[1]), F(WELL[0], WELL[3]),
                                                                       F(WELL[2], WELL[3]), F(WELL[2], WELL[1])],
                                height=1.1)["guids"]
        for u0, v0, u1, v1 in COURTS:
            slabs.append(slab(s, "Ground", rect(u0, v0, u1, v1), "Courtyard paving 150", name="Courtyard paving"))
        # the skylight over the stair: a glass lantern on a low wall
        made += box_walls(s, "Roof", *WELL, 0.9, "Parapet 300", "Lantern wall")
        slabs.append(slab(s, "Roof", rect(WELL[0] - 0.2, WELL[1] - 0.2, WELL[2] + 0.2, WELL[3] + 0.2), "Skylight 60",
                          1.0, "Skylight"))
        # the courtyard parapets on the roof
        for k, (u0, v0, u1, v1) in enumerate(COURTS):
            made.append(wall(s, "Roof", (u0, v0), (u1, v0), 1.1, "Parapet 300", "Courtyard parapet"))
            made.append(wall(s, "Roof", (u1, v1), (u0, v1), 1.1, "Parapet 300", "Courtyard parapet north"))
            made.append(wall(s, "Roof", (u0, v1), (u0, v0), 1.1, "Parapet 300", "Courtyard parapet"))
            made.append(wall(s, "Roof", (u1, v0), (u1, v1), 1.1, "Parapet 300", "Courtyard parapet"))
        # the Carrara marble stair: a U stair in the middle of the hall, from the ground floor to level 3
        stair = s.t("create.stair", level="Ground", start=F(26.05, 15.6), end=F(26.05, 27.6), width=2.2, shape="U",
                    turn="right", storeys=3, cut_slab=False)["guids"]
        s.material(stair, "Marble")
        tint(s, stair, "Marble")
        made += stair
        # vestibule steps inside the three portals, from the street up to the ground floor
        for i, a in PORTALS.items():
            made += vestibule(s, i, a, streets[i])
        # a later water tank house on the east wing's roof
        tank = box_walls(s, "Roof", 47.5, 16.0, 51.5, 21.0, 2.6, "Core wall 250", "Water tank house")
        tank.append(slab(s, "Roof", rect(47.3, 15.8, 51.7, 21.2), "Floor 300", 2.9, "Water tank house"))
        s.surface(mk.by.get("D1 Street portal", []), "Wrought iron")
        for srf, gs in finish.items():
            s.surface(gs, srf, side="Top")
        made += mk.name(s)
        s.status(made + slabs + tank, "existing")


def vestibule(s, i, a, street):
    """Steps up from the street inside a portal: granite steps to the ground floor (+1.6), and an opening in the
    floor over them."""
    rise = ELEV["Ground"] - street
    n = max(2, math.ceil(rise / 0.18))
    r = rise / n
    t = THICK["Ground"]
    run = 0.3 * (n - 1)
    lo, hi = a - 1.5, a + 1.5
    if i == 0:
        box = lambda d0, d1: rect(lo, d0, hi, d1)
        name = "south"
    elif i == 4:
        box = lambda d0, d1: rect(lo, D - d1, hi, D - d0)
        name = "north"
    else:
        box = lambda d0, d1: rect(W - d1, lo, W - d0, hi)
        name = "east"
    made = [slab(s, "Ground", box(0.0, t), "Step 450", street - ELEV["Ground"] + 0.02, "Threshold")]
    for k in range(1, n):
        made.append(slab(s, "Ground", box(t + 0.3 * (k - 1), t + run), "Step 450",
                         street - ELEV["Ground"] + r * k, "Vestibule step"))
    floor = named("IfcSlab", f"Floor {name} Ground")
    if floor:
        s.t("create.slab_opening", slab=floor[0], points=world(box(t - 0.05, t + run)))
    return made


def program(s: Studio):
    with s.milestone("M2 Open house: the program",
                     "The street facades restored; a public ground floor (the library in the old ballroom on "
                     "Monteverde, a study room, a café with its terrace in the east courtyard, workshops on "
                     "Cuestas, an exhibition and the halls); 52 student rooms on levels 1 and 2 and 26 studio flats "
                     "for young workers on level 3, each with its own shower room; shared kitchens and common "
                     "rooms in the corners; new balconies, French doors, open steel stairs and shade sails in the "
                     "courtyards; two lifts, platform lifts in the portals; a roof terrace. New work: status new."):
        made, gone, mk = [], [], Marks()
        # lifts in the stair hall, from the basement to the roof
        for u0, v0, u1, v1 in LIFTS:
            core = box_walls(s, "Basement", u0, v0, u1, v1, 24.6, "Core wall 250", "Lift")
            made += core
            for level, z in [lv for lv in LEVELS if lv[0] != "Street"]:
                mk.open(s, "D6 Lift door", "door", core[0], (u1 - u0) / 2, 1.0, 2.2, z - ELEV["Basement"])
            for level in ("Ground",) + tuple(UPPER) + ("Roof",):
                for g in named("IfcSlab", f"Stair hall floor {level}"):
                    s.t("create.slab_opening", slab=g, points=FR(u0, v0, u1, v1))
            made.append(slab(s, "Roof", rect(u0 - 0.1, v0 - 0.1, u1 + 0.1, v1 + 0.1), "Floor 300", 2.8, "Lift"))
        # a stair from the stair hall down to the basement
        made += s.t("create.stair", level="Basement", start=F(23.0, 11.3), end=F(29.5, 11.3), width=1.4,
                    height=H["Basement"])["guids"]
        # the courtyards: balconies on three sides on every floor, French doors to them, an open steel stair
        for k, (u0, v0, u1, v1) in enumerate(COURTS):
            west = k == 0
            uw = u0 if west else u1                       # the wing side
            sgn = 1 if west else -1
            a, b = uw + sgn * 0.25, uw + sgn * (0.25 + BALC)
            uh = u1 - 0.25 if west else u0 + 0.25        # the stair hall side
            for level in UPPER + ["Roof"]:
                if level != "Roof":
                    made.append(slab(s, level, rect(min(a, uh), v0 + 0.25, max(a, uh), v0 + 0.25 + BALC),
                                     "Balcony 180", 0.0, "Courtyard balcony"))
                    made.append(slab(s, level, rect(min(a, b), v0 + 0.25 + BALC, max(a, b), v1 - 0.25 - BALC),
                                     "Balcony 180", 0.0, "Courtyard balcony"))
                made.append(slab(s, level, rect(min(a, uh), v1 - 0.25 - BALC, max(a, uh), v1 - 0.25), "Balcony 180",
                                 0.0, "Courtyard balcony"))
                stair_edge = uh - sgn * 2.6
                if level == "Roof":
                    pts = [(a, v1 - 0.25 - BALC), (stair_edge, v1 - 0.25 - BALC)]
                else:
                    pts = [(uh, v0 + 0.25 + BALC), (b, v0 + 0.25 + BALC), (b, v1 - 0.25 - BALC),
                           (stair_edge, v1 - 0.25 - BALC)]
                made += s.t("create.railing", level=level, points=world(pts), height=1.1)["guids"]
            st = s.t("create.stair", level="Ground", start=F(uh - sgn * 0.7, v1 - 0.3 - BALC),
                     end=F(uh - sgn * 0.7, v1 - 7.0), width=1.2, shape="U", turn="right" if west else "left",
                     storeys=4, cut_slab=False)["guids"]
            s.material(st, "Ochre steel")
            tint(s, st, "Faded ochre")
            made += st
            # a slatted pergola over the middle of the courtyard, at the height of the roof: summer shade
            beams = [s.beam("Roof", F(u0, v), F(u1, v), top=1.5) for v in (16.5, 23.5, 30.5)]
            s.material(beams, "Ochre steel")
            made += beams
            u = u0 + 0.4
            while u < u1 - 0.4:
                made.append(slab(s, "Roof", rect(u, 16.3, u + 0.12, 30.7), "Shade slat 60", 1.56, "Courtyard pergola"))
                u += 0.55
        gone += [g for lv in ("Roof",) for g in named("IfcWall", "Courtyard parapet north", lv)]
        for level in ["Ground"] + UPPER:
            for name in ("south", "north", "west", "east"):
                old = [g for g in named("IfcWindow", "W6 Courtyard window", level)
                       if _host(g) in named("IfcWall", f"Courtyard wall {name}", level)]
                gone += old
                host = named("IfcWall", f"Courtyard wall {name}", level)[0]
                a, b = court_walls()[name]
                for p in court_axes(name):
                    if level == "Ground":
                        mk.open(s, "D7 Courtyard door, ground floor", "door", host, along(a, b, p), 1.4, 3.4, 0.0)
                    else:
                        mk.open(s, "D8 Balcony door", "door", host, along(a, b, p), 1.2, 2.7, 0.0)
        # the corner rooms: glass screens to the corridors
        corners = [((COURT, SPINE), (COURT, COURT), (SPINE, COURT), (COURT, COURT)),
                   ((W - COURT, SPINE), (W - COURT, COURT), (W - SPINE, COURT), (W - COURT, COURT)),
                   ((W - COURT, D - SPINE), (W - COURT, D - COURT), (W - SPINE, D - COURT), (W - COURT, D - COURT)),
                   ((COURT, D - SPINE), (COURT, D - COURT), (SPINE, D - COURT), (COURT, D - COURT))]
        for level in ["Ground"] + UPPER:
            h = H[level] - 0.45
            for a1, b1, a2, b2 in corners:
                for a, b in ((a1, b1), (a2, b2)):
                    g = wall(s, level, a, b, h, "Glass wall 60", "Corner screen")
                    made.append(g)
                    mk.open(s, "D9 Glass door", "door", g, math.dist(a, b) / 2, 1.2, 2.4, 0.0)
        # rooms on the street: a partition between each pair of windows, a shower room in each
        for level in UPPER:
            t, h = THICK[level], H[level] - 0.45
            for u in PART_S:
                made.append(wall(s, level, (u, t), (u, SPINE - 0.25), h, "Room wall 200", "Room partition"))
                made.append(wall(s, level, (u, D - t), (u, D - SPINE + 0.25), h, "Room wall 200", "Room partition"))
            for v in PART_W:
                made.append(wall(s, level, (t, v), (SPINE - 0.25, v), h, "Room wall 200", "Room partition"))
                made.append(wall(s, level, (W - t, v), (W - SPINE + 0.25, v), h, "Room wall 200", "Room partition"))
            for side, x, y in street_modules():
                P, _ = frame(side, x, y)
                L = y - x
                d0, d1 = SPINE - 0.25 - 2.1, SPINE - 0.25
                made.append(wall(s, level, P(L - 1.75, d0), P(L - 1.75, d1), h - 0.4, "Partition 120", "Shower room"))
                front = wall(s, level, P(L - 1.75, d0), P(L - 0.1, d0), h - 0.4, "Partition 120", "Shower room")
                made.append(front)
                mk.open(s, "D10 Shower room door", "door", front, 0.8, 0.7, 2.1, 0.0)
        # the ground floor: wide openings between the public rooms, the café counter
        g0 = "Ground"
        for u in (S_MODS[0][1], S_MODS[1][2]):
            for v0, v1 in ((THICK[g0], SPINE), (D - THICK[g0], D - SPINE)):
                hosts = [g for g in named("IfcWall", "Cross wall", g0) if _near(g, (u, (v0 + v1) / 2))]
                if hosts:
                    mk.open(s, "D11 Wide opening", "door", hosts[0], abs(v1 - v0) / 2, 2.4, 3.4, 0.0)
        made.append(slab(s, g0, rect(46.5, 7.4, 52.5, 8.1), "Counter 1000", 1.0, "Café counter"))
        made.append(slab(s, g0, rect(1.6, 44.0, 6.0, 44.7), "Counter 1000", 1.0, "Library desk"))
        # platform lifts beside the vestibule steps
        for i, a in PORTALS.items():
            z = portal_sill(s, i) - ELEV[g0]
            t = THICK[g0]
            box = {0: (a + 1.6, t + 0.1, a + 3.0, t + 1.7), 4: (a + 1.6, D - t - 1.7, a + 3.0, D - t - 0.1),
                   2: (W - t - 1.7, a + 1.6, W - t - 0.1, a + 3.0)}[i]
            made += box_walls(s, g0, *box, round(-z + 1.2, 2), "Glass wall 60", "Platform lift", z=z)
            floor = named("IfcSlab", f"Floor {({0: 'south', 4: 'north', 2: 'east'})[i]} {g0}")
            if floor:
                s.t("create.slab_opening", slab=floor[0], points=FR(*box))
        # the courtyards on the ground floor: a reading garden (west) and the café terrace (east)
        u0, v0, u1, v1 = COURTS[0]
        for vb in ((13.0, 20.0), (27.0, 34.0)):
            made.append(slab(s, g0, rect(u0 + 0.6, vb[0], u0 + 3.2, vb[1]), "Planting 600", 0.45, "Planting bed"))
            made += box_walls(s, g0, u0 + 0.5, vb[0] - 0.1, u0 + 3.3, vb[1] + 0.1, 0.5, "Planter wall 200", "Planter")
        made.append(slab(s, g0, rect(15.6, 21.2, 19.4, 25.8), "Water 100", 0.25, "Basin"))
        made += box_walls(s, g0, 15.5, 21.1, 19.5, 25.9, 0.45, "Planter wall 200", "Basin")
        u0, v0, u1, v1 = COURTS[1]
        for vb in ((13.0, 20.0), (27.0, 34.0)):
            made.append(slab(s, g0, rect(u1 - 3.2, vb[0], u1 - 0.6, vb[1]), "Planting 600", 0.45, "Planting bed"))
            made += box_walls(s, g0, u1 - 3.3, vb[0] - 0.1, u1 - 0.5, vb[1] + 0.1, 0.5, "Planter wall 200", "Planter")
        # the roof terrace: pergolas and planters on Cerrito and Piedras, looking at the bay
        rf = "Roof"
        for v0, v1 in ((2.0, 8.2), (D - 8.2, D - 2.0)):
            cols = []
            for u in (11.0, 17.0, 37.5, 43.5):
                for v in (v0 + 0.3, v1 - 0.3):
                    cols.append(s.column(rf, F(u, v), 2.8))
            s.material(cols, "Ochre steel")
            s.t("elements.rename", elements=cols, name="Roof pergola")
            made += cols
            for ua, ub in ((10.6, 17.4), (37.1, 43.9)):
                u = ua
                while u < ub:
                    made.append(slab(s, rf, rect(u, v0, u + 0.12, v1), "Shade slat 60", 3.0, "Roof pergola"))
                    u += 0.5
            for ua, ub in ((3.0, 9.5), (45.0, 51.5)):
                made.append(slab(s, rf, rect(ua, v0 + 1.0, ub, v0 + 2.2), "Planting 600", 0.6, "Roof planter"))
        # rooms
        rooms = ground_rooms() + upper_rooms() + basement_rooms()
        for level, at, name in rooms:
            try:
                s.room(level, F(*at), name)
            except Exception as ex:  # noqa: BLE001
                print("room skipped:", level, name, str(ex)[:100])
        gone += named("IfcWall", "Water tank house") + named("IfcSlab", "Water tank house")
        made += mk.name(s)
        s.status(gone, "demolish")
        s.status(made, "new")


def _host(guid):
    from kimbim import app_bridge as B
    e = B._model.by_guid(guid)
    for fill in e.FillsVoids or ():
        return fill.RelatingOpeningElement.VoidsElements[0].RelatingBuildingElement.GlobalId
    return None


def _near(guid, uv, tol=0.6, reach=7.0):
    """Whether a wall's axis (from its placement: the start point and the direction) passes within tol of a
    grid point, no further than `reach` from its start."""
    import ifcopenshell.util.placement as P
    from kimbim import app_bridge as B
    m = P.get_local_placement(B._model.by_guid(guid).ObjectPlacement)
    a = G(m[0][3] / 1000.0, m[1][3] / 1000.0)              # the model is in millimetres
    d = (m[0][0] * CA + m[1][0] * SA, -m[0][0] * SA + m[1][0] * CA)
    t = (uv[0] - a[0]) * d[0] + (uv[1] - a[1]) * d[1]
    return -0.1 < t < reach and math.dist(uv, (a[0] + t * d[0], a[1] + t * d[1])) < tol


def ground_rooms():
    g = "Ground"
    r = [(g, (3.4, 23.5), "Library"), (g, (4.0, 43.0), "Library"), (g, (4.0, 4.0), "Reception"),
         (g, (50.5, 4.0), "Café"), (g, (50.5, 43.0), "Workshop"),
         (g, (12.0, 3.4), "Exhibition"), (g, (18.0, 3.4), "Exhibition"), (g, (27.25, 3.4), "Hall"),
         (g, (36.0, 3.4), "Café"), (g, (42.5, 3.4), "Café"), (g, (12.0, 43.6), "Study room"),
         (g, (18.0, 43.6), "Study room"), (g, (27.25, 43.6), "Hall"), (g, (36.0, 43.6), "Workshop"),
         (g, (42.5, 43.6), "Workshop"), (g, (51.1, 13.8), "Workshop"), (g, (51.1, 23.5), "Workshop"),
         (g, (51.1, 33.0), "Workshop"), (g, (16.1, 23.5), "Courtyard"), (g, (38.4, 23.5), "Courtyard"),
         (g, (27.25, 34.0), "Stair hall")]
    r += [(g, p, "Corridor") for p in ((8.4, 23.5), (27.25, 8.4), (27.25, 38.6), (46.1, 23.5))]
    return r


def upper_rooms():
    out = []
    for level in UPPER:
        home = "Studio flat" if level == "Level 3" else "Student room"
        for side, x, y in street_modules():
            P, _ = frame(side, x, y)
            out.append((level, P((y - x) / 2 - 0.4, 2.5), home))
        corner = {"Level 1": ["Shared kitchen", "Common room", "Shared kitchen", "Common room"],
                  "Level 2": ["Shared kitchen", "Common room", "Shared kitchen", "Common room"],
                  "Level 3": ["Shared kitchen", "Common room", "Shared kitchen", "Common room"]}[level]
        for (u, v), name in zip(((4.0, 4.0), (50.5, 4.0), (50.5, 43.0), (4.0, 43.0)), corner):
            out.append((level, (u, v), name))
        mids = {"Level 1": ("Study room", "Laundry"), "Level 2": ("Study room", "Common room"),
                "Level 3": ("Common room", "Laundry")}[level]
        out += [(level, (27.25, 3.4), mids[0]), (level, (27.25, 43.6), mids[1]),
                (level, (27.25, 34.0), "Stair hall")]
        out += [(level, p, "Corridor") for p in ((8.4, 23.5), (27.25, 8.4), (27.25, 38.6), (46.1, 23.5))]
    return out


def basement_rooms():
    b = "Basement"
    return [(b, (16.0, 3.4), "Bike store"), (b, (27.25, 3.4), "Store"), (b, (38.0, 3.4), "Store"),
            (b, (16.0, 43.6), "Plant"), (b, (38.0, 43.6), "Plant"), (b, (3.4, 23.5), "Store"),
            (b, (51.1, 23.5), "Workshop"), (b, (16.1, 23.5), "Store"), (b, (38.4, 23.5), "Store"),
            (b, (27.25, 22.0), "Stair hall")]


# ---------------------------------------------------------------- option: the mansards rebuilt

OPTIONS = {"mansard": "Option B - the mansards rebuilt"}
RISE, PITCH = 3.4, 70.0
RUN = RISE / math.tan(math.radians(PITCH))
FOOT = 0.4                                        # the mansard's foot, in from the street face
PAVILIONS = {
    "Cerrito": rect(HALL[0] - 0.4, FOOT, HALL[1] + 0.4, 9.4),
    "Piedras": rect(HALL[0] - 0.4, D - 9.4, HALL[1] + 0.4, D - FOOT),
    "Cuestas": rect(W - 9.4, 18.2, W - FOOT, 28.8),
    "Monteverde": rect(FOOT, 18.2, 9.4, 28.8),
}
_c = CH + FOOT * math.sqrt(2) - FOOT
PAVILIONS.update({
    "Cerrito and Monteverde": [(FOOT + _c, FOOT), (9.4, FOOT), (9.4, 9.4), (FOOT, 9.4), (FOOT, FOOT + _c)],
    "Cerrito and Cuestas": [(W - 9.4, FOOT), (W - FOOT - _c, FOOT), (W - FOOT, FOOT + _c), (W - FOOT, 9.4), (W - 9.4, 9.4)],
    "Cuestas and Piedras": [(W - 9.4, D - 9.4), (W - FOOT, D - 9.4), (W - FOOT, D - FOOT - _c), (W - FOOT - _c, D - FOOT),
                            (W - 9.4, D - FOOT)],
    "Piedras and Monteverde": [(FOOT, D - 9.4), (9.4, D - 9.4), (9.4, D - FOOT), (FOOT + _c, D - FOOT), (FOOT, D - FOOT - _c)],
})


def _street_edge(a, b):
    """Whether a pavilion edge lies on the street side (near the outline)."""
    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    return min(m[0], m[1], W - m[0], D - m[1]) < 1.0 or (abs(a[0] - b[0]) > 0.1 and abs(a[1] - b[1]) > 0.1)


def mansard_side(s, a, b, z0=0.15, thick=0.2):
    """One steep side of a mansard: a slab tilted 70 degrees, rising inwards from the edge a-b (grid)."""
    L = math.dist(a, b)
    dx, dy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    ix, iy = -dy, dx                                   # inwards (the pavilion outline runs counter-clockwise)
    w = math.hypot(RUN, RISE)
    off = 60.0
    g = s.slab("Roof", [[0, 0], [w, 0], [w, L], [0, L]], type="Zinc roof 200", offset=off)
    s.t("elements.set_slab_slope", elements=[g], slope_x=round(RISE / RUN, 6))
    s.t("elements.rotate", elements=[g], angle=round(ANGLE + math.degrees(math.atan2(iy, ix)), 4), center=[0, 0])
    x, y = F(*b)
    s.t("elements.move", elements=[g], dx=x, dy=y, dz=round(z0 - (off - thick), 4))
    return g


def dormer(s, a, b, at):
    """A dormer on the mansard side a-b, `at` metres from a: a front wall with a window, two cheeks, a hip roof."""
    L = math.dist(a, b)
    dx, dy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    ix, iy = -dy, dx
    c = (a[0] + dx * at + ix * 0.1, a[1] + dy * at + iy * 0.1)
    p0, p1 = (c[0] - dx * 0.8, c[1] - dy * 0.8), (c[0] + dx * 0.8, c[1] + dy * 0.8)
    q0, q1 = (p0[0] + ix * 1.1, p0[1] + iy * 1.1), (p1[0] + ix * 1.1, p1[1] + iy * 1.1)
    front = wall(s, "Roof", p0, p1, 2.4, "Parapet 300", "Dormer", z=0.15)
    made = [front, wall(s, "Roof", q0, p0, 2.4, "Parapet 300", "Dormer", z=0.15),
            wall(s, "Roof", p1, q1, 2.4, "Parapet 300", "Dormer", z=0.15)]
    made.append(s.opening("window", front, 0.8, 1.0, 1.5, sill=0.5))
    made.append(s.roof("Roof", world([(p0[0] - dx * 0.15 - ix * 0.15, p0[1] - dy * 0.15 - iy * 0.15),
                                      (p1[0] + dx * 0.15 - ix * 0.15, p1[1] + dy * 0.15 - iy * 0.15),
                                      (q1[0] + dx * 0.15, q1[1] + dy * 0.15), (q0[0] - dx * 0.15, q0[1] - dy * 0.15)]),
                       kind="hip", pitch=38, offset=2.55, thickness=0.15))
    return made


def options(s: Studio):
    with s.option(OPTIONS["mansard"]):
        with s.milestone(f"M2 {OPTIONS['mansard']}",
                         "The mansards that crowned the chamfers and the middle of each facade until 1912 come back "
                         "as eight zinc pavilions with dormers, with studio flats under them; the attics and the "
                         "roof pergolas go (docs/options.md)."):
            made = []
            gone = named("IfcWall", "Attic")
            from kimbim import app_bridge as B
            for e in list(B._model.by_type("IfcProduct")):
                if (e.Name or "") in ("Roof pergola", "Roof planter"):
                    gone.append(e.GlobalId)
            new_gone = [g for g in gone if g not in named("IfcWall", "Attic")]
            if new_gone:
                s.t("elements.delete", elements=new_gone)
            s.status(named("IfcWall", "Attic"), "demolish")
            for name, poly in PAVILIONS.items():
                sides = list(zip(poly, poly[1:] + poly[:1]))
                for a, b in sides:
                    made.append(mansard_side(s, a, b))
                top = offset(poly, RUN)
                made.append(s.roof("Roof", world(top), kind="hip", pitch=22, offset=round(0.15 + RISE, 2),
                                   thickness=0.2))
                for a, b in sides:
                    if not _street_edge(a, b):
                        continue
                    L = math.dist(a, b)
                    n = max(1, int(L // 3.4))
                    for k in range(n):
                        made += dormer(s, a, b, L * (k + 0.5) / n)
            s.material([m for m in made if m], "Zinc sheet")
            s.status([m for m in made if m], "new")


def mansard_area():
    """The floor under the rebuilt mansards (m²), for the booklet."""
    total = 0.0
    for poly in PAVILIONS.values():
        pts = offset(poly, 0.3)
        total += abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))) / 2
    return total


# ---------------------------------------------------------------- life

def life(s: Studio):
    with s.milestone("M3 Life in the house",
                     "Student rooms and studio flats furnished (beds, desks, wardrobes, showers, kitchenettes), "
                     "shared kitchens, common rooms and study rooms; the library with its shelves and long tables, "
                     "the café and its terrace, workshops, the exhibition; trees, benches and a basin in the "
                     "courtyards; plants and chairs on the balconies; the roof terrace; people everywhere. White "
                     "plaster ceilings under the floors."):
        from kimbim import app_bridge as B
        import ifcopenshell.util.element as EL
        for e in B._model.by_type("IfcSlab"):              # the ceilings: plaster under the vaulted floors
            st = EL.get_container(e)
            if st is not None and st.Name in ("Ground", "Level 1", "Level 2", "Level 3", "Roof") \
                    and not (e.Name or "").startswith("Sea"):
                try:
                    s.surface([e.GlobalId], "Plaster white", side="Bottom")
                except Exception:  # noqa: BLE001 - a slab without a bottom face
                    pass
        sitting = [k for k in s.catalogue if k.endswith("_sitting")]
        ppl = [k for k, v in s.catalogue.items() if v["kind"] == "person" and "sitting" not in k]
        young = [k for k in ppl if any(w in k for w in ("teen", "young", "casual", "tank", "red", "hoodie", "jacket"))] or ppl

        def put(asset, level, u, v, z=0.0, turn=0.0):
            return s.place_at(asset, level, *F(u, v), z, ANGLE + turn)

        def crowd(level, zone, n, z=0.0, who=None):
            u0, v0, u1, v1 = zone
            for _ in range(n):
                s.place_at(rnd.choice(who or young), level, *F(rnd.uniform(u0, u1), rnd.uniform(v0, v1)), z,
                           rnd.uniform(0, 360))

        # the rooms on the street: bed, desk at the window, wardrobe, shower room
        for level in UPPER:
            flat = level == "Level 3"
            for side, x, y in street_modules():
                P, turn = frame(side, x, y)
                L, t = y - x, THICK[level]

                def at(asset, sd, dd, rot=0.0, z=0.0):
                    u, v = P(sd, dd)
                    return put(asset, level, u, v, z, turn + rot)
                at("bedDouble" if flat else "bedSingle", 0.75 if not flat else 1.0, t + 1.25, 0.0)
                at("desk", L / 2 + 0.3, t + 0.45, 180.0)
                at("chairDesk", L / 2 + 0.3, t + 1.15, 0.0)
                at("bookcaseClosedWide", L - 0.35, t + 1.6, 90.0)
                at("shower", L - 0.55, SPINE - 0.85, 0.0)
                at("toilet", L - 1.35, SPINE - 1.0, 90.0)
                if flat:
                    at("kitchenCabinet", 0.35, SPINE - 1.0, -90.0)
                    at("kitchenSink", 0.35, SPINE - 1.6, -90.0)
                    at("tableRound", L / 2 - 0.3, t + 3.1)
                    at("chair", L / 2 - 0.9, t + 3.1, -90.0)
                    at("chair", L / 2 + 0.3, t + 3.1, 90.0)
                else:
                    at("lampRoundFloor", 0.4, t + 0.4)
                if rnd.random() < 0.35:
                    at(rnd.choice(sitting), L / 2 + 0.3, t + 1.15, 0.0)
                elif rnd.random() < 0.3:
                    at(rnd.choice(young), L / 2, t + 2.6, rnd.uniform(0, 360))
            # shared kitchens and common rooms in the corners, study rooms and laundries in the middle
            for (u, v), kind in zip(((4.6, 4.6), (49.9, 4.6), (49.9, 42.4), (4.6, 42.4)),
                                    ("kitchen", "common", "kitchen", "common")):
                if kind == "kitchen":
                    for k in range(5):
                        put("kitchenCabinet" if k % 2 else "kitchenStove", level, u - 2.4 + k * 0.62,
                            v - 3.1 if v < 20 else v + 3.1, turn=0.0 if v < 20 else 180.0)
                    put("kitchenFridgeLarge", level, u + 1.0, v - 3.1 if v < 20 else v + 3.1, turn=0.0 if v < 20 else 180.0)
                    put("kitchenBar", level, u, v - 0.6 if v < 20 else v + 0.6)
                    put("table", level, u + 1.0, v + 1.6 if v < 20 else v - 1.6)
                    for du in (-0.3, 0.6, 1.5):
                        for dv in (-0.6, 0.6):
                            put("chair", level, u + du, (v + 1.6 if v < 20 else v - 1.6) + dv, turn=0.0 if dv < 0 else 180.0)
                    crowd(level, (u - 2.0, v - 2.0, u + 2.0, v + 2.0), 3)
                else:
                    put("loungeSofaCorner", level, u - 1.2, v - 1.6 if v < 20 else v + 1.6)
                    put("tableCoffee", level, u, v)
                    put("rugRectangle", level, u, v)
                    put("loungeDesignChair", level, u + 1.8, v + 0.6, turn=90.0)
                    put("televisionModern", level, u - 2.8, v, turn=-90.0)
                    put("bookcaseOpen", level, u + 2.6, v - 2.2 if v < 20 else v + 2.2)
                    crowd(level, (u - 1.5, v - 1.5, u + 1.5, v + 1.5), 2, who=sitting)
            mid = {"Level 1": ("study", "laundry"), "Level 2": ("study", "common"), "Level 3": ("common", "laundry")}[level]
            for (u, v), kind in zip(((27.25, 3.6), (27.25, 43.4)), mid):
                if kind == "study":
                    for du in (-2.4, 2.4):
                        put("tableCross", level, u + du, v)
                        for dv in (-0.7, 0.7):
                            for k in (-0.6, 0.6):
                                put("chairDesk", level, u + du + k, v + dv, turn=0.0 if dv < 0 else 180.0)
                    crowd(level, (u - 3.5, v - 1.0, u + 3.5, v + 1.0), 5, who=sitting)
                elif kind == "laundry":
                    for k in range(5):
                        put("washer", level, u - 3.0 + k * 0.7, v - 2.0 if v < 20 else v + 2.0)
                    put("tableCross", level, u, v + 0.4 if v < 20 else v - 0.4)
                else:
                    put("loungeSofaLong", level, u - 1.5, v)
                    put("loungeSofa", level, u + 1.5, v, turn=180.0)
                    put("tableCoffee", level, u, v)
                    crowd(level, (u - 2.5, v - 1.0, u + 2.5, v + 1.0), 3, who=sitting)
            # balconies: plants on the railings, chairs, students
            for k, (u0, v0, u1, v1) in enumerate(COURTS):
                ub = u0 + 1.05 if k == 0 else u1 - 1.05
                for v in range(13, 35, 4):
                    put(rnd.choice(["bush_flowers", "potted_plant", "bush_flowers"]), level, ub + (0.5 if k == 0 else -0.5),
                        v + rnd.uniform(-0.5, 0.5))
                for v in (16.0, 26.0):
                    put("chair", level, ub, v, turn=-90.0 if k == 0 else 90.0)
                for u in range(int(u0) + 2, int(u1) - 1, 4):
                    put("potted_plant", level, u, v0 + 1.5)
                crowd(level, (ub - 0.4, 12.0, ub + 0.4, 34.0), 3)
                crowd(level, (u0 + 1.5, v1 - 1.5, u1 - 3.0, v1 - 0.6), 2)
        # the ground floor: the library in the old ballroom, the study room, the café, workshops, exhibition
        g = "Ground"
        for v in (11.0, 14.5, 18.0, 21.5, 25.5, 29.0, 32.5, 36.0):
            put("wooden_bookshelf_worn", g, 1.25, v, turn=-90.0)
        for v in (14.0, 20.0, 27.0, 33.0):
            put("tableCross", g, 4.0, v, turn=90.0)
            for dv in (-0.7, 0.7):
                for du in (-0.65, 0.65):
                    put("chair", g, 4.0 + du, v + dv, turn=0.0 if dv < 0 else 180.0)
            put("lampRoundFloor", g, 5.9, v + 1.4)
        crowd(g, (2.5, 11.0, 5.5, 36.0), 12, who=sitting)
        crowd(g, (1.5, 12.0, 6.0, 36.0), 5)
        for u in (2.0, 4.0, 6.0):
            put("wooden_bookshelf_worn", g, u, 45.5, turn=180.0)
        for u in (12.0, 16.5, 20.5):
            put("tableCross", g, u, 43.4)
            for du in (-0.6, 0.6):
                for dv in (-0.7, 0.7):
                    put("chairDesk", g, u + du, 43.4 + dv, turn=0.0 if dv < 0 else 180.0)
                    put("computerScreen", g, u + du, 43.4 + dv * 0.3, z=0.75, turn=180.0 if dv < 0 else 0.0)
        crowd(g, (10.5, 42.0, 21.5, 45.0), 8, who=sitting)
        for u, v in ((35.0, 2.6), (38.0, 4.6), (41.0, 2.6), (43.3, 4.6), (48.3, 2.8), (51.0, 5.4), (49.5, 9.0)):
            put("tableRound", g, u, v)
            for k in range(3):
                a = rnd.uniform(0, 360)
                put("chair", g, u + 0.8 * math.cos(math.radians(a)), v + 0.8 * math.sin(math.radians(a)), turn=a + 90)
        for u in (47.0, 48.2, 49.4, 50.6, 51.8):
            put("stoolBar", g, u, 6.8)
        put("cash_register", g, 51.8, 7.7, z=1.0, turn=180.0)
        put("display_bread", g, 47.5, 7.7, z=1.0, turn=180.0)
        crowd(g, (33.0, 1.5, 53.0, 9.0), 14, who=sitting)
        crowd(g, (33.0, 1.5, 53.0, 9.0), 5)
        for u in (12.0, 15.5, 19.0):
            put("bookcaseClosedWide", g, u, 1.4)
        crowd(g, (10.5, 1.5, 21.5, 6.0), 7, who=ppl)
        put("desk", g, 4.2, 4.6, turn=45.0)
        put("chairDesk", g, 3.6, 4.0, turn=225.0)
        for v in (13.0, 23.5, 33.0):
            put("tableCross", g, 51.0, v, turn=90.0)
            put("steel_frame_shelves_01", g, 53.0, v - 2.5, turn=90.0)
            put("steel_frame_shelves_01", g, 53.0, v + 2.5, turn=90.0)
            crowd(g, (49.0, v - 3.0, 52.5, v + 3.0), 3)
        for u in (36.0, 42.5):
            put("tableCross", g, u, 43.6)
            put("steel_frame_shelves_01", g, u, 45.6, turn=180.0)
        crowd(g, (33.0, 42.0, 53.0, 45.5), 5)
        crowd(g, (24.0, 3.0, 30.5, 6.5), 6, who=ppl)
        crowd(g, (23.0, 12.0, 31.5, 36.0), 10, who=ppl)
        for level in UPPER:
            crowd(level, (WELL[0] - 1.2, WELL[1] - 3.5, WELL[2] + 1.2, WELL[1] - 0.5), 2, who=ppl)
        # the courtyards: jacarandas in the reading garden, citrus-sized trees and tables on the café terrace
        u0, v0, u1, v1 = COURTS[0]
        for vb in ((13.0, 20.0), (27.0, 34.0)):
            for v in (vb[0] + 1.8, vb[1] - 1.8):
                put(rnd.choice(["jacaranda_1", "jacaranda_2"]), g, u0 + 1.9, v, z=0.45, turn=rnd.uniform(0, 360))
            put("bush_flowers", g, u0 + 1.9, (vb[0] + vb[1]) / 2, z=0.45)
        for v in (12.0, 35.0):
            put("park_bench", g, 17.0, v, turn=0.0 if v < 20 else 180.0)
        for v in (21.0, 26.0):
            put("park_benchcushion", g, 20.8, v, turn=90.0)
        crowd(g, (13.0, 11.5, 21.0, 35.5), 10, who=sitting)
        crowd(g, (13.0, 11.5, 21.0, 35.5), 6)
        u0, v0, u1, v1 = COURTS[1]
        for vb in ((13.0, 20.0), (27.0, 34.0)):
            for v in (vb[0] + 1.8, vb[1] - 1.8):
                put(rnd.choice(["young_tree", "ceibo_1"]), g, u1 - 1.9, v, z=0.45, turn=rnd.uniform(0, 360))
        for u, v in ((35.0, 13.0), (38.5, 14.5), (35.0, 18.0), (38.5, 21.0), (35.0, 24.5), (38.5, 28.0), (35.0, 31.5),
                     (38.0, 34.5)):
            put("outdoor_table_chair_set_01", g, u, v, turn=rnd.uniform(0, 90))
        for v in (16.0, 26.0):
            put("detail_parasol_b", g, 36.8, v)
        crowd(g, (33.5, 11.5, 40.0, 35.5), 12, who=sitting)
        crowd(g, (33.5, 11.5, 40.0, 35.5), 4)
        # the roof terrace
        rf = "Roof"
        for v in (5.1, D - 5.1):
            for u in (12.5, 15.5, 39.0, 42.0):
                put("tableRound", rf, u, v)
                put("chair", rf, u - 0.8, v, turn=-90.0)
                put("chair", rf, u + 0.8, v, turn=90.0)
            for u in (5.0, 7.5, 47.0, 49.5):
                put("loungeDesignChair", rf, u, v + (1.2 if v < 20 else -1.2), turn=180.0 if v < 20 else 0.0)
            crowd(rf, (10.5, v - 2.5, 44.0, v + 2.5), 8)
        for u, v in ((3.5, 15.0), (3.5, 32.0), (51.0, 15.0), (51.0, 32.0), (27.25, 12.5)):
            put("potted_plant", rf, u, v)
        # the streets: lamps on the facades, people and benches
        for u in range(4, 54, 10):
            for v in (-2.4, D + 2.4):
                x, y = F(u, v)
                s.place_at("street_lamp_01", "Street", x, y, round(s.ground(x, y), 2), ANGLE)
        place = json.loads((SITE / "context" / "placements.json").read_text())
        for x, y, z, a in place["people"]:
            s.place_at(rnd.choice(ppl), "Street", x, y, z, a)


# ---------------------------------------------------------------- documents

VEHICLES = {"sedan", "suv", "taxi", "hatchback_sports", "van", "suv_luxury", "delivery", "truck"}
TOP = 23.2
PLANS = [("Basement", "Basement"), ("Ground", "Ground floor"), ("Level 1", "Level 1"), ("Level 2", "Level 2"),
         ("Level 3", "Level 3"), ("Roof", "Roof")]
SECTIONS = {  # name: (grid line start, end, depth m, z range)
    "Section A-A": ((-6, 23.0), (W + 6, 23.0), 3, (-2.5, TOP + 0.5)),
    "Section B-B": ((16.5, D + 6), (16.5, -6), 3, (-2.5, TOP + 0.5)),
}
ELEVATIONS = {
    "Cerrito elevation": ((-4, -8), (W + 4, -8), 9),
    "Piedras elevation": ((W + 4, D + 8), (-4, D + 8), 9),
    "Monteverde elevation": ((-8, D + 4), (-8, -4), 9),
    "Cuestas elevation": ((W + 8, -4), (W + 8, D + 4), 9),
}
SURVEY = {"Ground": "Ground floor survey", "Level 1": "Level 1 survey"}   # plans without the new rooms
DETAILS = {  # name: (line start, end, depth, (z0, z1)), sections at 1:20
    "Street wall detail": ((40.0, -1.6), (40.0, 2.0), 0.6, (ELEV["Level 1"] - 0.8, ELEV["Level 2"] + 0.6)),
    "Courtyard wall detail": ((16.13, 8.0), (16.13, 12.4), 0.6, (ELEV["Level 2"] - 0.7, ELEV["Level 3"] + 0.5)),
}


def _box(u0, v0, u1, v1, z0=0.0, z1=0.0):
    return [F(u, v) + [z] for u in (u0, u1) for v in (v0, v1) for z in (z0, z1)]


def _sheet(s, number, title, purpose="Restored presentation", paper="A1"):
    s.sheet(number, title, paper=paper, purpose=purpose)
    s.title_block(number, project="Hotel Nacional: open house", project_number="HNA-01",
                  client="Spiculo", address="Cerrito, Piedras, Monteverde and Juan Lindolfo Cuestas, Ciudad Vieja",
                  date="December 2026", issued="Concept design", revision="C1")
    return number


def site_plan_png():
    """The site map at 1:1000 as a PNG for the A-100 sheet (made in site/context/, which git ignores)."""
    sys.path.insert(0, str(PROJECT.parents[1] / "tools" / "geo"))
    import map as M

    style = {**json.loads((SITE / "map-style.json").read_text()), "size_mm": [800, 500],
             "extent": [-400, -250, 400, 250], "scale_bar": 50}
    return M.to_png(M.render(site, style), SITE / "context" / "site-plan-1000.png", dpi=200, font="IBM Plex Sans")


def hidden_sets(s):
    from kimbim import app_bridge as B
    context = [e.GlobalId for e in B._model.by_type("IfcBuildingElementProxy") if (e.Name or "").startswith("Context ")]
    cars = [e.GlobalId for e in B._model.by_type("IfcProduct") if e.IsTypedBy and any(
        (r.RelatingType.Tag or "") in VEHICLES for r in e.IsTypedBy)]
    people = [e.GlobalId for e in B._model.by_type("IfcProduct") if e.IsTypedBy and any(
        (r.RelatingType.Tag or "") in s.catalogue and s.catalogue[r.RelatingType.Tag]["kind"] == "person"
        for r in e.IsTypedBy)]
    terrain = [e.GlobalId for e in B._model.by_type("IfcGeographicElement")]
    sea = [e.GlobalId for e in B._model.by_type("IfcSlab") if (e.Name or "").startswith("Sea")]
    trees = [e.GlobalId for e in B._model.by_type("IfcProduct") if e.IsTypedBy and any(
        (r.RelatingType.Tag or "") in s.catalogue and s.catalogue[r.RelatingType.Tag]["kind"] == "tree"
        for r in e.IsTypedBy)]
    return context, cars, people, terrain, sea, trees


def documents(s: Studio):
    with s.milestone("M4 Drawings and sheets",
                     "Plans of every floor at 1:200, two sections and the four street elevations at 1:200, the "
                     "site plan at 1:1000, the survey plans and the existing, demolition and new plans, the "
                     "street wall and the courtyard wall at 1:20, the room, door and window schedules, on A1 "
                     "sheets in the Restored print pen set."):
        s.t("project.set_settings", changes={"sun": IDENT["sun"]})
        for name, d in s.drawings().items():
            if d["kind"] == "elevation" and d.get("auto"):
                s.t("drawings.delete", drawing=name)
        context, cars, people, terrain, sea, trees = hidden_sets(s)
        outside = context + cars + terrain + sea
        for level, _ in PLANS:
            name = f"{level} Floor Plan"
            s.t("drawings.set_scale", drawing=name, scale=200)
            s.hide_in([name], outside + trees)
            s.crop_world(name, _box(-3.5, -3.5, W + 3.5, D + 3.5), margin=3)
        from kimbim import app_bridge as B
        s.status([e.GlobalId for e in B._model.by_type("IfcSpace")], "new")   # the rooms are the new program
        # the survey purpose shows no rooms and no furniture: hiding a room in a drawing keeps its fill and label
        tables = s.t("graphics.tables")["tables"]
        sets, purposes = tables["visibility_sets"], tables["purposes"]
        sets["Survey"] = {"hidden_kinds": ["rooms", "furniture", "plumbing", "hvac", "electrical"], "rules": []}
        purposes["Restored survey"]["visibility"] = "Survey"
        s.t("project.set_settings", changes={"visibility_sets": sets, "purposes": purposes})
        for level, name in SURVEY.items():
            if name not in s.drawings():
                guid = s.t("drawings.create", kind="plan", level=level)["guid"]
                s.t("drawings.rename", drawing=guid, name=name)
            s.t("drawings.set_scale", drawing=name, scale=200)
            s.hide_in([name], outside + trees + people)
            s.crop_world(name, _box(-3.5, -3.5, W + 3.5, D + 3.5), margin=3)
        for name, (a, b, depth, (z0, z1)) in SECTIONS.items():
            s.section(name, [F(*a), F(*b)], scale=100, depth=depth)
            s.hide_in([name], outside)
            s.crop_world(name, [F(*a) + [z0], F(*b) + [z1]], margin=4)
        for name, (a, b, depth) in ELEVATIONS.items():
            s.elevation(name, [F(*a), F(*b)], scale=200, depth=depth)
            s.hide_in([name], outside + people + trees)
            s.crop_world(name, [F(*a) + [-2.0], F(*b) + [TOP]], margin=4)
        for name, (a, b, depth, (z0, z1)) in DETAILS.items():
            s.section(name, [F(*a), F(*b)], scale=20, depth=depth)
            s.hide_in([name], outside + people + trees)
            s.crop_world(name, [F(*a) + [z0], F(*b) + [z1]], margin=4)
            s.t("drawings.detail", drawing=name, level="fine")
        # schedules: rooms, doors and windows by mark
        s.t("schedules.save", name="Room areas", classes=["IfcSpace"],
            fields=[{"source": "info", "name": "level", "label": "Level"},
                    {"source": "attribute", "name": "LongName", "label": "Room"},
                    {"source": "quantity", "name": "area", "label": "Area m²"}],
            group_by=["info:level", "attribute:LongName"],
            sort=[{"field": {"source": "info", "name": "level"}}, {"field": {"source": "attribute", "name": "LongName"}}])
        ids = {}
        for cls, title, pset in (("IfcDoor", "Doors", "Pset_DoorCommon"), ("IfcWindow", "Windows", "Pset_WindowCommon")):
            ids[cls] = s.t("schedules.save", name=title, classes=[cls],
                           fields=[{"source": "attribute", "name": "Name", "label": "Mark"},
                                   {"source": "property", "name": "Status", "pset": pset, "label": "Status"},
                                   {"source": "quantity", "name": "width", "label": "Width m"},
                                   {"source": "quantity", "name": "height", "label": "Height m"},
                                   {"source": "quantity", "name": "count", "label": "Count"}],
                           group_by=["attribute:Name", f"property:{pset}.Status", "quantity:width", "quantity:height"],
                           sort=[{"field": {"source": "attribute", "name": "Name"}}])["id"]

        _sheet(s, "A-100", "Site plan")
        s.t("sheets.place_picture", sheet="A-100", path=str(site_plan_png()), at=[20, 20], width=800)
        for pair, num, title in ((PLANS[0:2], "A-101", "Basement and ground floor"),
                                 (PLANS[2:4], "A-102", "Levels 1 and 2"),
                                 (PLANS[4:6], "A-103", "Level 3 and roof")):
            _sheet(s, num, title)
            for i, (level, _) in enumerate(pair):
                s.put(num, f"{level} Floor Plan", (25 + 395 * i, 30), 200)
            s.t("sheets.place_symbol", sheet=num, kind="north", at=[800, 40])
            s.t("sheets.place_symbol", sheet=num, kind="scalebar", at=[640, 480], drawing=f"{pair[0][0]} Floor Plan")
        for num, name, title in (("A-201", "Section A-A", "Cross section"), ("A-202", "Section B-B", "Long section")):
            _sheet(s, num, title)
            s.put(num, name, (25, 110), 100)
            s.t("sheets.place_symbol", sheet=num, kind="scalebar", at=[640, 500], drawing=name)
        _sheet(s, "A-301", "Street elevations")
        s.put("A-301", "Cerrito elevation", (20, 20), 200)
        s.put("A-301", "Piedras elevation", (20, 175), 200)
        s.put("A-301", "Monteverde elevation", (20, 330), 200)
        s.put("A-301", "Cuestas elevation", (420, 330), 200)
        s.t("sheets.place_symbol", sheet="A-301", kind="scalebar", at=[660, 150], drawing="Cerrito elevation")
        _sheet(s, "A-401", "Survey: the building as it stands", purpose="Restored survey")
        s.put("A-401", SURVEY["Ground"], (25, 30), 200)
        s.put("A-401", SURVEY["Level 1"], (420, 30), 200)
        _sheet(s, "A-402", "Existing, demolition and new", purpose="Restored renovation")
        s.put("A-402", "Ground Floor Plan", (25, 30), 200)
        s.put("A-402", "Level 1 Floor Plan", (420, 30), 200)
        s.t("sheets.place_legend", sheet="A-402")
        _sheet(s, "A-501", "Wall details")
        s.put("A-501", "Street wall detail", (90, 40), 20)
        s.put("A-501", "Courtyard wall detail", (440, 40), 20)
        s.t("sheets.place_symbol", sheet="A-501", kind="scalebar", at=[660, 520], drawing="Street wall detail")
        _sheet(s, "A-601", "Rooms, doors and windows")
        from kimbim import sheets as SH         # the tool cannot merge equal rows yet (root finding F32)
        s.t("sheets.place_schedule", sheet="A-601", schedule="Room areas", at=[25, 30], width=230)
        json.loads(SH.place_schedule("A-601", ids["IfcDoor"], 290, 30, 250.0, "true"))
        json.loads(SH.place_schedule("A-601", ids["IfcWindow"], 570, 30, 250.0, "true"))


STAGES = {"setup": setup, "existing": existing, "program": program, "options": options, "life": life,
          "documents": documents}

if __name__ == "__main__":
    sys.modules["build"] = sys.modules["__main__"]           # the revision stages import this file as "build"
    import importlib.util as _u
    _spec = _u.spec_from_file_location("revision_stages", HERE / "review.py")
    _mod = _u.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
    STAGES.update(_mod.STAGES)
    with Studio("hotel-nacional", "Hotel Nacional") as studio:
        studio.load_grid(SITE / "context") if (SITE / "context" / "terrain.json").exists() else None
        for stage in sys.argv[1:]:
            STAGES[stage](studio)
