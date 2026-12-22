"""Estación Central, "The station returns": the NicBim model, milestone by milestone.

    tools/nbkit/run projects/estacion-central/scripts/build.py STAGE [STAGE...]

Stages: setup, existing, program, options, park, life, documents. Each stage is one NicBim version; the
options stage makes the design that was not chosen (the market under the shed) as a NicBim design option.

Geometry: the station's outline from OpenStreetMap (site/site.json), in local metres round the anchor (UTM 21S,
x east, y north). The station is designed in its own grid: u along La Paz (4.47 deg north of east), v towards
the bay. F(u, v) maps grid metres to local metres. The 1897 building is modelled from public sources: the
outline (OpenStreetMap), the 47 m main arch over four platforms and seven tracks, the 31 m clock pavilion on
La Paz, two side naves and four corner towers. Other sizes are estimates (docs/brief.md).
"""
from __future__ import annotations

import json
import math
import pathlib
import random
import sys

try:
    from nbkit import Studio
except ImportError:  # the tools environment (outputs.py finish/booklet) reads the geometry only
    Studio = None

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parent
SITE = PROJECT / "site"
IDENT = json.loads((PROJECT / "identity.json").read_text())
site = json.loads((SITE / "site.json").read_text())

ORIGIN = (-35.76, -77.57)               # the south-west corner of the station (OpenStreetMap way 81685413)
ANGLE = 4.4678
CA, SA = math.cos(math.radians(ANGLE)), math.sin(math.radians(ANGLE))
W, L = 83.95, 149.3                     # the station's width on La Paz and its length towards the bay
HEAD = 18.0                             # the headhouse on La Paz: v 0 to 18
ARC = (18.5, 65.5)                      # the main arch: 47 m between the side naves
TOWER = 12.0                            # four corner towers, 12 m square
LEVELS = [("Ground", 0.0), ("Level 1", 6.5), ("Level 2", 11.5), ("Roof", 15.0)]
H = {"Ground": 6.5, "Level 1": 5.0, "Level 2": 3.5}
SPRING, RISE = 11.5, 13.0               # the arch springs from the naves' eaves and rises 13 m (top 24.5 m)
TRACK_END = 26.0                        # the buffer stops: the concourse is between the headhouse and here
# the shed floor across u: platforms (P) and tracks (T), from the west nave to the east nave
STRIPS = [("P1", 18.5, 23.5), ("T1", 23.5, 27.3), ("T2", 27.3, 31.1), ("P2", 31.1, 36.1), ("T3", 36.1, 39.9),
          ("T4", 39.9, 43.7), ("P3", 43.7, 48.7), ("T5", 48.7, 52.5), ("T6", 52.5, 56.3), ("P4", 56.3, 61.3),
          ("T7", 61.3, 65.1)]
RIBS = [18.6 + (148.9 - 18.6) * k / 15 for k in range(16)]   # sixteen iron ribs, 8.7 m apart
BAYS = [18.0 + (137.0 - 18.0) * k / 8 for k in range(9)]     # eight bays of the naves between the towers
rnd = random.Random(1897)


def F(u, v):
    return [round(ORIGIN[0] + u * CA - v * SA, 3), round(ORIGIN[1] + u * SA + v * CA, 3)]


def G(x, y):
    dx, dy = x - ORIGIN[0], y - ORIGIN[1]
    return dx * CA + dy * SA, -dx * SA + dy * CA


def FR(u0, v0, u1, v1):
    return [F(u0, v0), F(u1, v0), F(u1, v1), F(u0, v1)]


def strip(name):
    return next((a, b) for n, a, b in STRIPS if n == name)


def arc_points(n=14):
    """The main arch as n straight pieces: (u, z) from the west springing to the east one."""
    span = ARC[1] - ARC[0]
    r = (span ** 2 / 4 + RISE ** 2) / (2 * RISE)
    zc = SPRING + RISE - r
    ph = math.asin(span / 2 / r)
    mid = (ARC[0] + ARC[1]) / 2
    return [(mid + r * math.sin(-ph + 2 * ph * i / n), zc + r * math.cos(-ph + 2 * ph * i / n)) for i in range(n + 1)]


def arch_z(u):
    pts = arc_points(60)
    for (ua, za), (ub, zb) in zip(pts, pts[1:]):
        if ua <= u <= ub:
            return za + (zb - za) * (u - ua) / (ub - ua)
    return SPRING


def tilted(s, level, u0, z0, u1, z1, v0, length, thick, type=None):
    """A slab tilted across u, from (u0, z0) to (u1, z1) (its underside), running `length` m along v from v0.
    NicBim tilts a slab about the level's own y axis, so the slab is made at the origin, tilted, turned to the
    grid and moved into place (root finding F29)."""
    w = math.hypot(u1 - u0, z1 - z0)
    off = 60.0
    g = s.slab(level, [[0, 0], [w, 0], [w, length], [0, length]], type=type, offset=off)
    s.t("elements.set_slab_slope", elements=[g], slope_x=round((z1 - z0) / (u1 - u0), 6))
    s.t("elements.rotate", elements=[g], angle=ANGLE, center=[0, 0])
    x, y = F(u0, v0)
    s.t("elements.move", elements=[g], dx=x, dy=y, dz=round(z0 - (off - thick), 4))
    return g


def wall(s, level, a, b, height, type, name=None, join=False):
    g = s.wall(level, F(*a), F(*b), height=height, type=type, join=join)
    if name:
        s.t("elements.rename", elements=[g], name=name)
    return g


def length_of(s, guid):
    return s.t("elements.get", elements=[guid])["items"][0]["dimensions"]["values"]["Length"]


def windows(s, guid, every, width, height, sill, start=None, end=None, kind="window"):
    """Openings spaced `every` m along a wall, from `start` to `end` (m from the wall's start)."""
    n = length_of(s, guid)
    a, b = (start if start is not None else every / 2), (end if end is not None else n - every / 2)
    b = min(b, n - width / 2 - 0.6)
    out, x = [], a
    while x <= b + 1e-6:
        out.append(s.opening(kind, guid, round(x, 3), width, height, sill=sill))
        x += every
    return out


def typed(cls, type_name):
    """GlobalIds of the elements of a class whose type has this name."""
    from kimbim import app_bridge as B
    return [e.GlobalId for e in B._model.by_type(cls)
            if any((r.RelatingType.Name or "") == type_name for r in e.IsTypedBy or ())]


def bench(s, level, u0, v0, u1, v1, top=0.45):
    return s.slab(level, FR(u0, v0, u1, v1), type="Bench 450", offset=round(top, 3))


# ---------------------------------------------------------------- stages

