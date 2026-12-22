"""Our own entourage: plain, correctly sized objects for the POC projects (decision P36).

    pixi run python -I tools/entourage/own.py standards/entourage

Writes own.ifc beside the downloaded libraries and adds its types to catalogue.json. The street lamps, trains and some
furniture of the downloaded models were out of scale or did not suit Montevideo, so these replace them. Every object
stands on z = 0, centred, with its back to +y (the rule of the whole library).
"""
from __future__ import annotations

import json
import math
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build_library as BL  # noqa: E402

STEEL, DARK, WOOD, PALE, CLOTH, WHITE = "#3a3d3d", "#232526", "#a9793f", "#d8d2c6", "#5b6f6b", "#ecebe6"
GLOW, GLASS, RED, CANVAS, RUBBER, BLUE = "#ffe3b8", "#2f3a40", "#9c3b2c", "#e6dcc6", "#2b2b2c", "#31506b"


class Shape:
    def __init__(self):
        self.parts = {}

    def add(self, colour, v, f):
        vs, fs = self.parts.setdefault(colour, ([], []))
        n = len(vs)
        vs += [tuple(p) for p in v]
        fs += [tuple(i + n for i in t) for t in f]

    def box(self, c, x0, y0, z0, x1, y1, z1, tilt=0.0):
        """A box; `tilt` moves its top along y (a leaning back)."""
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0 + tilt, z1), (x1, y0 + tilt, z1), (x1, y1 + tilt, z1), (x0, y1 + tilt, z1)]
        f = []
        for a, b, d, e in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            f += [(a, b, d), (a, d, e)]
        self.add(c, v, f)

    def tube(self, c, a, b, r0, r1=None, n=16):
        r1 = r0 if r1 is None else r1
        a, b = np.array(a, float), np.array(b, float)
        d = (b - a) / np.linalg.norm(b - a)
        x = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0))
        x /= np.linalg.norm(x)
        y = np.cross(d, x)
        ring = [x * math.cos(2 * math.pi * k / n) + y * math.sin(2 * math.pi * k / n) for k in range(n)]
        v = [a + q * r0 for q in ring] + [b + q * r1 for q in ring] + [a, b]
        f = []
        for k in range(n):
            j = (k + 1) % n
            f += [(k, j, n + j), (k, n + j, n + k), (2 * n, j, k), (2 * n + 1, n + k, n + j)]
        self.add(c, v, f)

    def out(self):
        return [(BL._hex(c), np.array(v, float), np.array(f, int)) for c, (v, f) in self.parts.items()]


def column_lamp():
    s = Shape()
    s.tube(STEEL, (0, 0, 0), (0, 0, .05), .15, n=24)
    s.tube(STEEL, (0, 0, .05), (0, 0, 4.5), .06, .036)
    s.tube(STEEL, (0, 0, 4.48), (0, 0, 4.6), .20, .28, 28)
    s.tube(GLOW, (0, 0, 4.465), (0, 0, 4.48), .19, n=24)
    return s


def timber_bench():
    s = Shape()
    for k in range(5):
        s.box(WOOD, -.9, -.27 + k * .092, .425, .9, -.19 + k * .092, .46)
    for k in range(4):
        s.box(WOOD, -.9, .20 + k * .022, .54 + k * .095, .9, .235 + k * .022, .618 + k * .095)
    for x in (-.74, .74):
        s.box(DARK, x - .025, -.25, 0, x + .025, -.20, .43)
        s.box(DARK, x - .025, .15, 0, x + .025, .20, .43)
        s.box(DARK, x - .025, -.25, .385, x + .025, .20, .425)
        s.box(DARK, x - .02, .16, .42, x + .02, .20, .93, tilt=.115)
    return s


def flat_bench():
    s = Shape()
    for k in range(4):
        s.box(WOOD, -.9, -.19 + k * .097, .42, .9, -.105 + k * .097, .455)
    for x in (-.7, .7):
        s.box(DARK, x - .025, -.18, 0, x + .025, -.14, .42)
        s.box(DARK, x - .025, .14, 0, x + .025, .18, .42)
        s.box(DARK, x - .025, -.18, .38, x + .025, .18, .42)
    return s


