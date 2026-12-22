"""NicBim's vector drawings as line drawings in a booklet (decision P41).

    L = Lines(F, angle, OUT / "drawings")
    svg, frame = L.plan("Ground Floor Plan", (u0, v0, u1, v1), page=(420, 297), scale=200)
    svg, frame = L.section("Section A-A", (u0, v0), (u1, v1), (z0, z1), page=(420, 140))
    booklet.linework(tone, [{"svg": svg, "frame": frame, "at": (x, y), "name": ...}], ...)

The drawings are the SVG files of the release (outputs/<release>/drawings), so walls, doors, stairs and furniture are the
model's own. Each is turned to the project's grid and put on the page at a standard scale; frame is the same as in views.py,
so notes and labels find their place with spot(). Room tags, level marks and section marks come off: the page has its own.
The drawing takes the text colour of its page: cuts are filled with it, what lies behind is drawn with thinner lines."""
from __future__ import annotations

import json
import pathlib
import re
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "render"))
from views import Views, spot  # noqa: E402

PENS = {"cut": .20, "edge": .10, "thin": .075}            # millimetres on the page
CSS = """
.ln { position: absolute; inset: 0; width: 100%; height: 100%; display: block; overflow: hidden; }
.ln g { stroke: currentColor; fill: none; stroke-width: var(--edge); stroke-linejoin: round; }
.ln g[class^="Ifc"], .ln g[class^="cut"] { fill: currentColor; stroke-width: var(--cut); fill-rule: evenodd; }
.ln g[class^="projection"] { stroke-opacity: .62; }
.ln g[class$="IfcFurniture"], .ln g[class$="IfcSanitaryTerminal"], .ln g[data-kind="object"] { fill: none; stroke-width: var(--thin); stroke-opacity: .55; }
.ln g[class="IfcDoor"], .ln g[class="IfcWindow"], .ln g[class="IfcRailing"], .ln g[class="cut IfcCurtainWall"], .ln g[class="IfcMember"] { fill-opacity: .25; stroke-width: var(--edge); }
.ln g[data-kind="swing"], .ln g[data-kind="stair"], .ln g[data-kind="window"] { stroke-width: var(--thin); stroke-opacity: .8; }
.ln g[class$="IfcGeographicElement"] { fill-opacity: .35; }
.ln polygon { fill: currentColor; fill-opacity: .055; }
.ln .own polygon { fill-opacity: .5; }
"""