def setup(s: Studio):
    with s.milestone("M0 Site, identity and levels",
                     "Georeferenced on the real station (UTM 21S), terrain from Copernicus heights graded round "
                     "the station, La Aguada from OpenStreetMap: buildings, streets, sidewalks, rails, the bay, "
                     "parked cars and people. The Platform identity: Barlow fonts, Platform print pens, surfaces, "
                     "materials, types."):
        s.info(number="EST-01", name="Estación Central", client="Spiculo",
               address="La Paz and Paraguay, La Aguada, Montevideo")
        s.levels(LEVELS)
        s.identity(IDENT)
        s.settings(sheet_paper="A1", scales=[1000, 500, 300, 200, 100, 50, 20])
        ter = json.loads((SITE / "context" / "terrain.json").read_text())
        s.georeference(site, ter["zero"])
        t = s.terrain("Ground", ter["points"], name="La Aguada ground")
        s.surface([t], "Ground")
        s.context(SITE / "context", level="Ground")
        place = json.loads((SITE / "context" / "placements.json").read_text())
        cars = ["sedan", "suv", "taxi", "hatchback_sports", "van", "suv_luxury", "sedan", "taxi"]
        for x, y, z, a in place["cars"]:
            s.place_at(rnd.choice(cars), "Ground", x, y, z, a - 90)


def _ring(s, level, u0, v0, u1, v1, height, type, name):
    pts = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    return [wall(s, level, a, b, height, type, name) for a, b in zip(pts, pts[1:] + pts[:1])]


TOWERS = {"South-west tower": (0, 0), "South-east tower": (W - TOWER, 0),
          "North-west tower": (0, L - TOWER), "North-east tower": (W - TOWER, L - TOWER)}
PAVILION = (34.0, 0.0, 50.0, 8.0)       # the clock pavilion over the entrance


