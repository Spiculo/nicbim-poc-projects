"""The presentation booklet: A3 landscape pages in the project's identity, printed to PDF (decision P22).

Pages are HTML made from NicBim outputs: renders (PNG or JPEG) and drawings (SVG, inlined so the project's
fonts apply). A Chromium browser in headless mode prints them; BROWSER overrides the path.

Page types (docs/graphic-references.md): cover, chapter (a large chapter number, text, one image), facts
(a facts table with a map), timeline, image (full bleed with a short caption), drawing (a white panel with
numbered notes), exploded (stacked floors with labels), compare (the same view of several designs),
multiples (a grid of small images), figures (a table of numbers with an image), closing (the last image).
Client pages only: no notes on tools, fonts, process or next steps (decision P29).
"""
from __future__ import annotations

import html
import os
import pathlib
import re
import subprocess

FONTS = pathlib.Path(__file__).resolve().parents[2] / "standards" / "fonts"
BROWSERS = [os.environ.get("BROWSER", ""),
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium"]


def esc(text) -> str:
    return html.escape(str(text or ""))


def _faces(ident: dict) -> str:
    out = []
    for family in sorted(set(ident["booklet_fonts"])):
        for style, weight in (("Regular", 400), ("Bold", 700)):
            path = FONTS / family / f"{family.replace(' ', '')}-{style}.ttf"
            if path.exists():
                out.append(f'@font-face {{ font-family: "{family}"; font-weight: {weight}; '
                           f'src: url("{path.as_uri()}"); }}')
    return "\n".join(out)


def _css(ident: dict) -> str:
    c = ident["colors"]
    body, heading = ident["fonts"]["roles"]["body"], ident["fonts"]["roles"]["heading"]
    return _faces(ident) + f"""
:root {{ --dark: {c['dark']}; --light: {c['light']}; --a1: {c['accent1']}; --a2: {c['accent2']};
         --m: 16mm; }}
@page {{ size: 420mm 297mm; margin: 0; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; font-family: "{body}"; color: var(--dark); font-size: 10.5pt; line-height: 1.5; }}
h1, h2, h3, .big, .num {{ font-family: "{heading}"; font-weight: 700; margin: 0; letter-spacing: -.01em; }}
p {{ margin: 0 0 3mm 0; }}
img {{ display: block; }}
.page {{ width: 420mm; height: 297mm; position: relative; overflow: hidden; background: var(--light);
         page-break-after: always; }}
.page.dark {{ background: var(--dark); color: var(--light); }}
.foot {{ position: absolute; left: var(--m); right: var(--m); bottom: 7mm; display: flex; justify-content: space-between;
         font-size: 7.5pt; letter-spacing: .08em; text-transform: uppercase; opacity: .6; }}
.on-image .foot {{ color: #fff; opacity: .85; }}
.fill {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }}
.lead {{ font-size: 15pt; line-height: 1.38; }}
.cap {{ font-size: 8pt; line-height: 1.4; opacity: .7; }}

/* cover */
.cover h1 {{ font-size: 64pt; line-height: .95; color: #fff; }}
.cover .plate {{ position: absolute; left: var(--m); bottom: 22mm; max-width: 175mm; }}
.cover .place {{ color: #fff; font-size: 12pt; margin-top: 5mm; opacity: .92; }}
.cover .shade {{ position: absolute; inset: 0;
                 background: linear-gradient(0deg, rgba(0,0,0,.55) 0%, rgba(0,0,0,.15) 38%, rgba(0,0,0,0) 60%); }}
.cover .bar {{ position: absolute; left: var(--m); bottom: 14mm; width: 40mm; height: 2.2mm; background: var(--a2); }}

/* chapter: number, text column, image */
.chapter {{ display: grid; grid-template-columns: 112mm 1fr; height: 100%; }}
.chapter .col {{ padding: var(--m) 10mm var(--m) var(--m); display: flex; flex-direction: column; position: relative; }}
.chapter .big {{ font-size: 150pt; line-height: .8; color: var(--a1); opacity: .18; margin: -2mm 0 0 -2mm; }}
.chapter h2 {{ font-size: 25pt; line-height: 1.08; margin: 8mm 0 7mm; }}
.chapter .media {{ position: relative; }}
.chapter .media img {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }}
.chapter .media .cap {{ position: absolute; left: 8mm; bottom: 7mm; color: #fff; opacity: .9; }}
.chapter .col .foot {{ position: static; margin-top: auto; padding-top: 6mm; }}

/* facts with a map */
.facts {{ display: grid; grid-template-columns: 150mm 1fr; gap: 0; height: 100%; }}
.facts .col {{ padding: var(--m); display: flex; flex-direction: column; }}
.facts h2 {{ font-size: 25pt; line-height: 1.08; margin-bottom: 8mm; }}
.facts table {{ border-collapse: collapse; width: 100%; margin: 4mm 0 8mm; }}
.facts td {{ padding: 2.1mm 0; border-bottom: .2mm solid rgba(0,0,0,.14); vertical-align: top; }}
.facts td:first-child {{ width: 46mm; opacity: .65; }}
.facts .map {{ background: #fff; display: flex; align-items: center; justify-content: center; padding: 10mm; }}
.facts .map svg {{ width: 100%; height: 100%; }}

/* timeline */
.timeline {{ padding: var(--m); height: 100%; display: flex; flex-direction: column; }}
.timeline h2 {{ font-size: 25pt; margin-bottom: 10mm; max-width: 220mm; }}
.timeline .strip {{ display: grid; gap: 8mm; flex: 1; min-height: 0; }}
.timeline .step {{ display: flex; flex-direction: column; min-height: 0; border-top: .7mm solid var(--dark); padding-top: 4mm; }}
.timeline .step.now {{ border-top-color: var(--a1); }}
.timeline .step > div:nth-child(2) {{ font-size: 12pt; line-height: 1.4; max-width: 85mm; }}
.timeline .year {{ font-family: "{heading}"; font-weight: 700; font-size: 26pt; line-height: 1; margin-bottom: 3mm; }}
.timeline .step.now .year {{ color: var(--a1); }}
.timeline .step img {{ width: 100%; flex: 1; min-height: 0; object-fit: cover; margin-top: 4mm; }}

/* full image */
.image .cap {{ position: absolute; left: var(--m); bottom: 14mm; color: #fff; opacity: .95; font-size: 10pt;
               max-width: 160mm; }}
.image .title {{ position: absolute; left: var(--m); top: var(--m); color: #fff; font-family: "{heading}";
                 font-weight: 700; font-size: 20pt; max-width: 200mm; line-height: 1.1;
                 text-shadow: 0 0 12mm rgba(0,0,0,.25); }}

/* drawing panel */
.drawing {{ display: grid; grid-template-columns: 1fr 84mm; height: 100%; }}
.drawing .panel {{ background: #fff; position: relative; min-width: 0; }}
.drawing .panel svg, .drawing .panel img {{ position: absolute; left: 12mm; top: 12mm; width: calc(100% - 24mm);
                                            height: calc(100% - 24mm); object-fit: contain; }}
.drawing .col {{ padding: var(--m) var(--m) var(--m) 10mm; display: flex; flex-direction: column; }}
.drawing h2 {{ font-size: 19pt; line-height: 1.12; margin-bottom: 2mm; }}
.drawing .scale {{ font-size: 8.5pt; opacity: .6; margin-bottom: 8mm; }}
.drawing ol {{ list-style: none; padding: 0; margin: 0; counter-reset: n; }}
.drawing li {{ counter-increment: n; position: relative; padding-left: 9mm; margin-bottom: 3.2mm; }}
.drawing li::before {{ content: counter(n); position: absolute; left: 0; top: .2mm; width: 5.6mm; height: 5.6mm;
                       border-radius: 50%; background: var(--a1); color: #fff; font-size: 7.5pt; font-weight: 700;
                       display: flex; align-items: center; justify-content: center; }}
.drawing .col .foot {{ position: static; margin-top: auto; }}

/* exploded floors */
.exploded {{ display: grid; grid-template-columns: 1fr 120mm; height: 100%; }}
.exploded .stack {{ position: relative; }}
.exploded .stack img {{ position: absolute; left: 6%; width: 74%; max-height: 30%; object-fit: contain;
                         object-position: left top; }}
.exploded .stack .lab {{ position: absolute; left: 81%; font-size: 9pt; border-top: .3mm solid var(--dark);
                         padding-top: 1mm; width: 17%; }}
.exploded .stack .lab b {{ display: block; font-family: "{heading}"; font-size: 10pt; }}
.exploded .col {{ padding: var(--m); display: flex; flex-direction: column; }}
.exploded h2 {{ font-size: 25pt; line-height: 1.08; margin-bottom: 7mm; }}
.key {{ margin-top: 6mm; }}
.key div {{ display: flex; align-items: center; gap: 3mm; margin-bottom: 2mm; font-size: 9pt; }}
.key i {{ display: inline-block; width: 7mm; height: 4.5mm; border-radius: .8mm; }}
.exploded .col .foot {{ position: static; margin-top: auto; }}

/* compare and multiples */
.grid-page {{ padding: var(--m); height: 100%; display: flex; flex-direction: column; }}
.grid-page h2 {{ font-size: 23pt; line-height: 1.1; margin-bottom: 3mm; max-width: 250mm; }}
.grid-page .intro {{ max-width: 230mm; margin-bottom: 8mm; }}
.grid {{ display: grid; gap: 7mm; flex: 1; min-height: 0; }}
.cell {{ display: flex; flex-direction: column; min-height: 0; }}
.cell .pic {{ flex: 1; min-height: 0; position: relative; }}
.cell .pics {{ flex: 1; min-height: 0; display: grid; grid-template-rows: 1fr 1fr; gap: 3mm; }}
.cell .pics .pic {{ flex: none; }}
.cell .pic img {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }}
.cell h3 {{ font-size: 12pt; margin: 4mm 0 1.5mm; display: flex; align-items: center; gap: 3mm; }}
.cell.pick .pics {{ outline: 1.4mm solid var(--a2); outline-offset: 1.6mm; }}
.cell.pick .pic {{ outline: 1.4mm solid var(--a2); outline-offset: -1.4mm; }}
.cell.pick h3::after {{ content: ""; width: 9mm; height: 1.6mm; background: var(--a2); }}
.cell p {{ font-size: 9.5pt; margin: 0; }}
.grid-page .foot {{ position: static; margin-top: 8mm; }}

/* figures */
.figures {{ display: grid; grid-template-columns: 175mm 1fr; height: 100%; }}
.figures .col {{ padding: var(--m); display: flex; flex-direction: column; }}
.figures h2 {{ font-size: 25pt; line-height: 1.08; margin-bottom: 6mm; }}
.figures .nums {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6mm 8mm; margin-bottom: 8mm; }}
.figures .num {{ font-size: 34pt; line-height: 1; color: var(--a1); }}
.figures .num small {{ font-size: 14pt; }}
.figures table {{ border-collapse: collapse; width: 100%; font-size: 9.5pt; }}
.figures td {{ padding: 1.6mm 0; border-bottom: .2mm solid rgba(0,0,0,.14); }}
.figures td:last-child {{ text-align: right; font-variant-numeric: tabular-nums; }}
.figures .media {{ position: relative; }}
.figures .media img {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }}
.figures .col .foot {{ position: static; margin-top: auto; }}

/* closing */
.closing .plate {{ position: absolute; right: var(--m); bottom: 20mm; text-align: right; color: #fff; max-width: 190mm; }}
.closing h2 {{ font-size: 34pt; line-height: 1.02; }}
.closing p {{ margin-top: 4mm; font-size: 11pt; opacity: .92; }}
"""


def inline_svg(path) -> str:
    """A NicBim SVG drawing inlined: no XML prolog, sized by its viewBox so it scales to its box."""
    svg = pathlib.Path(path).read_text(encoding="utf-8")
    svg = re.sub(r"<\?xml[^>]*\?>", "", svg)
    start = svg.find("<svg")
    end = svg.find(">", start)
    tag = re.sub(r'\s(width|height)="[^"]*"', "", svg[start:end]) + ' preserveAspectRatio="xMidYMid meet"'
    return svg[:start] + tag + svg[end:]


def img(path, cls="", style="") -> str:
    return f'<img class="{cls}" style="{style}" src="{pathlib.Path(path).resolve().as_uri()}">'


def figure(path) -> str:
    return inline_svg(path) if str(path).endswith(".svg") else img(path)


def paras(items) -> str:
    return "".join(f"<p>{esc(p)}</p>" for p in items)


def svg_to_pdf(svg_path, out_pdf, width_mm: float, height_mm: float, families=()) -> pathlib.Path:
    """One SVG page (a NicBim sheet) printed to PDF at its paper size, with the fonts from standards/fonts.
    Used for sheets because the app's PDF export ignores clip paths (root finding F24)."""
    faces = _faces({"booklet_fonts": list(families)})
    svg = inline_svg(svg_path)
    page = (f'<!doctype html><html><head><meta charset="utf-8"><style>{faces} @page {{ size: {width_mm}mm '
            f'{height_mm}mm; margin: 0; }} html, body {{ margin: 0; }} svg {{ display: block; width: {width_mm}mm; '
            f'height: {height_mm}mm; }}</style></head><body>{svg}</body></html>')
    out_pdf = pathlib.Path(out_pdf)
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    source = out_pdf.with_suffix(".html")
    source.write_text(page, encoding="utf-8")
    browser = next((b for b in BROWSERS if b and pathlib.Path(b).exists()), None)
    if browser is None:
        raise RuntimeError("no Chromium browser found: set BROWSER")
    try:
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        "--allow-file-access-from-files", "--virtual-time-budget=10000",
                        f"--print-to-pdf={out_pdf.resolve()}", source.resolve().as_uri()], check=True, capture_output=True)
    finally:
        source.unlink(missing_ok=True)
    return out_pdf


