"""Site data for a project: OpenStreetMap features and a terrain grid around an anchor (decision P28).

    pixi run python -I tools/geo/site.py projects/<slug>/site LAT LON RADIUS_M

Writes, in the project's `site/` folder:
- osm.json: the raw Overpass answer (© OpenStreetMap contributors, ODbL 1.0)
- dem.json: Copernicus GLO-90 heights from the Open-Meteo elevation API on a grid
- site.json: everything in local metres: x east, y north (UTM 21S grid, EPSG:32721), origin at the anchor
  rounded to the metre; buildings (outline, height, levels, name), streets (centre line, kind, width),
  railways, areas (parks, squares, beaches, water, landuse), trees, the land/water split from the
  coastline, and the georeferencing values for NicBim (eastings, northings, true north).
"""
from __future__ import annotations

import json
import math
import pathlib
import sys
import time
import urllib.parse
import urllib.request

import numpy as np
from pyproj import Proj, Transformer
from shapely.geometry import LineString, Point, Polygon, box, mapping
from shapely.ops import polygonize, unary_union

UA = {"User-Agent": "nicbim-poc-projects/1.0 (site data)"}
OVERPASS = "https://overpass-api.de/api/interpreter"
TO_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32721", always_xy=True)
LEVEL_HEIGHT = 3.1

STREET_WIDTH = {"motorway": 22, "trunk": 20, "primary": 18, "secondary": 15, "tertiary": 12, "residential": 10,
                "unclassified": 9, "living_street": 7, "service": 5, "pedestrian": 8, "footway": 3,
                "cycleway": 2.5, "path": 2, "steps": 3, "track": 4}


def fetch(url: str, data: bytes | None = None) -> bytes:
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, data=data, headers=UA)
            with urllib.request.urlopen(req, timeout=180) as r:
                return r.read()
        except Exception:  # noqa: BLE001 - the public APIs throttle: wait and retry
            time.sleep(20 * (attempt + 1))
    raise RuntimeError(f"could not fetch {url}")


def overpass(south, west, north, east) -> dict:
    b = f"{south},{west},{north},{east}"
    q = f"""[out:json][timeout:120];
(
  way["building"]({b}); relation["building"]({b}); way["building:part"]({b});
  way["highway"]({b}); way["area:highway"]({b});
  way["railway"]({b});
  way["landuse"]({b}); relation["landuse"]({b});
  way["leisure"]({b}); relation["leisure"]({b});
  way["natural"]({b}); relation["natural"]({b}); node["natural"="tree"]({b});
  way["place"="square"]({b}); way["amenity"]({b}); way["man_made"]({b}); way["waterway"]({b});
  way["barrier"="wall"]({b}); node["historic"]({b}); way["historic"]({b});
);
out body geom;"""
    return json.loads(fetch(OVERPASS, urllib.parse.urlencode({"data": q}).encode()))


def heights(lats, lons) -> list:
    out = []
    for i in range(0, len(lats), 100):
        url = ("https://api.open-meteo.com/v1/elevation?latitude=" + ",".join(f"{v:.6f}" for v in lats[i:i + 100])
               + "&longitude=" + ",".join(f"{v:.6f}" for v in lons[i:i + 100]))
        out += json.loads(fetch(url))["elevation"]
        time.sleep(2.0)
    return out


def _number(value, default=None):
    try:
        return float(str(value).split()[0].replace(",", "."))
    except (TypeError, ValueError, IndexError):
        return default