def existing(s: Studio):
    with s.milestone("M1 The station as it stands (existing)",
                     "The 1897 station on its real outline: the headhouse on La Paz with its arcade and clock "
                     "pavilion, the two side naves, four corner towers, the 47 m iron arch with its skylight and "
                     "sixteen ribs, four platforms and seven tracks. Status: existing."):
        made, opens = [], []
        e8, e6, e4 = "Existing wall 800", "Existing wall 600", "Existing wall 400"
        for level in ("Ground", "Level 1"):
            h = H[level]
            south = wall(s, level, (0, 0), (W, 0), h, e8, f"La Paz wall {level}")
            east = wall(s, level, (W, 0), (W, L), h, e6, f"Paraguay wall {level}")
            west = wall(s, level, (0, L), (0, 0), h, e6, f"Rambla wall {level}")
            north_w = wall(s, level, (ARC[0], L), (0, L), h, e6, f"North wall {level}")
            north_e = wall(s, level, (W, L), (ARC[1], L), h, e6, f"North wall {level}")
            back = wall(s, level, (0, HEAD), (W, HEAD), h, e6, f"Concourse wall {level}")
            nave_w = wall(s, level, (ARC[0], HEAD), (ARC[0], L), h, e6, f"West platform wall {level}")
            nave_e = wall(s, level, (ARC[1], L), (ARC[1], HEAD), h, e6, f"East platform wall {level}")
            made += [south, east, west, north_w, north_e, back, nave_w, nave_e]
            for name, (u0, v0) in TOWERS.items():
                inner = [((u0 + TOWER, v0), (u0 + TOWER, v0 + TOWER)) if u0 == 0 else ((u0, v0), (u0, v0 + TOWER)),
                         ((u0, v0 + TOWER), (u0 + TOWER, v0 + TOWER)) if v0 == 0 else ((u0, v0), (u0 + TOWER, v0))]
                made += [wall(s, level, a, b, h, e4, f"{name} wall {level}") for a, b in inner]
            if level == "Ground":
                # the arcade on La Paz: fifteen arches, and the wall behind it with three doors
                opens += windows(s, south, 4.0, 3.2, 5.2, 0.0, start=TOWER + 2.0, end=W - TOWER - 2.0, kind="door")
                loggia = wall(s, level, (TOWER, 5.0), (W - TOWER, 5.0), h, e6, "Arcade wall Ground")
                made.append(loggia)
                for at in (8.0, 30.0, 52.0):
                    opens.append(s.opening("door", loggia, at, 3.0, 4.6, sill=0.0))
                opens += windows(s, loggia, 4.0, 1.8, 3.4, 1.0, start=4.0, end=56.0)
                for u in (30.0, 54.0):
                    p = wall(s, level, (u, 5.0), (u, HEAD), h, e4, "Hall wall Ground")
                    made.append(p)
                    opens.append(s.opening("door", p, 6.5, 2.4, 3.6, sill=0.0))
                for g in (nave_w, nave_e):            # doors from the naves onto the platforms
                    opens += windows(s, g, 7.4, 2.6, 4.0, 0.0, start=4.0, kind="door")
                for g in (east, west):
                    opens += windows(s, g, 6.2, 2.0, 3.6, 1.4, start=TOWER + 3.0, end=L - TOWER - 3.0)
                opens += windows(s, back, 6.0, 3.0, 4.6, 0.0, start=21.5, end=62.5, kind="door")
                opens += [s.opening("door", back, at, 2.4, 3.6, sill=0.0) for at in (15.0, W - 15.0)]
            else:
                opens += windows(s, south, 4.0, 2.0, 3.0, 0.9, start=2.0)
                for g in (east, west):
                    opens += windows(s, g, 6.2, 1.8, 2.6, 1.0, start=TOWER + 3.0, end=L - TOWER - 3.0)
                for g in (nave_w, nave_e):
                    opens += windows(s, g, 6.2, 1.8, 2.6, 1.0, start=3.0)
                opens += windows(s, back, 6.0, 2.0, 3.0, 0.9, start=21.5, end=62.5)
                opens += [s.opening("door", back, at, 1.2, 2.4, sill=0.0) for at in (15.0, W - 15.0)]
            for g in (north_w, north_e):
                opens += windows(s, g, 3.2, 1.6, 2.6 if level == "Level 1" else 3.6, 1.0, start=8.0, end=8.0)
            # the towers' own windows, one in the middle of each street face
            wh, ws = (3.6, 1.4) if level == "Ground" else (2.6, 1.0)
            for g, n in ((south, W), (east, L), (west, L)):
                for at in (TOWER / 2, n - TOWER / 2):
                    opens.append(s.opening("window", g, at, 2.0, wh, sill=ws))
            for g, n in ((north_w, ARC[0]), (north_e, W - ARC[1])):
                opens.append(s.opening("window", g, n - TOWER / 2, 2.0, wh, sill=ws))
        # level 2: the headhouse's attic floor and the towers
        lv = "Level 2"
        made += _ring(s, lv, 0, 0, W, HEAD, H[lv], e6, "Headhouse wall Level 2")
        for name, (u0, v0) in TOWERS.items():
            if v0 > 0:
                made += _ring(s, lv, u0, v0, u0 + TOWER, v0 + TOWER, H[lv], e6, f"{name} wall {lv}")
        ring2 = s.find(kind="wall", level=lv, name="Headhouse wall Level 2")
        opens += windows(s, ring2[0], 4.0, 1.2, 1.5, 1.0, start=2.0)
        for g in ring2[1::2]:
            opens += windows(s, g, 6.0, 1.2, 1.5, 1.0, start=6.0, end=12.0)
        for name, (u0, v0) in TOWERS.items():
            if v0 > 0:
                for g in s.find(kind="wall", level=lv, name=f"{name} wall {lv}"):
                    opens.append(s.opening("window", g, TOWER / 2, 1.4, 1.6, sill=1.0))
        # the roof: a balustrade on the headhouse, the towers and the clock pavilion rise above it
        rf = "Roof"
        made += _ring(s, rf, TOWER, 0, W - TOWER, HEAD, 1.2, "Parapet 300", "Headhouse parapet")
        tops = []
        for name, (u0, v0) in TOWERS.items():
            ring = _ring(s, rf, u0, v0, u0 + TOWER, v0 + TOWER, 5.5, e6, f"{name} wall Roof")
            made += ring
            for g in ring:
                for at in (3.6, 8.4):
                    opens.append(s.opening("window", g, at, 1.4, 2.6, sill=1.4))
            tops.append(s.roof(rf, FR(u0 - 0.4, v0 - 0.4, u0 + TOWER + 0.4, v0 + TOWER + 0.4), kind="hip", pitch=32,
                               offset=5.5, thickness=0.25))
        u0, v0, u1, v1 = PAVILION
        made += _ring(s, rf, u0, v0, u1, v1, 7.0, e8, "Clock pavilion wall")
        tops.append(s.roof(rf, FR(u0 - 0.5, v0 - 0.5, u1 + 0.5, v1 + 0.5), kind="hip", pitch=35, offset=7.0, thickness=0.25))
        made += _ring(s, rf, 39.0, 1.0, 45.0, 7.0, 12.0, e6, "Clock lantern wall")
        tops.append(s.roof(rf, FR(38.6, 0.6, 45.4, 7.4), kind="hip", pitch=45, offset=12.0, thickness=0.2))
        clock = s.find(kind="wall", name="Clock pavilion wall")
        for g in clock[:1]:
            opens.append(s.opening("window", g, 8.0, 3.0, 3.0, sill=2.5))
        s.material(tops, "Slate roofing")
        # stucco cornices: over the arcade, at the eaves of the naves and under the headhouse balustrade
        cornices = [s.slab("Level 1", FR(-0.5, -0.7, W + 0.5, 0.0), type="Floor 300", offset=0.3),
                    s.slab("Roof", FR(-0.6, -0.8, W + 0.6, 0.0), type="Floor 300", offset=0.0),
                    s.slab("Level 2", FR(-0.6, -0.8, W + 0.6, 0.0), type="Floor 300", offset=0.0)]
        for u0, u1 in ((-0.7, 0.0), (W, W + 0.7)):
            cornices += [s.slab("Level 2", FR(u0, 0.0, u1, L), type="Floor 300", offset=0.0),
                         s.slab("Level 1", FR(u0, 0.0, u1, L), type="Floor 300", offset=0.25)]
        for name, (u0, v0) in TOWERS.items():
            cornices.append(s.slab(rf, FR(u0 - 0.5, v0 - 0.5, u0 + TOWER + 0.5, v0 + TOWER + 0.5), type="Floor 300",
                                   offset=5.5))
        cornices.append(s.slab(rf, FR(PAVILION[0] - 0.6, -0.6, PAVILION[2] + 0.6, PAVILION[3] + 0.6), type="Floor 300",
                               offset=7.0))
        s.t("elements.rename", elements=cornices, name="Cornice")
        made += cornices
        # floors
        slabs = []
        naves = [(0, HEAD, ARC[0], L), (ARC[1], HEAD, W, L)]
        for level in ("Ground", "Level 1"):
            slabs.append(s.slab(level, FR(0, 0, W, HEAD), type="Floor 300"))
            slabs += [s.slab(level, FR(*n), type="Floor 300") for n in naves]
        slabs.append(s.slab("Level 2", FR(0, 0, W, HEAD), type="Floor 300"))
        for name, (u0, v0) in TOWERS.items():
            if v0 > 0:
                slabs.append(s.slab("Level 2", FR(u0, v0, u0 + TOWER, v0 + TOWER), type="Floor 300"))
            slabs.append(s.slab(rf, FR(u0, v0, u0 + TOWER, v0 + TOWER), type="Floor 300"))
        slabs.append(s.slab(rf, FR(TOWER, 0, W - TOWER, HEAD), type="Slate roof 250"))
        # the naves' gable roofs, between the headhouse and the north towers
        for u0, u1 in ((0, ARC[0]), (ARC[1], W)):
            tops.append(s.roof("Level 2", FR(u0 - 0.5, HEAD, u1 + 0.5, L - TOWER), kind="gable", pitch=24, thickness=0.25))
        for u0, u1 in ((TOWER, ARC[0]), (ARC[1], W - TOWER)):
            slabs.append(s.slab("Level 2", FR(u0, L - TOWER, u1, L), type="Slate roof 250", offset=0.25))
        s.material(tops, "Slate roofing")
        # the shed floor: the concourse, four stone platforms on the track bed, seven tracks
        shed = [s.slab("Ground", FR(ARC[0], HEAD, ARC[1], L), type="Track bed 300", offset=-0.9),
                s.slab("Ground", FR(ARC[0], HEAD, ARC[1], TRACK_END), type="Platform 900")]
        for name, a, b in STRIPS:
            if name.startswith("P"):
                shed.append(s.slab("Ground", FR(a, TRACK_END, b, L), type="Platform 900"))
        rails = []
        for name, a, b in STRIPS:
            if name.startswith("T"):
                c = (a + b) / 2
                for d in (-0.75, 0.75):
                    g = s.slab("Ground", FR(c + d - 0.04, TRACK_END + 0.5, c + d + 0.04, L), type="Rail 150", offset=-0.6)
                    s.t("elements.rename", elements=[g], name=f"Rail {name}")
                    rails.append(g)
        # the main arch: zinc with a glass skylight down the middle, on sixteen iron ribs
        roof, ribs = [], []
        pts = arc_points(14)
        for i, ((ua, za), (ub, zb)) in enumerate(zip(pts, pts[1:])):
            glass = 4 <= i <= 9
            g = tilted(s, "Ground", ua, za, ub, zb, HEAD, L - HEAD, 0.06 if glass else 0.12,
                       "Shed glass 60" if glass else "Shed zinc 120")
            s.t("elements.rename", elements=[g], name="Shed skylight" if glass else "Shed roof")
            roof.append(g)
        first = [tilted(s, "Ground", ua, za - 0.7, ub, zb - 0.7, RIBS[0], 0.35, 0.6, "Rib 400")
                 for (ua, za), (ub, zb) in zip(pts, pts[1:])]
        ribs += first
        for v in RIBS[1:]:
            (x0, y0), (x1, y1) = F(0, RIBS[0]), F(0, v)
            s.t("elements.copy", elements=first, dx=round(x1 - x0, 4), dy=round(y1 - y0, 4))
        ribs = typed("IfcSlab", "Rib 400")      # elements.copy does not return the copies (root finding F30)
        s.t("elements.rename", elements=ribs, name="Iron rib")
        # the lunettes: glass fans closing the arch over the headhouse and over the open north end
        fans = []
        fine = arc_points(28)
        for (ua, za), (ub, zb) in zip(fine, fine[1:]):
            top = min(za, zb)
            if top > LEVELS[3][1] + 0.3:
                fans.append(s.curtain("Roof", F(ua, HEAD), F(ub, HEAD), round(top - LEVELS[3][1], 2), spacing=1.2))
            if top > SPRING + 0.3:
                fans.append(s.curtain("Level 2", F(ub, L), F(ua, L), round(top - SPRING, 2), spacing=1.2))
        s.t("elements.rename", elements=fans, name="Lunette")
        s.surface(opens, "Clear glass")
        # later additions inside the naves (offices from the 1950s), removed by the project
        later = []
        # (each stops short of the nave's walls, where its doors were: NicBim rooms are still bounded by walls
        # marked demolish, root finding F31)
        for v in (46.0, 76.0, 106.0):
            later.append(wall(s, "Ground", (1.3, v), (ARC[0] - 1.3, v), 3.2, "Partition 150", "Later partition"))
        for v in (56.0, 96.0):
            later.append(wall(s, "Ground", (ARC[1] + 1.3, v), (W - 1.3, v), 3.2, "Partition 150", "Later partition"))
        s.status(made + opens + slabs + tops + shed + rails + roof + ribs + fans + later, "existing")