def lockers():
    s = Shape()
    s.box(DARK, -.9, -.24, 0, .9, .25, .1)
    s.box(PALE, -.9, -.23, .1, .9, .25, 1.9)
    for i in range(6):
        for z0, z1 in ((.11, .995), (1.005, 1.89)):
            x = -.9 + .3 * i
            s.box(BLUE, x + .006, -.25, z0, x + .294, -.23, z1)
            s.box(DARK, x + .24, -.262, (z0 + z1) / 2 - .05, x + .255, -.25, (z0 + z1) / 2 + .05)
    return s


def treadmill():
    s = Shape()
    s.box(DARK, -.42, -.95, .06, .42, .95, .20)
    s.box(RUBBER, -.26, -.93, .20, .26, .72, .215)
    for x in (-.38, .38):
        s.box(STEEL, x - .03, .62, .2, x + .03, .72, 1.25, tilt=.06)
        s.box(STEEL, x - .025, .15, .92, x + .025, .75, .97)
    s.box(DARK, -.40, .64, 1.2, .40, .78, 1.5, tilt=.08)
    return s


def spin_bike():
    s = Shape()
    s.box(DARK, -.27, -.55, 0, .27, -.47, .07)
    s.box(DARK, -.27, .47, 0, .27, .55, .07)
    s.box(STEEL, -.04, -.5, .04, .04, .5, .12)
    s.tube(DARK, (-.03, .32, .33), (.03, .32, .33), .24, n=24)
    s.box(STEEL, -.03, -.3, .1, .03, -.22, .85, tilt=-.08)
    s.box(DARK, -.09, -.5, .85, .09, -.24, .92)
    s.box(STEEL, -.03, .26, .3, .03, .34, 1.0, tilt=.1)
    s.box(DARK, -.24, .28, 1.0, .24, .33, 1.05)
    for x in (-.24, .21):
        s.box(DARK, x, .28, 1.0, x + .03, .52, 1.05)
    s.tube(STEEL, (-.17, -.02, .3), (.17, -.02, .3), .02, n=8)
    return s


def weight_rack():
    s = Shape()
    for x in (-.95, .91):
        s.box(DARK, x, -.25, 0, x + .04, .25, 1.0, tilt=.05)
    for k, z in enumerate((.25, .58, .91)):
        s.box(STEEL, -.95, -.22 + .06 * k, z, .95, .16 + .06 * k, z + .03)
        for i in range(8):
            x = -.83 + .237 * i
            y = -.03 + .06 * k
            s.tube(DARK, (x, y - .13, z + .09), (x, y - .05, z + .09), .06, n=10)
            s.tube(DARK, (x, y + .05, z + .09), (x, y + .13, z + .09), .06, n=10)
            s.tube(STEEL, (x, y - .05, z + .09), (x, y + .05, z + .09), .017, n=6)
    return s


def exam_couch():
    s = Shape()
    s.box(CLOTH, -.32, -.95, .62, .32, .38, .72)
    s.box(CLOTH, -.32, .39, .62, .32, .95, .72, tilt=0)
    s.box(WHITE, -.25, .55, .72, .25, .9, .79)
    s.box(PALE, -.27, -.75, .12, .27, .75, .60)
    s.box(DARK, -.25, -.72, 0, .25, .72, .12)
    return s


def reception_desk():
    s = Shape()
    s.box(WOOD, -1.3, -.35, 0, 1.3, -.29, 1.06)
    s.box(PALE, -1.34, -.42, 1.06, 1.34, -.08, 1.10)
    s.box(PALE, -1.28, -.29, .70, 1.28, .35, .74)
    for x in (-1.28, 1.24):
        s.box(WOOD, x, -.29, 0, x + .04, .35, .70)
    s.box(DARK, .35, -.05, .78, .85, -.02, 1.08)
    s.box(DARK, .57, -.03, .74, .63, .04, .8)
    return s


