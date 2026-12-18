"""Site maps as SVG from site.json, styled per project (decision P28): for booklets and checks.

    pixi run python -I tools/geo/map.py SITE_JSON OUT_SVG [STYLE_JSON]

to_png() prints a map to PNG through a headless Chromium browser, with the label font from standards/fonts,
for places that take pictures only (a sheet's picture).

STYLE_JSON keys (all optional): paper, land, water, green, beach, street, street_edge, building, building_edge,
highlight (colour for the project's own buildings), highlight_ids (OSM ids), highlight_outline ([[x, y]...]
local metres), rail, label_font, label_colour, size_mm ([w, h]), extent ([x0, y0, x1, y1] local metres),
north (true: draw a north arrow), scale_bar (metres), title.
"""
from __future__ import annotations

import json
import math
import os
import pathlib
import subprocess
import sys
import tempfile

from shapely.geometry import LineString, Polygon, box, shape
from shapely.ops import unary_union

DEFAULT = {"paper": "#F4F1EA", "land": "#ECE7DC", "water": "#AFC3C9", "green": "#C9D3B3", "beach": "#E9DCC0",
           "street": "#FFFFFF", "street_edge": "#D8D2C6", "building": "#D6CFC2", "building_edge": "#B9B0A1",
           "highlight": "#C8553D", "rail": "#9A9488", "label_font": "sans-serif", "label_colour": "#4A4640",
           "size_mm": [280, 200], "north": True, "scale_bar": 100, "title": ""}
GREEN = {"park", "garden", "grass", "recreation_ground", "village_green", "meadow", "wood", "scrub", "forest",
         "playground", "pitch", "golf_course", "cemetery"}
BEACH = {"beach", "sand"}
WATER = {"water", "basin", "reservoir", "bay"}
PAVED = {"square", "pedestrian", "marketplace", "parking"}


def _path(poly, k, x0, y1) -> str:
    def ring(coords):
        return "M" + " L".join(f"{(x - x0) * k:.2f},{(y1 - y) * k:.2f}" for x, y in coords) + " Z"
    if poly.geom_type == "MultiPolygon":
        return " ".join(_path(p, k, x0, y1) for p in poly.geoms)
    if poly.geom_type != "Polygon" or poly.is_empty:
        return ""
    return " ".join([ring(poly.exterior.coords)] + [ring(i.coords) for i in poly.interiors])


