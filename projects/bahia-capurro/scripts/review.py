"""Bahía Capurro, revision C2 (the integral review, decisions P34 to P36, B12 to B18): one NicBim version for the model
and one for the drawings.

    tools/nbkit/run projects/bahia-capurro/scripts/build.py review documents2

review      the project on the land that is really free: rock armour in the west, the beach from u 0 to 172, nothing on
            the truck depot. The bath house is shorter and every room has a door; the boardwalk is level, with ramps; the
            bridge lands on the park's footpath; the lift and the stair stand beside the boardwalk, not on it
documents2  the drawings and sheets again, revision C2
"""
from __future__ import annotations

import json
import math
import random

from shapely.geometry import LineString, Point, Polygon, box

import build as b
import reviewkit as R       # tools/nbkit/reviewkit.py

F, FR, vs, vk, CERRO = b.F, b.FR, b.vs, b.vk, b.CERRO
A = b.ANGLE
SITE_AREA = [b.F(*p) for p in b.SITE2]
HOUSE, LAWN, STAGE = b.HOUSE2, b.LAWN2, b.STAGE2
rnd = random.Random(2026)
WEST, EAST = 0.95, 0.65                      # the boardwalk's two levels, joined by a 20 m ramp from u -104 to -84
BRIDGE = (-196.0, 73.0, -25.0)               # u, and v of its two ends: the park's footpath and the boardwalk's edge
PIER = ((-34.0, 5.2), (-34.0 + 146 * CERRO[0], 5.2 + 146 * CERRO[1]))
LINK = 12.0                                  # the beach path runs at this v
LANDING = (105.0, -21.0)                     # where the fixed ramp meets the floating walkway
GONE = {"Boardwalk", "Sea wall", "Wetland walk", "Sorting hut", "Pier", "Pier head", "Pier canopy", "Footbridge", "Bridge parapet",
        "Bridge lift", "Bath house", "Bath house floor", "Bath house roof", "Event lawn", "Stage", "Stage canopy", "Shade frame",
        "Floating walkway", "Lifeguard cabin", "Terrain", "Capurro ground"}


def armour(path):
    """Rocks from the boardwalk down to the water, u -236 to 2, as one mesh (the shore as the aerial photograph has it)."""
    g, V, T = random.Random(7), [], []
    p = (1 + 5 ** .5) / 2
    ico = [(-1, p, 0), (1, p, 0), (-1, -p, 0), (1, -p, 0), (0, -1, p), (0, 1, p), (0, -1, -p), (0, 1, -p), (p, 0, -1), (p, 0, 1), (-p, 0, -1), (-p, 0, 1)]
    tri = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2),
           (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    u = -237.0
    while u < 3:
        lo, hi = vs(u) - 2.5, vk(u) - 1.6
        fade = min(1.0, max(.15, (3 - u) / 22))              # the armour runs out where the beach starts
        v = lo
        while v < hi:
            t = (v - lo) / (hi - lo)
            r = g.uniform(.5, .95)
            z = -2.25 + min(2.25, 2.6 * t) * fade - (.55 if v > vk(u) - 7.6 else 0) + g.uniform(-.15, .15)
            x, y = F(u + g.uniform(-.5, .5), v + g.uniform(-.4, .4))
            a, n = g.uniform(0, 6.28), len(V)
            sx, sy, sz = r * g.uniform(.8, 1.25), r * g.uniform(.7, 1.1), r * g.uniform(.55, .85)
            for q in ico:
                k = g.uniform(.78, 1.12) / 1.9
                px, py, pz = q[0] * sx * k, q[1] * sy * k, q[2] * sz * k
                V.append((x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a), z + pz))
            T += [(n + i, n + j, n + k) for i, j, k in tri]
            v += r * 1.15
        u += 1.05
    path.write_text("".join(f"v {x:.3f} {y:.3f} {z:.3f}\n" for x, y, z in V) + "".join(f"f {i + 1} {j + 1} {k + 1}\n" for i, j, k in T))
    return len(T)