def market_stall():
    s = Shape()
    for x in (-1.15, 1.11):
        s.box(DARK, x, -.70, 0, x + .04, -.66, 2.35)
        s.box(DARK, x, .60, 0, x + .04, .64, 2.6)
    s.box(WOOD, -1.12, -.68, .30, 1.12, .20, .34)
    s.box(WOOD, -1.12, -.68, .80, 1.12, .20, .84)
    s.box(WOOD, -1.12, -.70, .34, 1.12, -.68, .84)
    rnd = np.random.default_rng(4)
    tones = ["#c0392b", "#d98e2b", "#5f8a3a", "#8a2f4a", "#d9c04a", "#3f6b35"]
    for i in range(6):
        for j in range(2):
            x, y = -1.08 + .365 * i, -.64 + .41 * j
            s.box(WOOD, x, y, .84, x + .33, y + .37, .93)
            for _ in range(9):
                px, py = x + .05 + rnd.random() * .23, y + .05 + rnd.random() * .27
                r = .035 + rnd.random() * .015
                s.box(tones[(i * 2 + j) % 6], px - r, py - r, .92, px + r, py + r, .93 + 1.6 * r)
    v = [(-1.35, -1.0, 2.25), (1.35, -1.0, 2.25), (1.35, .75, 2.68), (-1.35, .75, 2.68)]
    s.add(CANVAS, v + [(x, y, z - .03) for x, y, z in v], [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6)])
    s.box(CANVAS, -1.35, -1.01, 2.02, 1.35, -1.0, 2.25)
    return s


def sun_lounger():
    s = Shape()
    s.box(WOOD, -.33, -.95, .28, .33, .35, .32)
    s.box(CANVAS, -.30, -.93, .32, .30, .35, .38)
    s.box(CANVAS, -.30, .33, .33, .30, .40, .95, tilt=.42)
    for x in (-.31, .27):
        for y in (-.85, .55):
            s.box(WOOD, x, y, 0, x + .04, y + .05, .28)
    return s


def work_table():
    s = Shape()
    s.box(WOOD, -1.2, -.45, .86, 1.2, .45, .92)
    s.box(WOOD, -1.1, -.38, .22, 1.1, .38, .25)
    for x in (-1.12, 1.05):
        for y in (-.4, .33):
            s.box(DARK, x, y, 0, x + .07, y + .07, .86)
    return s


def train_car(end=False):
    """A suburban train car, 22 x 2.9 m and 3.9 m high, on wheels; `end` has the driver's window at -y."""
    s = Shape()
    L, w = 11.0, 1.45
    ring = [(-w, 1.05), (-w, 3.1), (-w + .30, 3.72), (0, 3.88), (w - .30, 3.72), (w, 3.1), (w, 1.05)]
    v = [(x, -L, z) for x, z in ring] + [(x, L, z) for x, z in ring]
    n = len(ring)
    f = []
    for k in range(n):
        j = (k + 1) % n
        f += [(k, n + k, n + j), (k, n + j, j)]
    f += [(0, k, k + 1) for k in range(1, n - 1)] + [(n, n + k + 1, n + k) for k in range(1, n - 1)]
    s.add(WHITE, v, f)
    for sx in (-1, 1):
        x0, x1 = sorted((sx * w, sx * (w + .012)))
        s.box(GLASS, x0, -L + .8, 2.0, x1, L - .8, 2.95)
        s.box(RED, x0, -L + .02, 1.15, x1, L - .02, 1.5)
        for y in (-6.5, 0, 6.5):
            x2, x3 = sorted((sx * w, sx * (w + .03)))
            s.box(RED, x2, y - .75, 1.1, x3, y + .75, 3.05)
            for d in (-.36, .36):
                x4, x5 = sorted((sx * w, sx * (w + .04)))
                s.box(GLASS, x4, y + d - .27, 1.9, x5, y + d + .27, 2.9)
    if end:
        s.box(GLASS, -1.15, -L - .02, 2.15, 1.15, -L, 3.2)
        s.box(RED, -w + .02, -L - .015, 1.1, w - .02, -L, 1.9)
        for x in (-1.0, .75):
            s.box(GLOW, x, -L - .03, 1.55, x + .25, -L, 1.75)
    s.box(DARK, -1.2, -L + 1, .55, 1.2, L - 1, 1.05)
    for y in (-8.2, -5.8, 5.8, 8.2):
        for x in (-.82, .72):
            s.tube(DARK, (x, y, .46), (x + .1, y, .46), .46, n=20)
    return s