def main(folder: pathlib.Path, lat: float, lon: float, radius: float) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    e0, n0 = TO_UTM.transform(lon, lat)
    e0, n0 = round(e0), round(n0)
    to_ll = Transformer.from_crs("EPSG:32721", "EPSG:4326", always_xy=True)
    lon_w, lat_s = to_ll.transform(e0 - radius, n0 - radius)
    lon_e, lat_n = to_ll.transform(e0 + radius, n0 + radius)
    raw_path = folder / "osm.json"
    if raw_path.exists():
        osm = json.loads(raw_path.read_text())
    else:
        osm = overpass(lat_s, lon_w, lat_n, lon_e)
        raw_path.write_text(json.dumps(osm))

    def local(lonv, latv):
        x, y = TO_UTM.transform(lonv, latv)
        return [round(x - e0, 2), round(y - n0, 2)]

    def ring(geom):
        return [local(p["lon"], p["lat"]) for p in geom]

    buildings, streets, rails, areas, trees, coast, historic = [], [], [], [], [], [], []
    for el in osm["elements"]:
        tags = el.get("tags", {})
        if el["type"] == "node":
            if tags.get("natural") == "tree":
                trees.append(local(el["lon"], el["lat"]))
            elif "historic" in tags:
                historic.append({"at": local(el["lon"], el["lat"]), "name": tags.get("name", ""), "kind": tags["historic"]})
            continue
        if el["type"] == "relation":
            outers = [ring(m["geometry"]) for m in el.get("members", []) if m.get("role") == "outer" and "geometry" in m]
            polys = list(polygonize([LineString(o) for o in outers if len(o) > 1]))
            shapes = [[list(c) for c in p.exterior.coords] for p in polys if p.area > 1]
            if not shapes:
                continue
        else:
            if "geometry" not in el:
                continue
            pts = ring(el["geometry"])
            shapes = [pts]
        closed = el["type"] == "relation" or (len(shapes[0]) > 3 and shapes[0][0] == shapes[0][-1])
        if "building" in tags or "building:part" in tags:
            levels = _number(tags.get("building:levels"))
            h = _number(tags.get("height"))
            if h is None:
                h = (levels or 4) * LEVEL_HEIGHT + (1.5 if levels else 0)
            base = _number(tags.get("min_height"), 0.0)
            for s in shapes:
                if len(s) >= 4:
                    buildings.append({"outline": s, "height": round(h, 2), "base": base, "levels": levels,
                                      "name": tags.get("name", ""), "kind": tags.get("building") or tags.get("building:part"),
                                      "part": "building:part" in tags, "id": el["id"]})
        elif "highway" in tags and not closed and tags["highway"] in STREET_WIDTH:
            width = _number(tags.get("width"), STREET_WIDTH[tags["highway"]])
            streets.append({"line": shapes[0], "kind": tags["highway"], "width": width, "name": tags.get("name", ""),
                            "bridge": tags.get("bridge") == "yes", "tunnel": tags.get("tunnel") == "yes"})
        elif "railway" in tags and not closed:
            rails.append({"line": shapes[0], "kind": tags["railway"], "name": tags.get("name", "")})
        elif tags.get("natural") == "coastline":
            coast.append(shapes[0])
        elif tags.get("natural") == "tree_row":
            for p in shapes[0]:
                trees.append(p)
        elif closed:
            kind = (tags.get("leisure") or tags.get("landuse") or tags.get("natural") or tags.get("place")
                    or tags.get("amenity") or tags.get("man_made") or tags.get("area:highway") or tags.get("historic") or "")
            for s in shapes:
                areas.append({"outline": s, "kind": kind, "name": tags.get("name", ""),
                              "tags": {k: v for k, v in tags.items() if k in ("leisure", "landuse", "natural", "place",
                                                                            "amenity", "man_made", "surface")}})
        elif "historic" in tags:
            historic.append({"line": shapes[0], "name": tags.get("name", ""), "kind": tags["historic"]})

    # land and water: the coastline has land on its left
    frame = box(-radius, -radius, radius, radius)
    land = frame
    if coast:
        lines = unary_union([LineString(c) for c in coast] + [frame.exterior])
        pieces = list(polygonize(lines))
        keep = []
        for piece in pieces:
            if not piece.intersects(frame):
                continue
            water = False
            for c in coast:
                for a, b in zip(c, c[1:]):
                    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                    dx, dy = b[0] - a[0], b[1] - a[1]
                    n = math.hypot(dx, dy) or 1
                    right = Point(mid[0] + dy / n * 0.5, mid[1] - dx / n * 0.5)  # the sea side
                    if piece.contains(right):
                        water = True
                        break
                if water:
                    break
            if not water:
                keep.append(piece)
        land = unary_union(keep).intersection(frame) if keep else frame

    # terrain grid (Copernicus GLO-90 through Open-Meteo): every 45 m (the data is 90 m)
    dem_path = folder / "dem.json"
    step = 45.0
    xs = np.arange(-radius, radius + 1e-6, step)
    if dem_path.exists():
        dem = json.loads(dem_path.read_text())
    else:
        grid = [(x, y) for y in xs for x in xs]
        lls = [to_ll.transform(e0 + x, n0 + y) for x, y in grid]
        z = heights([p[1] for p in lls], [p[0] for p in lls])
        dem = {"step": step, "xs": xs.tolist(), "z": z}
        dem_path.write_text(json.dumps(dem))

    p = Proj("EPSG:32721")
    factors = p.get_factors(lon, lat)
    site = {
        "anchor": {"lat": lat, "lon": lon, "eastings": e0, "northings": n0, "epsg": 32721,
                   "true_north": round(-factors.meridian_convergence, 4), "radius": radius},
        "attribution": "© OpenStreetMap contributors (ODbL 1.0); terrain: Copernicus GLO-90 via Open-Meteo",
        "buildings": buildings, "streets": streets, "rails": rails, "areas": areas, "trees": trees,
        "historic": historic, "coast": coast,
        "land": mapping(land) if not land.is_empty else None,
        "dem": dem,
    }
    (folder / "site.json").write_text(json.dumps(site))
    print(f"{folder}: {len(buildings)} buildings, {len(streets)} streets, {len(rails)} rails, {len(areas)} areas, "
          f"{len(trees)} trees, coast {len(coast)}, anchor E {e0} N {n0}")


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]))