def review(s):
    with s.milestone("M5 Integral review (revision C2)",
                     "The project on the land that is free. The aerial photograph of 2017 shows rock armour west of the beach "
                     "and a truck depot east of it: the bath house moves west and gets shorter, the boardwalk stands on the "
                     "armour, the beach is the 170 m that exist. Every room has a door: changing rooms, showers and toilets "
                     "open from the boardwalk and from the beach. Step-free routes to the bath, the pier and the wetland "
                     "walk. The bridge lands on the park's footpath. People are taken out."):
        g, sea, fl, br = "Beach", "Sea", "Float", "Bridge"
        made = []
        s.materials(b.IDENT)
        RAIL = R.Rails(F)
        R.clean(s, SITE_AREA, plants=True)
        R.city(s, b.SITE / "context", g)
        m = R.model()
        s.t("elements.delete", elements=[e.GlobalId for e in m.by_type("IfcElement") if e.Name in ("Buoy", "Sailing boat", "Sailing boat, small", "Rowing boat", "Fishing boat", "Container ship")])
        gone = [e.GlobalId for e in m.by_type("IfcElement") if (e.Name or "") in GONE and e.is_a() not in ("IfcFurnishingElement",)]
        kinds = ("IfcRailing", "IfcColumn", "IfcStair", "IfcRamp")
        gone += [e.GlobalId for lv in (sea, fl, g, br) for k in kinds for e in m.by_type(k) if R.storey(e) == lv]
        gone += [e.GlobalId for e in m.by_type("IfcSlab") if (R.type_name(e) in ("Floor 250", "Roof 250", "Canvas 30", "Bridge deck 600", "Canopy 200", "Deck 250"))]
        gone += [e.GlobalId for e in m.by_type("IfcWall") if R.type_name(e) in ("Partition 120", "Timber wall 200")]
        gone += [e.GlobalId for e in m.by_type("IfcGeographicElement")] + [e.GlobalId for e in m.by_type("IfcSpace")]
        print("deleted", R.delete(s, gone), flush=True)
        ter = json.loads((b.SITE / "context" / "terrain.json").read_text())
        s.surface([s.terrain(g, ter["points"], name="Capurro ground")], "Ground")
        rocks = b.SITE / "context" / "armour.obj"
        print("armour triangles", armour(rocks))
        s.mesh(g, rocks, "Rock armour", "Gabion", "C-CONTEXT")
        dry = Polygon(b.band(-8.0, b.SITE_U1, lambda u: vs(u) - 1.0, lambda u: vk(u) - 5.5, 4.0)).difference(Polygon(LAWN).buffer(-.4)).difference(box(145.5, 34.0, 210.5, 60.0))
        R.ground_sheet(s, g, b.SITE / "context", "Beach sand", "Sand", dry, F)
        wet = Polygon(b.band(-14.0, b.SITE_U1, lambda u: vs(u) - 9.0, lambda u: vs(u) - .9, 4.0))
        R.ground_sheet(s, g, b.SITE / "context", "Wet sand strip", "Wet sand", wet, F)

        def P(lv, items, z=0.0):
            R.put(s, lv, F, A, items, z)

        def door(lv, u, v, w=1.0, h=2.1, **k):
            made.append(R.door(s, lv, F(u, v), w, h, **k))

        def deck(pts, top, name, type="Deck 250", lv=g):
            made.append(b.slab(s, lv, pts, type, top, name))
            return made[-1]

        def rect(u0, v0, u1, v1):
            return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]

        def ramp(lv, p, q, z0, z1, w, name, rails=True):
            """A ramp between two grid points, z0 at p and z1 at q (metres over the level)."""
            if z1 < z0:
                p, q, z0, z1 = q, p, z1, z0
            L = math.dist(p, q)
            r = s.t("create.ramp", level=lv, start=F(*p), end=F(*q), width=w, height=round(z1 - z0, 3), slope=round(100 * (z1 - z0) / L, 4))["guids"]
            s.t("elements.move", elements=r, dz=round(z0, 3))
            s.t("elements.rename", elements=r, name=name)
            s.surface(r, "Timber")
            made.extend(r)
            if rails:
                e = b.strip(p, q, w - .1)
                up = dict(b.LEVELS)[lv]
                for a, c in ((e[0], e[1]), (e[3], e[2])):
                    RAIL.run((*a, up + z0), (*c, up + z1))

        def rail(lv, pts, z=0.0):
            made.extend(b.railing(s, lv, pts, z))

        def slim(lv, u, v, h, z=0.0, type="Timber post 140", w=.14):
            made.append(b.wall(s, lv, (u - w / 2, v), (u + w / 2, v), h, type, "Post", z))

        def post(lv, u, v, h, z=0.0):
            c = s.column(lv, F(u, v), round(h, 3))
            if abs(z) > .005:
                s.t("elements.move", elements=[c], dz=round(z, 3))
            made.append(c)

        # ------------------------------------------------ the wall along the Rambla, with its openings to the boardwalk
        walls_, gates = [], (-196.0, -150.0, 30.0, 105.0, 152.0, 190.0)
        ends = [b.U0] + [q for u in gates for q in (u - 1.5, u + 1.5)] + [b.SITE_U1]
        for a, c in zip(ends[::2], ends[1::2]):
            u = a
            while u < c - .1:
                u1 = min(u + 14.0, c)
                for k in (-110.0, -53.0, 7.0, 57.0, 101.0, 150.0):
                    if u + .5 < k < u1 - .5:
                        u1 = k
                walls_.append(b.wall(s, sea, (u, vk(u) - 1.0), (u1, vk(u1) - 1.0), 3.1, "Sea wall 600", "Sea wall"))
                u = u1
        s.status(walls_, "existing")
        for u in gates:                                                      # sills between the Rambla and the boardwalk
            top = WEST if u < -100 else EAST
            deck([(u - 1.5, vk(u - 1.5) - 1.4), (u + 1.5, vk(u + 1.5) - 1.4), (u + 1.5, vk(u + 1.5) + 1.2), (u - 1.5, vk(u - 1.5) + 1.2)], top, "Gate", "Pad 300")
        # ------------------------------------------------ the boardwalk: two levels and one ramp
        def walk(a, c, top):
            u = a
            while u < c - .1:
                u1 = min(u + 12.0, c)
                for k in (-53.0, 7.0, 57.0, 101.0, 150.0, -110.0, -180.0):        # joints where the kerb bends
                    if u + .5 < k < u1 - .5:
                        u1 = k
                deck([(u, vk(u) - 6.5), (u1, vk(u1) - 6.5), (u1, vk(u1) - 1.3), (u, vk(u) - 1.3)], top, "Boardwalk")
                u = u1
        walk(b.U0 + 2, -110.0, WEST)
        walk(-90.0, b.SITE_U1, EAST)
        ramp(g, (-110.0, vk(-110) - 3.9), (-90.0, vk(-90) - 3.9), WEST, EAST, 5.1, "Boardwalk ramp", rails=False)
        for a, c in ((-234.0, -203.0), (-176.0, -157.0), (-143.0, -36.5), (-31.5, 2.0)):       # a rail where the rocks are below
            u, pts = a, []
            while u < c:
                pts.append((u, vk(u) - 6.4))
                u += 9.0
            pts.append((c, vk(c) - 6.4))
            for p, q in zip(pts, pts[1:]):
                um = (p[0] + q[0]) / 2
                rail(g, [p, q], WEST if um < -110 else EAST if um > -90 else WEST + (EAST - WEST) * (um + 110) / 20)
        for u in range(-232, 6, 8):                                           # its piles in the rocks
            for d in (-6.2, -1.9):
                top = WEST if u < -100 else EAST
                post(sea, u, vk(u) + d, 2.0 + top - .25)
        for u0, u1 in ((7.0, 34.0),):                                            # timber steps from the boardwalk to the sand
            for k in range(3):
                deck([(u0, vk(u0) - 6.5 - .5 * (k + 1)), (u1, vk(u1) - 6.5 - .5 * (k + 1)), (u1, vk(u1) - 6.5 - .5 * k), (u0, vk(u0) - 6.5 - .5 * k)],
                     EAST - .2 * (k + 1), "Seating steps")
        # ------------------------------------------------ the bridge, on the park's footpath and beside the boardwalk
        u, v1, v0 = BRIDGE
        s.t("elements.rename", elements=[deck(b.strip((u, v1), (u, v0), 3.4), 0.0, "Footbridge", "Bridge deck 600", br)], name="Footbridge")
        rail(br, [(u - 1.6, v1), (u - 1.6, v0 - 3.4)])
        rail(br, [(u + 1.6, v1), (u + 1.6, v0)])
        for v in (28.0, 60.0):                                                   # on the grass between the carriageways
            z = s.ground(*F(u, v))
            made.append(b.wall(s, g, (u - 1.2, v), (u + 1.2, v), 6.4 - z, "Sea wall 600", "Bridge pier", z))
        v = -11.6                                                                # between the Rambla and its wall
        made.append(b.wall(s, g, (u - 1.2, v), (u + 1.2, v), 5.4, "Sea wall 600", "Bridge pier", 1.0))
        top = deck(rect(u - 1.7, v0 - 3.5, u + 4.6, v0), 0.0, "Bridge landing", "Bridge deck 600", br)
        s.t("create.slab_opening", slab=top, points=FR(u - 1.6, v0 - 3.4, u + 1.0, v0 - .4))
        rail(br, [(u - 1.6, v0 - 3.4), (u + 4.5, v0 - 3.4), (u + 4.5, v0 - 2.8)])
        rail(br, [(u + 1.6, v0 - .1), (u + 4.5, v0 - .1), (u + 4.5, v0 - .6)])
        lift = b.box_walls(s, g, u - 1.6, v0 - 3.2, u + .9, v0 - .5, 9.4, "Glass wall 60", "Bridge lift", z=WEST)
        made += lift
        door(g, u - .35, v0 - .5, 1.1, 2.1, near=.3)
        door(br, u + .9, v0 - 1.85, 1.1, 2.1, near=.3, tall=g, sill=7.0 - WEST)
        made.append(b.slab(s, br, rect(u - 1.8, v0 - 3.4, u + 1.1, v0 - .3), "Canopy 200", 3.55, "Lift roof"))
        # the stair: three flights with landings, 6.05 m down to the boardwalk
        z, x, vc = 7.0, u + 4.6, v0 - 1.75
        for k in range(3):
            low = z - 6.05 / 3
            st = s.t("create.stair", level=g, start=F(x + 3.3, vc), end=F(x, vc), width=2.2, height=round(6.05 / 3, 4), riser=.17, tread=.3, cut_slab=False)["guids"]
            s.t("elements.move", elements=st, dz=round(low, 3))
            made += st
            for d in (-1.05, 1.05):                                               # a rail for each half flight
                RAIL.run((x, vc + d, z), (x + 3.3, vc + d, low))
            x += 3.3
            if k < 2:
                deck(rect(x, vc - 1.2, x + 1.5, vc + 1.2), low, "Stair landing", "Floor 250")
                for d in (-1.05, 1.05):
                    rail(g, [(x, vc + d), (x + 1.5, vc + d)], low)
                for d in (-1.0, 1.0):
                    post(g, x + .75, vc + d, low - .25 + 1.2, -1.2)
                x += 1.5
            z = low
        deck([(u - 3.0, v0 - 3.6), (x + 2.5, v0 - 3.6), (x + 2.5, vk(x + 2.5) - 6.5), (u - 3.0, vk(u - 3) - 6.5)], WEST, "Bridge square")
        rail(g, [(u - 2.9, vk(u - 3) - 6.5), (u - 2.9, v0 - 3.5), (x + 2.4, v0 - 3.5), (x + 2.4, vk(x + 2.5) - 6.5)], WEST)
        for uu in (u - 2.6, u + 6, u + 14, x + 2):
            post(sea, uu, v0 - 3.3, 2.7)
        # ------------------------------------------------ the wetland walk: a loop from the boardwalk and back, no steps
        W = [(-150.0, vk(-150) - 6.5), (-160.0, -40.0), (-176.0, -62.0), (-204.0, -74.0), (-222.0, -62.0), (-214.0, -44.0), (-214.0, vk(-214) - 6.5)]
        Z = [WEST, .10, -.9, -.9, -.45, .15, WEST]
        for p, q, za, zb in zip(W, W[1:], Z, Z[1:]):
            L = math.dist(p, q)
            d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
            p1 = p if p == W[0] else (p[0] + d[0] * 1.6, p[1] + d[1] * 1.6)
            q1 = q if q == W[-1] else (q[0] - d[0] * 1.6, q[1] - d[1] * 1.6)
            if abs(za - zb) > .01:
                ramp(g, p1, q1, za, zb, 2.4, "Wetland walk")
            else:
                deck(b.strip(p1, q1, 2.4), za, "Wetland walk")
                e = b.strip(p1, q1, 2.3)
                rail(g, [e[0], e[1]], za)
                rail(g, [e[3], e[2]], za)
            for k in range(1, int(L // 5)):
                post(sea, p[0] + (q[0] - p[0]) * k * 5 / L, p[1] + (q[1] - p[1]) * k * 5 / L, 2.0 + za + (zb - za) * k * 5 / L - .25)
        for p, z in zip(W[1:-1], Z[1:-1]):                                      # an octagonal place to stop at each corner
            deck([(p[0] + 1.75 * math.cos(math.radians(22.5 + 45 * k)), p[1] + 1.75 * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)], z, "Wetland walk")
        # ------------------------------------------------ the sorting hut, beside the boardwalk
        u0, v0, u1, v1 = -146.0, -28.6, -134.0, -20.6
        edge = lambda u: vk(u) - 6.5
        deck([(u0 - .6, v0 - .6), (u1 + .6, v0 - .6), (u1 + .6, edge(u1 + .6)), (u0 - .6, edge(u0 - .6))], WEST, "Sorting hut floor", "Floor 250")
        made += b.box_walls(s, g, u0, v0, u1, v1, 3.2, "Timber wall 200", "Sorting hut", z=WEST)
        made.append(b.slab(s, g, rect(u0 - 1, v0 - 1, u1 + 1, v1 + 1.4), "Roof 250", WEST + 3.45, "Sorting hut roof"))
        for uu in (u0, -140.0, u1):
            for vv in (v0, v1):
                post(sea, uu, vv, 2.0 + WEST - .25)
        made.append(R.door(s, g, F(-142.5, v1), 3.0, 2.6, sill=0.0, hole=True))
        door(g, -136.5, v1, 1.0)
        for uu in (-143.5, -140.0, -136.5):
            q = R.door(s, g, F(uu, v0), 2.6, 1.2, sill=1.3, hole=True)
            made.append(q)
        # ------------------------------------------------ the pier, level with the boardwalk
        a, e = PIER
        deck(b.strip(a, e, 4.0), EAST, "Pier")
        q = b.strip(a, (e[0] - 4.5 * CERRO[0], e[1] - 4.5 * CERRO[1]), 3.9)
        rail(g, [q[0], q[1]], EAST)
        rail(g, [q[3], q[2]], EAST)
        head = b.strip((e[0] - 9 * CERRO[1], e[1] + 9 * CERRO[0]), (e[0] + 9 * CERRO[1], e[1] - 9 * CERRO[0]), 9.0)
        deck(head, EAST, "Pier head")
        L = math.dist(a, e)
        at = lambda t, o: (a[0] + CERRO[0] * t - CERRO[1] * o, a[1] + CERRO[1] * t + CERRO[0] * o)
        E1 = L - 4.45
        rail(g, [at(E1, 1.95), at(E1, 8.9), at(L + 4.4, 8.9), at(L + 4.4, -8.9), at(E1, -8.9), at(E1, -1.95)], EAST)
        for k in range(int(L // 6) + 1):
            for o in (-1.7, 1.7):
                post(sea, *at(k * 6 + 2, o), 2.0 + EAST - .25)
        for t in (L - 3.6, L + 3.6):
            for o in (-8, -4, 4, 8):
                post(sea, *at(t, o), 2.0 + EAST - .25)
        for t in (L - 2.2, L + 2.2):
            for o in (-6, -2, 2, 6):
                slim(g, *at(t, o), 3.0, EAST)
        for k in range(24):                                                    # a slatted roof over the head
            o = -6.6 + 13.2 * k / 23
            made.append(b.slab(s, g, b.strip(at(L - 2.9, o), at(L + 2.9, o), .2), "Shade slat 50", EAST + 3.15, "Pier canopy"))
        for t in (L - 2.2, L + 2.2):
            made.append(b.slab(s, g, b.strip(at(t, -6.8), at(t, 6.8), .16), "Canopy 200", EAST + 3.1, "Pier canopy"))
        # ------------------------------------------------ the way to the bath: a beach path and one long ramp, 1 in 17
        made.append(b.slab(s, g, LAWN, "Lawn 200", 0.55, "Event lawn"))
        deck([(39.0, edge(39)), (43.0, edge(43)), (43.0, LINK + 1.5), (39.0, LINK + 1.5)], .62, "Beach path")
        deck([(39.0, LINK - 1.5), (142.0, LINK - 1.5), (142.0, LINK + 1.5), (39.0, LINK + 1.5)], .62, "Beach path")
        deck([(139.0, LINK + 1.5), (142.0, LINK + 1.5), (142.0, edge(142)), (139.0, edge(139))], .62, "Beach path")
        ramp(g, (LANDING[0], LINK - 1.5), LANDING, .62, b.LEVELS[1][1], 3.0, "Bath ramp")
        n = 6
        for k in range(1, n):
            z = .62 + (b.LEVELS[1][1] - .62) * k / n
            v = LINK - 1.5 + (LANDING[1] - LINK + 1.5) * k / n
            for d in (-1.2, 1.2):
                post(g, LANDING[0] + d, v, z + 2.6, -2.7)
        w1 = b.WALKWAY[1]
        deck(b.strip(LANDING, w1, 3.0), 0.0, "Floating walkway", "Pontoon 500", fl)
        q = b.strip(LANDING, w1, 2.9)
        rail(fl, [q[0], q[1]])
        rail(fl, [q[3], q[2]])
        # ------------------------------------------------ the harbour bath: mooring piles, a cabin with toilets
        u0, v0, u1, v1 = b.POOL_DECK
        rail(fl, [(103.5, v1 - .1), (u0 + .1, v1 - .1), (u0 + .1, v0 + .1), (u1 - .1, v0 + .1), (u1 - .1, v1 - .1), (106.5, v1 - .1)])
        for uu, vv in ((u0 - .4, v0 + 6), (u0 - .4, v1 - 6), (u1 + .4, v0 + 6), (u1 + .4, v1 - 6), (92, v0 - .4), (122, v0 - .4), (82, v1 + .4), (128, v1 + .4)):
            post(sea, uu, vv, 4.6, -1.0)                                         # it rides up and down on these with the bay
        cab = (136.6, v0 + 1.2, 143.0, v0 + 17.2)
        made += b.box_walls(s, fl, *cab, 2.8, "Timber wall 200", "Bath cabin")
        for vv in (cab[1] + 4.4, cab[1] + 8.4, cab[1] + 12.4):
            made.append(b.wall(s, fl, (cab[0], vv), (cab[2], vv), 2.8, "Partition 120"))
        made.append(b.slab(s, fl, rect(cab[0] - 1.6, cab[1] - .6, cab[2] + .6, cab[3] + .6), "Canopy 200", 3.0, "Bath cabin roof"))
        for vv in (cab[1] + 2.2, cab[1] + 6.4, cab[1] + 10.4, cab[1] + 14.2):
            door(fl, cab[0], vv, 1.0)
        s.opening("window", *R.wall_at(s, fl, F((cab[0] + cab[2]) / 2, cab[3])), 3.6, 1.4, sill=1.0)
        for su in (109.0, 140.0):
            made.append(b.slab(s, fl, rect(su - 3.5, -70, su + 3.5, -62), "Canvas 30", 3.2, "Shade sail"))
            for cu, cv in ((su - 3.3, -69.8), (su + 3.3, -69.8), (su - 3.3, -62.2), (su + 3.3, -62.2)):
                slim(fl, cu, cv, 3.2, 0.0, "Steel post 120", .12)
        kid = b.POOLS[1]
        for k in range(3):                                                      # broad steps into the children's pool
            made.append(b.slab(s, fl, rect(kid[0] + .1, kid[3] - .1 - .5 * (k + 1), kid[0] + 5.1, kid[3] - .1 - .5 * k), "Pool floor 300", -.4 - .2 * k, "Pool steps"))
        # ------------------------------------------------ the bath house: staff, a passage, changing block, a passage, kiosks
        u0, v0, u1, v1 = HOUSE
        z, H = EAST, 3.2
        deck(rect(u0, v0 - 10.0, u1, v0), z, "Bath house terrace")
        deck([(u0, v1), (u1, v1), (u1, edge(u1) + .02), (150.0, edge(150) + .02), (u0, edge(u0) + .02)], z, "Bath house apron")
        deck(rect(u0, v0, u1, v1), z, "Bath house floor", "Floor 250")
        X = dict(staff=(146.0, 156.0), changing=(160.0, 188.0), kiosks=(192.0, 210.0))

        def wall(p, q, type="Timber wall 200", h=H, name="Bath house"):
            made.append(b.wall(s, g, p, q, h, type, name, z))
            return made[-1]
        for a0, a1 in X.values():
            for p, q in zip(rect(a0, v0, a1, v1), rect(a0, v0, a1, v1)[1:] + rect(a0, v0, a1, v1)[:1]):
                wall(p, q)
        wall((146.0, 41.3), (156.0, 41.3), "Partition 120")                      # lifeguards | first aid and staff
        wall((151.6, 41.3), (151.6, 48.3), "Partition 120")
        for a0 in (172.0, 176.0):                                                 # women | families | men
            wall((a0, v0), (a0, v1), "Partition 120")
        for a0, a1 in ((160.0, 172.0), (176.0, 188.0)):                          # changing by the beach, showers and toilets behind
            wall((a0, 41.7), (a1, 41.7), "Partition 120")
            wall((a0 + 6.0, 41.7), (a0 + 6.0, 48.3), "Partition 120")
        wall((172.0, 41.3), (176.0, 41.3), "Partition 120")                      # two family rooms: one off the beach, one off the boardwalk
        for a0 in (198.0, 204.0):
            wall((a0, v0), (a0, v1), "Partition 120")
        wall((192.0, 43.7), (210.0, 43.7), "Partition 120")                       # kitchens and stores behind the kiosks
        near = dict(near=.35)
        door(g, 151.0, v0, 1.6, 2.4, **near)
        door(g, 148.8, v1, 1.6, 2.2, **near)
        door(g, 153.8, v1, 1.0, **near)
        door(g, 148.8, 41.3, 1.0, **near)
        door(g, 153.8, 41.3, 1.0, **near)
        for a0 in (160.0, 176.0):
            door(g, a0 + 6.0, v0, 1.4, 2.3, **near)                                # from the beach
            door(g, a0 + 3.0, 41.7, 1.2, 2.1, hole=True, **near)
            door(g, a0 + 9.0, 41.7, 1.2, 2.1, hole=True, **near)
            door(g, a0 + (4.6 if a0 == 160 else 7.6), v1, 1.2, 2.1, **near)                  # toilets, also from the boardwalk
        door(g, 174.0, v0, 1.0, **near)
        door(g, 174.0, v1, 1.0, **near)
        for a0 in (192.0, 198.0, 204.0):
            made.append(R.door(s, g, F(a0 + 2.2, v0), 3.0, 1.4, sill=1.05, hole=True, **near))   # the hatch
            door(g, a0 + 4.8, v0, 1.0, 2.2, **near)
            door(g, a0 + 4.8, 43.7, .95, **near)
            door(g, a0 + 1.6, v1, 1.0, **near)
        for a0, a1 in ((160.6, 171.4), (176.6, 187.4)):                          # high windows: light without a view in
            for k in range(4):
                c = a0 + (a1 - a0) * (k + .5) / 4
                for v in (v0, v1):
                    s.opening("window", *R.wall_at(s, g, F(c, v)), 2.0, .55, sill=2.5)
        s.opening("window", *R.wall_at(s, g, F(148.2, v0)), 3.0, 1.5, sill=.9)
        made.append(b.slab(s, g, rect(u0 - 1.2, v0 - 4.6, u1 + .6, v1 + 1.0), "Canopy 200", z + H + .2, "Bath house roof"))
        for k in range(17):                                                         # slender posts under the front of the roof
            slim(g, u0 + k * 4.0, v0 - 4.2, H, z)
        for a0, a1 in ((156.0, 160.0), (188.0, 192.0)):                            # slatted screens beside the two passages
            for k in range(9):
                uu = a0 + .35 + (a1 - a0 - .7) * k / 8
                if not a0 + 1.0 < uu < a1 - 1.0:
                    wall((uu, v1 - 1.0), (uu, v1), "Screen 40", H, "Passage screen")
        for k in range(75):                                                         # a skin of upright boards in front of the changing block
            uu = 160.2 + 27.6 * k / 74
            if not any(abs(uu - c) < 1.0 for c in (166.0, 174.0, 182.0)):
                wall((uu, v0 - .28), (uu, v0 - .1), "Screen 40", H, "Facade board")
        s.surface([d.GlobalId for d in R.on(g, "IfcDoor")], "Timber")
        for at, name in (((151, 37.8), "Lifeguards"), ((148.8, 44.8), "First aid"), ((153.8, 44.8), "Staff room"), ((166, 38.3), "Women's changing room"), ((163, 45.3), "Women's showers"),
                         ((169, 45.3), "Women's toilets"), ((182, 38.3), "Men's changing room"), ((179, 45.3), "Men's showers"), ((185, 45.3), "Men's toilets"), ((174, 36.3), "Family changing room"),
                         ((174, 41.3), "Family changing room"), ((174, 46.3), "Family changing room"), ((195, 38.3), "Kiosk"), ((201, 38.3), "Kiosk"), ((207, 38.3), "Kiosk"),
                         ((195, 46.3), "Kiosk store"), ((201, 46.3), "Kiosk store"), ((207, 46.3), "Kiosk store"), ((-140, -24), "Sorting hut")):
            try:
                s.room(g, F(*at), name)
            except Exception as ex:  # noqa: BLE001
                print("ROOM SKIPPED:", name, str(ex)[:120], flush=True)
        for at, name in (((139.8, cab[1] + 2.2), "Filter plant"), ((139.8, cab[1] + 6.4), "Toilets"), ((139.8, cab[1] + 10.4), "Toilets"), ((139.8, cab[1] + 14.2), "Lifeguards")):
            s.room(fl, F(*at), name)
        # ------------------------------------------------ the stage, at the lawn's east end, looking west
        u0, v0, u1, v1 = STAGE
        deck(rect(u0, v0, u1, v1), 1.45, "Stage", "Stage 900")
        for uu in (u0 + .4, u1 - .4):
            for vv in (v0 + .4, v1 - .4):
                slim(g, uu, vv, 4.6, 1.45, "Steel post 120", .12)
        for vv in (v0 + .4, v1 - .4):
            made.append(b.slab(s, g, rect(u0 - .6, vv - .15, u1 + .6, vv + .15), "Canopy 200", 6.25, "Stage canopy"))
        for k in range(28):
            uu = u0 - .4 + (u1 - u0 + .8) * k / 27
            made.append(b.slab(s, g, rect(uu - .09, v0 - .6, uu + .09, v1 + .6), "Shade slat 50", 6.3, "Stage canopy"))
        ramp(g, (u1 + .75, v1 + 1.0), (u1 + .75, v1 - 9.8), .55, 1.45, 1.4, "Stage ramp", rails=False)
        st = s.t("create.stair", level=g, start=F(u0 - 1.5, (v0 + v1) / 2), end=F(u0, (v0 + v1) / 2), width=3.0, height=.9, cut_slab=False)["guids"]
        s.t("elements.move", elements=st, dz=.55)
        made += st
        # ------------------------------------------------ shade on the sand
        for cu in (14.0, 60.0, 84.0, 126.0, 150.0):
            cv = vs(cu) + (6.4 if cu < 140 else 16.0)
            z = s.ground(*F(cu, cv))
            for pu in (cu - 3.6, cu + 3.6):
                for pv in (cv - 2.6, cv + 2.6):
                    slim(g, pu, pv, 3.4, z - .5)
            for pv in (cv - 2.6, cv + 2.6):
                made.append(b.slab(s, g, rect(cu - 4.3, pv - .08, cu + 4.3, pv + .08), "Shade slat 50", z + 2.95, "Shade frame"))
            for k in range(24):
                x = cu - 4.2 + 8.4 * k / 23
                made.append(b.slab(s, g, rect(x - .07, cv - 3.2, x + .07, cv + 3.2), "Shade slat 50", z + 3.0, "Shade frame"))
        made = [q for q in made if q]
        made.append(RAIL.place(s, g, b.SITE / "context", "Sloped rails"))
        s.status(made, "new")
        life2(s, P)


def life2(s, P):
    """Furniture by use, lamps, benches, planting. No people."""
    g, fl, sea = "Beach", "Float", "Sea"
    for name, use in (("Lifeguards", "office"), ("First aid", "consult"), ("Staff room", "kitchen"), ("Women's changing room", "changing"), ("Men's changing room", "changing"),
                      ("Women's showers", "showers"), ("Men's showers", "showers"), ("Women's toilets", "toilets"), ("Men's toilets", "toilets"),
                      ("Kiosk store", "store"), ("Sorting hut", "workshop")):
        R.furnish(s, g, name, use, z=b.EAST2 if name != "Sorting hut" else WEST)
    for v0, v1 in ((34.4, 41.2), (41.4, 48.2)):
        P(g, [("wc_cubicle", 175.0, v1 - .95, 0), ("shower_cubicle", 173.0, v1 - .75, 0), ("lockers", 172.4, (v0 + v1) / 2, 90), ("flat_bench", 174.4, v0 + 2.6, 90)], EAST)
    for a0 in (192.0, 198.0, 204.0):
        P(g, [("kitchenBar", a0 + 1.0 + .85 * k, 35.3, 180) for k in range(3)] + [("kitchenFridgeLarge", a0 + .6, 43.1, 0), ("kitchenCabinet", a0 + 1.5, 43.2, 0),
              ("kitchenSink", a0 + 2.4, 43.2, 0), ("kitchenStove", a0 + 3.3, 43.2, 0)], EAST)
    for name, use in (("Toilets", "toilets"), ("Lifeguards", "office"), ("Filter plant", "store")):
        R.furnish(s, fl, name, use)
    # the terrace: tables by the kiosks, benches by the changing rooms, showers in the passages
    P(g, [q for u in (194.0, 198.0, 202.0, 206.0) for v in (26.3, 29.1) for q in (("tableRound", u, v, 20), ("chairModernCushion", u - .68, v, 90), ("chairModernCushion", u + .68, v, -90),
          ("chairModernCushion", u, v + .68, 0), ("chairModernCushion", u, v - .68, 180))] + [("timber_bench", u, 32.9, 180) for u in (162.5, 170.0, 178.0, 185.5)]
      + [("planter", u, 25.0, 0) for u in (150.0, 158.0, 166.0, 174.0, 182.0)] + [("bike_rack", u, vk(u) - 2.6, 5) for u in (164.0, 168.0, 177.0, 181.0)], EAST)
    # the boardwalk: a lamp and a bench by turns on the side of the Rambla
    for k, u in enumerate(range(-228, 208, 12)):
        z = WEST if u < -110 else EAST if u > -90 else WEST + (EAST - WEST) * (u + 110) / 20
        t = math.degrees(math.atan2(vk(u + 1) - vk(u - 1), 2))
        if not any(abs(u - x) < 4 for x in (-196, -150, 30, 105, 152, 190)):
            P(g, [("column_lamp", u, vk(u) - 1.9, t) if k % 2 else ("timber_bench", u, vk(u) - 2.1, t)], z)
    a, e = PIER
    turn = math.degrees(math.atan2(CERRO[1], CERRO[0]))
    L = math.dist(a, e)
    at = lambda t, o: (a[0] + CERRO[0] * t - CERRO[1] * o, a[1] + CERRO[1] * t + CERRO[0] * o)
    P(g, [("column_lamp", *at(t, 1.65 if k % 2 else -1.65), turn) for k, t in enumerate(range(12, int(L) - 8, 16))]
      + [("timber_bench", *at(t, -1.3 if k % 2 else 1.3), turn + (0 if k % 2 else 180)) for k, t in enumerate(range(20, int(L) - 8, 16))]
      + [("timber_bench", *at(L + d, o), turn + 90) for d in (0,) for o in (-6.4, -3.8, 3.8, 6.4)], EAST)
    # the bath: loungers in rows, benches by the children's pool
    P(fl, [("sun_lounger", 68.6, v, 90) for v in (-88, -85, -82, -79, -76, -73)] + [("sun_lounger", u, -65.0, 0) for u in range(76, 103, 3)]
      + [("sun_lounger", u, -61.4, 0) for u in range(76, 103, 3)] + [("timber_bench", u, -69.5, 0) for u in (118.0, 124.0, 130.0)]
      + [("timber_bench", 109.0, v, 90) for v in (-68.0, -64.5)])
    # the sand: parasols with two loungers, in small groups; canoes by the ramp
    for u in (8.0, 24.0, 32.0, 46.0, 72.0, 97.0, 114.0, 137.0):
        for d in (0.0, 3.6):
            v = vs(u + d) + rnd.uniform(5.5, 8.0)
            z = s.ground(*F(u + d, v))
            t = rnd.uniform(-20, 20)
            P(g, [("detail_parasol_a" if rnd.random() < .5 else "detail_parasol_b", u + d, v, t), ("sun_lounger", u + d - .8, v - .3, 180 + t), ("sun_lounger", u + d + .8, v - .3, 180 + t)], z)
    P(g, [("canoe", 110.0 + 1.1 * k, 7.0, 80 + 4 * k) for k in range(5)], s.ground(*F(112, 7)) + .02)
    # the lawn: trees along the Rambla side; dune plants between the beach and the path, and on the fill by the depot
    P(g, [(t, u, v, 40 * k) for k, (t, u, v) in enumerate((("pine_2", 54, 29.0), ("ceibo_1", 63, 31.0), ("ash_2", 73, 33.0), ("pine_2", 83, 35.0), ("ceibo_2", 93, 37.0), ("ash_2", 112, 40.0),
                                                           ("ceibo_1", 121, 41.0)))], .55)
    P(g, [("timber_bench", u, vk(u) - 10.6, 13) for u in (58, 68, 78, 88, 98, 116)], .55)
    spots = []
    for u0, v0, u1, v1, n in ((150, 5, 208, 22.5, 110), (46, 7.6, 100, 9.9, 34), (44.6, 16, 47.2, 25, 14), (112, 7.6, 138, 9.9, 16)):
        tries = 0
        while n and tries < 4000:
            u, v, tries = rnd.uniform(u0, u1), rnd.uniform(v0, v1), tries + 1
            if v > vs(u) + 6.5 and all(math.dist((u, v), q) > 1.45 for q in spots):
                spots.append((u, v))
                n -= 1
    for u, v in spots:
        P(g, [(rnd.choice(["reeds", "reeds", "bush_round", "bush_flowers"]), u, v, rnd.uniform(0, 360))], s.ground(*F(u, v)))
    W = LineString([(-150.0, vk(-150) - 6.5), (-160.0, -40.0), (-176.0, -62.0), (-204.0, -74.0), (-222.0, -62.0), (-214.0, -44.0), (-214.0, vk(-214) - 6.5)]).buffer(1.9)
    bed, pts = Polygon(b.REEDS).buffer(-1.0), []
    while len(pts) < 420:                                                       # reeds in clumps, none on the walk
        c = (rnd.uniform(-234, -114), rnd.uniform(-98, -42))
        for _ in range(7):
            p = Point(c[0] + rnd.gauss(0, 1.8), c[1] + rnd.gauss(0, 1.8))
            if bed.contains(p) and not W.contains(p) and all(math.dist((p.x, p.y), q) > .8 for q in pts):
                pts.append((p.x, p.y))
    P(sea, [("reeds", u, v, rnd.uniform(0, 360)) for u, v in pts], .25)


def documents2(s):
    with s.milestone("M6 Drawings and sheets for revision C2", "Every drawing again on the smaller site; revision C2 on every title block."):
        context, cars, terrain, sea, people = b.hidden_sets(s)
        rocks = [e.GlobalId for e in R.model().by_type("IfcProduct") if (e.Name or "") == "Rock armour"]
        rails = [e.GlobalId for e in R.model().by_type("IfcProduct") if (e.Name or "") == "Sloped rails"]
        out = context + cars + terrain
        s.hide_in(["Beach Floor Plan"], out + rocks)      # thousands of facets: the drawing would time out
        s.crop_world("Beach Floor Plan", b._box(-245, -140, b.SITE_U1 + 6, 96), margin=3)
        s.hide_in(["Float Floor Plan"], out + sea)
        s.crop_world("Float Floor Plan", b._box(64, -98, 146, -36), margin=3)      # the walkway goes on to the beach: the beach plan shows it
        sheets = [e.GlobalId for e in R.model().by_type("IfcProduct") if (e.Name or "") in ("Beach sand", "Wet sand strip")]
        s.hide_in(["Bath house plan"], out + sea + rocks + sheets)       # their facets would show
        s.crop_world("Bath house plan", b._box(HOUSE[0] - 4, HOUSE[1] - 12, HOUSE[2] + 4, HOUSE[3] + 7), margin=3)
        for name, (p, q, _d, (z0, z1)) in b.SECTIONS.items():
            s.hide_in([name], out + rocks + rails)
            s.crop_world(name, [F(*p) + [z0], F(*q) + [z1]], margin=4)
        name, p, q, _d = b.DETAIL
        s.hide_in([name], out + rocks)
        s.crop_world(name, [F(*p) + [-4.0], F(*q) + [2.5]], margin=4)
        for sheet in s.t("sheets.list")["sheets"]:
            s.title_block(sheet["number"], client="Spiculo", revision="C2", date="December 2026", issued="Concept design, revision C2")


def sand(s):
    """The sand lay 2 cm above the bath house terrace and the path beside the lawn. It now stops at every deck."""
    from shapely.ops import unary_union
    with s.milestone("The sand stops at the decks", "The terrace of the bath house and the path beside the lawn stand clear of the sand."):
        decks = []
        for e in R.model().by_type("IfcSlab"):
            if R.storey(e) == "Beach" and R.type_name(e) in ("Deck 250", "Floor 250"):
                shape = R.slab_outline(s, e)
                if not shape.is_empty:
                    decks.append(Polygon([b.G(*p) for p in shape.exterior.coords]).buffer(0))
        R.delete(s, [e.GlobalId for e in R.model().by_type("IfcProduct") if (e.Name or "") == "Beach sand"])
        dry = Polygon(b.band(-8.0, b.SITE_U1, lambda u: vs(u) - 1.0, lambda u: vk(u) - 5.5, 4.0)).difference(Polygon(LAWN).buffer(-.4))
        dry = dry.difference(box(145.5, 34.0, 210.5, 60.0)).difference(unary_union(decks))
        R.ground_sheet(s, "Beach", b.SITE / "context", "Beach sand", "Sand", dry, F)
        print("decks", len(decks), "sand m2", round(dry.area), flush=True)


def fit(s):
    with s.milestone("The bath plans fit their sheets", "The harbour bath stays inside the frame, and the bath house plan shows no facets of the sand."):
        s.crop_world("Float Floor Plan", b._box(64, -98, 146, -36), margin=3)
        s.hide_in(["Bath house plan"], [e.GlobalId for e in R.model().by_type("IfcProduct") if (e.Name or "") in ("Beach sand", "Wet sand strip")])
        s.crop_world("Bath house plan", b._box(HOUSE[0] - 4, HOUSE[1] - 12, HOUSE[2] + 4, HOUSE[3] + 7), margin=3)
        s.put("A-102", "Float Floor Plan", (60, 40), 250)
        s.put("A-103", "Bath house plan", (60, 40), 200)


def sitemap(s):
    with s.milestone("The site plan fills its sheet", "The map on A-100 is drawn again for the whole width of the A1 sheet."):
        R.site_plan(s, b)


STAGES = {"facing": lambda s: R.facing(s, "bahia-capurro"), "fit": fit, "sand": sand, "sitemap": sitemap, "review": review, "documents2": documents2}