def render(site: dict, style: dict) -> str:
    st = {**DEFAULT, **style}
    r = site["anchor"]["radius"]
    x0, y0, x1, y1 = st.get("extent") or (-r, -r, r, r)
    w_mm, h_mm = st["size_mm"]
    k = min(w_mm / (x1 - x0), h_mm / (y1 - y0))
    frame = box(x0, y0, x1, y1)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w_mm}mm" height="{h_mm}mm" '
           f'viewBox="0 0 {(x1 - x0) * k:.2f} {(y1 - y0) * k:.2f}">',
           f'<rect width="100%" height="100%" fill="{st["water"] if site.get("land") else st["land"]}"/>']
    if site.get("land"):
        out.append(f'<path d="{_path(shape(site["land"]).intersection(frame), k, x0, y1)}" fill="{st["land"]}" '
                   f'fill-rule="evenodd"/>')
    layers = {"green": [], "beach": [], "water": [], "paved": []}
    for a in site["areas"]:
        kind = a["kind"]
        group = "green" if kind in GREEN else "beach" if kind in BEACH else "water" if kind in WATER else \
            "paved" if kind in PAVED else None
        if group and len(a["outline"]) >= 4:
            p = Polygon(a["outline"]).buffer(0)
            if p.intersects(frame):
                layers[group].append(p.intersection(frame))
    for group, colour in (("green", st["green"]), ("beach", st["beach"]), ("water", st["water"]), ("paved", st["street"])):
        if layers[group]:
            out.append(f'<path d="{_path(unary_union(layers[group]), k, x0, y1)}" fill="{colour}" fill-rule="evenodd"/>')
    streets = [LineString(s["line"]).buffer(s["width"] / 2, cap_style=2) for s in site["streets"]
               if not s.get("tunnel") and s["kind"] not in ("footway", "path", "steps", "cycleway")]
    if streets:
        u = unary_union(streets).intersection(frame)
        out.append(f'<path d="{_path(u.buffer(0.8), k, x0, y1)}" fill="{st["street_edge"]}"/>')
        out.append(f'<path d="{_path(u, k, x0, y1)}" fill="{st["street"]}"/>')
    for rl in site["rails"]:
        line = LineString(rl["line"]).intersection(frame)
        if not line.is_empty and line.geom_type == "LineString":
            pts = " ".join(f"{(x - x0) * k:.2f},{(y1 - y) * k:.2f}" for x, y in line.coords)
            out.append(f'<polyline points="{pts}" fill="none" stroke="{st["rail"]}" stroke-width="{0.9 * k:.2f}" '
                       f'stroke-dasharray="{4 * k:.2f} {2 * k:.2f}"/>')
    hl = set(st.get("highlight_ids") or [])
    for b in site["buildings"]:
        if b.get("part"):
            continue
        p = Polygon(b["outline"]).buffer(0)
        if not p.intersects(frame):
            continue
        mine = b["id"] in hl
        out.append(f'<path d="{_path(p.intersection(frame), k, x0, y1)}" fill="{st["highlight"] if mine else st["building"]}" '
                   f'stroke="{st["building_edge"] if not mine else st["highlight"]}" stroke-width="{0.35 * k:.2f}"/>')
    if st.get("highlight_outline"):
        p = Polygon(st["highlight_outline"])
        out.append(f'<path d="{_path(p, k, x0, y1)}" fill="{st["highlight"]}" fill-opacity="0.85" '
                   f'stroke="{st["highlight"]}" stroke-width="{0.6 * k:.2f}"/>')
    seen = set()
    for s in sorted(site["streets"], key=lambda s: -LineString(s["line"]).length):
        name = s.get("name")
        if not name or name in seen or s["kind"] in ("footway", "path", "service", "steps"):
            continue
        line = LineString(s["line"]).intersection(frame.buffer(-20))
        if line.is_empty or line.geom_type != "LineString" or line.length < 90:
            continue
        seen.add(name)
        mid = line.interpolate(0.5, normalized=True)
        a = line.interpolate(0.45, normalized=True)
        b = line.interpolate(0.55, normalized=True)
        ang = math.degrees(math.atan2(-(b.y - a.y), b.x - a.x))
        if ang > 90:
            ang -= 180
        if ang < -90:
            ang += 180
        out.append(f'<text x="{(mid.x - x0) * k:.2f}" y="{(y1 - mid.y) * k:.2f}" transform="rotate({ang:.1f} '
                   f'{(mid.x - x0) * k:.2f} {(y1 - mid.y) * k:.2f})" font-family="{st["label_font"]}" '
                   f'font-size="{2.1:.2f}" fill="{st["label_colour"]}" text-anchor="middle" dominant-baseline="central" '
                   f'letter-spacing="0.15">{name}</text>')
    W, H = (x1 - x0) * k, (y1 - y0) * k
    if st.get("north"):
        tn = site["anchor"].get("true_north", 0.0)
        cx, cy = W - 12, 14
        out.append(f'<g transform="rotate({-tn:.2f} {cx} {cy})"><path d="M{cx},{cy - 7} L{cx + 3.2},{cy + 5} '
                   f'L{cx},{cy + 2.6} L{cx - 3.2},{cy + 5} Z" fill="{st["label_colour"]}"/>'
                   f'<text x="{cx}" y="{cy - 9}" font-family="{st["label_font"]}" font-size="3" text-anchor="middle" '
                   f'fill="{st["label_colour"]}">N</text></g>')
    if st.get("scale_bar"):
        L = st["scale_bar"] * k
        out.append(f'<g font-family="{st["label_font"]}" font-size="2.4" fill="{st["label_colour"]}">'
                   f'<rect x="10" y="{H - 12}" width="{L:.2f}" height="1.6" fill="{st["label_colour"]}"/>'
                   f'<rect x="{10 + L / 2:.2f}" y="{H - 12}" width="{L / 2:.2f}" height="1.6" fill="{st["paper"]}" '
                   f'stroke="{st["label_colour"]}" stroke-width="0.3"/>'
                   f'<text x="10" y="{H - 14}">0</text><text x="{10 + L:.2f}" y="{H - 14}" text-anchor="end">'
                   f'{st["scale_bar"]} m</text></g>')
    out.append(f'<text x="{W - 4}" y="{H - 3}" font-family="{st["label_font"]}" font-size="1.8" text-anchor="end" '
               f'fill="{st["label_colour"]}" fill-opacity="0.7">© OpenStreetMap contributors</text>')
    out.append("</svg>")
    return "\n".join(out)


FONTS = pathlib.Path(__file__).resolve().parents[2] / "standards" / "fonts"
BROWSERS = [os.environ.get("BROWSER", ""), "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium"]


def to_png(svg: str, out, dpi: int = 200, font: str = "") -> pathlib.Path:
    """The map SVG as a PNG at `dpi`, its labels in `font` (a family in standards/fonts)."""
    import re

    m = re.search(r'width="([\d.]+)mm" height="([\d.]+)mm"', svg)
    w_mm, h_mm = float(m.group(1)), float(m.group(2))
    px = (round(w_mm / 25.4 * dpi), round(h_mm / 25.4 * dpi))
    faces = ""
    if font:
        for style, weight in (("Regular", 400), ("Bold", 700)):
            path = FONTS / font / f"{font.replace(' ', '')}-{style}.ttf"
            if path.exists():
                faces += f'@font-face {{ font-family: "{font}"; font-weight: {weight}; src: url("{path.as_uri()}"); }}'
    body = re.sub(r'width="[\d.]+mm" height="[\d.]+mm"', f'width="{px[0]}" height="{px[1]}"', svg, count=1)
    page = (f"<!doctype html><html><head><meta charset='utf-8'><style>{faces} html,body{{margin:0}} "
            f"svg{{display:block}}</style></head><body>{body}</body></html>")
    browser = next((b for b in BROWSERS if b and pathlib.Path(b).exists()), None)
    if browser is None:
        raise RuntimeError("no Chromium browser found: set BROWSER")
    out = pathlib.Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        source = pathlib.Path(tmp) / "map.html"
        source.write_text(page, encoding="utf-8")
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                        f"--window-size={px[0]},{px[1]}", f"--screenshot={out.resolve()}", "--virtual-time-budget=5000",
                        source.as_uri()], check=True, capture_output=True)
    return out


if __name__ == "__main__":
    site = json.loads(pathlib.Path(sys.argv[1]).read_text())
    style = json.loads(pathlib.Path(sys.argv[3]).read_text()) if len(sys.argv) > 3 else {}
    pathlib.Path(sys.argv[2]).write_text(render(site, style))
