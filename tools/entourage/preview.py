"""A quick look at converted entourage parts: flat-shaded axonometric PNGs (Pillow, painter's algorithm)."""
import math

import numpy as np
from PIL import Image, ImageDraw


def render(parts, size=360, azimuth=-35.0, elevation=25.0, background=(246, 246, 242)):
    a, e = math.radians(azimuth), math.radians(elevation)
    right = np.array([math.cos(a), math.sin(a), 0.0])
    view = np.array([-math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])  # towards the eye
    up = np.cross(right, view)
    light = np.array([0.4, -0.5, 0.75])
    light /= np.linalg.norm(light)
    tris, cols = [], []
    for colour, v, f in parts:
        t = v[f]
        tris.append(t)
        cols.append(np.tile(colour, (len(f), 1)))
    t = np.vstack(tris)
    c = np.vstack(cols)
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    n *= np.sign((n @ view))[:, None] + (n @ view == 0)[:, None]
    shade = 0.55 + 0.45 * np.clip(n @ light, 0, 1)
    p2 = np.stack([t @ right, t @ up], axis=-1)
    depth = (t @ view).mean(axis=1)
    lo, hi = p2.reshape(-1, 2).min(axis=0), p2.reshape(-1, 2).max(axis=0)
    k = (size * 0.9) / max(hi - lo)
    off = (size - (hi - lo) * k) / 2
    img = Image.new("RGB", (size, size), background)
    d = ImageDraw.Draw(img)
    for i in np.argsort(depth):
        pts = [(off[0] + (x - lo[0]) * k, size - (off[1] + (y - lo[1]) * k)) for x, y in p2[i]]
        col = tuple(int(255 * min(1, x)) for x in c[i] * shade[i])
        d.polygon(pts, fill=col)
    return img
