"""Views for render.json that a page of a booklet can use to scale: plans and sections as cuts of the model.

    V = Views(F, angle, dark)          F(u, v): the project's grid to local metres; dark: the colour of the cut faces
    V.plan("plan-ground", level_z, 1.3, (u0, v0, u1, v1), page=(420, 297), ...)
    V.section("section-a", (u0, v0), (u1, v1), (z0, z1), ...)
    V.save(project_folder, ...)        writes render.json and views.json (the picture's frame, to place notes on it)

plan() and section() fit the zone into the page at a standard scale, so the drawing fills its page. free: millimetres kept
free at the left, bottom, right and top of the page, for the text panel."""
from __future__ import annotations

import json
import math
import pathlib

SCALES = [20, 25, 50, 75, 100, 125, 150, 200, 250, 300, 350, 400, 500, 600, 750, 1000, 1250, 1500, 2000]


def rgb(h):
    return [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]


class Views:
    def __init__(self, F, angle, dark="#2B2B2B", ground="#6B6258", px=5.905, sky="#DCE3E6"):
        self.F, self.angle, self.dark, self.soil, self.px, self.sky = F, angle, rgb(dark), rgb(ground), px, rgb(sky)
        self.views, self.frames = {}, {}

    def cam(self, name, eye, z, target, tz, fov=55, **k):
        self.views[name] = {"eye": [*self.F(*eye), z], "target": [*self.F(*target), tz], "fov": fov, **k}
        self.frames[name] = {"kind": "eye", "eye": [*eye, z], "target": [*target, tz], "fov": fov, "tilt": bool(k.get("tilt")), "page": k.get("size", (420, 297))}

    def raw(self, name, cam, ev=0.0, **k):
        """A camera found by roomcam.py."""
        self.views[name] = {**{q: cam[q] for q in ("eye", "target", "fov", "interior") if q in cam}, "ev": ev, **k}

    def rooms(self, project, **names):
        """Cameras from site/cameras.json (written by roomcam.py and by hand): name=key, or name=(key, ev)."""
        cams = json.loads((pathlib.Path(project) / "site" / "cameras.json").read_text())
        for name, key in names.items():
            key, ev = key if isinstance(key, tuple) else (key, None)
            c = cams[key]
            extra = {k: v for k, v in c.items() if k in ("lights", "light_step", "sun")}
            self.raw(name.replace("_", "-"), c, (.5 if c.get("interior") else 0.0) if ev is None else ev, **extra)

    def _fit(self, w, h, page, margin, scale, free):
        W, H = page
        if scale is None:
            scale = next(q for q in SCALES if w * 1000 / q <= W - 2 * margin - free[0] - free[2] and h * 1000 / q <= H - 2 * margin - free[1] - free[3])
        return scale, W * scale / 1000, H * scale / 1000

    def plan(self, name, z, cut, zone, page=(420, 297), margin=8, scale=None, shift=(0, 0), level=None, turn=0, free=(0, 0, 0, 0), **k):
        """A plan cut `cut` m above the floor z. shift: moves the drawing on the page, in page millimetres to the right and up.
        turn: 0, or 90 to lay a long building along the page (v runs to the right), or -90 (v runs to the left)."""
        u0, v0, u1, v1 = zone
        scale, W, H = self._fit(*((v1 - v0, u1 - u0) if turn else (u1 - u0, v1 - v0)), page, margin, scale, free)
        shift = (shift[0] + (free[0] - free[2]) / 2, shift[1] + (free[1] - free[3]) / 2)
        x, y = shift[0] * scale / 1000, shift[1] * scale / 1000
        x, y = (x, y) if not turn else (-y, x) if turn > 0 else (y, -x)
        c = ((u0 + u1) / 2 - x, (v0 + v1) / 2 - y)
        v = {"eye": [*self.F(*c), z + 400], "target": [*self.F(*c), z], "ortho": W, "size": [round(page[0] * self.px), round(page[1] * self.px)],
             "slice": {"p": [*self.F(*c), z + cut], "n": [0, 0, 1], "colour": self.dark}, "sun": [315 - self.angle, 52], "photo": False, "ev": .45, "turn": turn, **k}
        if level:
            v.update(only=level if isinstance(level, list) else [level], transparent=True)
        self.views[name] = v
        self.frames[name] = {"kind": "plan", "turn": turn, "scale": scale, "centre": c, "width": W, "height": H, "page": page}

    def section(self, name, a, b, zs, page=(420, 297), margin=8, scale=None, shift=(0, 0), soil=None, voids=(), free=(0, 0, 0, 0), **k):
        """A section along a-b in grid metres; the view looks to the left of the way from a to b."""
        w, h = math.dist(a, b), zs[1] - zs[0]
        scale, W, H = self._fit(w, h, page, margin, scale, free)
        shift = (shift[0] + (free[0] - free[2]) / 2, shift[1] + (free[1] - free[3]) / 2)
        t = ((b[0] - a[0]) / w, (b[1] - a[1]) / w)
        look = (-t[1], t[0])                              # to the left
        mid = ((a[0] + b[0]) / 2 - t[0] * shift[0] * scale / 1000, (a[1] + b[1]) / 2 - t[1] * shift[0] * scale / 1000)
        zc = (zs[0] + zs[1]) / 2 - shift[1] * scale / 1000
        eye = (mid[0] - look[0] * 300, mid[1] - look[1] * 300)
        f0, f1 = self.F(0, 0), self.F(-look[0], -look[1])
        n = [f1[0] - f0[0], f1[1] - f0[1], 0]
        s = {"p": [*self.F(*mid), 0], "n": n, "colour": self.dark, "ground": self.soil, "sky": self.sky}
        if soil is not None:
            m0 = (mid[0] - a[0]) * t[0] + (mid[1] - a[1]) * t[1]
            s.update(soil=zc - H / 2 - 1 if soil is True else soil, voids=[[p - m0, q - m0, z0, z1] for p, q, z0, z1 in voids])
        az = math.degrees(math.atan2(-look[0], -look[1]))   # the sun behind the viewer's shoulder
        self.views[name] = {"eye": [*self.F(*eye), zc], "target": [*self.F(*mid), zc], "ortho": W, "clip": 299.9, "slice": s, "ev": .45, "sun": [az + 38 - self.angle, 42],
                            "size": [round(page[0] * self.px), round(page[1] * self.px)], **k}
        self.frames[name] = {"kind": "section", "scale": scale, "a": a, "t": t, "mid": (mid[0] - a[0]) * t[0] + (mid[1] - a[1]) * t[1], "z": zc, "width": W, "height": H, "page": page}

    def wide(self, name, centre, bearing, distance, height, aim=0.0, fov=60, side=0.0, **k):
        """A picture from the air that looks along a compass bearing, over the project at `centre` (u, v). aim: the height it
        looks at; side: metres that the camera stands to the right."""
        a, b0 = math.radians(bearing), math.radians(self.angle)
        e, n = math.sin(a), math.cos(a)                   # east and north, then into the grid
        d = (e * math.cos(b0) + n * math.sin(b0), -e * math.sin(b0) + n * math.cos(b0))
        q = (centre[0] + d[1] * side, centre[1] - d[0] * side)
        self.cam(name, (q[0] - d[0] * distance, q[1] - d[1] * distance), height, q, aim, fov, **k)

    def axon(self, name, levels, centre, width, page=(420, 297), look=(-30, 32), names=None, shift=(0, 0), **k):
        """An exploded view without perspective. levels: {storey: metres to lift it}; centre: (u, v, z) in the middle of the
        page; names: {element name: metres}, before the lift of its storey; width: metres across the page; shift: millimetres to
        the right and up; look: from where one looks, (degrees from the u axis, degrees above the floor).
        Other options go to the renderer (hide, plants, cut)."""
        a, e = (math.radians(q) for q in look)
        back = (math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))            # from the target to the eye
        right = (-math.sin(a), math.cos(a), 0.0)
        up = (back[1] * right[2] - back[2] * right[1], back[2] * right[0] - back[0] * right[2], back[0] * right[1] - back[1] * right[0])
        w = [width / page[0] * q for q in shift]
        centre = u, v, z = tuple(centre[i] - right[i] * w[0] - up[i] * w[1] for i in range(3))
        lift = {**levels, **(names or {})}
        eye = (u + back[0] * 600, v + back[1] * 600)
        self.views[name] = {"eye": [*self.F(*eye), z + back[2] * 600], "target": [*self.F(u, v), z], "ortho": width, "only": list(levels), "explode": lift,
                            "transparent": True, "size": [round(page[0] * self.px), round(page[1] * self.px)], "ev": .35, "photo": False,
                            "sun": [90 - look[0] - 48 - self.angle, 46], **k}
        self.frames[name] = {"kind": "axon", "centre": centre, "right": right, "up": up, "width": width, "height": width * page[1] / page[0], "page": page, "lift": lift}

    def save(self, project, ifc, release, **job):
        project = pathlib.Path(project)
        (project / "render.json").write_text(json.dumps({"release": release, "ifc": ifc, "angle": self.angle, **job, "views": self.views}, indent=1) + "\n")
        (project / "views.json").write_text(json.dumps(self.frames, indent=1) + "\n")