def program(s: Studio):
    with s.milestone("M2 The station returns: the program",
                     "The headhouse opens: the arcade, the civic hall in the old booking hall, a café and a bike "
                     "hub; stairs and lifts in the towers; workshops in the west nave, tech studios over them and in "
                     "the headhouse; the 1950s partitions and six of the seven tracks go; track 1 and its platform "
                     "stay for a future stop. New work: status new."):
        made, gone = [], []
        gone += s.find(kind="wall", name="Later partition")
        gone += [g for t in ("T2", "T3", "T4", "T5", "T6", "T7") for g in s.find(kind="slab", name=f"Rail {t}")]
        # stairs and lifts in the towers: the south towers to level 2, the north towers to level 1
        for name, (u0, v0) in TOWERS.items():
            south = v0 == 0
            west = u0 == 0
            us = u0 + (2.0 if west else 6.5)
            r = s.t("create.stair", level="Ground", start=F(us, v0 + 2.0), end=F(us, v0 + 9.0), width=1.5, shape="U",
                    turn="right" if west else "left", storeys=2 if south else 1)
            made += r["guids"]
            ul = u0 + (8.0 if west else 1.4)
            made += s.walls("Ground", FR(ul, v0 + 3.0, ul + 2.6, v0 + 5.6), height=15.0 if south else 11.5,
                            type="Core wall 250")
        # the civic hall rises through level 1: the old booking hall over two floors
        l1 = s.find(kind="slab", level="Level 1")
        head1 = [g for g in l1 if abs(s.t("elements.get", elements=[g])["items"][0].get("dimensions", {})
                                      .get("values", {}).get("Area", 0) - W * HEAD) < 5]
        if head1:
            s.t("create.slab_opening", slab=head1[0], points=FR(30.4, 5.4, 53.6, 17.6))
        made += s.t("create.railing", level="Level 1",
                    points=[F(30.4, 17.6), F(30.4, 5.4), F(53.6, 5.4), F(53.6, 17.6)], height=1.1)["guids"]
        # headhouse ground floor: café to the west, bike hub and toilets to the east
        g = "Ground"
        made.append(wall(s, g, (64.0, 5.0), (64.0, HEAD), 3.6, "Partition 150"))
        made.append(wall(s, g, (64.0, 11.0), (W - TOWER, 11.0), 3.6, "Partition 150"))
        made.append(s.slab(g, FR(12.6, 14.0, 22.0, 15.0), type="Stall counter 900", offset=1.05))
        # headhouse level 1 and level 2: tech studios and a reading room round the hall
        for lv in ("Level 1", "Level 2"):
            for u in (21.0, 63.0):
                made.append(wall(s, lv, (u, 0.4), (u, HEAD - 0.3), H[lv] - 0.2, "Glass wall 60"))
            if lv == "Level 2":
                made.append(wall(s, lv, (42.0, 0.4), (42.0, HEAD - 0.3), H[lv] - 0.2, "Partition 150"))
        # the west nave: eight workshops on the ground floor, tech studios over them
        for lv in ("Ground", "Level 1"):
            for v in BAYS[1:-1]:
                made.append(wall(s, lv, (0.3, v), (ARC[0] - 0.3, v), H[lv] - 0.3, "Brick wall 300"))
            made.append(wall(s, lv, (0.3, BAYS[0]), (ARC[0] - 0.3, BAYS[0]), H[lv] - 0.3, "Brick wall 300"))
        west = s.find(kind="wall", level="Ground", name="Rambla wall Ground")[0]
        for k in range(8):                                   # a door from each workshop to the street
            at = L - (BAYS[k] + BAYS[k + 1]) / 2
            made.append(s.opening("door", west, round(at - 2.2, 2), 2.4, 3.4, sill=0.0))
        s.surface([m for m in made if s.t("elements.get", elements=[m])["items"][0]["class"] == "IfcDoor"],
                  "Clear glass")
        # rooms
        rooms = [("Ground", (42, 2.5), "Arcade"), ("Ground", (42, 11), "Civic hall"), ("Ground", (25, 11), "Café"),
                 ("Ground", (59, 11), "Bike hub"), ("Ground", (68, 14), "Toilets"), ("Ground", (68, 8), "First aid"),
                 ("Level 1", (16, 9), "Reading room"), ("Level 1", (26, 3), "Gallery"), ("Level 1", (68, 9), "Co-working"),
                 ("Level 2", (30, 9), "Tech studio"), ("Level 2", (54, 9), "Tech studio"),
                 ("Level 2", (16, 9), "Meeting room"), ("Level 2", (68, 9), "Meeting room")]
        for name, (u0, v0) in TOWERS.items():
            rooms.append(("Ground", (u0 + 6, v0 + 6), "Stair"))
            rooms.append(("Level 1", (u0 + 6, v0 + 6), "Stair"))
        for k in range(8):
            v = (BAYS[k] + BAYS[k + 1]) / 2
            if BAYS[k] < L - TOWER:
                rooms.append(("Ground", (9, v), "Workshop"))
                rooms.append(("Level 1", (9, v), "Tech studio"))
        for level, at, name in rooms:
            try:
                s.room(level, F(*at), name)
            except Exception as ex:  # noqa: BLE001
                print("room skipped:", level, name, str(ex)[:100])
        s.status(gone, "demolish")
        s.status(made, "new")


