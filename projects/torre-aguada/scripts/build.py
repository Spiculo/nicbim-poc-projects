"""Torre Aguada, "Vertical neighbourhood": the NicBim model, milestone by milestone.

    pixi run python -I projects/torre-aguada/scripts/build.py context      # writes site/context.json
    tools/nbkit/run projects/torre-aguada/scripts/build.py STAGE [STAGE...]

Stages: setup, base, tower, options, life, documents. Each stage is one NicBim version; the options stage makes the
design that was not chosen (two towers of about 105 m) as a NicBim design option.

Geometry: the former rail yard north of the Estación Central, between Rambla Sud América and Paraguay, in local
metres round the anchor (UTM 21S, x east, y north). The project is designed in its own grid: v along Paraguay
(4.95 deg west of north), u across it; the origin is where the axes of Paraguay and Nueva York meet. F(u, v) maps
grid metres to local metres. The lot is a hypothetical block of the yard between the lines of Nueva York and
Asunción (docs/brief.md).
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

ORIGIN = (71.0, -46.0)                  # the axes of Paraguay and Nueva York (OpenStreetMap)
ANGLE = math.degrees(math.atan2(9, 104))   # Paraguay, 4.95 deg west of north: the u axis is 4.95 deg north of east
CA, SA = math.cos(math.radians(ANGLE)), math.sin(math.radians(ANGLE))
ZERO = 5.00                             # the yard, metres above sea (the station concourse, project C)
LOT = (-112.0, 8.0, -9.0, 96.0)         # u0, v0, u1, v1: from the Rambla to Paraguay, Nueva York to Asunción
BARS = {"west": {"out": -90.0, "cor_out": -80.0, "cor_in": -77.0, "inn": -66.0},
        "east": {"out": -30.0, "cor_out": -40.0, "cor_in": -43.0, "inn": -54.0}}
PASSAGE = (-66.0, -54.0)                # the covered passage between the bars
BV = (8.0, 96.0)                        # the bars run the whole block
TW = (-90.0, -30.0)                     # the tower, u
TV = (60.0, 84.8)                       # the tower with its balconies, v
FAC = (62.4, 82.4)                      # the glass facades behind the balconies
COR = (71.5, 73.3)                      # the corridor
CORE_W = (-90.0, -80.0)                 # the west core; the east core is its mirror round u = -60
CB = FAC                                # the core band in the bars
APTS = [(-80.0, -68.0, 3), (-68.0, -60.0, 2), (-60.0, -52.0, 2), (-52.0, -40.0, 3)]   # u0, u1, rooms (a study is one of them)
PARTY = [-68.0, -60.0, -52.0]
FINS = [-80.0, -68.0, -60.0, -52.0, -40.0]
FLOOR_H, GARDEN_H, VIEW_H = 3.2, 6.4, 5.0
rnd = random.Random(2027)


def tower_levels():
    """[(name, elevation, kind)] from level 3: eight floors of homes and a sky garden, five times, then six floors,
    the viewpoint and the roof."""
    out, z, n = [], 13.0, 3
    for g in range(5):
        for _ in range(8):
            out.append((f"Level {n}", round(z, 2), "home"))
            n += 1
            z += FLOOR_H
        out.append((f"Sky garden {g + 1}", round(z, 2), "garden"))
        z += GARDEN_H
    for _ in range(6):
        out.append((f"Level {n}", round(z, 2), "home"))
        n += 1
        z += FLOOR_H
    out.append(("Viewpoint", round(z, 2), "view"))
    out.append(("Roof", round(z + VIEW_H, 2), "roof"))
    return out


TOWER = tower_levels()
LEVELS = [("Ground", 0.0), ("Level 1", 5.0), ("Level 2", 9.0)] + [(n, z) for n, z, _ in TOWER]
ELEV = dict(LEVELS)
HOMES = [n for n, _, k in TOWER if k == "home"]
GARDENS = [n for n, _, k in TOWER if k == "garden"]
BASE_H = {"Ground": 5.0, "Level 1": 4.0, "Level 2": 4.0}
TOP = ELEV["Roof"] + 3.0


def tenure(level: str) -> str:
    """Cooperatives on levels 3 to 18, social rent on 19 to 34, market homes on 35 to 48."""
    n = int(level.split()[-1])
    return "Cooperative home" if n <= 18 else "Social rent home" if n <= 34 else "Market home"


def F(u, v):
    return [round(ORIGIN[0] + u * CA - v * SA, 3), round(ORIGIN[1] + u * SA + v * CA, 3)]


def G(x, y):
    dx, dy = x - ORIGIN[0], y - ORIGIN[1]
    return dx * CA + dy * SA, -dx * SA + dy * CA


def FR(u0, v0, u1, v1):
    return [F(u0, v0), F(u1, v0), F(u1, v1), F(u0, v1)]


def world(pts):
    return [F(*p) for p in pts]


def rect(u0, v0, u1, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def mu(u):
    """The mirror of u round the tower's middle (the passage axis)."""
    return -120.0 - u


def bays(v0, v1, step=8.0):
    n = max(1, round((v1 - v0) / step))
    return [(v0 + (v1 - v0) * k / n, v0 + (v1 - v0) * (k + 1) / n) for k in range(n)]


def context_config() -> dict:
    """The context choices: the lot, its plazas and the new streets kept free; the yard graded flat at the zero."""
    keep = world([(-118, -45), (-3, -45), (-3, 112), (-118, 112)])
    pad = world([(-260, -160), (120, -160), (120, 260), (-260, 260)])
    return {"radius": 480, "terrain_radius": 500, "exclude_buildings": [], "exclude_areas": [keep + [keep[0]]],
            "zero": ZERO, "flatten": [[pad, [ZERO, 0.0, 0.0], 60]], "trees": 45, "cars": 1.2, "people": 70,
            "people_radius": 170, "seed": 2027}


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


def slab(s, level, pts, type, top=None, name=None):
    g = s.slab(level, world(pts), type=type, offset=None if top is None else round(top, 3))
    if name:
        s.t("elements.rename", elements=[g], name=name)
    return g


def room(s, level, at, name):
    """A room where walls enclose the point; open ground (the passage, the yards) is skipped."""
    try:
        return s.room(level, at, name)
    except Exception as ex:  # noqa: BLE001
        print("no room", name, level, str(ex)[:80], flush=True)
        return None


def along(a, b, p):
    L = math.dist(a, b)
    return ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / L


def named(cls, name, level=None):
    from kimbim import app_bridge as B
    import ifcopenshell.util.element as E
    return [e.GlobalId for e in B._model.by_type(cls) if (e.Name or "") == name
            and (level is None or (E.get_container(e) is not None and E.get_container(e).Name == level))]


def on_level(level, classes=("IfcWall", "IfcSlab", "IfcCurtainWall", "IfcColumn", "IfcBeam")):
    """The GlobalIds of the elements of these classes on a level."""
    from kimbim import app_bridge as B
    import ifcopenshell.util.element as E
    out = []
    for cls in classes:
        out += [e.GlobalId for e in B._model.by_type(cls)
                if E.get_container(e) is not None and E.get_container(e).Name == level]
    return out


def parts(guids):
    """The elements and everything they are made of (a stair's flights and landings)."""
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
    for g in parts(guids):
        try:
            s.surface([g], surface)
        except Exception:  # noqa: BLE001 - a slab-like part takes its top only
            try:
                s.surface([g], surface, side="Top")
            except Exception:  # noqa: BLE001
                pass


def copy_to(s, guids, level):
    """Copies of walls, slabs and curtain walls on another level (walls bring their doors and windows)."""
    if not guids:
        return []
    return s.bridge("copy_to_storey", json.dumps(guids), s.levels_by_name()[level]).get("guids", [])