def spot(frame, *p):
    """Where a point lies on the page, in % from the left and the top: (u, v) on a plan, (along, z) on a section,
    (u, v, z) or (u, v, z, storey) on an exploded view."""
    if frame["kind"] == "eye":                             # (u, v, z) in a picture with perspective, as scene.py aims its camera
        e, look = frame["eye"], [b - a for a, b in zip(frame["eye"], frame["target"])]
        flat, L = math.hypot(look[0], look[1]), math.dist(look, (0, 0, 0))
        upright = abs(look[2]) / L < .30 and not frame["tilt"]
        f = (look[0] / flat, look[1] / flat, 0) if upright else tuple(q / L for q in look)
        right = (look[1] / flat, -look[0] / flat, 0)
        up = (right[1] * f[2] - right[2] * f[1], right[2] * f[0] - right[0] * f[2], right[0] * f[1] - right[1] * f[0])
        q = [a - b for a, b in zip(p, e)]
        x, y, d = (sum(a * b for a, b in zip(q, w)) for w in (right, up, f))
        if d <= 0:
            return -99.0, -99.0                            # behind the camera
        t = 2 * math.tan(math.radians(frame["fov"]) / 2)
        W, H = frame["page"]
        return 50 + 100 * x / d / t, 50 - 100 * (y / d / t - (look[2] / flat / t if upright else 0)) * W / H
    if frame["kind"] == "axon":                            # (u, v, z) or (u, v, z, storey): with the lift of its storey
        q = [p[i] - frame["centre"][i] for i in range(3)]
        q[2] += frame["lift"].get(p[3], 0) if len(p) > 3 else 0
        x, y = (sum(a * b for a, b in zip(q, frame[k])) for k in ("right", "up"))
    elif frame["kind"] == "plan":
        x, y = p[0] - frame["centre"][0], p[1] - frame["centre"][1]
        x, y = (x, y) if not frame["turn"] else (-y, x) if frame["turn"] < 0 else (y, -x)
    else:
        x, y = p[0] - frame["mid"], p[1] - frame["z"]
    return 50 + 100 * x / frame["width"], 50 - 100 * y / frame["height"]


