"""The city beyond the measured surroundings, out to 3 km, so that a far view does not end at an edge (decision P39).

    pixi run python -I tools/geo/far.py region                       # once: heights, footprints and photo of the bay
    pixi run python -I tools/geo/far.py site projects/<slug>/site    # site/context/far.npz and far.jpg

`region` keeps its files in the download cache (~/poc-downloads/far):
- heights of the 2017-2018 flight (IDEuy): the surface every 2 m and the bare ground every 10 m
- building outlines (Microsoft Global ML Building Footprints, ODbL)
- buildings.json: each outline cut into roof steps, with the height measured in the surface model

`site` writes the part round one site, in the site's local metres (z from the project zero):
- the ground on a grid that gets coarser with the distance, joined to the edge of the near terrain
- the water, and the buildings as blocks (nothing inside the near context, which context.py makes in detail)
- the orthophoto of the same area, 1.5 m for each pixel

These are for the renderer only (tools/render/scene.py): NicBim does not get them.
"""
from __future__ import annotations

import concurrent.futures as cf
import gzip
import json
import math
import os
import pathlib
import sys
import urllib.parse
import urllib.request

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ideuy  # noqa: E402

CACHE = ideuy.CACHE.parent / "far"
BOX = (568700.0, 6133800.0, 576900.0, 6144000.0)          # UTM 21S: the six sites and 3 km round them
REACH = 3000.0                                            # how far the city goes from a site
QUADS = ("210330200", "210330202")                        # the footprint files that hold BOX
INDEX = "https://minedbuildings.z5.web.core.windows.net/global-buildings/dataset-links.csv"
WMS = "https://mapas.ide.uy/geoserver-raster/ows"
NOTE = ("Beyond the measured surroundings: heights and photograph IDEuy (Datos Abiertos Uruguay), outlines Microsoft "
        "Global ML Building Footprints (ODbL)")


def raster(kind: str, res: float) -> np.ndarray:
    """A height raster of BOX, north row first, NaN where there is no data. Only the rows it needs are read."""
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.windows import from_bounds

    path = CACHE / f"{kind}-{res:g}m.npy"
    if path.exists():
        return np.load(path)
    x0, y0, x1, y1 = BOX
    out = np.full((round((y1 - y0) / res), round((x1 - x0) / res)), np.nan, np.float32)
    tiles = [t for t in json.loads((ideuy.CACHE / "index.json").read_text())[kind]
             if min(x1, t["bounds"][2]) - max(x0, t["bounds"][0]) > res and min(y1, t["bounds"][3]) - max(y0, t["bounds"][1]) > res]

    def one(t):
        bx0, by0, bx1, by1 = t["bounds"]
        c0, c1 = math.ceil((max(x0, bx0) - x0) / res), math.floor((min(x1, bx1) - x0) / res)
        r0, r1 = math.ceil((y1 - min(y1, by1)) / res), math.floor((y1 - max(y0, by0)) / res)
        for go in range(4):
            try:
                with rasterio.open("/vsicurl/" + t["url"]) as d:
                    win = from_bounds(x0 + c0 * res, y1 - r1 * res, x0 + c1 * res, y1 - r0 * res, d.transform)
                    a = d.read(1, window=win, out_shape=(r1 - r0, c1 - c0), resampling=Resampling.nearest).astype(np.float32)
                a[(a == t["nodata"]) | (a < -50) | (a > 1000)] = np.nan
                return r0, r1, c0, c1, a
            except Exception as ex:  # noqa: BLE001 - a slow answer: try again
                err = ex
        raise RuntimeError(f"{t['url']}: {err}")

    with cf.ThreadPoolExecutor(8) as pool:
        for k, (r0, r1, c0, c1, a) in enumerate(pool.map(one, tiles)):
            part = out[r0:r1, c0:c1]
            part[np.isnan(part)] = a[np.isnan(part)]
            if k % 15 == 0:
                print(kind, k + 1, "of", len(tiles), flush=True)
    np.save(path, out)
    return out