# ---------------------------------------------------------------- the shed: covered park (chosen) or market

def _cross(s, v, us=((27.3, 31.1), (36.1, 43.7))):
    """Boardwalks across the gardens at v: step-free routes between the workshops and the market."""
    return [s.slab("Ground", FR(a, v - 1.5, b, v + 1.5), type="Boardwalk 150") for a, b in us]


def market_stalls(s, level, rows, v0, v1, every=12.0, depth=2.0, gap=3.0):
    """Market stalls: counters 0.9 m high under amber awnings, in rows along v, with a gap every `every` m."""
    made, stalls = [], []
    for u0 in rows:
        v = v0
        while v + every - gap <= v1 + 1e-6:
            a, b = v, v + every - gap
            made.append(s.slab(level, FR(u0, a, u0 + depth, b), type="Stall counter 900", offset=0.9))
            made.append(s.slab(level, FR(u0 - 0.4, a, u0 + depth + 0.4, b), type="Awning 80", offset=3.0))
            stalls.append((u0 + depth / 2, (a + b) / 2))
            v += every
    return made, stalls


def park_stage(s: Studio):
    made = []
    g = "Ground"
    # the market hall in the east nave: its level 1 floor goes in the middle, so the hall rises to the roof
    l1 = s.find(kind="slab", level="Level 1")
    for guid in l1:
        it = s.t("elements.get", elements=[guid])["items"][0]
        spec = it.get("properties", {}).get("KIMBIM_Slab")
        if not spec:
            continue
        pts = json.loads(spec["Points"])
        us = [G(*p)[0] for p in pts]
        if min(us) > ARC[1] - 1:
            s.status([guid], "demolish")
    made.append(s.slab("Level 1", FR(ARC[1], HEAD, W, 30.0), type="Floor 300"))
    made.append(s.slab("Level 1", FR(ARC[1], 125.0, W, L), type="Floor 300"))
    for v in (30.0, 125.0):        # glass over the market: the kitchen and the office look down into the hall
        made.append(wall(s, "Level 1", (ARC[1] + 0.3, v), (W - 0.3, v), H["Level 1"] - 0.2, "Glass wall 60"))
    m, _ = market_stalls(s, g, (ARC[1] + 0.9, W - 2.9), 31.0, 124.0)
    made += m
    m, _ = market_stalls(s, g, (73.8,), 33.0, 122.0, every=12.0, depth=2.4, gap=4.0)
    made += m
    made.append(wall(s, g, (ARC[1] + 0.3, 24.0), (W - 0.3, 24.0), 3.4, "Partition 150"))
    made.append(wall(s, g, (ARC[1] + 0.3, 130.0), (W - 0.3, 130.0), 3.4, "Partition 150"))
    east = s.find(kind="wall", level="Ground", name="Paraguay wall Ground")[0]
    for v in (40.0, 64.0, 88.0, 112.0):                  # wide doors from the market to Paraguay
        made.append(s.opening("door", east, round(v - 3.1, 2), 3.0, 4.2, sill=0.0))
    # the covered park: the track beds become gardens, a lawn, a playground and a stage; track 1 stays
    a, b = strip("T2")
    made.append(s.slab(g, FR(a, TRACK_END, b, L), type="Planting 600", offset=-0.3))
    a, b = strip("T3")[0], strip("T4")[1]
    made.append(s.slab(g, FR(a, TRACK_END, b, L), type="Lawn 600", offset=-0.3))
    for v0, v1 in ((30, 52), (64, 78), (90, 104), (116, 140)):                    # tree beds in the lawn
        made.append(s.slab(g, FR(a + 1.2, v0, b - 1.2, v1), type="Planting 600", offset=-0.25))
    a, b = strip("T5")[0], strip("T6")[1]
    made.append(s.slab(g, FR(a, TRACK_END, b, 44.0), type="Paving fill 900"))
    made.append(s.slab(g, FR(a, 44.0, b, 76.0), type="Play deck 900"))
    made.append(s.slab(g, FR(a, 76.0, b, 118.0), type="Lawn 600", offset=-0.3))
    made.append(s.slab(g, FR(a, 118.0, b, L), type="Paving fill 900"))
    made.append(s.slab(g, FR(45.0, 128.0, 59.0, 139.0), type="Stage 900", offset=0.9))
    for k in range(3):                                                           # steps round the stage
        made.append(s.slab(g, FR(45.0 + 0, 124.6 + k * 1.1, 59.0, 125.7 + k * 1.1), type="Step 450",
                           offset=0.3 * (k + 1)))
    a, b = strip("T7")
    made.append(s.slab(g, FR(a, TRACK_END, b, L), type="Paving fill 900"))
    for v in (38.0, 62.0, 86.0, 110.0, 134.0):
        made += _cross(s, v)
    for v in (86.0, 110.0):
        made += _cross(s, v, ((48.7, 56.3),))
    # track 1 stays for a future stop: a railing keeps people off it until trains return
    for u in (strip("T1")[0] - 0.15, strip("T1")[1] + 0.15):
        made += s.t("create.railing", level=g, points=[F(u, TRACK_END + 1), F(u, L - 0.5)], height=1.1)["guids"]
    rooms = [("Ground", (74, 60), "Market hall"), ("Level 1", (74, 24), "Market kitchen"),
             ("Level 1", (74, 135), "Producers' office"), ("Ground", (74, 21), "Toilets"),
             ("Ground", (69, 134), "Store"), ("Ground", (42, 22), "Covered park")]
    return made, rooms