def places(project, G):
    """Known places of the city in a project's grid: {name: (u, v)}."""
    from rasterio.warp import transform
    a = json.loads((pathlib.Path(project) / "site" / "site.json").read_text())["anchor"]
    xs, ys = transform("EPSG:4326", "EPSG:32721", [q[1] for q in PLACES.values()], [q[0] for q in PLACES.values()])
    return {k: G(x - a["eastings"], y - a["northings"]) for k, x, y in zip(PLACES, xs, ys)}


PLACES = {  # latitude, longitude
    "Palacio Legislativo": (-34.89115, -56.18730), "Torre Antel": (-34.88935, -56.19480), "Palacio Salvo": (-34.90620, -56.19905), "Intendencia": (-34.90600, -56.18600),
    "Plaza Independencia": (-34.90640, -56.20010), "Port": (-34.90070, -56.20800), "Mercado del Puerto": (-34.90650, -56.21150), "Ciudad Vieja": (-34.90750, -56.20700),
    "Estación Central": (-34.89620, -56.19480), "Parque Capurro": (-34.87200, -56.21850), "Teatro Solís": (-34.90770, -56.20100), "Rambla Sur": (-34.91200, -56.19500)}


class Rooms:
    """The rooms of a model (site/rooms.json, from roomcam.py): counts, areas and the labels of a plan."""

    def __init__(self, project, G):
        self.all, self.G = json.loads((pathlib.Path(project) / "site" / "rooms.json").read_text()), G

    def total(self, *names):
        return sum(r["area"] for r in self.all if r["name"] in names)

    def count(self, *names):
        return len([r for r in self.all if r["name"] in names])

    def labels(self, level, least=25, skip=(), short=(), apart=9.0):
        """[((u, v), name)] for a plan. Rooms of one name that stand together get one label."""
        out = []
        for r in sorted((r for r in self.all if r["level"] == level and r["area"] >= least and r["name"] not in skip), key=lambda r: -r["area"]):
            p, name = self.G(r["x"], r["y"]), dict(short).get(r["name"], r["name"])
            if not any(n == name and math.dist(p, q) < apart for q, n in out):
                out.append((p, name))
        return out