class Lines:
    def __init__(self, F, angle, folder):
        self.F, self.folder = F, pathlib.Path(folder)
        self.V = Views(F, angle)
        self.without = set()                              # GlobalIds that stay out of the next drawings

    def status(self, ifc, *kinds):
        """The GlobalIds of the elements with a status, for example "NEW". Kept in a file: a big IFC takes a while to read."""
        ifc = pathlib.Path(ifc)
        cache = ifc.parents[1] / "_work" / f"status-{ifc.stem}.json"
        if not cache.exists() or cache.stat().st_mtime < ifc.stat().st_mtime:
            import ifcopenshell
            import ifcopenshell.util.element as el
            out = {}
            for e in ifcopenshell.open(str(ifc)).by_type("IfcElement"):
                q = next((p["Status"] for p in el.get_psets(e).values() if p.get("Status")), None)
                out[e.GlobalId] = q[0] if isinstance(q, (list, tuple)) else q
            cache.parent.mkdir(exist_ok=True)
            cache.write_text(json.dumps(out))
        return {g for g, q in json.loads(cache.read_text()).items() if q in kinds}

    def _read(self, name):
        s = (self.folder / f"{name}.svg").read_text(encoding="utf-8")
        if self.without:
            out, last = [], 0
            for m in re.finditer(r'<g [^>]*(?:ifc:guid|data-guid)="([^"]*)"[^>]*>', s):
                if m.start() < last or m.group(1) not in self.without:
                    continue
                depth, end = 1, m.end()                   # to the end of this group, with the groups inside it
                while depth:
                    q = re.compile(r"<g[ >]|</g>").search(s, end)
                    depth, end = depth + (-1 if q.group(0) == "</g>" else 1), q.end()
                out.append(s[last:m.start()])
                last = end
            s = re.sub(r'<g data-kind="swing">.*?</g>', "", "".join(out) + s[last:], flags=re.S)      # a swing does not name its door
            s = re.sub(r"<polygon[^>]*/>", "", s)         # the floor tint has the outlines of the new rooms
        plane, m3 = (json.loads(re.search(rf'ifc:{k}="([^"]*)"', s).group(1)) for k in ("plane", "matrix3"))
        s = s[s.index(">", s.index("<svg")) + 1:s.rindex("</svg>")]
        s = re.sub(r"<defs>\s*<marker.*?</defs>", "", s, flags=re.S)
        cut = s.find('<g class="kimbim-marks"')
        s = s[:cut] if cut >= 0 else s                    # tags, level marks and scale bars close every drawing
        s = re.sub(r'<g data-kind="marker">.*?</g>', "", s, flags=re.S)
        s = re.sub(r'\s(?:ifc:\w+|id|stroke|stroke-width|stroke-linecap|clip-path|font-family|fill-rule)="[^"]*"', "", s)
        s = re.sub(r'(<g[^>]*?)\sfill="[^"]*"', r"\1", s)
        s = re.sub(r"<clipPath.*?</clipPath>", "", s, flags=re.S)
        inv = np.linalg.inv(np.array(plane, float))
        k = np.array(m3, float)

        def at(p):
            """Where a point of the model lies in the file."""
            q = inv @ np.array([*p, 1.0])
            return np.array([k[0, 0] * q[0] + k[0, 2], k[1, 2] - k[1, 1] * q[1]])
        return s, at

    def _svg(self, name, frame, model, own=False):
        """model: three places [(place in the frame, point in the model)]; they give the turn and the scale."""
        s, at = self._read(name)
        W, H = frame["page"]
        src = np.array([[*at(p), 1.0] for _, p in model])
        dst = np.array([[spot(frame, *q)[0] * W / 100, spot(frame, *q)[1] * H / 100] for q, _ in model])
        (a, b), (c, d), (e, f) = np.linalg.solve(src, dst)
        assert a * d - b * c > 0, f"{name} would be mirrored: give the line the other way round"
        k = abs(a * d - b * c) ** .5                      # page millimetres for one unit of the file
        digits = 2 if k < .8 else 3
        s = re.sub(r"-?\d+\.\d{3,}", lambda m: f"{float(m.group(0)):.{digits}f}", s)
        pens = ";".join(f"--{n}:{w / k:.3f}" for n, w in PENS.items())
        return (f'<svg class="ln" viewBox="0 0 {W} {H}" style="{pens}"><g class="{"own" if own else "draw"}" transform="matrix({a:.6f} {b:.6f} {c:.6f} {d:.6f} {e:.4f} {f:.4f})">'
                f"{s}</g></svg>")

    def plan(self, name, zone, own=False, **k):
        self.V.plan("x", 0, 1, zone, **k)
        fr = self.V.frames["x"]
        c = fr["centre"]
        return self._svg(name, fr, [(q, (*self.F(*q), 0)) for q in (c, (c[0] + 10, c[1]), (c[0], c[1] + 10))], own), fr

    def _earth(self, fr, a, voids, step=1.0):
        """The ground under a section, from the measured terrain (site/context/terrain.json): one filled shape. voids:
        [(from, to, z0, z1)] along the section, for basements and halls."""
        g = json.loads((self.folder.parents[2] / "site" / "context" / "terrain.json").read_text())["grid"]
        xs, z = np.asarray(g["xs"]), np.asarray(g["z"])
        s0, s1 = fr["mid"] - fr["width"] / 2, fr["mid"] + fr["width"] / 2
        s = np.arange(s0, s1 + step, step)
        x, y = np.array([self.F(a[0] + fr["t"][0] * q, a[1] + fr["t"][1] * q) for q in s]).T
        i, j = (np.clip((q - xs[0]) / g["step"], 0, len(xs) - 1.001) for q in (x, y))
        i0, j0 = i.astype(int), j.astype(int)
        i, j = i - i0, j - j0
        h = z[j0, i0] * (1 - i) * (1 - j) + z[j0, i0 + 1] * i * (1 - j) + z[j0 + 1, i0] * (1 - i) * j + z[j0 + 1, i0 + 1] * i * j
        W, H = fr["page"]
        pt = lambda q, zz: "{:.2f} {:.2f}".format(spot(fr, q, zz)[0] * W / 100, spot(fr, q, zz)[1] * H / 100)      # noqa: E731
        d = "M" + " L".join(pt(q, zz) for q, zz in zip(s, h)) + f" L{W} {H} L0 {H} Z"
        for p, q, z0, z1 in voids:
            d += f" M{pt(p, z0)} L{pt(p, z1)} L{pt(q, z1)} L{pt(q, z0)} Z"
        return f'<path d="{d}" fill="currentColor" fill-opacity=".16" fill-rule="evenodd" stroke="none"/>'

    def section(self, name, a, b, zs, earth=False, voids=(), **k):
        """The same line as in the project's build.py; also for elevations and details. earth: the ground under it."""
        self.V.section("x", a, b, zs, **k)
        fr = self.V.frames["x"]
        t = fr["t"]
        p = lambda s, z: (*self.F(a[0] + t[0] * s, a[1] + t[1] * s), z)      # noqa: E731
        svg = self._svg(name, fr, [((s, z), p(s, z)) for s, z in ((0, 0), (10, 0), (0, 10))])
        if earth:
            svg = svg.replace('"><g class="draw"', '">' + self._earth(fr, a, voids) + '<g class="draw"', 1)
        return svg, fr
