"""Furnish a room the way it is used (decision P35).

A Room knows its outline, its doors and its windows. Furniture is placed against a wall or in groups with room to walk
round them; nothing stands in a wall, in front of a door or on something else. `furnish(room, use)` returns
[(asset, x, y, z, angle)] in the coordinates of the outline. The rule of the library holds: at angle 0 the back of an
object is towards +y, so an object against a wall looks into the room.
"""
from __future__ import annotations

import json
import math
import pathlib

from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

CAT = json.loads((pathlib.Path(__file__).resolve().parents[2] / "standards/entourage/catalogue.json").read_text())
FOOT = {  # the real footprint, where the library's model is larger or smaller than the object we draw
    "tableRound": (.85, .85), "chair": (.46, .5), "chairCushion": (.46, .5), "chairModernCushion": (.5, .5), "chairDesk": (.56, .56),
    "bookcaseOpen": (.92, .36), "wooden_bookshelf_worn": (1.4, .4), "loungeChair": (.88, .82), "loungeDesignChair": (.88, .82),
    "potted_plant": (.6, .6), "kitchenFridgeLarge": (.8, .75), "kitchenCabinet": (.6, .6), "kitchenSink": (.6, .6),
    "kitchenStove": (.6, .6), "toilet": (.45, .7), "bathroomSink": (.55, .48), "bookcaseClosedWide": (2.02, .6), "loungeSofaLong": (2.6, .96),
    "loungeSofaCorner": (2.6, .96), "washer": (.62, .62), "lampRoundFloor": (.35, .35), "stoolBar": (.36, .36)}


def size(asset):
    return FOOT.get(asset) or tuple(CAT[asset]["size"][:2])


def foot(asset, x, y, angle):
    w, d = size(asset)
    return affinity.translate(affinity.rotate(box(-w / 2, -d / 2, w / 2, d / 2), angle, origin=(0, 0)), x, y)