class Marks:
    """Doors and windows by mark: the schedules group them by name."""

    def __init__(self):
        self.by = {}

    def open(self, s, mark, kind, host, at, width, height, sill=0.0):
        g = s.opening(kind, host, round(at, 3), width, height, sill=round(sill, 3))
        self.by.setdefault(mark, []).append(g)
        return g

    def name(self, s):
        for mark, gs in self.by.items():
            s.t("elements.rename", elements=gs, name=mark)
        made = [g for gs in self.by.values() for g in gs]
        self.by = {}
        return made


def hosted(s, mk, level, a, b, height, type, name, openings=(), z=0.0):
    """A wall from a to b with its openings: (mark, kind, point on the wall, width, height, sill)."""
    g = wall(s, level, a, b, height, type, name, z)
    for mark, kind, p, w, h, sill in openings:
        mk.open(s, mark, kind, g, along(a, b, p), w, h, sill)
    return g


# ---------------------------------------------------------------- the cores

def core(s, mk, level, height, side="west", lobby_door=True):
    """One core: concrete end walls with slot windows, the wall to the corridor, the stair and three lifts."""
    m = (lambda u: u) if side == "west" else mu
    o, i = m(CORE_W[0]), m(CORE_W[1])
    v0, v1, vs, vl = FAC[0], FAC[1], 68.6, 76.2
    made = [hosted(s, mk, level, (o, v0), (o, v1), height, "End wall 450", "Core end wall",
                   [("W1 Core window", "window", (o, 65.5), 0.9, 2.4, 0.3),
                    ("W1 Core window", "window", (o, 72.4), 0.9, 2.4, 0.3)]),
            wall(s, level, (o, v0), (i, v0), height, "End wall 450", "Core wall"),
            wall(s, level, (o, v1), (i, v1), height, "End wall 450", "Core wall"),
            hosted(s, mk, level, (i, v0), (i, v1), height, "Core wall 300", "Core wall",
                   [("D3 Core door", "door", (i, 72.4), 1.6, 2.1, 0.0)] if lobby_door else []),
            hosted(s, mk, level, (o, vs), (i, vs), height, "Core wall 300", "Stair wall",
                   [("D4 Stair door", "door", (m(-82.0), vs), 1.0, 2.1, 0.0)]),
            hosted(s, mk, level, (o, vl), (i, vl), height, "Core wall 300", "Lift wall",
                   [("D5 Lift door", "door", (m(u), vl), 1.1, 2.1, 0.0) for u in (-88.3, -85.0, -81.7)])]
    for u in (-86.67, -83.33):
        made.append(wall(s, level, (m(u), vl), (m(u), v1), height, "Core wall 300", "Lift wall"))
    return made


def stair(s, level, side, height=None):
    """The U stair in a core, from this level to the next."""
    a, b = (F(-81.0, 64.0), F(-88.6, 64.0)) if side == "west" else (F(mu(-81.0), 64.0), F(mu(-88.6), 64.0))
    args = dict(level=level, start=a, end=b, width=1.2, shape="U", turn="right" if side == "west" else "left",
                cut_slab=False)
    if height:
        args["height"] = height
    g = s.t("create.stair", **args)["guids"]
    tint(s, g, "Light concrete")
    return g


# ---------------------------------------------------------------- stages

def setup(s: Studio):
    with s.milestone("M0 Site, identity and levels",
                     "Georeferenced on the former rail yard north of the Estación Central (UTM 21S), the yard graded "
                     "flat, La Aguada from OpenStreetMap: buildings, streets, sidewalks, rails, the bay, parked "
                     "cars and people. The Ceibo identity: Space Grotesk and Inter, Ceibo print pens, surfaces, "
                     "materials, types. 56 levels: the base, 46 floors of homes, five sky gardens, the viewpoint."):
        s.info(number="TAG-01", name="Torre Aguada", client="Spiculo",
               address="Former rail yard, Paraguay and Nueva York, La Aguada, Montevideo")
        s.levels(LEVELS)
        s.identity(IDENT)
        s.settings(sheet_paper="A1", scales=[2000, 1000, 500, 200, 100, 50, 20])
        ter = json.loads((SITE / "context" / "terrain.json").read_text())
        s.georeference(site, ter["zero"])
        t = s.terrain("Ground", ter["points"], name="La Aguada ground")
        s.surface([t], "Ground")
        s.context(SITE / "context", level="Ground")
        place = json.loads((SITE / "context" / "placements.json").read_text())
        for x, y, z in place.get("trees", []):
            s.place_at(rnd.choice(["plane_tree_1", "plane_tree_2", "ash_1", "young_tree"]), "Ground", x, y, z,
                       rnd.uniform(0, 360))
        cars = ["sedan", "suv", "taxi", "hatchback_sports", "van", "taxi", "sedan"]
        for x, y, z, a in place["cars"]:
            s.place_at(rnd.choice(cars), "Ground", x, y, z, a - 90)
        # the structure grid of the tower: the cores, the party walls, the facades and the corridor
        s.t("create.grid", level="Ground", origin=F(TW[0], FAC[0]), angle=ANGLE,
            across=[10.0, 12.0, 8.0, 8.0, 12.0, 10.0], along=[10.0, 10.0], extension="4m")


BAR_ROOMS = {  # (bar, level): (outer zone, inner zone) as [(v0, v1, name)]; the core band is the tower's
    ("west", "Ground"): ([(8, 40, "Health centre"), (40, 62.4, "Health centre"), (82.4, 96, "Bike store")],
                         [(8, 24, "Café"), (24, 32, "Shop"), (32, 40, "Shop"), (40, 48, "Shop"), (48, 56, "Shop"),
                          (56, 88, "Lobby"), (88, 96, "Shop")]),
    ("west", "Level 1"): ([(8, 24, "Health centre"), (24, 40, "Health centre"), (40, 62.4, "Health centre"),
                           (82.4, 96, "Health centre")], [(a, b, "Health centre") for a, b in bays(8, 96)]),
    ("west", "Level 2"): ([(8, 40, "Cooperative hall"), (40, 62.4, "Cooperative hall"), (82.4, 96, "Cooperative hall")],
                          [(a, b, "Cooperative hall") for a, b in bays(8, 96)]),
    ("east", "Ground"): ([(8, 24, "Childcare"), (24, 40, "Childcare"), (40, 62.4, "School"), (82.4, 96, "School")],
                         [(8, 24, "Childcare"), (24, 40, "Shop"), (40, 56, "School"), (56, 88, "Lobby"),
                          (88, 96, "Shop")]),
    ("east", "Level 1"): ([(a, b, "School") for a, b in bays(8, 62.4) + bays(82.4, 96)],
                         [(a, b, "School") for a, b in bays(8, 96)]),
    ("east", "Level 2"): ([(a, b, "School") for a, b in bays(8, 62.4) + bays(82.4, 96)],
                         [(a, b, "School") for a, b in bays(8, 96)]),
}