def plazas(s: Studio):
    """The forecourt on La Paz, the yard on Río Negro and the platform plaza on the former track land."""
    made = []
    g = "Ground"
    made.append(s.slab(g, FR(-10.5, -20.5, W + 1.0, -0.2), type="Granite paving 150", offset=0.02))
    made.append(s.slab(g, FR(-10.5, -0.2, -0.4, L + 0.2), type="Granite paving 150", offset=0.02))
    plaza = s.slab(g, FR(-22.0, L + 0.2, 84.0, 205.0), type="Granite paving 150", offset=0.02)
    made.append(plaza)
    # the old track lines run on into the plaza as oak benches, planting and a water mirror
    for u in (20.0, 31.0, 46.0, 58.0):
        made.append(s.slab(g, FR(u, 156.0, u + 3.0, 200.0), type="Planting 600", offset=0.45))
    made.append(s.slab(g, FR(37.0, 158.0, 42.0, 198.0), type="Water 100", offset=0.12))
    made += s.walls(g, FR(36.8, 157.8, 42.2, 198.2), height=0.3, type="Planter wall 250")
    for u in (24.0, 50.0, 62.0):
        made.append(bench(s, g, u, 160.0, u + 0.6, 196.0))
    # a kiosk on the plaza, with a café terrace
    made += s.walls(g, FR(-6.0, 168.0, 6.0, 176.0), height=3.4, type="Glass wall 60")
    made.append(s.slab(g, FR(-7.0, 167.0, 7.0, 177.0), type="Canopy 200", offset=3.6))
    return made


def park(s: Studio):
    with s.milestone("M3 The covered park and the market hall (chosen)",
                     "Under the arch, the track beds become gardens: a lawn with trees, a planted strip, a "
                     "playground, a stage for free culture, boardwalks across. Track 1 stays for a future stop. "
                     "The market for local producers fills the east nave, open to Paraguay and to the park. New "
                     "plazas on La Paz, on Río Negro and on the former track land, towards the bay."):
        made, rooms = park_stage(s)
        made += plazas(s)
        for level, at, name in rooms:
            try:
                s.room(level, F(*at), name)
            except Exception as ex:  # noqa: BLE001
                print("room skipped:", level, name, str(ex)[:100])
        s.status(made, "new")


OPTIONS = {"market": "Option B - market under the arch"}


def options(s: Studio):
    with s.option(OPTIONS["market"]):
        with s.milestone(f"M3 {OPTIONS['market']}",
                         "The market fills the shed: the track beds are paved level with the platforms and stalls "
                         "run in rows under the arch; the east nave becomes offices (docs/options.md)."):
            g, made = "Ground", []
            made.append(s.slab(g, FR(strip("T2")[0], TRACK_END, ARC[1], L), type="Paving fill 900"))
            m, _ = market_stalls(s, g, (30.0, 37.4, 42.2, 50.0, 54.6, 62.0), 30.0, 144.0, every=11.0, depth=2.2)
            made += m
            for v in BAYS[1:-1]:
                made.append(wall(s, g, (ARC[1] + 0.3, v), (W - 0.3, v), H[g] - 0.3, "Brick wall 300"))
            made += plazas(s)
            s.status(made, "new")


# ---------------------------------------------------------------- life