class Room:
    """outline: [(x, y)]; doors and windows: [((x, y) of the middle, width)]; keep: polygons to leave free."""

    def __init__(self, outline, doors=(), windows=(), keep=(), margin=.04):
        self.poly = Polygon(outline).buffer(0)
        if self.poly.geom_type != "Polygon":
            self.poly = max(self.poly.geoms, key=lambda g: g.area)
        self.poly = self.poly.simplify(.05)
        self.inner = self.poly.buffer(-margin, join_style=2)
        self.items, self.used = [], []
        self.doors, self.windows = [], []
        pts = list(self.poly.exterior.coords)
        if self.poly.exterior.is_ccw is False:
            pts = pts[::-1]
        self.edges = []
        for a, b in zip(pts, pts[1:]):
            L = math.dist(a, b)
            if L < .3:
                continue
            d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
            self.edges.append({"a": a, "b": b, "L": L, "d": d, "n": (-d[1], d[0]), "doors": [], "windows": []})
        best = max(self.edges, key=lambda e: e["L"])
        self.axis = math.degrees(math.atan2(best["d"][1], best["d"][0]))
        self.zones = [k if hasattr(k, "area") else Polygon(k) for k in keep]
        for name, group in (("doors", doors), ("windows", windows)):
            for (p, w) in group:
                e = min(self.edges, key=lambda e: LineString([e["a"], e["b"]]).distance(Point(p)))
                if LineString([e["a"], e["b"]]).distance(Point(p)) > .75:
                    continue
                t = (p[0] - e["a"][0]) * e["d"][0] + (p[1] - e["a"][1]) * e["d"][1]
                e[name].append((t - w / 2, t + w / 2))
                if name == "doors":
                    q = [(t - w / 2 - .12, 0), (t + w / 2 + .12, 0), (t + w / 2 + .12, 1.15), (t - w / 2 - .12, 1.15)]
                    self.zones.append(Polygon([self.at(e, *c) for c in q]))
                    self.doors.append(self.at(e, t, 0))
                else:
                    self.windows.append(self.at(e, t, 0))
        c = self.poly.representative_point()
        if self.doors:                                   # the way in: from each door to the middle of the room
            m = self.poly.centroid if self.poly.contains(self.poly.centroid) else c
            for d in self.doors:
                self.zones.append(LineString([d, (d[0] + (m.x - d[0]) * .35, d[1] + (m.y - d[1]) * .35)]).buffer(.42, cap_style=2))

    @staticmethod
    def at(e, t, off):
        return (e["a"][0] + e["d"][0] * t + e["n"][0] * off, e["a"][1] + e["d"][1] * t + e["n"][1] * off)

    @staticmethod
    def facing(n):
        """The angle at which an object looks along n."""
        return math.degrees(math.atan2(n[0], -n[1]))

    def free(self, p, gap=.0, zones=True):
        if not self.inner.buffer(.02).contains(p):
            return False
        q = p.buffer(gap) if gap else p
        return not any(q.intersects(u) for u in self.used) and not (zones and any(q.intersects(z) for z in self.zones))

    def put(self, asset, x, y, angle, z=0.0, solid=True):
        self.items.append((asset, round(x, 3), round(y, 3), z, round(angle, 1)))
        if solid:
            self.used.append(foot(asset, x, y, angle).buffer(-.01))

    # -- against the walls

    def order(self, prefer="solid"):
        """Walls from best to worst: `solid` (no window), `window`, `far` (from the doors), `door` (the door's own wall)."""
        def key(e):
            m = self.at(e, e["L"] / 2, 0)
            far = min((math.dist(m, d) for d in self.doors), default=0)
            glazed = sum(b - a for a, b in e["windows"]) / e["L"]
            if prefer == "solid":
                return (glazed > .15, len(e["doors"]) > 0, -e["L"])
            if prefer == "window":
                return (glazed < .05, -e["L"])
            if prefer == "far":
                return (len(e["doors"]) > 0, -far)
            return (len(e["doors"]) == 0, -e["L"])
        return sorted(self.edges, key=key)

    def row(self, assets, n=99, prefer="solid", gap=.02, tall=None, front=.7, walls=None, off=.03, corner=.06, group=None):
        """Objects side by side along the walls. assets: one name or a list to repeat; `front`: free depth to use them;
        `group`: stop after the first wall that takes that many. Returns how many were placed."""
        assets = [assets] if isinstance(assets, str) else list(assets)
        done = 0
        for e in self.order(prefer)[:walls or 99]:
            t, here = corner, 0
            while done < n and t < e["L"]:
                a = assets[done % len(assets)]
                w, d = size(a)
                high = tall if tall is not None else CAT[a]["size"][2] > 1.25
                if t + w > e["L"] - corner:
                    break
                x, y = self.at(e, t + w / 2, d / 2 + off)
                ang = self.facing(e["n"])
                blocked = any(b > t - .02 and c < t + w + .02 for c, b in e["doors"]) or \
                    high and any(b > t + .05 and c < t + w - .05 for c, b in e["windows"])
                use = affinity.translate(affinity.rotate(box(-w / 2, -d / 2 - front, w / 2, d / 2), ang, origin=(0, 0)), x, y)
                if not blocked and self.free(foot(a, x, y, ang)) and not any(use.intersects(u) for u in self.used):
                    self.put(a, x, y, ang)
                    if front > .3:
                        self.used.append(affinity.scale(use, .96, .96))
                    t += w + gap
                    done, here = done + 1, here + 1
                else:
                    t += .1
            if done >= n or group and here >= group:
                break
        return done

    # -- free-standing groups

    def group(self, parts, x, y, angle, gap=0.0, zones=True):
        """parts: [(asset, dx, dy, turn[, z])] round the group's own middle; placed only if all of it fits."""
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        placed = [(p[0], x + p[1] * c - p[2] * s, y + p[1] * s + p[2] * c, angle + p[3], p[4] if len(p) > 4 else 0.0) for p in parts]
        hard = [q for q in placed if not q[0].startswith("rug")] or placed
        solid = unary_union([foot(a, px, py, an) for a, px, py, an, z in hard if z < .3])
        hull = solid.convex_hull
        if not self.free(hull, gap, zones):
            return False
        for a, px, py, an, z in placed:
            self.put(a, px, py, an, z, solid=False)
        self.used.append(hull.buffer(max(0, gap - .05)))
        return True

    def grid(self, parts, pitch, n=99, turn=0.0, gap=.0, edge=.35, zones=True, alternate=None, along=None):
        """Groups on a regular grid aligned with the room, centred between its walls."""
        ax = self.axis if along is None else along
        local = affinity.rotate(self.poly, -ax, origin=(0, 0))
        x0, y0, x1, y1 = local.bounds
        px, py = pitch
        W, H = x1 - x0 - 2 * edge, y1 - y0 - 2 * edge
        nx, ny = max(1, int(W // px)), max(1, int(H // py))
        c, s = math.cos(math.radians(ax)), math.sin(math.radians(ax))
        done = 0
        for j in range(ny):
            for i in range(nx):
                if done >= n:
                    return done
                lx = x0 + edge + W * (i + .5) / nx
                ly = y0 + edge + H * (j + .5) / ny
                parts_ = alternate if alternate and (i + j) % 2 else parts
                done += self.group(parts_, lx * c - ly * s, lx * s + ly * c, ax + turn, gap, zones)
        return done

    def middle(self, parts, turn=0.0, gap=.5, tries=(0, .5, -.5, 1, -1, 1.6, -1.6, 2.4, -2.4)):
        """One group near the middle of the room, moved until it fits."""
        m = self.poly.centroid if self.poly.contains(self.poly.centroid) else self.poly.representative_point()
        c, s = math.cos(math.radians(self.axis)), math.sin(math.radians(self.axis))
        for g in (gap, gap / 2, 0):
            for q in (0, 90):
                for dx in tries:
                    for dy in tries:
                        if self.group(parts, m.x + dx * c - dy * s, m.y + dx * s + dy * c, self.axis + turn + q, g):
                            return True
        return False

    def counter(self, n=3):
        """A counter with room for the staff behind it, and their units on the wall."""
        w = size("kitchenBar")[0]
        for k in range(n, 0, -1):
            for e in self.order("far"):
                span = k * w
                t = e["L"] / 2 - span / 2
                for t0 in (.9, e["L"] - span - .9, t):
                    if t0 < .05 or t0 + span > e["L"] - .05:
                        continue
                    area = Polygon([self.at(e, t0 - .0, .02), self.at(e, t0 + span, .02), self.at(e, t0 + span, 3.0), self.at(e, t0, 3.0)])
                    if any(b > t0 - .1 and a < t0 + span + .1 for a, b in e["doors"]) or not self.free(area):
                        continue
                    ang = self.facing(e["n"])
                    for i in range(k):
                        self.put("kitchenBar", *self.at(e, t0 + w * (i + .5), 2.0), ang, solid=False)
                    for i in range(int(span // .6)):
                        self.put(("kitchenCabinet", "kitchenSink", "kitchenCabinet", "kitchenStove")[i % 4], *self.at(e, t0 + .3 + .6 * i, .33), ang, solid=False)
                    self.used.append(area)
                    return k
        return 0

    def dress(self, use):
        """What hangs on the bare walls: timber slats, pictures or pin boards, between the doors, windows and tall units."""
        what = {"cafe": "slat_panel", "bar": "slat_panel", "library": "slat_panel", "lounge": "slat_panel", "reception": "slat_panel",
                "studio": "slat_panel", "lobby": "slat_panel", "seats": "slat_panel", "bakery": "slat_panel", "dining": "picture", "treatment": "picture", "waiting": "picture", "office": "pin_board", "study": "picture", "classroom": "pin_board", "homework": "pin_board",
                "childcare": "pin_board", "meeting": "slat_panel", "workshop": "pin_board", "kitchen": "picture", "consult": "picture",
                "physio": "picture", "gym": "picture", "living": "picture", "bedroom": "picture", "spin": "slat_panel", "mats": "slat_panel", "home": "picture"}.get(use)
        if not what:
            return
        w = {"picture": 1.0, "pin_board": 2.4, "slat_panel": 1.2}[what]
        tall = [foot(a, x, y, t).buffer(.03) for a, x, y, z, t in self.items if CAT[a]["size"][2] > 1.2 and a != "chairDesk"]
        k = 0
        for e in self.order("solid")[:3]:
            t, runs, run = .15, [], []
            while t + w < e["L"] - .1:
                x, y = self.at(e, t + w / 2, .035)
                q = foot(what if what != "picture" else "picture_a", x, y, self.facing(e["n"])).buffer(.02)
                bad = any(b > t - .12 and c < t + w + .12 for c, b in e["doors"] + e["windows"]) or any(q.intersects(u) for u in tall)
                if bad:
                    t += .1
                    if run:
                        runs.append(run)
                        run = []
                    continue
                run.append((x, y))
                t += w + {"picture": .5, "pin_board": .9, "slat_panel": 0}[what]
            runs += [run] if run else []
            for run in runs:
                run = run if what == "slat_panel" else run[:4 if what == "picture" else 2]
                for x, y in run:
                    name = what if what != "picture" else ("picture_a", "picture_b")[k % 2]
                    self.put(name, x, y, self.facing(e["n"]), solid=False)
                    k += 1
            if k > 14:
                break

    def plant(self, n=1):
        """Plants in free corners."""
        for i, e in enumerate(self.edges * 2):
            if n <= 0:
                break
            x, y = self.at(e, .42 if i < len(self.edges) else e["L"] - .42, .42)
            if self.free(foot("potted_plant", x, y, 0)):
                self.put("potted_plant", x, y, 37 * i)
                n -= 1


# ---------------------------------------------------------------- groups (dx, dy, turn): an object at turn t looks to -y turned by t

def table_for(n, table="table", chair="chair"):
    """A table with chairs that look at it."""
    w, d = size(table)
    out = [(table, 0, 0, 0)]
    if table == "tableRound":
        r = w / 2 + .24
        for k in range(n):
            a = 360 * k / n + 45
            out.append((chair, r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), a - 90))      # it looks at the middle
        return out
    side = (n + 1) // 2 if n < 7 else (n - 2 + 1) // 2
    for k in range(side):
        x = -w / 2 + w * (k + .5) / side
        out += [(chair, x, d / 2 + .17, 0), (chair, x, -d / 2 - .17, 180)][:2 if n > 1 else 1]
    if n >= 7:
        out += [(chair, w / 2 + .2, 0, -90), (chair, -w / 2 - .2, 0, 90)]
    return out


def desks(n=4, screen=True):
    """n desks face to face in two rows, each with its chair and screen."""
    out = []
    for k in range((n + 1) // 2):
        x = 1.42 * (k - ((n + 1) // 2 - 1) / 2)
        for s, t in ((1, 0), (-1, 180)):
            if len(out) >= n * (3 if screen else 2):
                break
            out += [("desk", x, s * .36, t), ("chairDesk", x, s * .95, t)]
            if screen:
                out.append(("computerScreen", x, s * .16, t + 180, .74))
    return out


SOFAS = [("rugRectangle", 0, 0, 0), ("loungeSofa", 0, 1.15, 0), ("tableCoffee", 0, .15, 0), ("loungeChair", -.75, -1.05, 180),
         ("loungeChair", .75, -1.05, 180)]
SOFAS2 = [("rugRectangle", 0, 0, 0), ("loungeDesignSofa", 0, 1.1, 0), ("tableCoffee", 0, 0, 0), ("loungeDesignSofa", 0, -1.1, 180)]


# ---------------------------------------------------------------- rooms by use

def furnish(r: Room, use: str, n: int | None = None, dress: bool = True):
    A = r.poly.area
    if use == "cafe":
        r.counter(3 if A > 70 else 2)
        r.grid(table_for(4, "tableRound", "chairModernCushion"), (2.5, 2.4), n or max(4, int(A / 9)), gap=.12, alternate=table_for(2, "tableRound", "chairModernCushion"))
        r.plant(2)
    elif use == "bar":
        r.counter(3)
        r.grid(table_for(3, "tableRound", "chairModernCushion"), (2.4, 2.3), n or int(A / 9), gap=.1)
    elif use == "bedroom":
        if not r.row("bedDouble" if A > 11 else "bedSingle", n or 1, "solid", front=.55, tall=False, corner=.35):
            r.row("bedSingle", 1, "solid", front=.4, tall=False)
        r.row("bookcaseClosedWide", 1, "solid", front=.6)
        r.row(["desk"], 1, "window" if r.windows else "solid", front=.7, tall=False)
    elif use == "bath":
        r.row("shower", 1, "solid", front=.6, tall=True)
        r.row("toilet", 1, "solid", front=.6)
        r.row("bathroomSink", 1 if A < 9 else 2, "solid", gap=.3, front=.6)
        r.row("washer", 1, "solid", front=.6)
    elif use == "living":                                # kitchen on the wall, a table, the sofa by the balcony
        r.row(["kitchenFridgeLarge", "kitchenCabinet", "kitchenSink", "kitchenCabinet", "kitchenStove", "kitchenCabinet"], 6, "far", gap=0, front=1.0, group=5)
        r.middle(table_for(4, "table", "chair"), gap=.3)
        r.middle([("rugRectangle", 0, 0, 0), ("loungeSofa", 0, .95, 0), ("tableCoffee", 0, -.1, 0)], gap=.15, tries=(0, -1, 1, -1.8, 1.8, -2.6, 2.6, -3.2, 3.2))
        r.row("cabinetTelevision", 1, "solid", front=.5, tall=False)
        r.row("bookcaseOpen", 2, "solid", front=.6)
        r.plant(1)
    elif use == "terrace":
        r.grid(table_for(4, "tableRound", "chairModernCushion"), (3.0, 3.0), n or 99, gap=.15, alternate=table_for(2, "tableRound", "chairModernCushion"))
    elif use == "loungers":
        r.grid([("sun_lounger", 0, 0, 0)], (1.3, 2.6), n or 99, gap=.15)
    elif use == "library":
        r.row("wooden_bookshelf_worn", n or max(6, int(A / 9)), "solid", front=1.0, tall=True)
        r.grid(table_for(6, "tableCross", "chair"), (4.6, 3.6), max(1, int(A / 26)), gap=.45)
        r.row(["loungeChair", "sideTable"], 6, "window", gap=.12, front=.5, walls=1)
        r.plant(2)
    elif use == "study":
        r.row("bookcaseOpen", max(3, int(A / 14)), "solid", front=.9)
        r.grid(table_for(6, "tableCross", "chair"), (4.0, 3.2), n or 99, gap=.4)
    elif use == "classroom":
        r.row(["bookcaseClosedWide"], 2, "solid", front=.8, walls=1)
        r.grid([("desk", 0, -.3, 0), ("chair", -.35, .3, 0), ("chair", .35, .3, 0)], (2.15, 1.75), n or max(4, int(A / 5)), gap=.05, edge=.9)
    elif use == "office":
        r.row("bookcaseClosedWide", max(1, int(A / 40)), "solid", front=.8, walls=2)
        if A > 110:                                      # a big floor: a table to meet and a corner to talk
            r.middle(table_for(8, "tableCross", "chairCushion"), gap=.35)
            r.middle(SOFAS2, gap=.2, tries=(3, -3, 5, -5, 7, -7, 0, 1.6, -1.6))
        r.grid(desks(4), (4.4, 3.7), n or max(1, int(A / 17)), gap=.4)
        r.plant(1 + int(A > 60) * 2)
    elif use == "studio":                                # a small company: desks, a meeting table, a corner to talk
        r.row("bookcaseClosedWide", max(1, int(A / 60)), "solid", front=.8, walls=2)
        r.grid(desks(6), (6.4, 4.2), n or max(1, int(A / 36)), gap=.45)
        r.middle(table_for(8, "tableCross", "chairCushion"), gap=.3)
        r.middle(SOFAS2, gap=.2)
        r.plant(3)
    elif use == "meeting":
        r.middle(table_for(8, "tableCross", "chairCushion"), gap=.6)
        r.row("cabinetTelevision", 1, "solid", front=.6)
        r.plant(1)
    elif use == "lounge":
        k = r.grid(SOFAS, (4.4, 4.4), n or max(1, int(A / 26)), gap=.35)
        if not k:
            r.middle(SOFAS, gap=.2)
        r.row("bookcaseOpen", 3, "solid", front=.8, walls=1)
        r.plant(2)
    elif use == "consult":
        r.row("exam_couch", 1, "solid", front=.8)
        r.middle([("desk", 0, 0, 0), ("chairDesk", 0, .62, 0), ("computerScreen", .35, 0, 180, .74), ("chair", -.35, -.68, 180), ("chair", .35, -.68, 180)], gap=.35)
        r.row("bookcaseClosedWide", 1, "solid", front=.8)
        r.row("bathroomSink", 1, "solid", front=.6)
    elif use == "physio":
        r.grid([("exam_couch", 0, 0, 0)], (2.6, 3.2), n or max(2, int(A / 14)), gap=.5)
        r.row("bookcaseClosedWide", 2, "solid", front=.8, walls=2)
        r.row("bathroomSink", 1, "solid", front=.6)
    elif use == "reception":
        r.middle([("reception_desk", 0, 0, 0), ("chairDesk", -.4, .75, 0), ("chairDesk", .6, .75, 0)], gap=.6)
        r.row("chairCushion", n or 8, "window", gap=.08, front=.8, tall=False)
        r.plant(2)
    elif use == "waiting":
        r.row("loungeDesignSofa", n or 4, "solid", gap=.3, front=.9, tall=False)
        r.plant(2)
    elif use == "seats":                                 # a public waiting hall: a desk, rows of chairs
        r.middle([("reception_desk", 0, 0, 0), ("chairDesk", -.4, .75, 0), ("chairDesk", .6, .75, 0)], gap=.8, tries=(0, 4, -4, 6, -6, 8, -8))
        r.grid([("chairCushion", .6 * (i - 2), 0, 0) for i in range(5)], (4.3, 1.75), n or max(3, int(A / 11)), gap=.25)
        r.plant(4)
    elif use == "dining":
        r.row(["kitchenFridgeLarge", "kitchenCabinet", "kitchenSink", "kitchenCabinet", "kitchenStove", "kitchenCabinet"], 12, "solid", gap=0, front=1.2, walls=1)
        r.grid(table_for(8, "tableCross", "chair"), (4.3, 2.9), n or 99, gap=.2)
        r.plant(2)
    elif use == "bakery":
        r.counter(3)
        r.row("bookcaseOpen", 5, "solid", gap=.05, front=.9, walls=2)
        r.grid(table_for(2, "tableRound", "chairModernCushion"), (2.6, 2.2), n or 8, gap=.12)
    elif use == "market":
        r.grid([("market_stall", 0, 0, 0)], (3.5, 3.1), n or 6, gap=.2, edge=.9)
        r.row("bookcaseOpen", 5, "solid", gap=.05, front=.6, walls=2)
        r.row("kitchenBar", 1, "door", front=.8)
    elif use == "lobby":
        r.middle([("reception_desk", 0, 0, 0), ("chairDesk", -.4, .75, 0), ("chairDesk", .6, .75, 0)], gap=.7, tries=(0, 1.6, -1.6, 3, -3))
        r.grid(SOFAS, (5.0, 4.4), n or 5, gap=.35)
        r.plant(6)
    elif use == "post":
        r.row("lockers", n or 14, "solid", gap=0, front=1.1)
        r.middle([("tableCross", 0, 0, 0)], gap=.8)
    elif use == "treatment":
        r.row("exam_couch", 1, "solid", front=.8)
        r.row("bookcaseClosedWide", 1, "solid", front=.8)
        r.row(["bathroomSink", "chair"], 2, "solid", gap=.4, front=.6)
    elif use == "nurse":
        r.row(["desk"], 2, "solid", gap=.3, front=.9, tall=False)
        r.row("steel_frame_shelves_01", 2, "solid", gap=.02, front=.9)
        r.row("bathroomSink", 1, "solid", front=.6)
    elif use == "changing":
        r.row("lockers", n or max(2, int(A / 9)), "solid", gap=0, front=1.1)
        r.grid([("flat_bench", 0, 0, 0)], (2.6, 2.4), max(1, int(A / 12)), gap=.55)
    elif use == "gym":
        r.row("treadmill", 6, "window", gap=.45, front=.5, walls=1, off=.15, tall=False)
        r.row("weight_rack", 2, "solid", gap=.4, front=1.6)
        r.grid([("spin_bike", 0, 0, 0)], (1.5, 2.0), 8, gap=.3)
    elif use == "spin":
        r.grid([("spin_bike", 0, 0, 0)], (1.55, 1.9), n or max(6, int(A / 4.2)), gap=.25, edge=.8)
    elif use == "mats":
        r.grid([("rugRectangle", 0, 0, 90)], (2.0, 3.0), n or max(4, int(A / 8)), gap=.1, edge=.9)
    elif use == "shop":
        r.row("bookcaseOpen", n or max(4, int(A / 9)), "solid", gap=.05, front=.9, walls=3)
        r.grid([("tableCross", 0, 0, 0)], (4.0, 3.0), max(1, int(A / 30)), gap=.7)
        r.row("kitchenBar", 1, "door", front=1.0)
        r.plant(1)
    elif use == "workshop":
        r.row("steel_frame_shelves_01", max(3, int(A / 25)), "solid", gap=.03, front=.9, walls=2)
        r.grid([("work_table", 0, 0, 0), ("stoolBar", -.6, .75, 0), ("stoolBar", .6, .75, 0), ("stoolBar", -.6, -.75, 180), ("stoolBar", .6, -.75, 180)],
               (3.7, 3.2), n or max(1, int(A / 17)), gap=.45)
        r.row("bookcaseClosedWide", max(1, int(A / 60)), "solid", front=.8)
    elif use == "store":
        r.row("steel_frame_shelves_01", n or max(3, int(A / 6)), "solid", gap=.02, front=.9)
    elif use == "kitchen":
        r.row(["kitchenFridgeLarge", "kitchenCabinet", "kitchenSink", "kitchenCabinet", "kitchenStove", "kitchenCabinet"], 6, "solid", gap=0, front=1.0, walls=2)
        r.grid(table_for(6, "table", "chair"), (4.2, 3.4), n or max(1, int(A / 24)), gap=.35)
        r.plant(1)
    elif use == "laundry":
        r.row("washer", n or 6, "solid", gap=.03, front=1.0, tall=False)
        r.middle([("table", 0, 0, 0)], gap=.6)
        r.row("bookcaseClosedWide", 1, "solid", front=.8)
    elif use == "exhibition":
        r.grid([("tableCross", 0, 0, 0)], (3.8, 3.0), n or max(2, int(A / 18)), gap=.5)
        r.row("flat_bench", 2, "window", gap=1.0, front=.8, tall=False)
    elif use == "homework":
        r.grid(table_for(4, "table", "chair"), (3.6, 3.0), n or 99, gap=.35)
        r.row("bookcaseOpen", 4, "solid", front=.9)
        r.plant(2)
    elif use == "childcare":
        r.row("bookcaseOpen", 4, "solid", front=.9)
        r.row("bookcaseClosedWide", 2, "solid", front=.8, walls=2)
        r.grid([("rugRound", 0, 0, 0)], (5.0, 5.0), 3 if A > 120 else 2, gap=.2)
        r.grid(table_for(4, "tableRound", "chairModernCushion"), (3.0, 3.0), max(2, int(A / 16)), gap=.3)
    elif use == "toilets":
        r.row("wc_cubicle", n or max(2, int(A / 7)), "solid", gap=0, front=1.0, tall=True)
        r.row("washbasins", max(1, int(A / 24)), "door", gap=.2, front=.8)
    elif use == "showers":                               # lockers and benches in the middle, wet places on the walls
        r.row("wc_cubicle", max(1, int(A / 45)), "solid", gap=0, front=1.0, tall=True)
        r.row("shower_cubicle", n or max(3, int(A / 14)), "solid", gap=0, front=1.0, tall=True)
        r.row("washbasins", 1, "solid", gap=.2, front=.8)
        r.row("lockers", max(2, int(A / 18)), "solid", gap=0, front=1.2)
        r.grid([("flat_bench", 0, 0, 0)], (2.8, 2.6), max(1, int(A / 14)), gap=.5)
    elif use == "bikes":
        r.row("bike_rack", n or max(1, int(A / 14)), "solid", gap=.2, front=1.2, tall=False)
        r.grid([("bike_rack", 0, 0, 0)], (5.0, 3.2), max(0, int(A / 24)), gap=.5)
    if dress:
        r.dress(use)
    return r.items