def footprints() -> list:
    """The building outlines in BOX, in UTM metres."""
    from rasterio.warp import transform

    links = urllib.request.urlopen(INDEX, timeout=60).read().decode()
    x0, y0, x1, y1 = BOX
    out = []
    for q in QUADS:
        path = CACHE / f"ms-{q}.csv.gz"
        if not path.exists():
            url = next(line.split(",")[2] for line in links.splitlines() if line.startswith(f"Uruguay,{q},"))
            urllib.request.urlretrieve(url, path.with_suffix(".part"))
            path.with_suffix(".part").rename(path)
        rings = []
        with gzip.open(path, "rt") as fh:
            for line in fh:
                ring = json.loads(line)["geometry"]["coordinates"][0]
                if -56.26 < ring[0][0] < -56.15 and -34.95 < ring[0][1] < -34.83:
                    rings.append(ring)
        n = [len(r) for r in rings]
        xs, ys = transform("EPSG:4326", "EPSG:32721", [p[0] for r in rings for p in r], [p[1] for r in rings for p in r])
        k = 0
        for m in n:
            ring = list(zip(xs[k:k + m], ys[k:k + m]))
            k += m
            if x0 < ring[0][0] < x1 and y0 < ring[0][1] < y1:
                out.append(ring)
    return out


def region() -> None:
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    from scipy import ndimage as nd
    from shapely.geometry import Polygon

    CACHE.mkdir(parents=True, exist_ok=True)
    res = 2.0
    mds, mdt = raster("mds", res), raster("mdt", 10.0)
    x0, y0, x1, y1 = BOX
    low = mdt.copy()
    hole = np.isnan(low)
    low = low[tuple(nd.distance_transform_edt(hole, return_distances=False, return_indices=True))]
    low = nd.zoom(nd.median_filter(low, 3), 5, order=1)[:mds.shape[0], :mds.shape[1]]
    h = mds - low
    out, lost = [], 0
    for ring in footprints():
        p = Polygon(ring).buffer(0)
        if p.geom_type != "Polygon" or p.area < 30:
            continue
        a, b, c, d = p.bounds
        c0, c1 = max(0, int((a - x0) / res) - 3), min(h.shape[1], int((c - x0) / res) + 4)
        r0, r1 = max(0, int((y1 - d) / res) - 3), min(h.shape[0], int((y1 - b) / res) + 4)
        if c1 - c0 < 3 or r1 - r0 < 3:
            continue
        left, top = x0 + c0 * res, y1 - r0 * res
        mask = rasterize([(p, 1)], out_shape=(r1 - r0, c1 - c0), transform=from_origin(left, top, res, res), fill=0, dtype="uint8") > 0
        part = h[r0:r1, c0:c1]
        ok = mask & np.isfinite(part)
        if ok.sum() < 4:
            lost += 1
            continue
        steps = ideuy._steps(part, mask, p, left, top, res, 2.2) if p.area > 500 and ok.sum() == mask.sum() else []
        if not steps:
            steps = [{"h": round(float(np.percentile(part[ok], 60)), 1), "outline": [[round(x, 1), round(y, 1)] for x, y in p.simplify(.4).exterior.coords], "holes": []}]
        steps = [s for s in steps if s["h"] > 2.0]
        if steps:
            out.append({"at": [round(p.centroid.x, 1), round(p.centroid.y, 1)], "area": round(p.area), "steps": steps})
    (CACHE / "buildings.json").write_text(json.dumps({"note": NOTE, "buildings": out}, separators=(",", ":")))
    print(len(out), "buildings,", sum(len(b["steps"]) for b in out), "roof steps;", lost, "without a height;",
          "highest", max(s["h"] for b in out for s in b["steps"]), "m")


