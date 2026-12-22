"""Things the renderer makes itself, in Blender: palms, cars, lamps, grass and simple furniture.

Each maker returns a Blender mesh (or a list of (mesh, matrix) parts) in metres, standing on z = 0 and centred on the
origin, so it can take the place of an entourage type (scene.py, PROXIES). All of it is original geometry.
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector


def mesh_from(name, verts, faces, mats=(), index=None, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for m in mats:
        me.materials.append(m)
    if index:
        me.polygons.foreach_set("material_index", index)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(faces))
    me.update()
    return me


class Shape:
    """A small mesh builder: boxes, tubes and lofts with a material per part."""

    def __init__(self):
        self.v, self.f, self.i, self.mats = [], [], [], []

    def mat(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def add(self, verts, faces, m):
        n = len(self.v)
        self.v += [tuple(p) for p in verts]
        self.f += [tuple(n + i for i in f) for f in faces]
        self.i += [self.mat(m)] * len(faces)

    def box(self, x0, y0, z0, x1, y1, z1, m, r=0.0):
        if r <= 0:
            v = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
            self.add(v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m)
            return
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for p in bm.verts:
            p.co = Vector(((x0 + x1) / 2 + p.co.x * (x1 - x0), (y0 + y1) / 2 + p.co.y * (y1 - y0),
                           (z0 + z1) / 2 + p.co.z * (z1 - z0)))
        r = min(r, 0.49 * min(x1 - x0, y1 - y0, z1 - z0))
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=r, segments=3, profile=0.6, affect="EDGES")
        bm.verts.index_update()
        self.add([p.co[:] for p in bm.verts], [[q.index for q in f.verts] for f in bm.faces], m)
        bm.free()

    def tube(self, pts, radii, m, n=10, caps=True):
        rings = []
        for k, p in enumerate(pts):
            p = Vector(p)
            d = (Vector(pts[min(k + 1, len(pts) - 1)]) - Vector(pts[max(k - 1, 0)])).normalized()
            a = d.orthogonal().normalized()
            b = d.cross(a)
            r = radii[k] if isinstance(radii, (list, tuple)) else radii
            rings.append([p + a * r * math.cos(2 * math.pi * j / n) + b * r * math.sin(2 * math.pi * j / n) for j in range(n)])
        v = [q for ring in rings for q in ring]
        f = [(k * n + j, k * n + (j + 1) % n, (k + 1) * n + (j + 1) % n, (k + 1) * n + j)
             for k in range(len(pts) - 1) for j in range(n)]
        if caps:
            f += [tuple(range(n))[::-1], tuple((len(pts) - 1) * n + j for j in range(n))]
        self.add(v, f, m)

    def mesh(self, name, smooth=False):
        return mesh_from(name, self.v, self.f, self.mats, self.i, smooth)


def palm(name, M, height=12.0, frond=3.2, count=62, seed=1, trunk=0.24, stiff=0.5):
    """A palm: a slightly leaning ringed trunk, arching feather fronds and a skirt of dry ones under the crown."""
    rnd = random.Random(seed)
    s = Shape()
    lean = Vector((rnd.uniform(-.25, .25), rnd.uniform(-.25, .25), 0))
    top = height - frond * 0.55
    pts, rad = [], []
    for k in range(34):
        t = k / 33
        pts.append(lean * t * t + Vector((0, 0, top * t)))
        rad.append(trunk * (1.35 - 0.35 * min(1, t * 6)) * (1 + 0.05 * (k % 2)) * (1.0 - 0.12 * t))
    s.tube(pts, rad, M["palm trunk"], 12)
    head = pts[-1]
    for k in range(count + 14):
        dry = k >= count
        a = 2.39996 * k + rnd.uniform(-.1, .1)
        up = (1.25 - 1.75 * (k / count)) if not dry else rnd.uniform(-1.25, -.9)
        L = frond * rnd.uniform(.88, 1.08) * (0.62 if dry else 1)
        d = Vector((math.cos(a) * math.cos(up), math.sin(a) * math.cos(up), math.sin(up)))
        side = Vector((-math.sin(a), math.cos(a), 0))
        droop = (1.0 - stiff) * L * 0.75
        spine = [head + d * L * t - Vector((0, 0, droop * t * t * 1.4)) for t in [j / 9 for j in range(10)]]
        s.tube(spine, [0.028 * (1 - .8 * j / 9) for j in range(10)], M["palm dry" if dry else "palm stem"], 3, False)
        v, f = [], []
        for j in range(44):
            t = 0.10 + 0.90 * j / 43
            q = t * 9
            i = min(int(q), 8)
            p = spine[i].lerp(spine[i + 1], q - i)
            ax = (spine[i + 1] - spine[i]).normalized()
            nrm = side.cross(ax).normalized()
            w = 0.46 * math.sin(math.pi * min(1, .12 + t * .86)) ** .7 * (frond / 3.2)
            for sg in (-1, 1):
                tip = p + side * sg * w + ax * w * .75 + nrm * w * (-.28 if dry else rnd.uniform(-.05, .3)) - Vector((0, 0, w * .25))
                b = ax * 0.021
                n = len(v)
                v += [p - b, p + b, tip]
                f.append((n, n + 1, n + 2))
        s.add(v, f, M["palm dry" if dry else "palm leaf"])
    return s.mesh(name, smooth=False)


def car(name, M, paint, kind="hatch"):
    """A plain modern car, about 4.2 x 1.78 x 1.48 m, the front towards +y; kinds: hatch, sedan, suv, van."""
    L, W, H = {"hatch": (4.0, 1.75, 1.48), "sedan": (4.5, 1.78, 1.45), "suv": (4.45, 1.85, 1.68), "van": (5.0, 1.95, 1.95)}[kind]
    roof = {"hatch": (.17, .30, .66, .97), "sedan": (.17, .33, .64, .86), "suv": (.15, .27, .74, .97), "van": (.08, .20, .93, .99)}[kind]
    s = Shape()
    belt = H * (.62 if kind != "van" else .55)
    n = 26

    def low(t):                                       # the bonnet, the belt line and the tail
        front = belt * (.80 + .20 * min(1, t / roof[0]))
        nose = 1 - max(0, (.05 - t) / .05) ** 2 * .35
        tail = 1 - max(0, (t - .95) / .05) ** 2 * .22
        return front * nose * tail

    def width(t):
        return W / 2 * (1 - .16 * max(0, (.16 - t) / .16) ** 2 - .10 * max(0, (t - .86) / .14) ** 2)

    ring = []
    for k in range(n + 1):
        t = k / n
        y, w, top, base = L / 2 - L * t, width(t), low(t), .22
        ring.append([(-w * .94, y, base), (-w, y, base + .16), (-w * 1.0, y, top * .72), (-w * .93, y, top),
                     (0, y, top + .035), (w * .93, y, top), (w, y, top * .72), (w, y, base + .16), (w * .94, y, base)])
    m = len(ring[0])
    v = [p for r in ring for p in r]
    f = [(k * m + j, k * m + j + 1, (k + 1) * m + j + 1, (k + 1) * m + j) for k in range(n) for j in range(m - 1)]
    f += [(k * m, (k + 1) * m, (k + 1) * m + m - 1, k * m + m - 1) for k in range(n)]
    f += [tuple(range(m)), tuple(n * m + j for j in range(m))[::-1]]
    s.add(v, f, paint)
    a, b, c, d = roof
    st = [(a, 0.0), (a + (b - a) * .5, .55), (b, .95), ((b + c) / 2, 1.0), (c, .97), (c + (d - c) * .55, .6), (d, 0.0)]
    g = []
    for t, h in st:
        w = width(t)
        z = low(t) + (H - low(t)) * h
        g.append([(-w * .92, L / 2 - L * t, low(t) - .01), (-w * (.92 - .17 * h), L / 2 - L * t, z - .05 * h),
                  (-w * (.92 - .30 * h), L / 2 - L * t, z), (w * (.92 - .30 * h), L / 2 - L * t, z),
                  (w * (.92 - .17 * h), L / 2 - L * t, z - .05 * h), (w * .92, L / 2 - L * t, low(t) - .01)])
    for k in range(len(g) - 1):
        for j in range(5):
            quad = [g[k][j], g[k][j + 1], g[k + 1][j + 1], g[k + 1][j]]
            solid = j in (1, 3) or (j == 2 and 2 <= k <= 3)
            s.add(quad, [(0, 1, 2, 3)], paint if solid else M["car glass"])
    for y in (L * .31, -L * .29):
        for sg in (-1, 1):
            x = sg * (W / 2 - .11)
            s.tube([(x - .11, y, .32), (x + .11, y, .32)], .32, M["tyre"], 22)
            s.tube([(x + sg * .105, y, .32), (x + sg * .118, y, .32)], .205, M["rim"], 16)
    for sg in (-1, 1):
        s.box(sg * W * .33 - .17, L / 2 - .075, belt * .60, sg * W * .33 + .17, L / 2 - .02, belt * .73, M["headlight"], .015)
        s.box(sg * W * .36 - .13, -L / 2 + .01, belt * .68, sg * W * .36 + .13, -L / 2 + .06, belt * .84, M["tail light"], .015)
    s.box(-W * .30, L / 2 - .05, .30, W * .30, L / 2 + .005, .48, M["tyre"], .01)
    return s.mesh(name, smooth=False)


def lamp(name, M, height=4.6):
    """A plain column lamp: a tapered steel column on a small base and a flat round head that lights the ground only."""
    s = Shape()
    s.tube([(0, 0, 0), (0, 0, .05)], .15, M["lamp metal"], 24)
    s.tube([(0, 0, .04), (0, 0, 1.0), (0, 0, height - .1)], [.06, .055, .036], M["lamp metal"], 20)
    s.tube([(0, 0, height - .12), (0, 0, height - .06), (0, 0, height)], [.05, .27, .28], M["lamp metal"], 40)
    s.tube([(0, 0, height - .126), (0, 0, height - .075)], [.20, .21], M["lamp light"], 32)
    return s.mesh(name)


def bench(name, M, L=1.8):
    """A timber bench with a back, on cast legs, the seat towards +y."""
    s = Shape()
    for k in range(5):
        s.box(-L / 2, -.18 + k * .092, .425, L / 2, -.10 + k * .092, .46, M["bench wood"], .008)
    for k in range(4):
        z = .54 + k * .095
        s.box(-L / 2, -.235 - k * .022, z, L / 2, -.20 - k * .022, z + .078, M["bench wood"], .008)
    for x in (-L / 2 + .16, L / 2 - .16):
        s.box(x - .025, -.20, 0, x + .025, -.15, .43, M["lamp metal"], .006)
        s.box(x - .025, .20, 0, x + .025, .25, .43, M["lamp metal"], .006)
        s.box(x - .025, -.20, .385, x + .025, .25, .425, M["lamp metal"], .006)
        s.add([(x - .02, -.20, .42), (x + .02, -.20, .42), (x + .02, -.315, .93), (x - .02, -.315, .93),
               (x - .02, -.16, .42), (x + .02, -.16, .42), (x + .02, -.285, .93), (x - .02, -.285, .93)],
              [(0, 1, 2, 3), (7, 6, 5, 4), (0, 3, 7, 4), (1, 5, 6, 2)], M["lamp metal"])
    return s.mesh(name)


def chair(name, M, seat="chair wood", arms=False, h=.80):
    """A light stacking chair, the seat towards +y (the back at -y)."""
    s = Shape()
    w, d = .22, .21
    for x in (-w, w):
        s.tube([(x * 1.05, d * 1.08, 0), (x * .92, d * .9, .44)], .0115, M["chair metal"], 8)
        s.tube([(x * 1.05, -d * 1.25, 0), (x * .92, -d * .95, .44), (x * .90, -d * 1.22, h)], .0115, M["chair metal"], 8)
        if arms:
            s.tube([(x * 1.08, d * .7, .44), (x * 1.2, d * .7, .65), (x * 1.2, -d * 1.05, .66)], .0115, M["chair metal"], 8)
    s.box(-w * .98, -d, .435, w * .98, d, .46, M[seat], .012)
    v, f = [], []
    for i in range(9):
        a = -.55 + 1.1 * i / 8
        for z in (h - .26, h):
            t = (z - .44) / (h - .44)
            y = -d * (.95 + .27 * t) - .035 * math.cos(a * 1.6) + .02
            v += [(w * .98 * math.sin(a) / math.sin(.55), y, z), (w * .98 * math.sin(a) / math.sin(.55), y - .014, z)]
    for i in range(8):
        k = i * 4
        f += [(k, k + 2, k + 6, k + 4), (k + 1, k + 5, k + 7, k + 3), (k + 2, k + 3, k + 7, k + 6), (k, k + 4, k + 5, k + 1)]
    f += [(0, 1, 3, 2), (32, 34, 35, 33)]
    s.add(v, f, M[seat])
    return s.mesh(name)


def stool(name, M, h=.64):
    s = Shape()
    s.tube([(0, 0, h - .035), (0, 0, h)], [.165, .17], M["chair wood"], 28)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        c, d = math.cos(a), math.sin(a)
        s.tube([(.20 * c, .20 * d, 0), (.12 * c, .12 * d, h - .03)], .011, M["chair metal"], 8)
    s.tube([(.17 * math.cos(2 * math.pi * k / 24), .17 * math.sin(2 * math.pi * k / 24), .22) for k in range(25)], .007, M["chair metal"], 6)
    return s.mesh(name)


def table(name, M, w, d, h=.74, round_=False, top="table top"):
    s = Shape()
    if round_:
        s.tube([(0, 0, h - .028), (0, 0, h)], w / 2, M[top], 48)
        s.tube([(0, 0, .02), (0, 0, h - .02)], .028, M["chair metal"], 16)
        s.tube([(0, 0, 0), (0, 0, .018)], w * .28, M["chair metal"], 32)
    else:
        s.box(-w / 2, -d / 2, h - .032, w / 2, d / 2, h, M[top], .006)
        for x in (-w / 2 + .07, w / 2 - .07):
            for y in (-d / 2 + .07, d / 2 - .07):
                s.box(x - .02, y - .02, 0, x + .02, y + .02, h - .03, M["chair metal"], .003)
            s.box(x - .015, -d / 2 + .07, h - .075, x + .015, d / 2 - .07, h - .032, M["chair metal"])
    return s.mesh(name)


def sofa(name, M, w=2.1, d=.88, cloth="sofa cloth"):
    """A sofa (or an armchair when it is narrow), the seat towards +y."""
    s = Shape()
    arm = .14 if w > 1.2 else .10
    s.box(-w / 2, -d / 2, .11, w / 2, d / 2, .30, M[cloth], .03)
    s.box(-w / 2, -d / 2, .11, w / 2, -d / 2 + .20, .76, M[cloth], .05)
    for x in (-w / 2, w / 2 - arm):
        s.box(x, -d / 2, .11, x + arm, d / 2, .56, M[cloth], .04)
    n = 1 if w < 1.2 else (2 if w < 2.3 else 3)
    seat = (w - 2 * arm) / n
    for k in range(n):
        x = -w / 2 + arm + k * seat
        s.box(x + .006, -d / 2 + .19, .29, x + seat - .006, d / 2 + .01, .44, M[cloth], .045)
        s.box(x + .012, -d / 2 + .15, .42, x + seat - .012, -d / 2 + .33, .80, M[cloth], .06)
    for x in (-w / 2 + .08, w / 2 - .08):
        for y in (-d / 2 + .08, d / 2 - .08):
            s.tube([(x, y, 0), (x, y, .12)], .016, M["chair metal"], 10)
    return s.mesh(name, smooth=False)


def bed(name, M, w=1.6, L=2.05):
    """A bed with a headboard at +y, a mattress, a folded cover and pillows."""
    s = Shape()
    s.box(-w / 2, -L / 2, .12, w / 2, L / 2, .30, M["bed wood"], .01)
    s.box(-w / 2 - .02, L / 2 - .05, .10, w / 2 + .02, L / 2, .98, M["bed wood"], .01)
    s.box(-w / 2 + .02, -L / 2 + .02, .30, w / 2 - .02, L / 2 - .06, .50, M["linen"], .06)
    s.box(-w / 2 - .02, -L / 2, .36, w / 2 + .02, L / 2 - .62, .555, M["linen"], .07)
    s.box(-w / 2 - .025, -L / 2 - .01, .37, w / 2 + .025, -L / 2 + .62, .575, M["throw"], .06)
    n = 2 if w > 1.3 else 1
    for k in range(n):
        x = -w / 2 + (k + .5) * w / n
        s.box(x - .33, L / 2 - .52, .49, x + .33, L / 2 - .10, .64, M["linen"], .07)
    for x in (-w / 2 + .08, w / 2 - .08):
        for y in (-L / 2 + .08, L / 2 - .08):
            s.box(x - .025, y - .025, 0, x + .025, y + .025, .13, M["bed wood"])
    return s.mesh(name)


def shelf(name, M, w=.9, d=.32, h=2.0, books=True, seed=3):
    """A bookcase, the open side towards +y, with books of plain colours."""
    rnd = random.Random(seed)
    s = Shape()
    for x in (-w / 2, w / 2 - .022):
        s.box(x, -d / 2, 0, x + .022, d / 2, h, M["bed wood"])
    s.box(-w / 2, -d / 2, 0, w / 2, -d / 2 + .01, h, M["bed wood"])
    n = max(3, round(h / .38))
    for k in range(n + 1):
        z = .06 + (h - .085) * k / n
        s.box(-w / 2, -d / 2, z, w / 2, d / 2, z + .022, M["bed wood"])
        if k < n and books:
            x = -w / 2 + .03
            while x < w / 2 - .07:
                if rnd.random() < .07:
                    x += rnd.uniform(.05, .16)
                    continue
                t, hh = rnd.uniform(.015, .042), min((h - .085) / n - .05, rnd.uniform(.19, .30))
                s.box(x, -d / 2 + .02, z + .022, x + t, d / 2 - rnd.uniform(.05, .10), z + .022 + hh, M[f"book {rnd.randrange(6)}"])
                x += t + .001
    return s.mesh(name)


def desk(name, M, w=1.4, d=.7):
    me = table(name, M, w, d, .74, top="table top")
    return me


def cabinet(name, M, w, d, h, doors=2, top="counter"):
    """A base or tall unit, the doors towards +y."""
    s = Shape()
    s.box(-w / 2, -d / 2, .08, w / 2, d / 2 - .02, h - .03, M["cabinet"])
    s.box(-w / 2 + .02, -d / 2, 0, w / 2 - .02, d / 2 - .07, .08, M["chair metal"])
    s.box(-w / 2, -d / 2, h - .03, w / 2, d / 2, h, M[top], .004)
    for k in range(doors):
        x0, x1 = -w / 2 + k * w / doors + .003, -w / 2 + (k + 1) * w / doors - .003
        s.box(x0, d / 2 - .02, .085, x1, d / 2 - .001, h - .036, M["cabinet"], .003)
    return s.mesh(name)


def parasol(name, M, r=1.35, h=2.55):
    s = Shape()
    s.tube([(0, 0, 0), (0, 0, .06)], .27, M["lamp metal"], 28)
    s.tube([(0, 0, .05), (0, 0, h + .05)], .021, M["bench wood"], 12)
    n = 8
    rim = [(r * math.cos(2 * math.pi * k / n + .39), r * math.sin(2 * math.pi * k / n + .39), h - .36) for k in range(n)]
    v = [(0, 0, h)] + rim + [(x, y, z - .16) for x, y, z in rim]
    f = [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)] + [(1 + k, 1 + n + k, 1 + n + (k + 1) % n, 1 + (k + 1) % n) for k in range(n)]
    s.add(v, f, M["canvas"])
    for k in range(n):
        s.tube([(0, 0, h - .03), tuple(c * .985 for c in rim[k][:2]) + (rim[k][2] - .01,)], .007, M["bench wood"], 5)
    return s.mesh(name)


def grass_clump(name, M, seed=1, blades=34, h=.07, r=.07, w=.0024):
    rnd = random.Random(seed)
    v, f = [], []
    for _ in range(blades):
        a, d = rnd.uniform(0, 6.283), r * math.sqrt(rnd.random())
        x, y = d * math.cos(a), d * math.sin(a)
        b = rnd.uniform(0, 6.283)
        hh = h * rnd.uniform(.55, 1.25)
        dx, dy = math.cos(b), math.sin(b)
        bend = hh * rnd.uniform(.2, .75)
        n = len(v)
        v += [(x - dy * w, y + dx * w, 0), (x + dy * w, y - dx * w, 0),
              (x + dx * bend * .4 + dy * w * .8, y + dy * bend * .4 - dx * w * .8, hh * .62),
              (x + dx * bend * .4 - dy * w * .8, y + dy * bend * .4 + dx * w * .8, hh * .62), (x + dx * bend, y + dy * bend, hh)]
        f += [(n, n + 1, n + 2, n + 3), (n + 3, n + 2, n + 4)]
    return mesh_from(name, v, f, [M["grass blade"]])


def reeds(name, M, seed=1, h=1.6, r=1.1):
    rnd = random.Random(seed)
    s = Shape()
    for _ in range(190):
        a, d = rnd.uniform(0, 6.283), r * math.sqrt(rnd.random())
        x, y, hh = d * math.cos(a), d * math.sin(a), h * rnd.uniform(.6, 1.08)
        dx, dy = rnd.uniform(-.2, .2), rnd.uniform(-.2, .2)
        w = .006
        s.add([(x - w, y, 0), (x + w, y, 0), (x + dx * .4 + w, y + dy * .4, hh * .6), (x + dx * .4 - w, y + dy * .4, hh * .6),
               (x + dx, y + dy, hh)], [(0, 1, 2, 3), (3, 2, 4)], M["reed"])
    return s.mesh(name)


__all__ = [k for k in dir() if not k.startswith("_")] + ["Matrix"]
