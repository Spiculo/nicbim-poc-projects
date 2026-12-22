"""Construction details for a booklet: what a wall, a floor or an edge is made of, layer by layer (decision P41).

NicBim joins the layers of a wall into one shape in its drawings (finding F49), so a detail at 1:20 shows a solid. These
details are drawn from the same layer lists as the model's types (material and thickness), with the usual hatches.

    d = Detail((x0, z0, x1, z1), page=(250, 297), scale=20)      metres in the drawing, millimetres on the page
    d.floor(x0, x1, top, [("Terrazzo", 50), ("Concrete", 250)])
    d.wall(x, z0, z1, [("Plaster", 15), ("Brick", 170), ("Plaster", 15)])
    booklet.linework([{"svg": d.svg(), "frame": d.frame, "marks": [...]}], ...)

new=True draws a part in the project's first accent colour (or linework(new="a2")): what the project adds to an old building."""
from __future__ import annotations

import math
import random

HATCH = {  # material (words) -> hatch
    "concrete": ("concrete", "granite", "marble", "precast", "terrazzo"), "wool": ("wool", "fibre", "insulation"), "masonry": ("masonry", "brick", "stone"),
    "timber": ("oak", "timber", "deck", "slat"), "solid": ("steel", "iron", "zinc", "bronze", "rail"), "glass": ("glazing", "glass"), "earth": ("soil", "planting", "lawn", "earth", "ballast", "gravel", "substrate", "rock"),
    "plaster": ("plaster", "stucco", "gypsum", "render", "tile", "screed", "rubber", "sheet", "ceramic"), "water": ("water",)}
CSS = """
.dt { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }
.dt .o { fill: none; stroke: currentColor; stroke-width: .22; stroke-linejoin: round; }
.dt .t { fill: none; stroke: currentColor; stroke-width: .10; }
.dt .g { fill: none; stroke: currentColor; stroke-width: .10; stroke-opacity: .55; }
.dt .solid { fill: currentColor; stroke: currentColor; stroke-width: .1; }
.dt .n { color: var(--new, var(--a1)); }
"""


def hatch(material):
    m = material.lower()
    return next((k for k, words in HATCH.items() if any(w in m for w in words)), "plaster")