def photo(cx, cy, R, out: pathlib.Path, px=4096) -> None:
    """The orthophoto of the square of half side R round a point, from the IDEuy map service."""
    from PIL import Image

    n = 4
    pic = Image.new("RGB", (px, px))
    for i in range(n):
        for j in range(n):
            bb = (cx - R + 2 * R * i / n, cy + R - 2 * R * (j + 1) / n, cx - R + 2 * R * (i + 1) / n, cy + R - 2 * R * j / n)
            q = urllib.parse.urlencode({"service": "WMS", "version": "1.1.1", "request": "GetMap", "layers": "ortofotos:ortofoto_urbana", "styles": "",
                                        "srs": "EPSG:32721", "bbox": ",".join(f"{v:.2f}" for v in bb), "width": px // n, "height": px // n, "format": "image/jpeg"})
            for go in range(4):
                try:
                    with urllib.request.urlopen(f"{WMS}?{q}", timeout=120) as r:
                        pic.paste(Image.open(r).convert("RGB"), (i * px // n, j * px // n))
                    break
                except Exception:  # noqa: BLE001 - a slow answer: try again
                    if go == 3:
                        raise
    pic.save(out, quality=88)


def site(folder: pathlib.Path) -> None:
    from scipy import ndimage as nd
    from shapely import constrained_delaunay_triangles
    from shapely.geometry import Polygon, box
    from shapely.geometry.polygon import orient

    out = folder / "context"
    a = json.loads((folder / "site.json").read_text())["anchor"]
    cfg = json.loads((folder / "context.json").read_text())
    near = json.loads((out / "terrain.json").read_text())
    E, N_, zero, TR = a["eastings"], a["northings"], near["zero"], float(near["radius"])
    x0, y0, x1, y1 = BOX
    mdt = np.load(CACHE / "mdt-10m.npy")
    wet = np.isnan(mdt) | (nd.median_filter(np.nan_to_num(mdt, nan=-9), 3) < .35)      # no data over the water
    wet = nd.binary_opening(wet, np.ones((3, 3)))
    dry = mdt[tuple(nd.distance_transform_edt(np.isnan(mdt), return_distances=False, return_indices=True))]
    dry = nd.gaussian_filter(dry, 1.0)

    def at(grid, x, y):
        """The value of a 10 m grid at local points; beyond the data, that of its edge."""
        c = np.clip(((np.asarray(x) + E - x0) / 10).astype(int), 0, grid.shape[1] - 1)
        r = np.clip(((y1 - np.asarray(y) - N_) / 10).astype(int), 0, grid.shape[0] - 1)
        return grid[r, c]

    # the ground: 20 m cells near the site, 40 m to 3 km, then a few wide ones to the horizon
    side = np.concatenate([np.arange(TR, TR + 400, 20), np.arange(TR + 400, REACH, 40), [REACH, 3600, 4600, 6500, 10000, 16000, 30000]])
    inner = np.arange(-TR, TR, 20.0)
    xs = np.unique(np.concatenate([-side, inner, side]))
    X, Y = np.meshgrid(xs, xs)
    cx, cy = np.clip(X, -REACH, REACH), np.clip(Y, -REACH, REACH)
    Z = at(dry, cx, cy) - zero
    W = at(wet, cx, cy)
    g = near["grid"]
    gx, gz = np.asarray(g["xs"]), np.asarray(g["z"])
    k = lambda v: np.clip(np.round((np.clip(v, -TR, TR) - gx[0]) / g["step"]).astype(int), 0, len(gx) - 1)      # noqa: E731
    edge, own = gz[k(Y), k(X)], at(dry, np.clip(X, -TR, TR), np.clip(Y, -TR, TR)) - zero
    d = np.maximum(np.maximum(np.abs(X), np.abs(Y)) - TR, 0)
    Z = np.where(W, -zero - 3.0, Z)                        # under the water
    Z = Z + (edge - np.where(at(wet, np.clip(X, -TR, TR), np.clip(Y, -TR, TR)), -zero - 3.0, own)) * np.exp(-d / 60)
    n = len(xs)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(n - 1))
    i, j = i.ravel(), j.ravel()
    mid = (xs[:-1] + xs[1:]) / 2
    keep = (np.abs(mid[i]) > TR - 20) | (np.abs(mid[j]) > TR - 20)      # one ring under the near terrain, so there is no gap
    Z = np.where(np.maximum(np.abs(X), np.abs(Y)) < TR - 1, Z - .6, Z)
    i, j = i[keep], j[keep]
    q = j * n + i
    ground_v = np.c_[X.ravel(), Y.ravel(), Z.ravel()].astype(np.float32)
    ground_f = np.concatenate([np.c_[q, q + 1, q + n + 1], np.c_[q, q + n + 1, q + n]]).astype(np.int32)

    # the buildings
    v, kind, uv, owner, count = [], [], [], [], 0
    R = float(cfg.get("radius", a["radius"]))
    inside = box(-R, -R, R, R)

    def face(p, k, t):
        v.extend(p)
        kind.append(k)
        uv.append(t)
        owner.append(count)

    for b in json.loads((CACHE / "buildings.json").read_text())["buildings"]:
        x, y = b["at"][0] - E, b["at"][1] - N_
        r = math.hypot(x, y)
        if r > REACH or (r > 1500 and b["area"] < 70) or max(abs(x), abs(y)) < R:
            continue
        base = float(at(dry, x, y)) - zero
        some = False
        for s in b["steps"]:
            p = Polygon([(px - E, py - N_) for px, py in s["outline"]], [[(px - E, py - N_) for px, py in h] for h in s["holes"] if r < 1500]).buffer(0)
            if r > 1200:
                p = p.simplify(1.0)
            if p.intersects(inside):
                p = p.difference(inside)
            for p in getattr(p, "geoms", [p]):
                if p.geom_type != "Polygon" or p.area < 12:
                    continue
                some = True
                top = base + s["h"]
                for t in constrained_delaunay_triangles(p).geoms:
                    A, B, C = list(t.exterior.coords)[:3]
                    if (B[0] - A[0]) * (C[1] - A[1]) - (B[1] - A[1]) * (C[0] - A[0]) < 0:
                        B, C = C, B
                    face([(*A, top), (*B, top), (*C, top)], 0, (A, B, C))
                o = orient(p)
                for ring in [o.exterior, *o.interiors]:
                    c, run = list(ring.coords), 0.0
                    for A, B in zip(c, c[1:]):
                        L = math.dist(A, B)
                        lo = base - 1.0
                        w = 1 if L > 2.5 else 2
                        face([(*A, lo), (*B, lo), (*B, top)], w, ((run, 0), (run + L, 0), (run + L, s["h"])))
                        face([(*A, lo), (*B, top), (*A, top)], w, ((run, 0), (run + L, s["h"]), (run, s["h"])))
                        run += L
        count += some
    np.savez_compressed(out / "far.npz", v=np.array(v, np.float32), kind=np.array(kind, np.uint8), owner=np.array(owner, np.int32),
                        uv=np.array(uv, np.float32), ground_v=ground_v, ground_f=ground_f, water=np.float32(-zero), reach=np.float32(REACH), near=np.float32(TR))
    photo(E, N_, REACH + 72, out / "far.jpg")
    (out / "far.json").write_text(json.dumps({"extent": [-REACH - 72, -REACH - 72, REACH + 72, REACH + 72], "note": NOTE}, ensure_ascii=False))
    print(folder.resolve().parent.name, count, "far buildings,", len(kind), "faces; ground", len(ground_f), "faces; water at", round(-zero, 2))


if __name__ == "__main__":
    region() if sys.argv[1] == "region" else site(pathlib.Path(sys.argv[2]))