def bar(s, mk, side, level):
    """One floor of a base bar: facades with windows, the corridor, rooms on both sides, doors to the corridor."""
    b = BARS[side]
    h = BASE_H[level]
    out, co, ci, inn = b["out"], b["cor_out"], b["cor_in"], b["inn"]
    ground = level == "Ground"
    wh, ws = (3.0, 0.6) if ground else (2.4, 0.9)
    made = []
    # the outer facade, broken by the core
    for v0, v1 in ((BV[0], CB[0]), (CB[1], BV[1])):
        wins = [("W2 Base window", "window", (out, v), 2.4, wh, ws) for a, c in bays(v0, v1) for v in
                ((3 * a + c) / 4, (a + 3 * c) / 4)]
        made.append(hosted(s, mk, level, (out, v0), (out, v1), h, "Base wall 350", "Base facade", wins))
    # the passage facade: glass on the ground floor, windows above
    rooms_in = BAR_ROOMS[(side, level)][1]
    if ground:
        doors = [("D6 Shop door", "door", (inn, (a + c) / 2), 1.8, 2.4, 0.0) for a, c, _ in rooms_in]
        made.append(hosted(s, mk, level, (inn, BV[0]), (inn, BV[1]), h, "Glass wall 60", "Passage front", doors))
    else:
        wins = [("W2 Base window", "window", (inn, v), 2.4, wh, ws) for a, c in bays(*BV) for v in
                ((3 * a + c) / 4, (a + 3 * c) / 4)]
        made.append(hosted(s, mk, level, (inn, BV[0]), (inn, BV[1]), h, "Base wall 350", "Passage facade", wins))
    # the ends on Nueva York and Asunción, with a door at the corridor on the ground floor
    for v in BV:
        ops = [("W2 Base window", "window", ((out + co) / 2, v), 2.4, wh, ws),
               ("W2 Base window", "window", ((ci + inn) / 2, v), 2.4, wh, ws)]
        if ground:
            ops.append(("D7 Street door", "door", ((co + ci) / 2, v), 1.8, 2.4, 0.0))
        made.append(hosted(s, mk, level, (out, v), (inn, v), h, "Base wall 350", "Base end", ops))
    # the corridor walls with a door to every room
    rooms_out = BAR_ROOMS[(side, level)][0]
    for u, rooms in ((co, rooms_out), (ci, rooms_in)):
        for v0, v1 in ((BV[0], CB[0]), (CB[1], BV[1])) if u == co else ((BV[0], BV[1]),):
            ds = [("D2 Room door", "door", (u, (a + c) / 2), 1.0, 2.1, 0.0) for a, c, _ in rooms if v0 <= a and c <= v1]
            made.append(hosted(s, mk, level, (u, v0), (u, v1), h, "Corridor wall 150", "Corridor wall", ds))
    # cross walls between rooms
    for (u0, u1), rooms in (((out, co), rooms_out), ((ci, inn), rooms_in)):
        for (a, c, _), (a2, _, _) in zip(rooms, rooms[1:]):
            if abs(c - a2) < 0.01 and c not in CB:
                made.append(wall(s, level, (u0, c), (u1, c), h, "Partition 100", "Room wall"))
    return made


def bar_rooms(s, side, level):
    b = BARS[side]
    rooms_out, rooms_in = BAR_ROOMS[(side, level)]
    for a, c, name in rooms_out:
        s.room(level, F((b["out"] + b["cor_out"]) / 2, (a + c) / 2), name)
    for a, c, name in rooms_in:
        s.room(level, F((b["cor_in"] + b["inn"]) / 2, (a + c) / 2), name)
    s.room(level, F((b["cor_out"] + b["cor_in"]) / 2, 30.0), "Corridor")


def base(s: Studio):
    with s.milestone("M1 The base",
                     "Two bars of three floors along a covered passage that carries the station plaza north: a "
                     "school and childcare, a health centre, shops, a café and the cooperatives' halls; the tower's "
                     "two cores and lobbies; roof gardens and the school's rooftop playground; the plaza, a "
                     "linear park on the Rambla, the schoolyard on Paraguay, Nueva York and Asunción carried "
                     "across the yard."):
        mk = Marks()
        made = []
        for level in ("Ground", "Level 1", "Level 2"):
            for side in ("west", "east"):
                made += bar(s, mk, side, level)
                made += core(s, mk, level, BASE_H[level], side)
            made.append(slab(s, level, rect(BARS["west"]["out"], BV[0], BARS["west"]["inn"], BV[1]), "Floor 300",
                             0.0, "Base floor"))
            made.append(slab(s, level, rect(BARS["east"]["inn"], BV[0], BARS["east"]["out"], BV[1]), "Floor 300",
                             0.0, "Base floor"))
        made += mk.name(s)
        for level in ("Ground", "Level 1", "Level 2"):
            for side in ("west", "east"):
                bar_rooms(s, side, level)
                core_rooms(s, level, side)
        # the passage: granite, a glass roof between red frames, the transfer structure under the tower
        made.append(slab(s, "Ground", rect(PASSAGE[0], -5.0, PASSAGE[1], 109.4), "Granite paving 150", 0.03,
                         "Passage"))
        for v0, v1 in ((BV[0], TV[0]), (TV[1], BV[1])):
            made.append(slab(s, "Level 2", rect(PASSAGE[0], v0, PASSAGE[1], v1), "Glass roof 60", 4.0, "Passage roof"))
            for a, _ in bays(v0, v1, 4.0):
                made.append(slab(s, "Level 2", rect(PASSAGE[0] - 0.4, a - 0.15, PASSAGE[1] + 0.4, a + 0.15),
                                 "Canopy 200", 3.9, "Passage frame"))
        made.append(slab(s, "Level 2", rect(PASSAGE[0] - 1, TV[0], PASSAGE[1] + 1, TV[1]), "Transfer 1500", 3.7,
                         "Transfer slab"))
        room(s, "Ground", F(-60.0, 30.0), "Passage")
        # the podium roofs: the cooperatives' garden on the west bar, the school's playground on the east
        w, e = BARS["west"], BARS["east"]
        for v0, v1 in ((BV[0], TV[0]), (TV[1], BV[1])):
            made.append(slab(s, "Level 3", rect(w["out"], v0, w["inn"], v1), "Roof 450", 0.0, "Roof garden"))
            made.append(slab(s, "Level 3", rect(e["inn"], v0, e["out"], v1), "Play surface 100", 0.0, "Playground"))
            made.append(slab(s, "Level 2", rect(e["inn"], v0, e["out"], v1), "Roof 450", 3.9, "Playground roof"))
        for v0, v1 in ((12.0, 22.0), (26.0, 36.0), (40.0, 50.0), (88.0, 94.0)):
            made.append(slab(s, "Level 3", rect(w["out"] + 2.0, v0, w["out"] + 7.0, v1), "Planting 600", 0.6,
                             "Roof planting"))
            made.append(slab(s, "Level 3", rect(w["inn"] - 6.0, v0, w["inn"] - 1.5, v1), "Planting 600", 0.6,
                             "Roof planting"))
        for v in [x for x, _ in bays(14.0, 54.0, 3.0)]:
            made.append(slab(s, "Level 3", rect(w["out"] + 8.0, v, w["inn"] - 7.0, v + 0.2), "Pergola 200", 2.8,
                             "Roof pergola"))
        for side, (u0, u1) in (("west", (w["out"], w["inn"])), ("east", (e["inn"], e["out"]))):
            kind, hgt = ("Parapet 250", 1.1) if side == "west" else ("Glass wall 60", 2.2)
            for v0, v1 in ((BV[0], TV[0]), (TV[1], BV[1])):
                pts = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                for a, b in zip(pts, pts[1:] + pts[:1]):
                    if not (a[1] == b[1] and b[1] in TV):
                        made.append(wall(s, "Level 3", a, b, hgt, kind, "Roof edge"))
        # the ground: plaza, streets, park, schoolyard, childcare garden
        made.append(slab(s, "Ground", rect(LOT[0] - 6, -45.0, -3.0, 112.0), "Granite paving 150", 0.02, "Plaza"))
        made.append(slab(s, "Ground", rect(-110.0, 12.0, -92.0, 56.0), "Lawn 300", 0.08, "Park lawn"))
        made.append(slab(s, "Ground", rect(-110.0, 62.0, -92.0, 92.0), "Play surface 100", 0.06, "Sports court"))
        made.append(slab(s, "Ground", rect(-28.0, 10.0, -11.0, 50.0), "Lawn 300", 0.08, "Childcare garden"))
        made.append(slab(s, "Ground", rect(-28.0, 54.0, -11.0, 94.0), "Play surface 100", 0.06, "Schoolyard"))
        made.append(slab(s, "Ground", rect(-63.0, -38.0, -57.0, -9.0), "Water 100", 0.1, "Water mirror"))
        made.append(slab(s, "Ground", rect(-109.0, -36.0, -70.0, -12.0), "Lawn 300", 0.08, "Plaza lawn"))
        made.append(slab(s, "Ground", rect(-50.0, -36.0, -12.0, -12.0), "Lawn 300", 0.08, "Plaza lawn"))
        fence = [((-30.0, 8.0), (-9.5, 8.0)), ((-9.5, 8.0), (-9.5, 96.0)), ((-9.5, 96.0), (-30.0, 96.0)),
                 ((-30.0, 52.0), (-9.5, 52.0))]
        for a, b in fence:
            made.append(wall(s, "Ground", a, b, 1.4, "Glass wall 60", "Schoolyard fence"))
        for u in (-104.0, -98.0):
            for a, c in bays(-36.0, -12.0, 6.0):
                made.append(slab(s, "Ground", rect(u, a + 1.0, u + 2.0, a + 1.5), "Bench 450", 0.45, "Bench"))
        room(s, "Ground", F(-20.0, 30.0), "Garden")
        room(s, "Ground", F(-20.0, 74.0), "Schoolyard")
        s.status(made, "new")