class Detail:
    def __init__(self, zone, page=(250, 297), scale=20, shift=(0, 0)):
        x0, z0, x1, z1 = zone
        self.page, self.scale, self.out, self.rnd, self.clips = page, scale, [], random.Random(3), 0
        w, h = page[0] * scale / 1000, page[1] * scale / 1000
        self.x0 = (x0 + x1) / 2 - w / 2 - shift[0] * scale / 1000
        self.z1 = (z0 + z1) / 2 + h / 2 - shift[1] * scale / 1000
        self.frame = {"kind": "section", "scale": scale, "mid": self.x0 + w / 2, "z": self.z1 - h / 2, "width": w, "height": h, "page": page}

    def at(self, x, z):
        return (x - self.x0) * 1000 / self.scale, (self.z1 - z) * 1000 / self.scale

    def _d(self, pts, close=True):
        return "M" + " L".join("{:.2f} {:.2f}".format(*self.at(*p)) for p in pts) + (" Z" if close else "")

    def shape(self, pts, material, new=False, outline=True):
        """A closed shape filled with the hatch of its material."""
        kind, d, c = hatch(material), self._d(pts), " n" if new else ""
        px = [self.at(*p) for p in pts]
        a, b, e, f = min(p[0] for p in px), min(p[1] for p in px), max(p[0] for p in px), max(p[1] for p in px)
        if kind == "solid":
            self.out.append(f'<path class="solid{c}" d="{d}"/>')
            return
        marks, r = [], self.rnd
        if kind == "masonry":
            q = a - (f - b)
            while q < e:
                marks.append(f"M{q:.2f} {f:.2f} L{q + f - b:.2f} {b:.2f}")
                q += 2.4
        elif kind == "timber":
            long = e - a >= f - b
            n = max(1, int((f - b if long else e - a) / .9))
            for k in range(1, n + 1):
                q = k / (n + 1)
                marks.append(f"M{a:.2f} {b + q * (f - b):.2f} L{e:.2f} {b + q * (f - b):.2f}" if long else f"M{a + q * (e - a):.2f} {b:.2f} L{a + q * (e - a):.2f} {f:.2f}")
        elif kind == "wool":
            flat = e - a >= f - b                         # a zigzag over the whole thickness
            L, T = (e - a, f - b) if flat else (f - b, e - a)
            step, k, pts2 = max(1.0, min(T * .55, 3.0)), 0, []
            while k * step <= L:
                s, t = k * step, T if k % 2 else 0
                pts2.append((a + s, b + t) if flat else (a + t, b + s))
                k += 1
            marks.append("M" + " L".join(f"{x:.2f} {y:.2f}" for x, y in pts2))
        elif kind == "concrete":
            for _ in range(min(1400, int((e - a) * (f - b) / 5.5))):
                x, y, s = r.uniform(a, e), r.uniform(b, f), r.uniform(.25, .75)
                if r.random() < .3:
                    marks.append(f"M{x:.2f} {y:.2f} l{s:.2f} {s * .3:.2f} l{-s * .7:.2f} {s * .6:.2f} Z")
                else:
                    marks.append(f"M{x:.2f} {y:.2f} l.12 .02")
        elif kind == "earth":
            for _ in range(min(1600, int((e - a) * (f - b) / 4))):
                x, y, an = r.uniform(a, e), r.uniform(b, f), r.uniform(0, 3.14)
                marks.append(f"M{x:.2f} {y:.2f} l{math.cos(an) * .9:.2f} {math.sin(an) * .5:.2f}")
        elif kind == "water":
            y = b + 1.2
            while y < f:
                x = a + r.uniform(0, 8)
                while x < e:
                    s = r.uniform(4, 14)
                    marks.append(f"M{x:.2f} {y:.2f} l{s:.2f} 0")
                    x += s + r.uniform(5, 16)
                y += 1.9
        elif kind == "plaster":
            for _ in range(min(900, int((e - a) * (f - b) / 1.6))):
                marks.append(f"M{r.uniform(a, e):.2f} {r.uniform(b, f):.2f} l.1 0")
        tint = {"glass": .10, "water": .12, "wool": .04, "earth": .16, "concrete": .13, "masonry": .10, "timber": .10}.get(kind, .05)
        i = f"c{id(self) % 99991}-{self.clips}"
        self.clips += 1
        self.out.append(f'<g class="{"n" if new else "d"}"><clipPath id="{i}"><path d="{d}"/></clipPath><path d="{d}" fill="currentColor" fill-opacity="{tint * (2.2 if new else 1):.2f}"/>'
                        f'<path class="t" clip-path="url(#{i})" d="{" ".join(marks)}"/>' + (f'<path class="o" d="{d}"/>' if outline else "") + "</g>")

    def rect(self, x0, z0, x1, z1, material, new=False):
        self.shape([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], material, new)

    def floor(self, x0, x1, top, layers, new=False):
        """Layers from the top down, in millimetres. Returns the underside."""
        for m, t in layers:
            self.rect(x0, top - t / 1000, x1, top, m, new)
            top -= t / 1000
        return top

    def wall(self, x, z0, z1, layers, new=False):
        """Layers from left to right. Returns the right face."""
        for m, t in layers:
            self.rect(x, z0, x + t / 1000, z1, m, new)
            x += t / 1000
        return x

    def line(self, *pts, thin=False, new=False, close=False):
        """What one sees behind the cut."""
        self.out.append(f'<path class="{"g" if thin else "o"}{" n" if new else ""}" d="{self._d(pts, close)}"/>')

    def circle(self, x, z, r, material=None, new=False):
        pts = [(x + r * math.cos(k * math.pi / 16), z + r * math.sin(k * math.pi / 16)) for k in range(32)]
        self.shape(pts, material, new) if material else self.line(*pts, thin=True, new=new, close=True)

    def vaults(self, x0, x1, under, rise=.14, pitch=.8, new=False):
        """Brick vaults between iron beams, seen across the beams, below a fill: the floors of the 19th century."""
        n = max(1, round((x1 - x0) / pitch))
        w = (x1 - x0) / n
        for k in range(n):
            a = x0 + k * w
            arc = lambda off: [(a + w * i / 12, under + .03 + rise * math.sin(math.pi * i / 12) + off) for i in range(13)]      # noqa: E731, B023
            self.shape(arc(0) + arc(.11)[::-1], "Brick", new)
            for lo, hi, half in ((0, .015, .05), (.015, .205, .008), (.205, .22, .05)):
                self.shape([(a - half, under + lo), (a + half, under + lo), (a + half, under + hi), (a - half, under + hi)], "Iron", new)

    def size(self, x0, x1, z, text=None):
        """A dimension line in millimetres."""
        (a, y), (b, _) = self.at(x0, z), self.at(x1, z)
        self.out.append(f'<path class="t" d="M{a:.2f} {y - 1.2:.2f} v2.4 M{b:.2f} {y - 1.2:.2f} v2.4 M{a:.2f} {y:.2f} H{b:.2f}"/>'
                        f'<text x="{(a + b) / 2:.2f}" y="{y - .9:.2f}" font-size="2.6" text-anchor="middle" fill="currentColor">{text or f"{(x1 - x0):.2f}"}</text>')

    def svg(self):
        W, H = self.page
        return f'<svg class="dt" viewBox="0 0 {W} {H}">{"".join(self.out)}</svg>'
