"""Real heights and aerial photographs for a site, from IDEuy (Uruguay's national spatial data office).

    pixi run python -I tools/geo/ideuy.py index                      # once: the tile index
    pixi run python -I tools/geo/ideuy.py site projects/<slug>/site  # surface, terrain and photo
    pixi run python -I tools/geo/ideuy.py roofs projects/<slug>/site # the real roofs and trees, as roofs.json
    pixi run python -I tools/geo/ideuy.py ground projects/<slug>/site # optional: the real ground, as dtm.json

IDEuy publishes the 2017-2018 urban flight of Montevideo as open data: a surface model (MDS, buildings and trees
included), a terrain model (MDT, bare ground) and orthophotos (RGB). The tiles are large (about 300 MB), so only
the window round each site is read, over HTTP range requests.

`site` writes, in the project's site/ folder:
- context/ortho.jpg and context/ortho.json: the orthophoto of the site, and its extent in local metres
  (the full height rasters stay in the download cache: they are large)
`roofs` writes roofs.json: the roof steps of each building of site.json, the buildings OpenStreetMap does not have,
and the real trees

Source note (required by the license): "IDEuy, Modelo Digital de Superficie, Modelo Digital de Terreno y
Ortoimagenes, cobertura urbana, Montevideo. Licencia de Datos Abiertos - Uruguay. Resampled and clipped."
"""
from __future__ import annotations

import concurrent.futures as cf
import json
import os
import pathlib
import re
import sys
import urllib.request

import numpy as np

os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
os.environ.setdefault("GDAL_HTTP_MULTIRANGE", "YES")
os.environ.setdefault("GDAL_HTTP_MAX_RETRY", "4")
os.environ.setdefault("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", ".tif,.jp2,.jpg")
BASE = "https://visualizador.ide.uy/descargas/datos/CU_Remesa_01"
SETS = {"mds": "01_MDT_MDS/01_Ciudad_MVD/02_MDS_GeoTIFF_Resolucion_10cm",
        "mdt": "01_MDT_MDS/01_Ciudad_MVD/04_MDT_GeoTIFF_Resolucion_100cm",
        "rgb": "02_Ortoimagenes/01_Ciudad_MVD/03_RGB_8bits"}
CACHE = pathlib.Path(os.environ.get("POC_DOWNLOADS", pathlib.Path.home() / "poc-downloads")) / "ideuy"
NOTE = ("IDEuy, Modelo Digital de Superficie, Modelo Digital de Terreno y Ortoimágenes, cobertura urbana, "
        "Montevideo. Licencia de Datos Abiertos – Uruguay. Clipped and resampled.")


def index() -> None:
    import rasterio

    def one(job):
        kind, url = job
        for _ in range(3):
            try:
                with rasterio.open("/vsicurl/" + url) as d:
                    return kind, {"url": url, "bounds": list(d.bounds), "crs": d.crs.to_string() if d.crs else None,
                                  "res": d.res[0], "nodata": d.nodata}
            except Exception as ex:  # noqa: BLE001 - a slow answer: try again
                err = ex
        print("skipped", url, str(err)[:80], flush=True)
        return kind, None

    jobs = []
    for kind, folder in SETS.items():
        page = urllib.request.urlopen(f"{BASE}/{folder}/", timeout=60).read().decode("utf-8", "replace")
        jobs += [(kind, f"{BASE}/{folder}/{n}") for n in sorted(set(re.findall(r'href="([^"?/]+\.(?:tif|jp2|jpg))"', page)))]
    print(len(jobs), "tiles", flush=True)
    out = {k: [] for k in SETS}
    with cf.ThreadPoolExecutor(8) as pool:
        for kind, rec in pool.map(one, jobs):
            if rec:
                out[kind].append(rec)
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / "index.json").write_text(json.dumps(out))
    print({k: len(v) for k, v in out.items()})