def core_rooms(s, level, side):
    m = (lambda u: u) if side == "west" else mu
    s.room(level, F(m(-85.0), 72.4), "Core")
    s.room(level, F(m(-85.0), 65.5), "Core")


# ---------------------------------------------------------------- the tower

def shell(s, mk, level):
    """A floor of homes without the rooms inside: the floor and its balconies, the glass facades, the fins, the
    balcony screens, the cores, the corridor and the party walls with the doors of the homes."""
    h = FLOOR_H - 0.3
    made = [slab(s, level, rect(TW[0], TV[0], TW[1], TV[1]), "Floor 300", 0.0, "Tower floor")]
    made.append(s.curtain(level, F(APTS[0][0], FAC[0]), F(APTS[-1][1], FAC[0]), h, spacing=2.0))
    made.append(s.curtain(level, F(APTS[-1][1], FAC[1]), F(APTS[0][0], FAC[1]), h, spacing=2.0))
    s.t("elements.rename", elements=made[-2:], name="Tower facade")
    s.surface(made[-2:], "Clear glass")
    for v in FAC:                             # curtain walls do not bound rooms (root F36): a glass sill does
        made.append(wall(s, level, (APTS[0][0], v), (APTS[-1][1], v), 0.05, "Glass wall 60", "Facade sill"))
    for v in (TV[0] + 0.1, TV[1] - 0.1):
        made.append(wall(s, level, (TW[0], v), (TW[1], v), 1.1, "Glass wall 60", "Balcony screen"))
    for u in FINS:
        made.append(wall(s, level, (u, TV[0]), (u, FAC[0]), h, "Fin 300", "Balcony fin"))
        made.append(wall(s, level, (u, FAC[1]), (u, TV[1]), h, "Fin 300", "Balcony fin"))
    for side in ("west", "east"):
        made += core(s, mk, level, FLOOR_H, side)
    for v, side in ((COR[0], "S"), (COR[1], "N")):
        doors = [("D1 Home door", "door", (u0 + (6.0 if n == 3 else 3.5), v), 1.0, 2.1, 0.0) for u0, _, n in APTS]
        made.append(hosted(s, mk, level, (CORE_W[1], v), (mu(CORE_W[1]), v), h, "Corridor wall 150", "Corridor wall",
                           doors))
    for u in PARTY:
        made.append(wall(s, level, (u, FAC[0]), (u, COR[0]), h, "Party wall 200", "Party wall"))
        made.append(wall(s, level, (u, COR[1]), (u, FAC[1]), h, "Party wall 200", "Party wall"))
    return made


def inside(s, mk, level):
    """The rooms inside the homes: a 3-bedroom home is 12 m wide, a 2-bedroom home 8 m; living rooms and the main
    bedrooms on the balcony, the kitchen, the bathroom and a study on the corridor side."""
    h = FLOOR_H - 0.3
    made = []
    for side in ("S", "N"):
        f0, sg = (FAC[0], 1) if side == "S" else (FAC[1], -1)
        depth = COR[0] - FAC[0]

        def P(u, d):
            return (u, f0 + sg * d)
        for u0, u1, n in APTS:
            if n == 3:
                for x in (3.4, 8.6):
                    made.append(hosted(s, mk, level, P(u0 + x, 0), P(u0 + x, depth), h, "Partition 100", "Home wall",
                                       [("D2 Room door", "door", P(u0 + x, 4.2), 0.9, 2.1, 0.0),
                                        ("D2 Room door", "door", P(u0 + x, 7.7), 0.9, 2.1, 0.0)]))
                made.append(wall(s, level, P(u0, 5.2), P(u0 + 3.4, 5.2), h, "Partition 100", "Home wall"))
                made.append(wall(s, level, P(u0 + 8.6, 5.2), P(u1, 5.2), h, "Partition 100", "Home wall"))
            else:
                made.append(hosted(s, mk, level, P(u0 + 4.6, 0), P(u0 + 4.6, depth), h, "Partition 100", "Home wall",
                                   [("D2 Room door", "door", P(u0 + 4.6, 4.2), 0.9, 2.1, 0.0),
                                    ("D2 Room door", "door", P(u0 + 4.6, 7.7), 0.9, 2.1, 0.0)]))
                made.append(wall(s, level, P(u0 + 4.6, 5.2), P(u1, 5.2), h, "Partition 100", "Home wall"))
                made.append(hosted(s, mk, level, P(u0, 6.7), P(u0 + 2.4, 6.7), h, "Partition 100", "Home wall",
                                   [("D2 Room door", "door", P(u0 + 1.2, 6.7), 0.8, 2.1, 0.0)]))
                made.append(wall(s, level, P(u0 + 2.4, 6.7), P(u0 + 2.4, depth), h, "Partition 100", "Home wall"))
    return made


def home_rooms(s, level):
    """One room per home, made before the rooms inside it are walled, so it holds the whole home."""
    name = tenure(level)
    for u0, u1, _ in APTS:
        s.room(level, F((u0 + u1) / 2, (FAC[0] + COR[0]) / 2), name)
        s.room(level, F((u0 + u1) / 2, (COR[1] + FAC[1]) / 2), name)
    s.room(level, F(-60.0, sum(COR) / 2), "Corridor")
    for side in ("west", "east"):
        core_rooms(s, level, side)


def garden(s, mk, level):
    """A sky garden: a double floor open to the air behind glass wind screens, planting and trees, a glass garden
    room with a kitchen in the middle."""
    h = GARDEN_H - 0.3
    made = [slab(s, level, rect(TW[0], TV[0], TW[1], TV[1]), "Floor 300", 0.0, "Garden floor")]
    for v in (TV[0] + 0.1, TV[1] - 0.1):
        made.append(wall(s, level, (TW[0] + 10, v), (TW[1] - 10, v), 1.8, "Glass wall 60", "Wind screen"))
    for u in (-80.0, -40.0):                  # the screens close on the cores
        for v0, v1 in ((TV[0] + 0.1, FAC[0]), (FAC[1], TV[1] - 0.1)):
            made.append(wall(s, level, (u, v0), (u, v1), 1.8, "Glass wall 60", "Wind screen"))
    for u in FINS:
        made.append(wall(s, level, (u, TV[0]), (u, TV[0] + 0.6), h, "Fin 300", "Garden fin"))
        made.append(wall(s, level, (u, TV[1] - 0.6), (u, TV[1]), h, "Fin 300", "Garden fin"))
    for side in ("west", "east"):
        made += core(s, mk, level, GARDEN_H, side)
    made.append(hosted(s, mk, level, (-66.0, 68.0), (-54.0, 68.0), 3.2, "Glass wall 60", "Garden room",
                       [("D8 Garden door", "door", (-60.0, 68.0), 1.8, 2.4, 0.0)]))
    for a, b in (((-54.0, 68.0), (-54.0, 77.0)), ((-54.0, 77.0), (-66.0, 77.0)), ((-66.0, 77.0), (-66.0, 68.0))):
        made.append(wall(s, level, a, b, 3.2, "Glass wall 60", "Garden room"))
    made.append(slab(s, level, rect(-66.5, 67.5, -53.5, 77.5), "Fin slab 200", 3.4, "Garden room roof"))
    for u0, u1 in ((-79.0, -69.0), (-51.0, -41.0)):
        for v0, v1 in ((61.0, 64.5), (80.7, 84.2)):
            made.append(slab(s, level, rect(u0, v0, u1, v1), "Planting 600", 0.6, "Garden planting"))
    made.append(slab(s, level, rect(-77.0, 69.0, -70.0, 76.0), "Play surface 100", 0.05, "Garden play"))
    made.append(slab(s, level, rect(-50.0, 70.0, -43.0, 75.0), "Lawn 300", 0.08, "Garden lawn"))
    return made


