"""Turn downloaded glTF models into flat-coloured parts for the NicBim entourage library (decision P27).

A model becomes a list of parts: (sRGB colour, vertices in metres with Z up, triangles). Colours come from
the material's base colour times its texture sampled at each triangle's centre, so atlas-textured low-poly
models (Kenney, Quaternius, Polygonal Mind) keep their flat colours. Skinned characters are posed with one
of their own animations at a chosen time, so people stand or walk instead of holding a T-pose.

Pure data: no NicBim, no IFC. Used by build_library.py.
"""
from __future__ import annotations

import base64
import io
import json
import math
import pathlib
import struct

import numpy as np
from PIL import Image

_COMPONENTS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
_DTYPES = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}


# ---------------------------------------------------------------- glTF reading

class Gltf:
    def __init__(self, path: pathlib.Path):
        data = path.read_bytes()
        self.folder = path.parent
        self.bin = None
        if data[:4] == b"glTF":
            offset = 12
            while offset < len(data):
                length, kind = struct.unpack("<II", data[offset:offset + 8])
                chunk = data[offset + 8:offset + 8 + length]
                if kind == 0x4E4F534A:
                    self.doc = json.loads(chunk)
                elif kind == 0x004E4942:
                    self.bin = chunk
                offset += 8 + length
        else:
            self.doc = json.loads(data)
        self.buffers = []
        for b in self.doc.get("buffers", []):
            uri = b.get("uri")
            if uri is None:
                self.buffers.append(self.bin)
            elif uri.startswith("data:"):
                self.buffers.append(base64.b64decode(uri.split(",", 1)[1]))
            else:
                self.buffers.append((self.folder / uri).read_bytes())
        self._images = {}

    def accessor(self, index: int) -> np.ndarray:
        a = self.doc["accessors"][index]
        n = _COMPONENTS[a["type"]]
        dtype = np.dtype(_DTYPES[a["componentType"]])
        count = a["count"]
        if "bufferView" not in a:
            return np.zeros((count, n), dtype=np.float32)
        view = self.doc["bufferViews"][a["bufferView"]]
        buf = self.buffers[view["buffer"]]
        start = view.get("byteOffset", 0) + a.get("byteOffset", 0)
        stride = view.get("byteStride") or dtype.itemsize * n
        raw = np.frombuffer(buf, dtype=np.uint8, count=stride * (count - 1) + dtype.itemsize * n, offset=start)
        rows = np.lib.stride_tricks.as_strided(raw, shape=(count, dtype.itemsize * n), strides=(stride, 1))
        out = np.ascontiguousarray(rows).view(dtype).reshape(count, n).astype(np.float64)
        if a.get("normalized"):
            out /= np.iinfo(dtype).max
        return out

    def image(self, texture_index: int):
        if texture_index in self._images:
            return self._images[texture_index]
        tex = self.doc["textures"][texture_index]
        src = tex.get("source")
        img = None
        if src is not None:
            im = self.doc["images"][src]
            if "uri" in im:
                raw = base64.b64decode(im["uri"].split(",", 1)[1]) if im["uri"].startswith("data:") \
                    else (self.folder / im["uri"]).read_bytes()
            else:
                view = self.doc["bufferViews"][im["bufferView"]]
                buf = self.buffers[view["buffer"]]
                raw = buf[view.get("byteOffset", 0):view.get("byteOffset", 0) + view["byteLength"]]
            img = np.asarray(Image.open(io.BytesIO(raw)).convert("RGBA"), dtype=np.float64) / 255.0
        self._images[texture_index] = img
        return img


