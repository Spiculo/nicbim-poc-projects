"""Can people reach and use every room? An audit of a project's IFC export (decision P35).

    pixi run python tools/audit/audit.py model.ifc out_folder [--maps]

For each storey it draws the floor on a 5 cm grid: slabs one can stand on, and what stands in the way between 0.2 m
and 1.9 m above the floor (walls, columns, glass, rails, fixed parts). Doors and openings are the gaps they leave. Then
it walks in from the street with a person 0.66 m wide, and up and down the stairs and ramps it can reach, and reports:

- rooms (IfcSpace) that cannot be reached, or only in part, with and without the furniture in place
- closed places with a floor and no way in (0.8 m2 or more) that no room covers
- furniture in walls, off the floor, in front of a door, or on top of other furniture
- people models left in the file

audit.json holds the findings; --maps writes one picture per storey (green reached, red not reached, blue furniture,
orange furniture with a problem, violet doors).
"""
from __future__ import annotations

import collections
import json
import math
import multiprocessing
import pathlib
import sys

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element as E
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from shapely import affinity
from shapely.geometry import MultiPoint, Polygon
from shapely.ops import unary_union

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[1] / d) for d in ("nbkit", "render")]
import ifcfix  # noqa: E402
from layout import FOOT  # noqa: E402

RES = 0.05
CAT = json.loads((pathlib.Path(__file__).resolve().parents[2] / "standards/entourage/catalogue.json").read_text())
BLOCK = ("IfcWall", "IfcColumn", "IfcCurtainWall", "IfcPlate", "IfcMember", "IfcRailing", "IfcWindow", "IfcBeam", "IfcFooting",
         "IfcBuildingElementProxy", "IfcTransportElement", "IfcCovering", "IfcSlab")
FLOOR = ("IfcSlab", "IfcRamp", "IfcRampFlight", "IfcGeographicElement", "IfcRoof")
UNDER = {"rugRectangle", "rugRound", "slat_panel", "picture_a", "picture_b", "pin_board",
         "detail_parasol_a", "detail_parasol_b"}      # flat on the floor or on a wall
PAIRS = {"flat_bench", "chair", "chairCushion", "chairDesk", "chairModernCushion", "stoolBar", "park_bench", "park_benchcushion"}
LOOSE = {"computerScreen", "books", "televisionModern", "lampRoundFloor", "potted_plant", "kitchenSink", "kitchenStove"}


def shapes(f):
    s = ifcopenshell.geom.settings()
    s.set("use-world-coords", True)
    s.set("mesher-linear-deflection", 0.05)
    keep = [e for e in f.by_type("IfcProduct") if e.Representation and not e.is_a("IfcAnnotation") and not e.is_a("IfcGrid")
            and not e.is_a("IfcOpeningElement")]
    it = ifcopenshell.geom.iterator(s, f, max(2, multiprocessing.cpu_count() - 2), include=keep)
    ok = it.initialize()
    while ok:
        g = it.get()
        yield f.by_id(g.id), np.array(g.geometry.verts, np.float64).reshape(-1, 3), np.array(g.geometry.faces, np.int32).reshape(-1, 3)
        ok = it.next()