def viewpoint(s, mk):
    level = "Viewpoint"
    h = VIEW_H - 0.3
    made = [slab(s, level, rect(TW[0], TV[0], TW[1], TV[1]), "Floor 300", 0.0, "Viewpoint floor")]
    made.append(s.curtain(level, F(-80.0, TV[0] + 0.5), F(-40.0, TV[0] + 0.5), h, spacing=2.5))
    made.append(s.curtain(level, F(-40.0, TV[1] - 0.5), F(-80.0, TV[1] - 0.5), h, spacing=2.5))
    s.t("elements.rename", elements=made[-2:], name="Viewpoint glass")
    s.surface(made[-2:], "Clear glass")
    for v in (TV[0] + 0.5, TV[1] - 0.5):
        made.append(wall(s, level, (-80.0, v), (-40.0, v), 0.05, "Glass wall 60", "Facade sill"))
    for u in (-80.0, -40.0):                  # the glass closes on the cores
        for v0, v1 in ((TV[0] + 0.5, FAC[0]), (FAC[1], TV[1] - 0.5)):
            made.append(wall(s, level, (u, v0), (u, v1), h, "Glass wall 60", "Viewpoint glass"))
    for side in ("west", "east"):
        made += core(s, mk, level, VIEW_H, side)
    for u in FINS:
        made.append(wall(s, level, (u, TV[0]), (u, TV[0] + 0.5), h, "Fin 300", "Viewpoint fin"))
        made.append(wall(s, level, (u, TV[1] - 0.5), (u, TV[1]), h, "Fin 300", "Viewpoint fin"))
    # the roof and the red crown
    made.append(slab(s, "Roof", rect(TW[0], TV[0], TW[1], TV[1]), "Roof 450", 0.0, "Tower roof"))
    pts = rect(TW[0], TV[0], TW[1], TV[1])
    for a, b in zip(pts, pts[1:] + pts[:1]):
        made.append(wall(s, "Roof", a, b, 3.0, "Crown 200", "Crown"))
    for u in FINS:
        made.append(wall(s, "Roof", (u, TV[0]), (u, TV[1]), 3.0, "Crown 200", "Crown"))
    return made


def tower(s: Studio):
    with s.milestone("M2 The tower",
                     "A slim tower over the passage, its long faces to the north sun and the bay: two concrete cores "
                     "at the ends, 46 floors of homes (eight to a floor, with one or two bedrooms and a study, deep balconies "
                     "between concrete fins), a sky garden after every eight floors, the free viewpoint at the top "
                     "under a red crown. Cooperatives on levels 3 to 18, social rent on 19 to 34, market homes on "
                     "35 to 48."):
        mk = Marks()
        first = HOMES[0]
        shell_ids = shell(s, mk, first)
        made = shell_ids + mk.name(s)
        for level in HOMES[1:]:
            made += copy_to(s, shell_ids, level)
            print("shell", level, flush=True)
        for level in HOMES:
            home_rooms(s, level)
        print("rooms", flush=True)
        inner = inside(s, mk, first)
        made += inner + mk.name(s)
        # one material, not layers: the partitions inside a home do not cut its room (rooms follow layered walls)
        s.material(inner, "Gypsum board")
        for level in HOMES[1:]:
            made += copy_to(s, inner, level)
        print("inside", flush=True)
        g0 = GARDENS[0]
        gm = garden(s, mk, g0) + mk.name(s)
        made += gm
        garden_ids = on_level(g0)
        for level in GARDENS[1:]:
            made += copy_to(s, garden_ids, level)
        for level in GARDENS:
            s.room(level, F(-60.0, 72.4), "Sky garden")
            room(s, level, F(-75.0, 62.0), "Sky garden")
            for side in ("west", "east"):
                core_rooms(s, level, side)
        made += viewpoint(s, mk) + mk.name(s)
        room(s, "Viewpoint", F(-60.0, 72.4), "Viewpoint")
        # the stairs in both cores: made once for a floor of homes and once for a sky garden, then copied
        names = [n for n, _ in LEVELS]
        for name in ("Ground", "Level 1", "Level 2", HOMES[0], GARDENS[0], HOMES[-1], "Viewpoint"):
            nxt = ELEV[names[names.index(name) + 1]]
            pair = stair(s, name, "west", round(nxt - ELEV[name], 2)) + stair(s, name, "east", round(nxt - ELEV[name], 2))
            made += pair
            if name in (HOMES[0], GARDENS[0]):
                whole = [g for g in pair if g in set(stair_ids())]
                for level in (HOMES[1:-1] if name == HOMES[0] else GARDENS[1:]):
                    made += copy_to(s, whole, level)
        s.status(made, "new")


def stair_ids():
    from kimbim import app_bridge as B
    return [e.GlobalId for e in B._model.by_type("IfcStair")]


def typed(cls, type_name):
    from kimbim import app_bridge as B
    return [e.GlobalId for e in B._model.by_type(cls)
            if any((r.RelatingType.Name or "") == type_name for r in e.IsTypedBy or ())]


# ---------------------------------------------------------------- the design option

OPTIONS = {"two": "Option B - two towers"}
TWO_TOP = "Sky garden 3"                 # option B: each tower ends with the third sky garden, about 103 m
SHIFT = -52.0                            # option B: the second tower, 52 m south over the same bars
TOWER_NAMES = {"Tower floor", "Tower facade", "Facade sill", "Balcony screen", "Balcony fin", "Core end wall", "Core wall",
               "Stair wall", "Lift wall", "Corridor wall", "Party wall", "Home wall", "Garden floor", "Wind screen",
               "Garden fin", "Garden room", "Garden room roof", "Garden planting", "Garden play", "Garden lawn"}
CORE_NAMES = {"Core end wall", "Core wall", "Stair wall", "Lift wall"}


def levels_between(a, b):
    names = [n for n, _ in LEVELS]
    return names[names.index(a):names.index(b) + 1]


def products(levels, names=None, classes=("IfcWall", "IfcSlab", "IfcCurtainWall", "IfcStair", "IfcFurnishingElement",
                                          "IfcBuildingElementProxy", "IfcSpace", "IfcColumn", "IfcBeam")):
    """The GlobalIds on these levels (contained or, for rooms, aggregated), optionally only with these names."""
    from kimbim import app_bridge as B
    import ifcopenshell.util.element as E
    levels = set(levels)
    out = []
    for cls in classes:
        for e in B._model.by_type(cls):
            st = E.get_container(e) or E.get_aggregate(e)
            if st is not None and st.Name in levels and (names is None or (e.Name or "") in names):
                out.append(e.GlobalId)
    return out


def two_homes() -> int:
    return 2 * 8 * len([n for n in levels_between(HOMES[0], TWO_TOP) if n in HOMES])