def _quat_matrix(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def _trs(t, r, s):
    m = np.eye(4)
    m[:3, :3] = _quat_matrix(r) * np.asarray(s)[None, :]
    m[:3, 3] = t
    return m


def _slerp(a, b, t):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = float(np.dot(a, b))
    if d < 0:
        b, d = -b, -d
    if d > 0.9995:
        q = a + t * (b - a)
        return q / np.linalg.norm(q)
    th = math.acos(d)
    return (math.sin((1 - t) * th) * a + math.sin(t * th) * b) / math.sin(th)


def _local_trs(node):
    if "matrix" in node:
        return None
    return (list(node.get("translation", [0, 0, 0])), list(node.get("rotation", [0, 0, 0, 1])),
            list(node.get("scale", [1, 1, 1])))


def _animated(g: Gltf, animation: str | None, phase: float) -> dict:
    """node index -> {translation|rotation|scale: value} for `animation` at `phase` (0..1 of its length)."""
    if not animation:
        return {}
    def short(name):
        return name.split("|")[-1].lower()

    anims = g.doc.get("animations", [])
    want = animation.lower()
    anim = next((a for a in anims if short(a.get("name", "")) == want), None) or \
        next((a for a in anims if short(a.get("name", "")).endswith("_" + want)), None)
    if anim is None:
        raise ValueError(f"no animation {animation}")
    times = [g.accessor(s["input"])[:, 0] for s in anim["samplers"]]
    end = max(float(t[-1]) for t in times)
    when = phase * end
    out: dict = {}
    for ch in anim["channels"]:
        sampler = anim["samplers"][ch["sampler"]]
        t = g.accessor(sampler["input"])[:, 0]
        v = g.accessor(sampler["output"])
        path = ch["target"]["path"]
        if path not in ("translation", "rotation", "scale"):
            continue
        if sampler.get("interpolation") == "CUBICSPLINE":
            v = v[1::3]
        i = int(np.searchsorted(t, when))
        if i <= 0:
            val = v[0]
        elif i >= len(t):
            val = v[-1]
        else:
            k = (when - t[i - 1]) / max(t[i] - t[i - 1], 1e-9)
            val = _slerp(v[i - 1], v[i], k) if path == "rotation" else v[i - 1] + k * (v[i] - v[i - 1])
        out.setdefault(ch["target"]["node"], {})[path] = list(val)
    return out


def _world(g: Gltf, pose: dict) -> dict:
    nodes = g.doc.get("nodes", [])
    parent = {c: i for i, n in enumerate(nodes) for c in n.get("children", [])}
    cache: dict = {}

    def world(i):
        if i in cache:
            return cache[i]
        n = nodes[i]
        trs = _local_trs(n)
        if trs is None:
            m = np.array(n["matrix"], dtype=float).reshape(4, 4).T
        else:
            t, r, s = trs
            over = pose.get(i, {})
            m = _trs(over.get("translation", t), over.get("rotation", r), over.get("scale", s))
        m = world(parent[i]) @ m if i in parent else m
        cache[i] = m
        return m

    return {i: world(i) for i in range(len(nodes))}


# ---------------------------------------------------------------- colours

def _srgb(linear):
    linear = np.clip(np.asarray(linear, float), 0, 1)
    return np.where(linear <= 0.0031308, linear * 12.92, 1.055 * np.power(linear, 1 / 2.4) - 0.055)


def _triangle_colours(g: Gltf, prim, uv, faces) -> np.ndarray:
    """sRGB colour per triangle: base colour factor (linear) times the texture at the triangle's centre."""
    mat = g.doc["materials"][prim["material"]] if "material" in prim else {}
    pbr = mat.get("pbrMetallicRoughness", {})
    factor = np.asarray(pbr.get("baseColorFactor", [1, 1, 1, 1])[:3], float)
    colours = np.tile(_srgb(factor), (len(faces), 1))
    tex = pbr.get("baseColorTexture")
    if tex is not None and uv is not None:
        img = g.image(tex["index"])
        if img is not None:
            h, w = img.shape[:2]
            c = uv[faces].mean(axis=1)
            x = np.mod(c[:, 0], 1.0) * (w - 1)
            y = np.mod(c[:, 1], 1.0) * (h - 1)
            texel = img[y.round().astype(int), x.round().astype(int)]  # textures are sRGB already
            opaque = img[..., 3] > 0.5
            mean = img[opaque][:, :3].mean(axis=0) if opaque.any() else img[..., :3].reshape(-1, 3).mean(axis=0)
            rgb = np.where(texel[:, 3:4] > 0.5, texel[:, :3], mean[None, :])  # leaf cards: the opaque mean
            colours = rgb * _srgb(factor)[None, :]
    return colours


def _cluster(colours: np.ndarray, limit: int, tolerance: float) -> np.ndarray:
    """A small palette: greedy clustering of triangle colours (sRGB distance), at most `limit` colours."""
    labels = -np.ones(len(colours), dtype=int)
    centres: list = []
    _uniq, inverse, counts = np.unique(np.round(colours * 40), axis=0, return_inverse=True, return_counts=True)
    order = np.argsort(-counts[inverse.ravel()], kind="stable")  # the most common colours seed the palette
    for i in order:
        c = colours[i]
        if centres:
            d = np.linalg.norm(np.asarray(centres) - c, axis=1)
            j = int(np.argmin(d))
            if d[j] < tolerance or len(centres) >= limit:
                labels[i] = j
                continue
        centres.append(c.copy())
        labels[i] = len(centres) - 1
    for j in range(len(centres)):  # the palette colour is the mean of its triangles
        if np.any(labels == j):
            centres[j] = colours[labels == j].mean(axis=0)
    return labels, np.asarray(centres)


# ---------------------------------------------------------------- the model

def load(path, node_names=None, animation=None, phase=0.0, colour_limit=10, tolerance=0.09):
    """[(colour sRGB (3,), vertices (n,3) metres Z-up, faces (m,3))] for the model (or only the nodes whose
    names are in `node_names`), posed with `animation` at `phase` when it is skinned."""
    g = Gltf(pathlib.Path(path))
    pose = _animated(g, animation, phase)
    world = _world(g, pose)
    all_v, all_f, all_c = [], [], []
    base = 0
    for ni, node in enumerate(g.doc.get("nodes", [])):
        if "mesh" not in node:
            continue
        if node_names and node.get("name") not in node_names:
            continue
        skin = g.doc["skins"][node["skin"]] if "skin" in node else None
        joint_mats = None
        if skin is not None:
            inv = g.accessor(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1) \
                if "inverseBindMatrices" in skin else np.tile(np.eye(4), (len(skin["joints"]), 1, 1))
            joint_mats = np.stack([world[j] @ inv[k] for k, j in enumerate(skin["joints"])])
        for prim in g.doc["meshes"][node["mesh"]]["primitives"]:
            if prim.get("mode", 4) != 4:
                continue
            v = g.accessor(prim["attributes"]["POSITION"])
            if joint_mats is not None and "JOINTS_0" in prim["attributes"]:
                joints = g.accessor(prim["attributes"]["JOINTS_0"]).astype(int)
                weights = g.accessor(prim["attributes"]["WEIGHTS_0"])
                weights = weights / np.maximum(weights.sum(axis=1, keepdims=True), 1e-9)
                vh = np.c_[v, np.ones(len(v))]
                skinned = np.zeros((len(v), 4))
                for k in range(joints.shape[1]):
                    skinned += weights[:, k:k + 1] * np.einsum("nij,nj->ni", joint_mats[joints[:, k]], vh)
                v = skinned[:, :3]
            else:
                v = (np.c_[v, np.ones(len(v))] @ world[ni].T)[:, :3]
            if "indices" in prim:
                f = g.accessor(prim["indices"]).astype(int).reshape(-1, 3)
            else:
                f = np.arange(len(v)).reshape(-1, 3)
            uv = g.accessor(prim["attributes"]["TEXCOORD_0"]) if "TEXCOORD_0" in prim["attributes"] else None
            all_c.append(_triangle_colours(g, prim, uv, f))
            all_v.append(v)
            all_f.append(f + base)
            base += len(v)
    if not all_v:
        raise ValueError(f"no mesh in {path} for nodes {node_names}")
    v = np.vstack(all_v)
    f = np.vstack(all_f)
    c = np.vstack(all_c)
    v = np.c_[v[:, 0], -v[:, 2], v[:, 1]]  # glTF Y up -> Z up
    labels, palette = _cluster(c, colour_limit, tolerance)
    parts = []
    for j, colour in enumerate(palette):
        sel = f[labels == j]
        if len(sel):
            parts.append((colour, v, sel))
    return parts


def node_names(path) -> list:
    g = Gltf(pathlib.Path(path))
    return [n.get("name", f"node{i}") for i, n in enumerate(g.doc.get("nodes", [])) if "mesh" in n]


def normalise(parts, height=None, size=None, rotate=0.0, origin="base"):
    """Compact each part, put the base centre at the origin, turn about Z, scale to a height or a largest
    plan size (metres)."""
    vs = np.vstack([v[np.unique(f)] for _c, v, f in parts])
    lo, hi = vs.min(axis=0), vs.max(axis=0)
    centre = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]])
    k = 1.0
    if height:
        k = height / max(hi[2] - lo[2], 1e-9)
    elif size:
        k = size / max(hi[0] - lo[0], hi[1] - lo[1], 1e-9)
    c, s = math.cos(math.radians(rotate)), math.sin(math.radians(rotate))
    rot = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    out = []
    for colour, v, f in parts:
        used = np.unique(f)
        remap = -np.ones(len(v), dtype=int)
        remap[used] = np.arange(len(used))
        nv = ((v[used] - centre) * k) @ rot.T
        out.append((colour, nv, remap[f]))
    return out


def decimate(parts, budget: int):
    """Fewer triangles when the model is over `budget`, each part in proportion (quadric decimation)."""
    total = sum(len(f) for _c, _v, f in parts)
    if total <= budget:
        return parts
    import fast_simplification

    keep = budget / total
    out = []
    for colour, v, f in parts:
        if len(f) < 40:
            out.append((colour, v, f))
            continue
        nv, nf = fast_simplification.simplify(v.astype(np.float32), f.astype(np.int64), target_reduction=1 - keep)
        out.append((colour, nv.astype(float), nf.astype(int)))
    return out


def bounds(parts):
    vs = np.vstack([v for _c, v, _f in parts])
    return vs.min(axis=0), vs.max(axis=0)