def canoe():
    s = Shape()
    n, L, w = 12, 2.5, .38
    v, f = [], []
    for k in range(n + 1):
        t = -1 + 2 * k / n
        b = w * (1 - abs(t) ** 2.4)
        lift = .16 * abs(t) ** 3
        v += [(-b, t * L, .36 + lift), (-b * .6, t * L * .97, .06 + lift * .6), (b * .6, t * L * .97, .06 + lift * .6), (b, t * L, .36 + lift)]
    for k in range(n):
        for j in range(3):
            a, c = k * 4 + j, (k + 1) * 4 + j
            f += [(a, a + 1, c + 1), (a, c + 1, c), (a, c + 1, a + 1), (a, c, c + 1)]
    s.add(RED, v, f)
    for y in (-.9, .7):
        s.box(WOOD, -.30, y, .27, .30, y + .2, .30)
    return s


def ring(s, c, centre, r, t=.018, n=20):
    """A wheel in the y-z plane."""
    x, y, z = centre
    pts = [(x, y + r * math.cos(2 * math.pi * k / n), z + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        s.tube(c, a, b, t, n=5)


def wc_cubicle():
    s = Shape()
    for x in (-.5, .47):
        s.box(PALE, x, -.75, .12, x + .03, .75, 2.05)
    s.box(BLUE, -.36, -.77, .12, .36, -.74, 2.05)
    for x0, x1 in ((-.5, -.37), (.37, .5)):
        s.box(PALE, x0, -.77, .12, x1, -.74, 2.05)
    s.box(WHITE, -.18, .02, .0, .18, .42, .40)
    s.box(WHITE, -.20, .0, .40, .20, .50, .44)
    s.box(WHITE, -.20, .52, .35, .20, .73, .86)
    return s


def shower_cubicle():
    s = Shape()
    for x in (-.5, .47):
        s.box(PALE, x, -.55, .10, x + .03, .55, 2.05)
    s.box(WHITE, -.47, -.55, 0, .47, .55, .04)
    s.tube(STEEL, (0, .5, 1.0), (0, .5, 2.12), .012, n=8)
    s.tube(STEEL, (0, .5, 2.12), (0, .22, 2.14), .012, n=8)
    s.tube(STEEL, (0, .22, 2.10), (0, .22, 2.13), .09, n=16)
    s.box(CANVAS, -.46, -.55, .2, .1, -.53, 1.95)
    return s


def washbasins():
    s = Shape()
    s.box(WHITE, -.9, -.26, .78, .9, .26, .90)
    s.box(WOOD, -.9, -.24, .70, .9, .26, .78)
    for x in (-.55, 0, .55):
        s.box(PALE, x - .2, -.2, .895, x + .2, .12, .905)
        s.tube(STEEL, (x, .2, .9), (x, .2, 1.08), .014, n=8)
        s.tube(STEEL, (x, .2, 1.08), (x, .05, 1.06), .012, n=8)
    s.box(GLASS, -.9, .245, 1.15, .9, .26, 2.0)
    return s


def bike_rack():
    s = Shape()
    tones = [RED, BLUE, "#3f6b4a", "#c9a23a"]
    for k in range(5):
        x = -1.6 + .8 * k
        for a, b in (((x, -.35, 0), (x, -.35, .75)), ((x, -.35, .75), (x, .35, .75)), ((x, .35, .75), (x, .35, 0))):
            s.tube(STEEL, a, b, .024, n=8)
        if k in (0, 1, 3, 4):
            x += .13
            c = tones[k % 4]
            for y in (-.52, .52):
                ring(s, DARK, (x, y, .34), .33)
            P = {"b": (x, -.52, .34), "c": (x, -.06, .30), "s": (x, -.22, .80), "h": (x, .36, .82), "f": (x, .52, .34)}
            for a, b in (("b", "c"), ("c", "s"), ("b", "s"), ("s", "h"), ("c", "h"), ("h", "f")):
                s.tube(c, P[a], P[b], .016, n=6)
            s.box(DARK, x - .05, -.34, .86, x + .05, -.10, .91)
            s.tube(DARK, (x - .22, .40, .98), (x + .22, .40, .98), .013, n=6)
            s.tube(c, P["h"], (x, .40, .98), .014, n=6)
    return s


def play_tower():
    s = Shape()
    for x in (-.8, .8):
        for y in (-.8, .8):
            s.tube(WOOD, (x, y, 0), (x, y, 2.9), .06, n=10)
    s.box(WOOD, -.85, -.85, 1.35, .85, .85, 1.42)
    for x0, y0, x1, y1 in ((-.82, -.82, -.78, .82), (-.82, .78, .82, .82)):
        s.box(BLUE, x0, y0, 1.42, x1, y1, 2.1)
    s.add(RED, [(-1.0, -1.0, 2.85), (1.0, -1.0, 2.85), (1.0, 1.0, 2.85), (-1.0, 1.0, 2.85), (0, 0, 3.6)],
          [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (0, 2, 1), (0, 3, 2)])
    s.add("#d9a441", [(.85, -.3, 1.40), (.85, .3, 1.40), (3.1, .3, .28), (3.1, -.3, .28), (3.6, .3, .25), (3.6, -.3, .25)] +
          [(.85, -.3, 1.34), (.85, .3, 1.34), (3.1, .3, .22), (3.1, -.3, .22), (3.6, .3, .19), (3.6, -.3, .19)],
          [(0, 2, 1), (0, 3, 2), (3, 4, 2), (3, 5, 4), (6, 7, 8), (6, 8, 9), (9, 8, 10), (9, 10, 11)])
    for k in range(5):
        s.tube(WOOD, (-.4, -.85 - .06, .25 * (k + 1)), (.4, -.85 - .06, .25 * (k + 1)), .022, n=6)
    return s


def swing():
    s = Shape()
    for x in (-1.9, 1.9):
        for y in (-.9, .9):
            s.tube(WOOD, (x, y, 0), (x, 0, 2.4), .055, n=10)
    s.tube(WOOD, (-2.0, 0, 2.4), (2.0, 0, 2.4), .06, n=10)
    for x in (-.8, .8):
        s.box(DARK, x - .25, -.09, .45, x + .25, .09, .49)
        for d in (-.22, .22):
            s.tube(STEEL, (x + d, 0, .47), (x + d, 0, 2.38), .008, n=5)
    return s


def planter():
    s = Shape()
    s.box(PALE, -.9, -.35, 0, .9, .35, .55)
    s.box("#4b3a2a", -.85, -.30, .50, .85, .30, .56)
    return s


def slat_panel():
    s = Shape()
    s.box(DARK, -.6, .012, .10, .6, .03, 2.5)
    for k in range(15):
        x = -.58 + .0815 * k
        s.box(WOOD, x, -.02, .10, x + .04, .012, 2.5)
    return s


def picture(tones):
    s = Shape()
    s.box(DARK, -.5, -.005, 1.05, .5, .02, 2.05)
    s.box(WHITE, -.48, -.009, 1.07, .48, -.005, 2.03)
    a, b, c = tones
    s.box(a, -.36, -.012, 1.20, .36, -.009, 1.52)
    s.box(b, -.36, -.012, 1.52, .05, -.009, 1.90)
    s.box(c, .05, -.012, 1.52, .36, -.009, 1.90)
    return s


def pin_board():
    s = Shape()
    s.box(WOOD, -1.2, -.005, .85, 1.2, .02, 2.05)
    s.box("#c9b489", -1.17, -.01, .88, 1.17, -.005, 2.02)
    tones = [WHITE, PALE, "#d9a441", WHITE, BLUE, PALE, RED, WHITE]
    for k in range(14):
        x, z = -1.05 + .31 * (k % 7) + .03 * (k % 3), 1.0 + .52 * (k // 7) + .04 * (k % 2)
        s.box(tones[k % 8], x, -.013, z, x + .21, -.01, z + .30)
    return s


OWN = [("slat_panel", "Timber slat wall panel", "furniture", slat_panel(), ["interior"]),
       ("picture_a", "Framed print", "furniture", picture(("#31506b", "#d9a441", "#d8d2c6")), ["interior"]),
       ("picture_b", "Framed print", "furniture", picture(("#9c3b2c", "#d8d2c6", "#3f6b4a")), ["interior"]),
       ("pin_board", "Pin board", "furniture", pin_board(), ["interior"]),
       ("wc_cubicle", "WC cubicle", "furniture", wc_cubicle(), ["interior"]),
       ("shower_cubicle", "Shower cubicle", "furniture", shower_cubicle(), ["interior"]),
       ("washbasins", "Washbasins", "furniture", washbasins(), ["interior"]),
       ("bike_rack", "Bicycle rack", "street", bike_rack(), ["street"]),
       ("play_tower", "Play tower with a slide", "street", play_tower(), ["park"]),
       ("swing", "Swings", "street", swing(), ["park"]),
       ("planter", "Planter", "street", planter(), ["street"]),
       ("column_lamp", "Column lamp", "street", column_lamp(), ["street", "plaza"]),
       ("timber_bench", "Timber bench with back", "street", timber_bench(), ["street", "park"]),
       ("flat_bench", "Timber bench", "street", flat_bench(), ["street", "park", "interior"]),
       ("lockers", "Lockers", "furniture", lockers(), ["interior", "sport"]),
       ("treadmill", "Treadmill", "furniture", treadmill(), ["sport"]),
       ("spin_bike", "Spin bike", "furniture", spin_bike(), ["sport"]),
       ("weight_rack", "Weight rack", "furniture", weight_rack(), ["sport"]),
       ("exam_couch", "Examination couch", "furniture", exam_couch(), ["health"]),
       ("reception_desk", "Reception desk", "furniture", reception_desk(), ["interior"]),
       ("market_stall", "Market stall", "furniture", market_stall(), ["market"]),
       ("sun_lounger", "Sun lounger", "street", sun_lounger(), ["beach", "pool"]),
       ("work_table", "Work table", "furniture", work_table(), ["workshop"]),
       ("canoe", "Canoe", "boat", canoe(), ["water"]),
       ("train_car", "Suburban train car", "vehicle", train_car(), ["rail"]),
       ("train_car_end", "Suburban train car, end", "vehicle", train_car(True), ["rail"])]


def main(out: pathlib.Path) -> None:
    catalogue = json.loads((out / "catalogue.json").read_text())
    lib = BL.Library("own")
    for tag, name, kind, shape, tags in OWN:
        parts = shape.out()
        lo, hi = np.min([v.min(0) for _, v, _ in parts], 0), np.max([v.max(0) for _, v, _ in parts], 0)
        guid = lib.add(tag, name, kind, parts, BL._symbol(parts, kind, "outline"), "Made for the POC projects")
        catalogue[tag] = {"file": "own.ifc", "guid": guid, "name": name, "kind": kind, "category": "own",
                          "size": [round(float(x), 3) for x in hi - lo], "triangles": int(sum(len(t) for _, _, t in parts)), "tags": tags}
        print(tag, catalogue[tag]["size"], catalogue[tag]["triangles"])
    lib.write(out / "own.ifc")
    (out / "catalogue.json").write_text(json.dumps(catalogue, indent=1) + "\n")


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]))