def options(s: Studio):
    """Option B: the same homes in two towers of about 103 m, one behind the other over the bars."""
    with s.option(OPTIONS["two"]):
        with s.milestone("M2 Option B: two towers",
                         f"Two towers of about {ELEV[TWO_TOP] + GARDEN_H:.0f} m in place of one of 200 m: the tower ends "
                         f"with its third sky garden and a second one stands 52 m south, over the same bars and the "
                         f"passage; {two_homes()} homes."):
            names = [n for n, _ in LEVELS]
            high = names[names.index(TWO_TOP) + 1:]
            gone = products(high, None, ("IfcWall", "IfcSlab", "IfcCurtainWall", "IfcStair", "IfcRailing",
                                         "IfcStairFlight", "IfcMember", "IfcPlate", "IfcFurnishingElement",
                                         "IfcBuildingElementProxy", "IfcSpace", "IfcColumn", "IfcBeam"))
            for k in range(0, len(gone), 400):
                s.t("elements.delete", elements=gone[k:k + 400])
            keep = levels_between(HOMES[0], TWO_TOP)
            ids = products(keep, TOWER_NAMES, ("IfcWall", "IfcSlab", "IfcCurtainWall", "IfcStair"))
            ids += products(["Ground", "Level 1", "Level 2"], CORE_NAMES, ("IfcWall",))
            ids += [g for g in stair_ids() if g in set(products(["Ground", "Level 1", "Level 2"], None, ("IfcStair",)))]
            ids += named("IfcSlab", "Transfer slab")
            dx, dy = (F(0, SHIFT)[0] - F(0, 0)[0], F(0, SHIFT)[1] - F(0, 0)[1])
            for k in range(0, len(ids), 300):
                s.t("elements.copy", elements=ids[k:k + 300], dx=round(dx, 3), dy=round(dy, 3))
                print("copied", k, flush=True)
            # each tower gets a red crown on its top garden
            mk = Marks()
            made = []
            for v0 in (TV[0], TV[0] + SHIFT):
                pts = rect(TW[0], v0, TW[1], v0 + TV[1] - TV[0])
                for a, b in zip(pts, pts[1:] + pts[:1]):
                    made.append(wall(s, TWO_TOP, a, b, 2.4, "Crown 200", "Crown", z=GARDEN_H - 0.3))
            s.status(made, "new")


# ---------------------------------------------------------------- life

SHOW = "Level 30"                       # the furnished floor of homes: the typical plan and the interior views


def life(s: Studio):
    with s.milestone("M3 Life in the neighbourhood",
                     "Planters on every balcony; a furnished floor of homes (level 30); the sky gardens with trees, "
                     "tables, a kitchen and people; the viewpoint; classrooms, childcare, the health centre, shops "
                     "and the café; the passage, the plaza, the park, the schoolyard and the roof gardens with trees, "
                     "benches and people."):
        cat = s.catalogue
        ppl = [k for k, v in cat.items() if v["kind"] == "person" and "sitting" not in k]
        young = [k for k in ppl if any(w in k for w in ("teen", "young", "casual", "tank", "hoodie", "jacket"))] or ppl
        kids = [k for k in ppl if any(w in k for w in ("kid", "child", "boy", "girl"))] or young

        def put(asset, level, u, v, z=0.0, turn=0.0):
            try:
                return s.place_at(asset, level, *F(u, v), z, ANGLE + turn)
            except Exception as ex:  # noqa: BLE001 - an asset the catalogue lacks
                print("no asset", asset, str(ex)[:60], flush=True)
                return None

        def crowd(level, n, u0, v0, u1, v1, z=0.0, who=None):
            for _ in range(n):
                put(rnd.choice(who or ppl), level, rnd.uniform(u0, u1), rnd.uniform(v0, v1), z, rnd.uniform(0, 360))

        # planters along every balcony, made once and copied up the tower
        pl = [slab(s, HOMES[0], rect(TW[0] + 0.5, TV[0] + 0.2, TW[1] - 0.5, TV[0] + 0.7), "Planting 600", 0.5,
                   "Balcony planter"),
              slab(s, HOMES[0], rect(TW[0] + 0.5, TV[1] - 0.7, TW[1] - 0.5, TV[1] - 0.2), "Planting 600", 0.5,
                   "Balcony planter")]
        s.status(pl, "new")
        for level in HOMES[1:]:
            s.status(copy_to(s, pl, level), "new")
        # the furnished floor
        for side in ("S", "N"):
            f0, sg, turn = (FAC[0], 1, 180.0) if side == "S" else (FAC[1], -1, 0.0)

            def at(u, d):
                return u, f0 + sg * d
            for u0, u1, n in APTS:
                def p(asset, s_, d, t=0.0, z=0.0):
                    put(asset, SHOW, *at(u0 + s_, d), z, turn + t)
                if n == 3:
                    p("bedDouble", 1.7, 2.6, 90)
                    p("loungeSofa", 6.0, 3.8)
                    p("tableCoffee", 6.0, 2.4)
                    p("rugRectangle", 6.0, 2.6)
                    p("table", 6.0, 6.0)
                    for ds in (-0.6, 0.6):
                        p("chair", 6.0 + ds, 5.4)
                        p("chair", 6.0 + ds, 6.6, 180)
                    for k, a in enumerate(("kitchenCabinet", "kitchenSink", "kitchenStove")):
                        p(a, 6.9 + 0.6 * k, 8.6, 180)
                    p("kitchenFridgeLarge", 3.9, 8.6, 180)
                    p("bedDouble", 10.3, 2.6, -90)
                    p("bedSingle", 10.9, 7.0, -90)
                    p("desk", 9.2, 8.5, 180)
                    p("toilet", 0.6, 8.5, 180)
                    p("shower", 2.6, 8.3)
                    p("outdoor_table_chair_set_01", 6.0, -1.2)
                    p("potted_plant", 1.0, -1.5)
                else:
                    p("loungeSofa", 2.3, 3.6)
                    p("tableCoffee", 2.3, 2.3)
                    p("tableRound", 2.8, 5.6)
                    p("chair", 2.2, 5.6, 90)
                    p("chair", 3.4, 5.6, -90)
                    p("kitchenCabinet", 4.2, 5.7, -90)
                    p("kitchenStove", 4.2, 6.3, -90)
                    p("bedDouble", 6.3, 2.6, -90)
                    p("bedSingle", 6.9, 7.2, -90)
                    p("toilet", 0.6, 8.5, 180)
                    p("shower", 1.8, 8.4)
                    p("outdoor_table_chair_set_01", 2.5, -1.2)
                    p("potted_plant", 7.2, -1.5)
                crowd(SHOW, 1, u0 + 2, f0 + sg * 2, u0 + 4, f0 + sg * 4, who=young)
        # the sky gardens
        for level in GARDENS:
            for u in (-74.0, -46.0):
                for v in (62.7, 82.5):
                    put(rnd.choice(["young_tree", "jacaranda_1", "ceibo_1"]), level, u, v, 0.6, rnd.uniform(0, 360))
            for u, v, t in ((-71.0, 66.0, 0), (-49.0, 66.0, 0), (-71.0, 79.0, 180), (-49.0, 79.0, 180)):
                put("park_bench", level, u, v, 0.0, t)
            for u, v in ((-56.0, 64.5), (-64.0, 80.5), (-44.0, 78.5)):
                put("outdoor_table_chair_set_01", level, u, v)
            for k, a in enumerate(("kitchenCabinet", "kitchenSink", "kitchenStove", "kitchenFridgeLarge")):
                put(a, level, -64.5 + 0.7 * k, 76.4, 0.0, 180)
            put("table", level, -60.0, 72.0)
            put("loungeSofa", level, -56.0, 70.0, 0.0, 90)
            for u in (-66.0, -54.0):
                put("potted_plant", level, u, 66.5)
            crowd(level, 10, -78, 61, -42, 84, who=young + kids)
        # the viewpoint
        for u in (-74.0, -64.0, -56.0, -46.0):
            put("park_bench", "Viewpoint", u, 63.0, 0.0, 180)
            put("park_bench", "Viewpoint", u, 81.8, 0.0, 0)
        crowd("Viewpoint", 16, -78, 61.5, -42, 83.5)
        # classrooms, childcare, the health centre, shops, the café, the lobbies, the cooperatives' hall
        for a, c in bays(8, 62.4)[:4]:
            for i in range(3):
                for j in range(4):
                    put("desk", "Level 1", -38.5 + 2.6 * i, a + 1.6 + 1.4 * j, 0.0, 180)
                    put("chairDesk", "Level 1", -38.5 + 2.6 * i, a + 2.2 + 1.4 * j, 0.0, 180)
        for v in (14.0, 30.0):
            for du in (-2.0, 2.0):
                put("tableRound", "Ground", -35.0 + du, v)
                for dv in (-0.8, 0.8):
                    put("chair", "Ground", -35.0 + du, v + dv, 0.0, 0 if dv < 0 else 180)
            put("rugRectangle", "Ground", -35.0, v + 4.0)
            put("bookcaseClosedWide", "Ground", -31.0, v - 4.0, 0.0, -90)
        for v in range(10, 38, 2):
            put("chair", "Ground", -86.0, float(v), 0.0, 90)
            put("chair", "Ground", -84.0, float(v), 0.0, -90)
        for a, c in ((24, 32), (32, 40), (40, 48), (48, 56)):
            put("steel_frame_shelves_01", "Ground", -75.5, (a + c) / 2, 0.0, 90)
            put("display_bread", "Ground", -70.0, (a + c) / 2)
            put("cash_register", "Ground", -72.0, a + 1.5)
        for v in (11.0, 15.0, 19.0):
            put("tableRound", "Ground", -72.0, v)
            put("stoolBar", "Ground", -75.5, v)
            put("outdoor_table_chair_set_01", "Ground", -63.2, v + 1.0)
        for side in ("west", "east"):
            m = (lambda u: u) if side == "west" else mu
            for v in (64.0, 80.0):
                put("loungeSofa", "Ground", m(-71.5), v, 0.0, 90 if side == "west" else -90)
        for v in (12.0, 20.0, 28.0, 36.0):
            put("table", "Level 2", -85.0, v)
            for dv in (-0.7, 0.7):
                put("chair", "Level 2", -85.0, v + dv, 0.0, 0 if dv < 0 else 180)
        # the passage, the plaza, the park, the yards and the roofs
        for v in (30.0, 46.0, 92.0):
            put("park_bench", "Ground", -60.0, v, 0.0, 90)
            put("potted_plant", "Ground", -60.0, v + 3.0)
        put("wooden_bookshelf_worn", "Ground", -60.0, 40.0, 0.0, 90)
        crowd("Ground", 26, -65, -4, -55, 108)
        for u in (-107.0, -101.0, -95.0, -47.0, -41.0, -35.0, -29.0, -23.0, -17.0):
            for v in (-33.0, -24.0, -15.0):
                put(rnd.choice(["plane_tree_1", "plane_tree_2", "plane_tree_3"]), "Ground", u, v, 0.0, rnd.uniform(0, 360))
        for v in range(14, 58, 8):
            put(rnd.choice(["jacaranda_1", "jacaranda_2"]), "Ground", -110.5, float(v), 0.0, rnd.uniform(0, 360))
            put(rnd.choice(["ceibo_1", "ceibo_2"]), "Ground", -93.0, float(v), 0.0, rnd.uniform(0, 360))
        for v in range(62, 96, 8):
            put(rnd.choice(["plane_tree_1", "ash_1"]), "Ground", -110.5, float(v), 0.0, rnd.uniform(0, 360))
        for u, v in ((-24.0, 16.0), (-15.0, 30.0), (-24.0, 44.0), (-14.0, 62.0), (-14.0, 88.0)):
            put(rnd.choice(["young_tree", "jacaranda_1"]), "Ground", u, v, 0.0, rnd.uniform(0, 360))
        crowd("Ground", 22, -108, -40, -12, 6)
        crowd("Ground", 12, -109, 62, -93, 92, who=young)
        crowd("Ground", 10, -28, 10, -11, 94, who=kids)
        for v0, v1 in ((12.0, 22.0), (26.0, 36.0), (40.0, 50.0)):
            put("young_tree", "Level 3", -85.5, (v0 + v1) / 2, 0.6)
            put("young_tree", "Level 3", -69.8, (v0 + v1) / 2, 0.6)
            put("outdoor_table_chair_set_01", "Level 3", -78.0, (v0 + v1) / 2)
        crowd("Level 3", 8, -88, 10, -68, 58, who=young)
        crowd("Level 3", 10, -52, 10, -32, 58, who=kids)
        place = json.loads((SITE / "context" / "placements.json").read_text())
        for x, y, z, a in place["people"]:
            s.place_at(rnd.choice(ppl), "Ground", x, y, z, a)