def life(s: Studio):
    with s.milestone("M4 Life in the station",
                     "Market stalls with fruit, bread and cheese; café tables in the hall and under the arcade; "
                     "chairs in the civic hall; workbenches, desks and shelves in the workshops and studios; trees "
                     "in the park and on the plazas; a heritage train on track 1; people in every space."):
        g, made = "Ground", []
        sitting = [k for k in s.catalogue if k.endswith("_sitting")]
        ppl = [k for k, v in s.catalogue.items() if v["kind"] == "person" and "sitting" not in k]
        kids = ["child_casual", "child_hoodie"]

        def crowd(level, zone, n, z=0.0, who=None):
            u0, v0, u1, v1 = zone
            for _ in range(n):
                s.place_at(rnd.choice(who or ppl), level, *F(rnd.uniform(u0, u1), rnd.uniform(v0, v1)), z,
                           rnd.uniform(0, 360))
        # trees: the lawn beds in the park, the plazas, La Paz and Río Negro
        a, b = strip("T3")[0], strip("T4")[1]
        for v0, v1 in ((30, 52), (64, 78), (90, 104), (116, 140)):
            v = v0 + 3.5
            while v < v1 - 2:
                s.place_at(rnd.choice(["jacaranda_1", "jacaranda_2", "ash_2", "young_tree"]), g, *F((a + b) / 2, v),
                           -0.25, rnd.uniform(0, 360))
                v += 7.5
        a, b = strip("T2")
        for v in range(32, 146, 9):
            s.place_at(rnd.choice(["bush_round", "bush_flowers", "reeds", "bush_large"]), g, *F((a + b) / 2, v), -0.3,
                       rnd.uniform(0, 360))
        for u in (21.5, 32.5, 47.5, 59.5):
            for v in range(160, 200, 9):
                s.place_at(rnd.choice(["plane_tree_1", "plane_tree_2", "plane_tree_3"]), g, *F(u, v), 0.45,
                           rnd.uniform(0, 360))
        for u in range(-6, 90, 12):
            if not 30 < u < 54:
                s.place_at(rnd.choice(["plane_tree_1", "plane_tree_2"]), g, *F(u, -16.0), 0.02, rnd.uniform(0, 360))
        for v in range(10, 146, 14):
            s.place_at(rnd.choice(["ceibo_1", "ceibo_2", "jacaranda_1"]), g, *F(-7.5, v), 0.02, rnd.uniform(0, 360))
        # the heritage train on track 1, at the north end
        c = sum(strip("T1")) / 2
        s.place_at("train_locomotive_passenger_a", g, *F(c, 132.0), -0.6, ANGLE + 90)
        s.place_at("train_carriage_box", g, *F(c, 112.0), -0.6, ANGLE + 90)
        # market: produce on the counters
        for u in (ARC[1] + 1.9, W - 1.9, 75.0):
            for v in range(33, 124, 12):
                s.place_at(rnd.choice(["display_fruit", "display_bread", "display_fruit", "freezer"]), g,
                           *F(u, v + 2.0), 0.0, ANGLE + (90 if u < 70 else -90))
                s.place_at("cash_register", g, *F(u, v + 6.0), 0.9, ANGLE + (90 if u < 70 else -90))
        crowd(g, (69.0, 30.0, 72.8, 124.0), 22)
        crowd(g, (77.0, 30.0, 80.5, 124.0), 22)
        # the market terrace on the old track 7, café tables under the arch
        for v in range(36, 140, 10):
            s.place_at("outdoor_table_chair_set_01", g, *F(63.2, v), 0.0, rnd.uniform(0, 90))
            if v % 20 == 16:
                s.place_at(rnd.choice(["detail_parasol_a", "detail_parasol_b"]), g, *F(63.2, v + 5), 0.0)
        crowd(g, (62.0, 30.0, 64.6, 140.0), 12, who=sitting)
        # benches on the platforms, under the arch
        for u, turn in ((32.4, -90), (47.6, 90), (60.0, 90)):
            for v in range(36, 146, 14):
                s.place_at(rnd.choice(["park_bench", "park_benchcushion", "painted_wooden_bench"]), g, *F(u, v), 0.0,
                           ANGLE + turn)
        # the park: people on the platforms, children at play, an audience by the stage
        crowd(g, (19.5, 28.0, 23.0, 146.0), 10)
        crowd(g, (31.5, 28.0, 35.6, 146.0), 16)
        crowd(g, (44.0, 28.0, 48.4, 146.0), 18)
        crowd(g, (56.6, 28.0, 60.8, 146.0), 14)
        crowd(g, (49.0, 46.0, 56.0, 74.0), 14, who=kids)
        crowd(g, (49.0, 46.0, 56.0, 74.0), 6)
        crowd(g, (49.0, 80.0, 56.0, 116.0), 10, z=-0.3, who=sitting)
        crowd(g, (37.0, 54.0, 43.0, 62.0), 6, z=-0.3, who=sitting)
        crowd(g, (46.0, 119.0, 58.0, 124.0), 16)
        crowd(g, (47.0, 130.0, 57.0, 137.0), 4, z=0.9)
        crowd(g, (19.5, 18.6, 65.0, 25.5), 18)
        # the headhouse: arcade and café, civic hall, bike hub
        for u in range(14, 30, 4):
            for v in (7.5, 11.5):
                s.place_at("outdoor_table_chair_set_01", g, *F(u, v), 0.0, rnd.uniform(0, 90))
        for u in range(15, 70, 6):
            s.place_at("outdoor_table_chair_set_01", g, *F(u, 2.5), 0.0, rnd.uniform(0, 90)) if not 34 < u < 50 else None
        crowd(g, (13.0, 6.0, 29.0, 13.0), 10, who=sitting)
        for k in range(6):
            for j in range(8):
                s.place_at("chair", g, *F(34.5 + j * 2.0, 9.0 + k * 1.3), 0.0, ANGLE)
        s.place_at("desk", g, *F(42.0, 16.5), 0.0, ANGLE + 180)
        crowd(g, (34.0, 8.5, 50.0, 16.0), 14, who=sitting)
        crowd(g, (31.0, 5.5, 53.0, 8.0), 8)
        for v in (6.5, 8.0, 9.5):
            s.place_at("steel_frame_shelves_01", g, *F(57.0, v), 0.0, ANGLE)
        # workshops: benches and shelves; studios: desks and screens
        for k in range(7):
            v = (BAYS[k] + BAYS[k + 1]) / 2
            s.place_at("table", g, *F(8.0, v - 2.0), 0.0, ANGLE)
            s.place_at("table", g, *F(8.0, v + 2.0), 0.0, ANGLE)
            s.place_at("steel_frame_shelves_01", g, *F(1.2, v), 0.0, ANGLE - 90)
            s.place_at("shelf_boxes", g, *F(16.5, v + 4.0), 0.0, ANGLE + 90)
            crowd(g, (4.0, v - 5.0, 14.0, v + 5.0), 3)
            for du in (4.0, 8.0, 12.0):
                s.place_at("desk", "Level 1", *F(du, v - 2.5), 0.0, ANGLE)
                s.place_at("chairDesk", "Level 1", *F(du, v - 1.6), 0.0, ANGLE + 180)
                s.place_at("computerScreen", "Level 1", *F(du, v - 2.6), 0.75, ANGLE + 180)
            crowd("Level 1", (3.0, v, 15.0, v + 5.0), 2)
        for u in range(23, 31, 3):
            s.place_at("desk", "Level 1", *F(u, 9.0), 0.0, ANGLE)
            s.place_at("chairDesk", "Level 1", *F(u, 9.9), 0.0, ANGLE + 180)
        for u in range(56, 62, 3):
            s.place_at("desk", "Level 1", *F(u, 9.0), 0.0, ANGLE)
        for v in (3.0, 6.0, 9.0, 12.0, 15.0):
            s.place_at("bookcaseClosedWide", "Level 1", *F(13.0, v), 0.0, ANGLE - 90)
        s.place_at("table", "Level 1", *F(17.0, 7.0), 0.0, ANGLE)
        s.place_at("table", "Level 1", *F(17.0, 11.0), 0.0, ANGLE)
        crowd("Level 1", (14.0, 4.0, 20.0, 14.0), 4, who=sitting)
        # the plazas and the streets
        for u in (-4.0, 4.0):
            s.place_at("outdoor_table_chair_set_01", g, *F(u, 181.0), 0.02, rnd.uniform(0, 90))
        crowd(g, (-20.0, 152.0, 80.0, 204.0), 40)
        crowd(g, (-8.0, -19.0, 82.0, -1.0), 30)
        crowd(g, (-9.5, 5.0, -1.5, 145.0), 24)
        for k in range(7):                       # the workshops spill out onto the yard on Río Negro
            v = (BAYS[k] + BAYS[k + 1]) / 2
            s.place_at(rnd.choice(["outdoor_table_chair_set_01", "steel_frame_shelves_01", "potted_plant"]), g,
                       *F(-3.0, v + 3.0), 0.02, ANGLE + 90)
            s.place_at("potted_plant", g, *F(-1.2, v - 3.5), 0.02)
        for u in range(-6, 90, 16):
            s.place_at("street_lamp_02", g, *F(u, -19.5), 0.02, ANGLE)
        for v in (158.0, 178.0, 198.0):
            for u in (8.0, 70.0):
                s.place_at("street_lamp_02", g, *F(u, v), 0.02, ANGLE)
        for u in range(0, 80, 10):
            made.append(bench(s, g, u, -12.0, u + 4.0, -11.5, 0.47)) if not 30 < u < 54 else None
        place = json.loads((SITE / "context" / "placements.json").read_text())
        for x, y, z, a in place["people"]:
            s.place_at(rnd.choice(ppl), g, x, y, z, a)
        s.status([m for m in made if m], "new")


# ---------------------------------------------------------------- documents

VEHICLES = {"sedan", "suv", "taxi", "hatchback_sports", "van", "suv_luxury", "delivery", "truck"}
TOP = 31.0
PLANS = [("Ground", "Ground floor"), ("Level 1", "Level 1"), ("Level 2", "Level 2"), ("Roof", "Roof")]
SECTIONS = {  # name: (grid line start, end, depth m, z range)
    "Section A-A": ((-14, 80), (98, 80), 5, (-3, 27)),
    "Section B-B": ((42, -24), (42, 210), 5, (-3, TOP + 1)),
}
ELEVATIONS = {
    "La Paz elevation": ((-12, -24), (96, -24), 62),
    "Paraguay elevation": ((90, -6), (90, 156), 54),
    "North elevation": ((96, 210), (-12, 210), 62),
}
DETAIL = ("Bay section", (-8, 68), (30, 68), 1.0)       # through the west nave and the arch springing, 1:50