def _window(kind: str, x0: float, y0: float, x1: float, y1: float, res: float) -> np.ndarray:
    """A height raster (metres, NaN where there is no data) for a window, north row first, mosaicked from the tiles."""
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.windows import from_bounds

    w, h = round((x1 - x0) / res), round((y1 - y0) / res)
    out = np.full((h, w), np.nan, np.float32)
    for t in json.loads((CACHE / "index.json").read_text())[kind]:
        bx0, by0, bx1, by1 = t["bounds"]
        ix0, iy0, ix1, iy1 = max(x0, bx0), max(y0, by0), min(x1, bx1), min(y1, by1)
        if ix1 - ix0 < res or iy1 - iy0 < res:
            continue
        c0, c1 = round((ix0 - x0) / res), round((ix1 - x0) / res)
        r0, r1 = round((y1 - iy1) / res), round((y1 - iy0) / res)
        with rasterio.open("/vsicurl/" + t["url"]) as d:
            a = d.read(1, window=from_bounds(ix0, iy0, ix1, iy1, d.transform), out_shape=(r1 - r0, c1 - c0),
                       resampling=Resampling.nearest, boundless=True, fill_value=t["nodata"]).astype(np.float32)
        a[(a == t["nodata"]) | (a < -50) | (a > 1000)] = np.nan
        part = out[r0:r1, c0:c1]
        part[np.isnan(part)] = a[np.isnan(part)]
        print(kind, pathlib.Path(t["url"]).name, a.shape, f"{np.isfinite(a).mean():.0%}", flush=True)
    return out


def _photo(x0: float, y0: float, x1: float, y1: float, res: float) -> np.ndarray:
    """The orthophoto of a window (RGB, north row first). The photo tiles are JPEG files placed by a world file."""
    from PIL import Image

    Image.MAX_IMAGE_PIXELS = None
    w, h = round((x1 - x0) / res), round((y1 - y0) / res)
    out = np.zeros((h, w, 3), np.uint8)
    index_ = json.loads((CACHE / "index.json").read_text())
    for t, m in zip(index_["rgb"], index_["mds"]):      # the photo tile with the same sheet name as the height tile
        bx0, by0, bx1, by1 = m["bounds"]
        if min(x1, bx1 + 40) - max(x0, bx0 - 40) < 1 or min(y1, by1 + 40) - max(y0, by0 - 40) < 1:
            continue
        assert pathlib.Path(t["url"]).name[:7] == pathlib.Path(m["url"]).name[:7]
        path = CACHE / pathlib.Path(t["url"]).name
        for url, p in ((t["url"], path), (t["url"][:-3] + "jgw", path.with_suffix(".jgw"))):
            if not p.exists():
                urllib.request.urlretrieve(url, p.with_suffix(p.suffix + ".part"))
                p.with_suffix(p.suffix + ".part").rename(p)
        a, _, _, e, cx, cy = [float(v) for v in path.with_suffix(".jgw").read_text().split()]
        im = Image.open(path)
        tx0, ty1 = cx - a / 2, cy - e / 2
        # the tile resampled into the window's own grid; places outside the tile stay black
        part = im.transform((w, h), Image.AFFINE, (res / a, 0, (x0 - tx0) / a, 0, res / -e, (ty1 - y1) / -e),
                            resample=Image.BILINEAR)
        part = np.asarray(part.convert("RGB"))
        empty = (out.sum(axis=2) < 12)
        out[empty] = part[empty]
        print("rgb", path.name, flush=True)
    return out