# ---------------------------------------------------------------- documents

VEHICLES = {"sedan", "suv", "taxi", "hatchback_sports", "van", "suv_luxury", "delivery", "truck"}
PLANS = {"Ground": "base", "Level 1": "base", "Level 2": "base", "Level 3": "base", SHOW: "tower",
         "Sky garden 3": "tower", "Viewpoint": "tower", "Roof": "tower"}
SECTIONS = {  # name: (grid line start, end, depth m)
    "Section A-A": ((-60.0, -45.0), (-60.0, 112.0), 3.0),
    "Section B-B": ((-118.0, 72.4), (-3.0, 72.4), 3.0),
}
ELEVATIONS = {  # each line just outside the lot, so the plaza and the streets do not load into the view
    "South elevation": ((-118.0, 4.0), (-3.0, 4.0), 62.0),   # to the tower's south homes: the rest is hidden
    "North elevation": ((-3.0, 100.0), (-118.0, 100.0), 44.0),
    "West elevation": ((-115.0, 100.0), (-115.0, 4.0), 76.0),
    "East elevation": ((-6.0, 4.0), (-6.0, 100.0), 76.0),
}
DETAILS = {  # name: (line start, end, depth, (z0, z1), scale)
    "Balcony detail": ((-56.0, 58.0), (-56.0, 66.0), 0.6, (ELEV[SHOW] - 0.8, ELEV[SHOW] + 3.8), 20),
    "Sky garden section": ((-63.0, 57.0), (-63.0, 88.0), 2.0, (ELEV["Sky garden 3"] - 1.0, ELEV["Sky garden 3"] + 7.2), 100),
}


def _box(u0, v0, u1, v1, z0=0.0, z1=0.0):
    return [F(u, v) + [z] for u in (u0, u1) for v in (v0, v1) for z in (z0, z1)]


def _sheet(s, number, title, purpose="Ceibo presentation", paper="A1"):
    s.sheet(number, title, paper=paper, purpose=purpose)
    s.title_block(number, project="Torre Aguada: vertical neighbourhood", project_number="TAG-01",
                  client="Spiculo", address="Former rail yard, Paraguay and Nueva York, La Aguada",
                  date="December 2026", issued="Concept design", revision="C1")
    return number


def site_plan_png():
    sys.path.insert(0, str(PROJECT.parents[1] / "tools" / "geo"))
    import map as M

    style = {**json.loads((SITE / "map-style.json").read_text()), "size_mm": [800, 500],
             "extent": [-400, -250, 400, 250], "scale_bar": 100}
    return M.to_png(M.render(site, style), SITE / "context" / "site-plan.png", dpi=200, font="Inter")


def hidden_sets(s):
    from kimbim import app_bridge as B
    context = [e.GlobalId for e in B._model.by_type("IfcBuildingElementProxy") if (e.Name or "").startswith("Context ")]
    cars = [e.GlobalId for e in B._model.by_type("IfcProduct") if e.IsTypedBy and any(
        (r.RelatingType.Tag or "") in VEHICLES for r in e.IsTypedBy)]
    kinds = lambda k: [e.GlobalId for e in B._model.by_type("IfcProduct") if e.IsTypedBy and any(  # noqa: E731
        (r.RelatingType.Tag or "") in s.catalogue and s.catalogue[r.RelatingType.Tag]["kind"] == k for r in e.IsTypedBy)]
    terrain = [e.GlobalId for e in B._model.by_type("IfcGeographicElement")]
    sea = [e.GlobalId for e in B._model.by_type("IfcSlab") if (e.Name or "").startswith("Sea")]
    return context, cars, kinds("person"), terrain, sea, kinds("tree")