def main(path: str, out: str, maps: bool) -> None:
    f = ifcopenshell.open(path)
    ifcfix.repair(f)
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    storeys = sorted(((s.Elevation or 0) / 1000.0, s.Name) for s in f.by_type("IfcBuildingStorey"))
    solids, floors, things, spaces, doors, stairs, people = [], [], [], [], [], [], collections.Counter()
    for e, v, t in shapes(f):
        ty = E.get_type(e)
        tag = (getattr(ty, "Tag", None) or "") if ty is not None else ""
        name = e.Name or ""
        if name.startswith("Context ") or not len(v):
            continue
        st = E.get_container(e) or (E.get_aggregate(e) if e.is_a("IfcSpace") else None)
        rec = {"guid": e.GlobalId, "cls": e.is_a(), "name": name, "tag": tag, "storey": st.Name if st is not None else "",
               "v": v, "t": t, "lo": v.min(0), "hi": v.max(0)}
        status = next((str(ps["Status"]) for ps in E.get_psets(e, psets_only=True).values() if isinstance(ps, dict) and ps.get("Status")), "")
        if "DEMOLISH" in status.upper():
            continue
        if e.is_a("IfcSpace"):
            tri = v[t]
            n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            low = tri[(n[:, 2] < -1e-9) & (tri[:, :, 2].max(1) < rec["lo"][2] + .05)]
            rec["poly"] = unary_union([Polygon(q[:, :2]).buffer(.001) for q in low]) if len(low) else MultiPoint(v[:, :2]).convex_hull
            rec["name"] = e.LongName or e.Name or ""
            spaces.append(rec)
        elif tag in CAT:
            kind = CAT[tag]["kind"]
            if kind == "person":
                people[rec["storey"]] += 1
            elif kind in ("furniture", "street", "plant"):
                rec["poly"] = MultiPoint(v[v[:, 2] < rec["lo"][2] + 1.9][:, :2]).minimum_rotated_rectangle
                if tag in FOOT:                           # the renderer draws it at its real size (tools/nbkit/layout.py)
                    k = min(1.0, math.sqrt(FOOT[tag][0] * FOOT[tag][1] / max(rec["poly"].area, 1e-6)))
                    rec["poly"] = affinity.scale(rec["poly"], k, k)
                things.append(rec)
        elif e.is_a("IfcSanitaryTerminal") or e.is_a("IfcFurniture"):
            rec["poly"] = MultiPoint(v[:, :2]).minimum_rotated_rectangle
            things.append(rec)
        elif e.is_a("IfcDoor"):
            rec["poly"] = MultiPoint(v[:, :2]).minimum_rotated_rectangle
            doors.append(rec)
        elif e.is_a("IfcSlab") and ty is not None and (ty.Name or "").startswith("Step"):
            stairs.append(rec)
            floors.append(rec)
        elif e.is_a("IfcStairFlight") or e.is_a("IfcStair") or e.is_a("IfcRampFlight"):
            stairs.append(rec)
            floors.append(rec)
        elif any(e.is_a(c) for c in FLOOR):
            floors.append(rec)
            if not e.is_a("IfcGeographicElement"):
                solids.append(rec)
        elif any(e.is_a(c) for c in BLOCK):
            solids.append(rec)
    own = [r for r in solids if r["cls"] in ("IfcWall", "IfcColumn", "IfcRailing", "IfcCurtainWall")]
    lo = np.min([r["lo"] for r in own], 0)[:2] - 4
    hi = np.max([r["hi"] for r in own], 0)[:2] + 4
    res = RES if max(hi - lo) < 160 else 0.1
    W, H = int((hi[0] - lo[0]) / res) + 1, int((hi[1] - lo[1]) / res) + 1

    def px(q):
        return [((x - lo[0]) / res, (hi[1] - y) / res) for x, y in q]

    def raster(polys):
        im = Image.new("1", (W, H))
        d = ImageDraw.Draw(im)
        for p in polys:
            for g in getattr(p, "geoms", [p]):
                if g.geom_type == "Polygon" and not g.is_empty:
                    d.polygon(px(g.exterior.coords), fill=1)
        return np.array(im)

    def section(z0, z1, recs):
        """The plan of everything between two heights: triangles that pass through, as filled shadows or lines."""
        im = Image.new("1", (W, H))
        d = ImageDraw.Draw(im)
        for r in recs:
            if r["hi"][2] < z0 or r["lo"][2] > z1:
                continue
            tri = r["v"][r["t"]]
            a, b = tri[:, :, 2].min(1), tri[:, :, 2].max(1)
            for q in tri[(b > z0) & (a < z1)]:
                p = px(q[:, :2])
                d.polygon(p, fill=1, outline=1)
                d.line(p + p[:1], fill=1, width=2)       # a vertical face is a line in plan
        return np.array(im)

    report = {"file": pathlib.Path(path).name, "people": sum(people.values()), "storeys": []}
    ground = [r for r in floors if r["cls"] == "IfcGeographicElement"]
    reached, ways = set(), {id(s) for s in stairs}

    def street(z):
        return any((r["v"][:, 2][(abs(r["v"][:, :2] - (lo + hi) / 2) < (hi - lo) / 2 + 3).all(1)] > z - .6).any()
                   and (r["v"][:, 2][(abs(r["v"][:, :2] - (lo + hi) / 2) < (hi - lo) / 2 + 3).all(1)] < z + .6).any() for r in ground)
    # from the street up, then down: a stair is a way in only when people reach it on the floor before
    first = min(storeys, key=lambda q: (not street(q[0]), abs(q[0])))[0]
    up, down = [q for q in storeys if q[0] >= first], [q for q in storeys if q[0] < first][::-1]
    for z, storey in up + down:
        rooms = [s for s in spaces if s["storey"] == storey or not s["storey"] and abs(s["lo"][2] - z) < .3]
        here = [t for t in things if t["storey"] == storey]
        fl = Image.new("1", (W, H))
        d = ImageDraw.Draw(fl)
        for r in floors:
            street = r["cls"] == "IfcGeographicElement"  # the street slopes: a floor within a step or a ramp of it
            dn, up_ = (1.3, 1.3) if street else (.45, .75)
            if r["hi"][2] < z - dn or r["lo"][2] > z + up_ or r["hi"][0] < lo[0] or r["lo"][0] > hi[0] or r["hi"][1] < lo[1] or r["lo"][1] > hi[1]:
                continue
            tri = r["v"][r["t"]]
            n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            up = n[:, 2] > .6 * np.linalg.norm(n, axis=1)
            zz = tri[:, :, 2]
            for q in tri[up & (zz.max(1) < z + up_) & (zz.min(1) > z - dn)]:
                d.polygon(px(q[:, :2]), fill=1, outline=1)
        floor = np.array(fl)
        if not floor.any():
            continue
        block = section(z + .45, z + 1.9, [s for s in solids if s["cls"] != "IfcSlab" or s["hi"][2] < z + 2.2])
        for dr in doors:                                 # a door is a way through, whatever its frame draws
            if dr["lo"][2] < z + .5 and dr["hi"][2] > z + 1.5:
                c, L = dr["poly"], max(dr["hi"][:2] - dr["lo"][:2])
                ax = np.array(c.exterior.coords) if c.geom_type == "Polygon" else None
                if ax is None or L < .5:
                    continue
                e1, e2 = ax[1] - ax[0], ax[2] - ax[1]
                long, short = (e1, e2) if np.linalg.norm(e1) > np.linalg.norm(e2) else (e2, e1)
                u, w = long / np.linalg.norm(long), short / max(np.linalg.norm(short), 1e-6)
                m, half = np.array(c.centroid.coords[0]), np.linalg.norm(long) / 2 - .04
                dr["axis"], dr["mid"], dr["half"], dr["here"] = w, m, half, storey
                gap = Polygon([m + u * half + w * .32, m - u * half + w * .32, m - u * half - w * .32, m + u * half - w * .32])
                block &= ~raster([gap])
        walk = floor & ~block
        disc = np.hypot(*np.mgrid[-7:8, -7:8]) * res <= .33
        if res > .06:
            disc = np.hypot(*np.mgrid[-4:5, -4:5]) * res <= .32

        def reach(obstacle):
            free = nd.binary_erosion(np.pad(walk & ~obstacle, 1, constant_values=False), disc)[1:-1, 1:-1]
            seed = np.zeros_like(free)
            for s in stairs:
                if id(s) in reached and s["lo"][2] < z + .6 and s["hi"][2] > z - .45:
                    seed |= raster([MultiPoint(s["v"][:, :2]).convex_hull.buffer(.75)])
            if any(g["lo"][2] < z + .5 and g["hi"][2] > z - .5 for g in ground):    # at the street
                rim = np.zeros_like(free)
                rim[:12], rim[-12:], rim[:, :12], rim[:, -12:] = True, True, True, True
                seed |= rim
            lab, k = nd.label(free, np.ones((3, 3)))
            good = np.unique(lab[seed & free])
            r = np.isin(lab, good[good > 0])
            return nd.binary_dilation(r, disc), bool((seed & free).any())
        empty, seeded = reach(np.zeros_like(walk))
        for _ in range(4):                                # flights that leave from what is reached lead on
            new = 0
            for s in stairs:
                if id(s) not in reached and s["lo"][2] < z + .6 and s["hi"][2] > z - .45:
                    if (raster([MultiPoint(s["v"][:, :2]).convex_hull.buffer(.6)]) & empty).any():
                        reached.add(id(s))
                        new += 1
            for s in stairs:                              # the flights of one stair follow each other between floors
                if id(s) not in reached and any(id(q) in reached and min(abs(q["hi"][2] - s["lo"][2]), abs(q["lo"][2] - s["hi"][2])) < .35 and
                                                 MultiPoint(q["v"][:, :2]).convex_hull.buffer(3.1).intersects(MultiPoint(s["v"][:, :2]).convex_hull)
                                                 for q in stairs) and s["lo"][2] < z + 5 and s["hi"][2] > z - 5:
                    reached.add(id(s))
                    new += 1
            if not new:
                break
        full, _ = reach(raster([t["poly"].buffer(-.03) for t in here if t["tag"] not in UNDER and t["tag"] not in PAIRS
                                and t["lo"][2] < z + 1.2 and t["hi"][2] - t["lo"][2] > .25]))
        rec = {"storey": storey, "z": z, "rooms": len(rooms), "way_in": seeded, "no_access": [], "blocked_by_furniture": [],
               "closed": [], "furniture": []}
        cut = [r for r in solids if r["cls"] == "IfcWall" and r["lo"][2] < z + 1 < r["hi"][2]]
        covered = np.zeros_like(walk)
        for s in rooms:
            m = raster([s["poly"]]) & walk
            covered |= raster([s["poly"].buffer(.3)])
            if m.sum() * res * res < .4:
                continue
            a, b = (m & empty).sum() / m.sum(), (m & full).sum() / m.sum()
            c = s["poly"].centroid
            item = {"room": s["name"], "area": round(s["poly"].area, 1), "at": [round(c.x, 1), round(c.y, 1)], "reached": round(float(a), 2)}
            if a < .35:
                rec["no_access"].append(item)
            elif b < .5 * a:
                rec["blocked_by_furniture"].append({**item, "reached": round(float(b), 2)})
        inside = raster([MultiPoint(np.concatenate([r["v"][:, :2] for r in solids if r["cls"] == "IfcWall" and r["lo"][2] < z + 1 < r["hi"][2]] or [np.zeros((1, 2))])).convex_hull])
        lab, k = nd.label(nd.binary_opening(walk & ~empty & ~covered & inside, np.ones((9, 9) if res < .06 else (5, 5))))
        for i in range(1, k + 1):
            a = (lab == i).sum() * res * res
            if a >= .8 and rooms:
                y, x = nd.center_of_mass(lab == i)
                rec["closed"].append({"area": round(float(a), 1), "at": [round(float(lo[0] + x * res), 1), round(float(hi[1] - y * res), 1)]})
        solid = nd.binary_erosion(block, np.ones((3, 3)))
        for i, t in enumerate(here):
            p = t["poly"].buffer(-.05)
            if p.is_empty or t["tag"] in UNDER or t["lo"][2] > z + .3:      # goods on a counter are where they belong
                continue
            m = raster([p])
            n = m.sum()
            if not n:                                     # outside the map: on the plaza or the street
                continue
            why = []
            if (m & solid).sum() / n > (.06 if res < .06 else .3):      # on a coarse map a cabinet that touches a wall shares a pixel with it
                why.append("in a wall")
            if (m & floor).sum() / n < .6 and t["lo"][2] < z + .6:
                why.append("off the floor")
            for dr in doors:
                if dr.get("here") == storey and t["tag"] not in LOOSE:
                    for sg in (-1, 1):
                        c = dr["mid"] + dr["axis"] * sg * .55
                        u = np.array([-dr["axis"][1], dr["axis"][0]])
                        w = dr["axis"]
                        h = dr["half"] * .8
                        zone = Polygon([c + u * h + w * .35, c - u * h + w * .35, c - u * h - w * .35, c + u * h - w * .35])
                        if p.intersection(zone).area > .06:
                            why.append("in front of a door")
                            break
            for o in here[i + 1:]:
                if o["tag"] in UNDER or t["tag"] in LOOSE or o["tag"] in LOOSE:
                    continue
                q = p.intersection(o["poly"]).area
                pair = (t["tag"] in PAIRS) != (o["tag"] in PAIRS)
                if q > (.6 if pair else .12) * min(p.area, o["poly"].area) and min(t["hi"][2], o["hi"][2]) - max(t["lo"][2], o["lo"][2]) > .1:
                    why.append(f"on {o['tag'] or o['name']}")
            if why:
                c = t["poly"].centroid
                t["bad"] = True
                rec["furniture"].append({"what": t["tag"] or t["name"], "guid": t["guid"], "at": [round(c.x, 2), round(c.y, 2)], "why": sorted(set(why))})
        report["storeys"].append(rec)
        if maps:
            im = np.full((H, W, 3), 255, np.uint8)
            im[floor] = (226, 224, 218)
            im[walk & empty] = (186, 220, 178)
            im[walk & ~empty & inside] = (226, 96, 84)
            im[block] = (50, 50, 50)
            pic = Image.fromarray(im)
            dd = ImageDraw.Draw(pic)
            for t in here:
                if t["poly"].geom_type == "Polygon":
                    dd.polygon(px(t["poly"].exterior.coords), outline=(214, 120, 0) if t.get("bad") else (40, 90, 160), fill=(255, 190, 90) if t.get("bad") else None)
            for dr in doors:
                if dr.get("here") == storey and dr["poly"].geom_type == "Polygon":
                    dd.polygon(px(dr["poly"].exterior.coords), fill=(150, 60, 200))
            for s in rooms:
                c = s["poly"].representative_point()
                dd.text(px([(c.x, c.y)])[0], s["name"][:22], fill=(0, 0, 0), anchor="mm")
            pic.save(out / f"{z:+07.2f} {storey.replace('/', '-')}.png")
    (out / "audit.json").write_text(json.dumps(report, indent=1, ensure_ascii=False))
    print(f"== {report['file']}: {report['people']} people models")
    why = collections.Counter(w.split(" on ")[0] if not w.startswith("on ") else "overlapping" for r in report["storeys"] for x in r["furniture"] for w in x["why"])
    for r in report["storeys"]:
        bits = []
        if r["no_access"]:
            bits.append("NO ACCESS: " + ", ".join(f"{x['room']} ({x['area']} m2)" for x in r["no_access"]))
        if r["blocked_by_furniture"]:
            bits.append("blocked by furniture: " + ", ".join(x["room"] for x in r["blocked_by_furniture"]))
        if r["closed"]:
            bits.append("closed places: " + ", ".join(f"{x['area']} m2 at {x['at']}" for x in r["closed"][:6]) + (f" and {len(r['closed']) - 6} more" if len(r["closed"]) > 6 else ""))
        if bits:
            print(f"  {r['storey']} ({r['rooms']} rooms): " + "; ".join(bits))
    print("  furniture:", dict(why), "of", len(things))
    assert math.pi and ways is not None


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], "--maps" in sys.argv)