def site(folder: pathlib.Path) -> None:
    """Read the windows for one site and store them: the full rasters in the download cache (they are large), the
    photo and the bare ground in site/context/."""
    from PIL import Image

    data = json.loads((folder / "site.json").read_text())
    a, R = data["anchor"], data["anchor"]["radius"]
    x0, y0, x1, y1 = a["eastings"] - R, a["northings"] - R, a["eastings"] + R, a["northings"] + R
    res = 0.5
    out = folder / "context"
    out.mkdir(exist_ok=True)
    mds = _window("mds", x0, y0, x1, y1, res)
    mdt = _window("mdt", x0, y0, x1, y1, 1.0)
    rgb = _photo(x0, y0, x1, y1, 0.2)
    slug = folder.resolve().parent.name
    np.savez_compressed(CACHE / f"{slug}.npz", mds=mds, mdt=mdt, res=res, radius=R)
    Image.fromarray(rgb).save(out / "ortho.jpg", quality=90)
    (out / "ortho.json").write_text(json.dumps({"extent": [-R, -R, R, R], "res": 0.2, "note": NOTE}))
    print(slug, "surface", mds.shape, f"{np.isfinite(mds).mean():.0%}", "ground", f"{np.isfinite(mdt).mean():.0%}",
          "ground at the anchor", mdt[mdt.shape[0] // 2, mdt.shape[1] // 2])


def ground(folder: pathlib.Path) -> None:
    """The bare ground from the national terrain model on a 5 m grid: site/dtm.json, used by context.py instead of
    the coarse Copernicus surface when it is there."""
    from scipy import ndimage as nd

    slug = folder.resolve().parent.name
    data = np.load(CACHE / f"{slug}.npz")
    t, R = data["mdt"], float(data["radius"])
    if np.isnan(t).any():
        idx = nd.distance_transform_edt(np.isnan(t), return_distances=False, return_indices=True)
        t = t[tuple(idx)]
    t = nd.median_filter(t, 5)[::-1]                     # south row first, like the site's DEM
    step = 5.0
    xs = np.arange(-R, R + 1e-6, step)
    ij = np.clip((xs + R).astype(int), 0, t.shape[0] - 1)
    z = t[np.ix_(ij, ij)]
    (folder / "dtm.json").write_text(json.dumps({"xs": xs.tolist(), "z": [round(float(v), 2) for v in z.ravel()],
                                                 "step": step, "note": NOTE}, ensure_ascii=False))
    print(slug, "ground", z.shape, f"{z.min():.1f} to {z.max():.1f} m")


def _steps(h: np.ndarray, mask: np.ndarray, poly, x0: float, y1: float, res: float, smooth: float = 1.1) -> list:
    """Regions of near-equal height inside one outline, as polygons: a block's courtyards, towers and set-backs."""
    import shapely
    from rasterio.features import shapes
    from rasterio.transform import from_origin
    from scipy import ndimage as nd
    from shapely.geometry import shape

    inner = nd.binary_erosion(mask, iterations=2)        # the surface model slopes over the last metre of a wall
    if inner.sum() < 12:
        inner = mask
    idx = nd.distance_transform_edt(~inner, return_distances=False, return_indices=True)
    h = np.where(mask, h[tuple(idx)], np.nan)
    if not np.isfinite(h[mask]).all() or np.nanmedian(h) < 2.2:       # no data, or built after the flight
        return []
    level = np.where(mask, np.round(np.nan_to_num(h) / 1.5), -9).astype(int)
    lab = np.zeros(mask.shape, int)
    n = 0
    for v in np.unique(level[mask]):                      # one region per connected area of one height band
        found, k = nd.label(level == v)
        lab[found > 0] = found[found > 0] + n
        n += k
    size = nd.sum(mask, lab, range(1, n + 1)) * res * res
    keep = np.isin(lab, [k + 1 for k in range(n) if size[k] >= max(14.0, 0.03 * poly.area)])
    if not keep.any():
        keep = mask.copy()
        lab[mask] = 1
    idx = nd.distance_transform_edt(~(keep & mask), return_distances=False, return_indices=True)
    lab = np.where(mask, lab[tuple(idx)], 0)
    med = {k: float(np.median(h[(lab == k) & mask])) for k in np.unique(lab[mask])}
    band, last = {}, None
    for k in sorted(med, key=med.get):                    # bands within 1.2 m of each other are one roof
        last = k if last is None or med[k] - med[last] > 1.2 else last
        band[k] = last
    joined = np.vectorize(lambda k: band.get(k, 0))(lab).astype("int32")
    top = {v: float(np.median(h[(joined == v) & mask])) for v in set(band.values())}
    wide = nd.distance_transform_edt(joined == 0, return_distances=False, return_indices=True)
    joined = joined[tuple(wide)]                          # grow past the outline, then cut to it exactly
    geoms = [(shape(g), int(v)) for g, v in shapes(joined, transform=from_origin(x0, y1, res, res))]
    with np.errstate(all="ignore"):
        simple = shapely.coverage_simplify([g for g, _ in geoms], smooth) if len(geoms) > 1 else [g for g, _ in geoms]
    parts = []
    for g, (_, v) in zip(simple, geoms):
        for piece in shapely.get_parts(g.buffer(0).intersection(poly)):
            if piece.geom_type == "Polygon" and piece.area > 1.0 and v in top:
                parts.append({"h": round(max(top[v], 0.0), 2),
                              "outline": [[round(x, 2), round(y, 2)] for x, y in piece.exterior.coords],
                              "holes": [[[round(x, 2), round(y, 2)] for x, y in q.coords] for q in piece.interiors]})
    return parts


def roofs(folder: pathlib.Path) -> None:
    """Measure what stands round the site. Writes site/roofs.json:
    - buildings: {OpenStreetMap id: roof steps}, each step {"h": metres above the ground, "outline", "holes"}
    - extra: roof steps of the buildings OpenStreetMap does not have, found in the surface model
    - trees: [x, y, height] of the real trees outside the buildings"""
    from rasterio.features import rasterize, shapes
    from rasterio.transform import from_origin
    from scipy import ndimage as nd
    from shapely.geometry import LineString, Polygon, shape

    slug = folder.resolve().parent.name
    data = json.loads((folder / "site.json").read_text())
    z = np.load(CACHE / f"{slug}.npz")
    R, res = float(z["radius"]), float(z["res"])
    mdt = np.repeat(np.repeat(z["mdt"], 2, 0), 2, 1)
    raw = z["mds"]
    hole = np.isnan(raw)
    if hole.any():
        idx = nd.distance_transform_edt(hole, return_distances=False, return_indices=True)
        far = nd.distance_transform_edt(hole) > 6
        raw = np.where(far, np.nan, raw[tuple(idx)])
    if np.isnan(mdt).any():
        idx = nd.distance_transform_edt(np.isnan(mdt), return_distances=False, return_indices=True)
        mdt = mdt[tuple(idx)]
    mds = nd.median_filter(np.nan_to_num(raw, nan=-99), 5)
    mds = np.where(mds < -50, np.nan, mds)
    tr = from_origin(-R, R, res, res)
    whole = [b for b in data["buildings"] if not b.get("part")]
    ids = rasterize([(Polygon(b["outline"]).buffer(0), i + 1) for i, b in enumerate(whole)], out_shape=mds.shape,
                    transform=tr, fill=0, dtype="int32")
    free = np.where(ids == 0, mdt, np.nan)               # the ground, only where no building stands

    def measure(poly, own):
        x0, y0, x1, y1 = poly.bounds
        c0, c1 = max(0, int((x0 + R) / res) - 12), min(mds.shape[1], int((x1 + R) / res) + 12)
        r0, r1 = max(0, int((R - y1) / res) - 12), min(mds.shape[0], int((R - y0) / res) + 12)
        if c1 - c0 < 4 or r1 - r0 < 4:
            return []
        mask = own[r0:r1, c0:c1]
        if mask.sum() < 24:
            return []
        g = free[r0:r1, c0:c1]
        g = np.nanmedian(g) if np.isfinite(g).sum() > 20 else np.nanmedian(mdt[r0:r1, c0:c1])
        return _steps(mds[r0:r1, c0:c1] - g, mask, poly, -R + c0 * res, R - r0 * res, res)

    out, stats = {}, []
    for i, b in enumerate(whole):
        parts = measure(Polygon(b["outline"]).buffer(0), ids == i + 1)
        if parts:
            out[str(b["id"])] = parts
            stats.append((b["height"], max(p["h"] for p in parts)))

    # what OpenStreetMap does not have: high, flat regions are buildings, high rough ones are trees
    h = np.nan_to_num(mds - mdt)
    osm = nd.binary_dilation(ids > 0, iterations=2)
    gy, gx = np.gradient(h)
    flat = (h > 2.3) & (np.hypot(gx, gy) < 0.4) & ~osm
    rough = nd.generic_gradient_magnitude(np.nan_to_num(raw - mdt), nd.sobel) / 8
    flat &= nd.uniform_filter((rough > 0.45).astype(float), 5) < 0.45
    road = rasterize([(LineString(x["line"]).buffer(x["width"] / 2), 1) for x in data["streets"]
                      if x["kind"] not in ("footway", "path", "steps", "cycleway", "pedestrian") and len(x["line"]) > 1],
                     out_shape=mds.shape, transform=tr, fill=0, dtype="uint8") > 0
    solid = nd.binary_opening(flat & ~road, np.ones((7, 7)))
    solid = nd.binary_dilation(solid, iterations=3, mask=(h > 2.0) & ~osm & ~road)
    solid = nd.binary_closing(solid, np.ones((3, 3))) & ~osm
    extra = []
    lab, n = nd.label(solid)
    size = nd.sum(solid, lab, range(1, n + 1)) * res * res
    big = np.isin(lab, [k + 1 for k in range(n) if size[k] >= 45])
    for g, v in shapes(np.where(big, lab, 0).astype("int32"), mask=big, transform=tr):
        poly = shape(g).simplify(1.2).buffer(0)
        for q in getattr(poly, "geoms", [poly]):
            if q.geom_type == "Polygon" and q.area > 40:
                q = Polygon(q.exterior, [r for r in q.interiors if Polygon(r).area > 25])
                own = rasterize([(q, 1)], out_shape=mds.shape, transform=tr, fill=0, dtype="uint8") > 0
                core = nd.binary_erosion(own, iterations=3)
                if core.sum() < 20 or np.median(rough[core]) > 0.22:         # a group of trees, not a roof
                    continue
                steps = measure(q, own)
                if steps:
                    extra.append(steps)
    crown = (h > 3.0) & (h < 24) & ~osm & ~nd.binary_dilation(big, iterations=2)
    crown = nd.binary_opening(crown, np.ones((6, 6)))         # 3 m across: no poles, cars or cranes
    smooth = nd.gaussian_filter(np.where(crown, h, 0), 1.6)
    peaks = (smooth == nd.maximum_filter(smooth, 11)) & (smooth > 2.2) & crown
    trees = [[round(-R + (c + .5) * res, 1), round(R - (r + .5) * res, 1), round(float(h[r, c]), 1)]
             for r, c in np.argwhere(peaks)]
    (folder / "roofs.json").write_text(json.dumps({"note": NOTE, "buildings": out, "extra": extra, "trees": trees},
                                                  ensure_ascii=False, separators=(",", ":")))
    a = np.array(stats)
    print(f"{slug}: {len(out)} of {len(whole)} mapped buildings measured, {sum(map(len, out.values()))} roof parts; "
          f"old heights wrong by more than 3 m: {(abs(a[:, 0] - a[:, 1]) > 3).mean():.0%}, mean error "
          f"{abs(a[:, 0] - a[:, 1]).mean():.1f} m; {len(extra)} buildings OpenStreetMap does not have; {len(trees)} trees")


if __name__ == "__main__":
    if sys.argv[1] == "index":
        index()
    else:
        {"site": site, "roofs": roofs, "ground": ground}[sys.argv[1]](pathlib.Path(sys.argv[2]))