def documents(s: Studio):
    with s.milestone("M4 Drawings and sheets",
                     "Plans of the base at 1:200 and of the tower at 1:100, two sections and the four elevations at "
                     "1:500, the balcony at 1:20 and a sky garden at 1:100, the site plan, the homes and the shared "
                     "rooms per floor, on A1 sheets in the Ceibo print pen set."):
        s.t("project.set_settings", changes={"sun": IDENT["sun"]})
        for name, d in s.drawings().items():
            keep = d["kind"] != "plan" or any(name == f"{lv} Floor Plan" for lv in PLANS)
            if (d["kind"] == "elevation" and d.get("auto")) or not keep:
                s.t("drawings.delete", drawing=name)
        context, cars, people, terrain, sea, trees = hidden_sets(s)
        outside = context + cars + terrain + sea
        # the tower's insides, seen through its glass: clutter at 1:500, and too heavy for the drawing worker
        tower = [lv for lv, _ in LEVELS if ELEV[lv] >= ELEV[HOMES[0]]]
        inside = products(tower, ("Home wall", "Party wall", "Corridor wall", "Lift wall", "Stair wall", "Room wall"),
                          ("IfcWall",))
        inside += products(tower, None, ("IfcDoor", "IfcStair", "IfcSpace", "IfcFurnishingElement",
                                         "IfcBuildingElementProxy"))
        for level, kind in PLANS.items():
            name = f"{level} Floor Plan"
            s.t("drawings.set_scale", drawing=name, scale=200 if kind == "base" or level in ("Viewpoint", "Roof") else 100)
            s.hide_in([name], outside + trees + people)
            box = _box(-93.0, 4.0, -27.0, 100.0) if kind == "base" else _box(-93.0, 57.0, -27.0, 87.8)
            s.crop_world(name, box, margin=3)
        for name, (a, b, depth) in SECTIONS.items():
            s.section(name, [F(*a), F(*b)], scale=500, depth=depth)
            s.hide_in([name], outside + trees)
            s.crop_world(name, [F(*a) + [-2.0], F(*b) + [TOP + 2]], margin=6)
        for name, (a, b, depth) in ELEVATIONS.items():
            s.elevation(name, [F(*a), F(*b)], scale=500, depth=depth)
            s.hide_in([name], outside + people + trees + inside)
            s.crop_world(name, [F(*a) + [-2.0], F(*b) + [TOP + 2]], margin=6)
        for name, (a, b, depth, (z0, z1), scale) in DETAILS.items():
            s.section(name, [F(*a), F(*b)], scale=scale, depth=depth)
            s.hide_in([name], outside + people + trees)
            s.crop_world(name, [F(*a) + [z0], F(*b) + [z1]], margin=2)
            s.t("drawings.detail", drawing=name, level="fine")
        # schedules: the homes per floor and tenure, the shared rooms
        lname = {"source": "attribute", "name": "LongName"}
        homes = s.t("schedules.save", name="Homes per floor", classes=["IfcSpace"],
                    fields=[{"source": "info", "name": "level", "label": "Level"},
                            {**lname, "label": "Homes"},
                            {"source": "quantity", "name": "count", "label": "Count"},
                            {"source": "quantity", "name": "area", "label": "Area m²"}],
                    group_by=["info:level", "attribute:LongName"],
                    filters={"op": "and", "rules": [{"field": lname, "op": "ends_with", "value": "home"}]},
                    sort=[{"field": {"source": "info", "name": "level"}}])["id"]
        shared = s.t("schedules.save", name="Shared rooms", classes=["IfcSpace"],
                     fields=[{**lname, "label": "Room"},
                             {"source": "quantity", "name": "count", "label": "Count"},
                             {"source": "quantity", "name": "area", "label": "Area m²"}],
                     group_by=["attribute:LongName"],
                     filters={"op": "and", "rules": [{"field": lname, "op": "not_contains", "value": "home"},
                                                     {"field": lname, "op": "ne", "value": "Corridor"},
                                                     {"field": lname, "op": "ne", "value": "Core"}]},
                     sort=[{"field": lname}])["id"]

        _sheet(s, "A-100", "Site plan")
        s.t("sheets.place_picture", sheet="A-100", path=str(site_plan_png()), at=[20, 20], width=800)
        for num, title, pair in (("A-101", "Ground floor and level 1", ("Ground", "Level 1")),
                                 ("A-102", "Level 2 and the podium roof", ("Level 2", "Level 3"))):
            _sheet(s, num, title)
            for i, level in enumerate(pair):
                s.put(num, f"{level} Floor Plan", (30 + 380 * i, 12), 200)      # clear of the title block
            s.t("sheets.place_symbol", sheet=num, kind="north", at=[790, 40])
            s.t("sheets.place_symbol", sheet=num, kind="scalebar", at=[640, 500], drawing=f"{pair[0]} Floor Plan")
        for num, title, level in (("A-103", "A floor of homes", SHOW), ("A-104", "A sky garden", "Sky garden 3")):
            _sheet(s, num, title)
            s.put(num, f"{level} Floor Plan", (40, 70), 100)
            s.t("sheets.place_symbol", sheet=num, kind="north", at=[790, 40])
            s.t("sheets.place_symbol", sheet=num, kind="scalebar", at=[640, 500], drawing=f"{level} Floor Plan")
        _sheet(s, "A-105", "The viewpoint and the roof")
        for i, level in enumerate(("Viewpoint", "Roof")):
            s.put("A-105", f"{level} Floor Plan", (40 + 390 * i, 120), 200)
        s.t("sheets.place_symbol", sheet="A-105", kind="north", at=[790, 40])
        s.t("sheets.place_symbol", sheet="A-105", kind="scalebar", at=[640, 500], drawing="Viewpoint Floor Plan")
        _sheet(s, "A-201", "Sections")
        s.put("A-201", "Section A-A", (30, 40), 500)
        s.put("A-201", "Section B-B", (430, 40), 500)
        s.t("sheets.place_symbol", sheet="A-201", kind="scalebar", at=[640, 500], drawing="Section A-A")
        for num, title, pair in (("A-301", "South and north elevations", ("South elevation", "North elevation")),
                                 ("A-302", "West and east elevations", ("West elevation", "East elevation"))):
            _sheet(s, num, title)
            s.put(num, pair[0], (30, 40), 500)
            s.put(num, pair[1], (420, 40), 500)
            s.t("sheets.place_symbol", sheet=num, kind="scalebar", at=[640, 500], drawing=pair[0])
        _sheet(s, "A-501", "Balcony and sky garden")
        s.put("A-501", "Balcony detail", (30, 60), 20)
        s.put("A-501", "Sky garden section", (470, 60), 100)
        s.t("sheets.place_symbol", sheet="A-501", kind="scalebar", at=[640, 500], drawing="Balcony detail")
        _sheet(s, "A-601", "Homes and shared rooms")
        from kimbim import sheets as SH         # the tool cannot merge equal rows yet (root finding F32)
        json.loads(SH.place_schedule("A-601", homes, 30, 30, 300.0, "true"))
        json.loads(SH.place_schedule("A-601", shared, 400, 30, 250.0, "true"))


STAGES = {"setup": setup, "base": base, "tower": tower, "options": options, "life": life, "documents": documents}

if __name__ == "__main__":
    sys.modules["build"] = sys.modules["__main__"]           # the revision stages import this file as "build"
    import importlib.util as _u
    _spec = _u.spec_from_file_location("revision_stages", HERE / "review.py")
    _mod = _u.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
    STAGES.update(_mod.STAGES)
    with Studio("torre-aguada", "Torre Aguada") as studio:
        studio.load_grid(SITE / "context") if (SITE / "context" / "terrain.json").exists() else None
        for stage in sys.argv[1:]:
            STAGES[stage](studio)