class Booklet:
    def __init__(self, ident: dict, project: str, place: str):
        self.ident, self.project, self.place = ident, project, place
        self.pages: list[str] = []

    def _foot(self) -> str:
        return (f'<div class="foot"><span>{esc(self.project)}</span><span>{esc(self.place)}</span>'
                f'<span>{len(self.pages) + 1:02d}</span></div>')

    def _add(self, inner: str, cls: str = "", foot_inside: bool = False) -> None:
        self.pages.append(f'<section class="page {cls}">{inner}{"" if foot_inside else self._foot()}</section>')

    def cover(self, title, place_line, image):
        self._add(f'{img(image, "fill")}<div class="shade"></div><div class="plate"><h1>{esc(title)}</h1>'
                  f'<div class="place">{esc(place_line)}</div></div><div class="bar"></div>', "cover on-image")

    def chapter(self, number, title, text, image, caption="", lead=""):
        lead = f'<p class="lead">{esc(lead)}</p>' if lead else ""
        self._add(f'<div class="chapter"><div class="col"><div class="big">{esc(number)}</div><h2>{esc(title)}</h2>'
                  f'{lead}{paras(text)}{self._foot()}</div><div class="media">{img(image)}'
                  f'<div class="cap">{esc(caption)}</div></div></div>', foot_inside=True)

    def facts(self, title, rows, map_svg, text=()):
        body = "".join(f"<tr><td>{esc(k)}</td><td>{esc(v)}</td></tr>" for k, v in rows)
        self._add(f'<div class="facts"><div class="col"><h2>{esc(title)}</h2>{paras(text)}<table>{body}</table>'
                  f'</div><div class="map">{inline_svg(map_svg)}</div></div>')

    def timeline(self, title, steps):
        """steps: [{year, text, image (optional), now (bool)}]"""
        cells = "".join(f'<div class="step{" now" if s.get("now") else ""}"><div class="year">{esc(s["year"])}</div>'
                        f'<div>{esc(s["text"])}</div>{img(s["image"]) if s.get("image") else ""}</div>' for s in steps)
        self._add(f'<div class="timeline"><h2>{esc(title)}</h2><div class="strip" style="grid-template-columns:'
                  f'repeat({len(steps)}, 1fr)">{cells}</div></div>')

    def image(self, image, caption="", title=""):
        t = f'<div class="title">{esc(title)}</div>' if title else ""
        self._add(f'{img(image, "fill")}{t}<div class="cap">{esc(caption)}</div>', "image on-image")

    def drawing(self, title, scale, path, notes=(), text=()):
        items = "".join(f"<li>{esc(n)}</li>" for n in notes)
        self._add(f'<div class="drawing"><div class="panel">{figure(path)}</div><div class="col"><h2>{esc(title)}</h2>'
                  f'<div class="scale">{esc(scale)}</div>{paras(text)}<ol>{items}</ol>{self._foot()}</div></div>',
                  foot_inside=True)

    def exploded(self, title, text, floors, key=()):
        """floors: [(image, name, line)] from the top floor down; each image a transparent PNG."""
        n = len(floors)
        step = 86.0 / max(n, 1)
        layers, labels = [], []
        for i, (path, name, line) in enumerate(floors):
            top = 3 + i * step
            layers.append(img(path, style=f"top:{top:.1f}%;z-index:{n - i}"))
            labels.append(f'<div class="lab" style="top:{top + step * 0.45:.1f}%"><b>{esc(name)}</b>{esc(line)}</div>')
        k = "".join(f'<div><i style="background:{c}"></i>{esc(t)}</div>' for t, c in key)
        self._add(f'<div class="exploded"><div class="stack">{"".join(layers)}{"".join(labels)}</div>'
                  f'<div class="col"><h2>{esc(title)}</h2>{paras(text)}<div class="key">{k}</div>{self._foot()}'
                  f'</div></div>', foot_inside=True)

    def compare(self, title, intro, items):
        """items: [{images: [two images], name, text, pick (bool)}]: the same two views of each design."""
        def pics(it):
            return '<div class="pics">' + "".join(f'<div class="pic">{img(p)}</div>' for p in it["images"]) + "</div>"
        cells = "".join(f'<div class="cell{" pick" if it.get("pick") else ""}">{pics(it)}'
                        f'<h3>{esc(it["name"])}</h3><p>{esc(it["text"])}</p></div>' for it in items)
        self._add(f'<div class="grid-page"><h2>{esc(title)}</h2><p class="intro">{esc(intro)}</p>'
                  f'<div class="grid" style="grid-template-columns:repeat({len(items)}, 1fr)">{cells}</div>'
                  f'{self._foot()}</div>', foot_inside=True)

    def multiples(self, title, intro, items, columns=2):
        """items: [(image, name, text)]"""
        cells = "".join(f'<div class="cell"><div class="pic">{img(p)}</div><h3>{esc(n)}</h3><p>{esc(t)}</p></div>'
                        for p, n, t in items)
        self._add(f'<div class="grid-page"><h2>{esc(title)}</h2><p class="intro">{esc(intro)}</p>'
                  f'<div class="grid" style="grid-template-columns:repeat({columns}, 1fr)">{cells}</div>'
                  f'{self._foot()}</div>', foot_inside=True)

    def figures(self, title, numbers, rows, image, text=()):
        """numbers: [(value, unit, label)]; rows: [(name, value)]"""
        nums = "".join(f'<div><div class="num">{esc(v)}<small> {esc(u)}</small></div><div class="cap">{esc(l)}</div>'
                       f'</div>' for v, u, l in numbers)
        body = "".join(f"<tr><td>{esc(a)}</td><td>{esc(b)}</td></tr>" for a, b in rows)
        self._add(f'<div class="figures"><div class="col"><h2>{esc(title)}</h2>{paras(text)}<div class="nums">{nums}'
                  f'</div><table>{body}</table>{self._foot()}</div><div class="media">{img(image)}</div></div>',
                  foot_inside=True)

    def closing(self, title, line, image):
        self._add(f'{img(image, "fill")}<div class="cover"><div class="shade"></div></div><div class="plate">'
                  f'<h2>{esc(title)}</h2><p>{esc(line)}</p></div>', "closing on-image")

    def write(self, out_pdf, workdir) -> pathlib.Path:
        workdir = pathlib.Path(workdir)
        workdir.mkdir(parents=True, exist_ok=True)
        page = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{esc(self.project)}</title>'
                f'<style>{_css(self.ident)}</style></head><body>{"".join(self.pages)}</body></html>')
        source = workdir / "booklet.html"
        source.write_text(page, encoding="utf-8")
        browser = next((b for b in BROWSERS if b and pathlib.Path(b).exists()), None)
        if browser is None:
            raise RuntimeError("no Chromium browser found: set BROWSER")
        out_pdf = pathlib.Path(out_pdf)
        out_pdf.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        "--allow-file-access-from-files", "--virtual-time-budget=15000",
                        f"--print-to-pdf={out_pdf}", source.as_uri()], check=True, capture_output=True)
        return out_pdf