def _box(u0, v0, u1, v1, z0=0.0, z1=0.0):
    return [F(u, v) + [z] for u in (u0, u1) for v in (v0, v1) for z in (z0, z1)]


def _sheet(s, number, title, purpose="Platform presentation", paper="A1"):
    s.sheet(number, title, paper=paper, purpose=purpose)
    s.title_block(number, project="Estación Central: the station returns", project_number="EST-01",
                  client="Spiculo", address="La Paz and Paraguay, La Aguada, Montevideo",
                  date="December 2026", issued="Concept design", revision="C1")
    return number


def site_plan_png():
    """The site map at 1:1000 as a PNG for the A-100 sheet (made in site/context/, which git ignores)."""
    sys.path.insert(0, str(PROJECT.parents[1] / "tools" / "geo"))
    import map as M

    style = {**json.loads((SITE / "map-style.json").read_text()), "size_mm": [800, 500],
             "extent": [-390, -210, 410, 290], "scale_bar": 50}
    return M.to_png(M.render(site, style), SITE / "context" / "site-plan-1000.png", dpi=200, font="Barlow")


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
    return context, cars, people, terrain, sea


def documents(s: Studio):
    with s.milestone("M5 Drawings and sheets",
                     "Plans of every floor at 1:400, the cross section and the long section, the La Paz, "
                     "Paraguay and north elevations, the site plan at 1:1000, the existing and demolition plans, "
                     "the bay section at 1:50 and the room schedule, on A1 sheets in the Platform print pen set."):
        s.t("project.set_settings", changes={"sun": IDENT["sun"]})   # late morning: sun through the skylight
        for name, d in s.drawings().items():
            if d["kind"] == "elevation" and d.get("auto"):
                s.t("drawings.delete", drawing=name)
        context, cars, people, terrain, sea = hidden_sets(s)
        for level, _ in PLANS:
            name = f"{level} Floor Plan"
            s.t("drawings.set_scale", drawing=name, scale=400)
            s.hide_in([name], terrain + context + sea + cars)
            s.crop_world(name, _box(-11, -9, 85, L + 1.5), margin=3)
        for name, (a, b, depth, (z0, z1)) in SECTIONS.items():
            s.section(name, [F(*a), F(*b)], scale=200 if name == "Section A-A" else 300, depth=depth)
            s.hide_in([name], context + cars + terrain + sea)
            (ua, va), (ub, vb) = a, b
            s.crop_world(name, [F(ua, va) + [z0], F(ub, vb) + [z1]], margin=4)
        for name, (a, b, depth) in ELEVATIONS.items():
            s.elevation(name, [F(*a), F(*b)], scale=300 if name == "Paraguay elevation" else 200, depth=depth)
            s.hide_in([name], context + cars + people + terrain)
            s.crop_world(name, [F(*a) + [-2], F(*b) + [TOP + 1]], margin=4)
        name, a, b, depth = DETAIL
        s.section(name, [F(*a), F(*b)], scale=50, depth=depth)
        s.hide_in([name], context + cars + terrain + sea)
        s.crop_world(name, [F(*a) + [-1.5], F(*b) + [20.5]], margin=4)
        s.t("drawings.detail", drawing=name, level="fine")
        s.t("drawings.detail", drawing="Section A-A", level="medium")
        # the room schedule
        s.t("schedules.save", name="Room areas", classes=["IfcSpace"],
            fields=[{"source": "info", "name": "level", "label": "Level"},
                    {"source": "attribute", "name": "LongName", "label": "Room"},
                    {"source": "quantity", "name": "area", "label": "Area m²"}],
            group_by=["info:level", "attribute:LongName"],
            sort=[{"field": {"source": "info", "name": "level"}}, {"field": {"source": "attribute", "name": "LongName"}}])

        _sheet(s, "A-100", "Site plan")
        s.t("sheets.place_picture", sheet="A-100", path=str(site_plan_png()), at=[20, 20], width=800)
        for pair, num, title in ((PLANS[0:2], "A-101", "Ground floor and level 1"),
                                 (PLANS[2:4], "A-102", "Level 2 and roof")):
            _sheet(s, num, title)
            for i, (level, _) in enumerate(pair):
                s.put(num, f"{level} Floor Plan", (60 + 370 * i, 30), 400)
            s.t("sheets.place_symbol", sheet=num, kind="north", at=[780, 40])
            s.t("sheets.place_symbol", sheet=num, kind="scalebar", at=[690, 480], drawing=f"{pair[0][0]} Floor Plan")
        _sheet(s, "A-201", "Sections")
        s.put("A-201", "Section A-A", (20, 20), 200)
        s.put("A-201", "Section B-B", (20, 250), 300)
        s.t("sheets.place_symbol", sheet="A-201", kind="scalebar", at=[640, 200], drawing="Section A-A")
        _sheet(s, "A-301", "Elevations")
        s.put("A-301", "La Paz elevation", (20, 20), 200)
        s.put("A-301", "North elevation", (20, 220), 200)
        s.put("A-301", "Paraguay elevation", (20, 420), 300)
        s.t("sheets.place_symbol", sheet="A-301", kind="scalebar", at=[640, 200], drawing="La Paz elevation")
        _sheet(s, "A-401", "Existing and demolition", purpose="Platform renovation")
        s.put("A-401", "Ground Floor Plan", (60, 30), 400)
        s.put("A-401", "Level 1 Floor Plan", (430, 30), 400)
        s.t("sheets.place_legend", sheet="A-401")
        _sheet(s, "A-501", "Bay section")
        s.put("A-501", name, (20, 20), 50)
        s.t("sheets.place_symbol", sheet="A-501", kind="scalebar", at=[660, 470], drawing=name)
        _sheet(s, "A-601", "Rooms and areas")
        s.t("sheets.place_schedule", sheet="A-601", schedule="Room areas", at=[30, 30], width=200)


STAGES = {"setup": setup, "existing": existing, "program": program, "options": options, "park": park,
          "life": life, "documents": documents}

if __name__ == "__main__":
    sys.modules["build"] = sys.modules["__main__"]           # the revision stages import this file as "build"
    import importlib.util as _u
    _spec = _u.spec_from_file_location("revision_stages", HERE / "review.py")
    _mod = _u.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
    STAGES.update(_mod.STAGES)
    with Studio("estacion-central", "Estación Central") as studio:
        studio.load_grid(SITE / "context") if (SITE / "context" / "terrain.json").exists() else None
        for stage in sys.argv[1:]:
            STAGES[stage](studio)
