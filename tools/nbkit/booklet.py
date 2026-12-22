"""The presentation booklet: A3 landscape pages in the project's identity, printed to PDF (decisions P22, P37).

Every page is a picture or a colour from edge to edge: no paper margins and no drawings alone on white. Text lies on a
solid panel in the project's colours, notes lie on the drawing itself. Plans and sections are cuts of the rendered model
(tools/render/views.py) at a standard scale, so a page 420 mm wide carries a drawing 420 mm wide.

Page types: cover, split (a picture and a text panel), plan (a drawing with notes, labels, scale bar, north), sections
(drawings as strips), mosaic (pictures without gaps, captions on them), tiles (numbers, facts, colours and pictures in one
grid), columns (years, options or before and after, side by side, full height), closing.
A Chromium browser in headless mode prints them; BROWSER overrides the path.
Client pages only: no notes on tools, fonts, process or next steps (decision P29).
"""
from __future__ import annotations

import html
import os
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "render"))
from detail import CSS as DETAIL_CSS  # noqa: E402
from linework import CSS as LINE_CSS  # noqa: E402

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


def _lum(h) -> float:
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return .2126 * r ** 2.2 + .7152 * g ** 2.2 + .0722 * b ** 2.2


def _on(h) -> str:
    """The text colour with the better contrast on a colour."""
    L = _lum(h)
    return "#FFFFFF" if 1.05 / (L + .05) > (L + .05) / .055 else "#16181A"


def _css(ident: dict) -> str:
    c = ident["colors"]
    body, heading = ident["fonts"]["roles"]["body"], ident["fonts"]["roles"]["heading"]
    mix = "#" + "".join(f"{round(int(c['light'][i:i + 2], 16) * .84 + int(c['dark'][i:i + 2], 16) * .16):02X}" for i in (1, 3, 5))      # a paper for drawings
    tones = "\n".join(f".{k} {{ background: {v}; color: {_on(v)}; }}" for k, v in
                      (("t-dark", c["dark"]), ("t-light", c["light"]), ("t-a1", c["accent1"]), ("t-a2", c["accent2"]), ("t-mid", mix)))
    return _faces(ident) + f"""
:root {{ --dark: {c['dark']}; --light: {c['light']}; --a1: {c['accent1']}; --a2: {c['accent2']}; --m: 13mm; }}
@page {{ size: 420mm 297mm; margin: 0; }}
* {{ box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
body {{ margin: 0; font-family: "{body}"; color: var(--dark); font-size: 13.5pt; line-height: 1.42; }}
h1, h2, h3, .num {{ font-family: "{heading}"; font-weight: 700; margin: 0; letter-spacing: -.012em; }}
h2 {{ font-size: 36pt; line-height: 1.02; text-wrap: balance; }}
h3 {{ font-size: 14pt; line-height: 1.12; }}
p {{ margin: 0 0 3.2mm 0; }}
img {{ display: block; }}
.page {{ width: 420mm; height: 297mm; position: relative; overflow: hidden; background: var(--dark); page-break-after: always; }}
.fill {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }}
{tones}
.tab {{ position: absolute; right: 0; bottom: 0; background: var(--dark); color: {_on(c['dark'])}; font-size: 7.5pt; line-height: 1;
        padding: 2.4mm 4mm; z-index: 9; }}
.tab b {{ margin-left: 3mm; }}
.lead {{ font-size: 16pt; line-height: 1.32; }}

/* text on pictures always has its own ground */
.cap {{ position: absolute; left: 0; bottom: 0; background: var(--dark); color: {_on(c['dark'])}; font-size: 11pt; line-height: 1.3;
        padding: 2.8mm 4.5mm; max-width: 82%; z-index: 3; }}
.cap b {{ font-family: "{heading}"; font-size: 13pt; margin-right: 2mm; }}

.cover h1 {{ font-size: 92pt; line-height: .88; max-width: 330mm; text-wrap: balance; }}
.cover .plate {{ position: absolute; left: 0; bottom: 0; padding: 11mm 16mm 12mm var(--m); }}
.cover .place {{ font-size: 14pt; margin-top: 6mm; }}

/* a picture and a text panel */
.split {{ display: grid; height: 100%; }}
.split .panel, .plan .panel {{ padding: var(--m); display: flex; flex-direction: column; min-height: 0; }}
.split .panel h2 {{ margin-bottom: 7mm; }}
.split .media {{ position: relative; min-width: 0; min-height: 0; }}
.split .wide {{ display: grid; grid-template-columns: 1fr 1.25fr; gap: 14mm; align-items: start; }}
dl {{ display: grid; grid-template-columns: auto 1fr; gap: 0 6mm; margin: 5mm 0 0; font-size: 12.5pt; line-height: 1.32; }}
dt, dd {{ margin: 0; padding: 2.5mm 0; border-top: .25mm solid currentColor; }}
dt {{ font-weight: 700; }}

/* drawings: the picture is the page */
.plan .draw {{ position: absolute; inset: 0; }}
.plan .draw img {{ width: 100%; height: 100%; object-fit: cover; }}
.plan .panel {{ position: absolute; top: 0; bottom: 0; z-index: 4; }}
.plan .panel h2 {{ font-size: 30pt; margin-bottom: 2.5mm; }}
.plan .panel .scale {{ font-size: 10pt; margin-bottom: 6mm; }}
.dot {{ position: absolute; width: 6.6mm; height: 6.6mm; margin: -3.3mm 0 0 -3.3mm; border-radius: 50%; display: flex; align-items: center;
        justify-content: center; font-size: 8.5pt; font-weight: 700; line-height: 1; z-index: 3; box-shadow: 0 0 0 .5mm #fff; }}
.lab {{ position: absolute; transform: translate(-50%, -50%); background: #fff; color: #16181A; font-size: 10pt; line-height: 1.15; font-weight: 700;
        padding: 1mm 2mm; z-index: 3; white-space: nowrap; text-align: center; }}
ol.notes {{ list-style: none; padding: 0; margin: 0; counter-reset: n; font-size: 12.5pt; line-height: 1.35; }}
ol.notes li {{ counter-increment: n; position: relative; padding-left: 10mm; margin-bottom: 3.6mm; }}
ol.notes li::before {{ content: counter(n); position: absolute; left: 0; top: -.4mm; width: 6.2mm; height: 6.2mm; border-radius: 50%;
        background: #fff; color: #16181A; font-size: 8.5pt; font-weight: 700; display: flex; align-items: center; justify-content: center; }}
.bar {{ position: absolute; z-index: 4; height: 1.6mm; background: #fff; border: .35mm solid #16181A; }}
.bar i {{ position: absolute; left: 0; top: 0; bottom: 0; width: 50%; background: #16181A; }}
.bar span {{ position: absolute; left: 100%; top: -1.9mm; margin-left: 1.8mm; font-size: 8pt; font-weight: 700; background: #fff; color: #16181A;
        padding: .5mm 1.4mm; white-space: nowrap; line-height: 1.2; }}
.north {{ position: absolute; z-index: 4; width: 11mm; height: 11mm; }}

/* pictures without gaps */
.mosaic {{ display: grid; height: 100%; gap: 1.6mm; background: var(--dark); }}
.mosaic > div {{ position: relative; overflow: hidden; min-width: 0; min-height: 0; }}
.mosaic .text {{ padding: 9mm var(--m); display: flex; flex-direction: column; justify-content: flex-end; }}
.mosaic .text h2 {{ font-size: 31pt; }}
.mosaic .text p {{ margin: 4mm 0 0; }}
.tile {{ padding: 7mm 8mm; display: flex; flex-direction: column; justify-content: space-between; }}
.tile .num {{ font-size: 68pt; line-height: .95; }}
.tile .num small {{ font-size: 24pt; margin-left: 1.5mm; }}
.tile .what {{ font-size: 15pt; line-height: 1.3; }}

/* columns: years, options */
.cols {{ display: grid; height: 100%; gap: 1.6mm; background: var(--dark); }}
.cols > div {{ display: flex; flex-direction: column; min-width: 0; min-height: 0; }}
.cols .pic {{ position: relative; flex: 1; min-height: 0; overflow: hidden; }}
.cols .txt {{ padding: 6mm 7mm 8mm; font-size: 10.5pt; line-height: 1.38; }}
.cols .txt .num {{ font-size: 30pt; line-height: 1; margin-bottom: 2.5mm; }}
.cols .txt h3 {{ font-size: 17pt; margin-bottom: 2.5mm; }}
.cols .txt p {{ margin: 0; }}
.headed {{ display: grid; grid-template-rows: auto 1fr; height: 100%; }}
.headed > header {{ padding: 8mm var(--m); display: grid; grid-template-columns: 1fr 1.2fr; gap: 14mm; align-items: end; }}
.headed > header p {{ margin: 0; }}

.closing .plate {{ position: absolute; left: 0; bottom: 0; padding: 10mm 14mm 11mm var(--m); max-width: 250mm; }}
.closing h2 {{ font-size: 40pt; }}
.closing p {{ margin: 4mm 0 0; font-size: 13pt; }}

/* line drawings */
.lines {{ position: absolute; inset: 0; }}
.lines .dw {{ position: absolute; overflow: hidden; }}
.lines .tag {{ position: absolute; transform: translate(-50%, -50%); font-size: 8.5pt; line-height: 1.12; font-weight: 700; text-align: center; white-space: nowrap;
        padding: .3mm 1mm; z-index: 3; }}
.lines .name {{ position: absolute; font-size: 9.5pt; line-height: 1.25; z-index: 4; white-space: nowrap; }}
.lines .name b {{ font-family: "{heading}"; font-size: 14pt; margin-right: 3mm; }}
.lines .lev {{ position: absolute; font-size: 7.5pt; line-height: 1; white-space: nowrap; border-top: .15mm solid currentColor; padding-top: .8mm; z-index: 2; }}
.lines .bar, .lines .bar span {{ background: none; color: inherit; }}
.lines .bar {{ height: 1.1mm; border: .25mm solid currentColor; }}
.lines .bar i {{ background: currentColor; }}
.lines .bar span {{ top: -1.4mm; padding: 0; }}
.lines .head {{ position: absolute; z-index: 4; }}
.lines .head h2 {{ font-size: 32pt; }}
.lines .head p {{ margin: 4mm 0 0; }}
.lines .head .notes {{ margin-top: 5mm; font-size: 11.5pt; }}
.lines .head .two {{ columns: 2; }}
.lines .floor {{ position: absolute; width: 62mm; transform: translateY(-50%); font-size: 10.5pt; line-height: 1.3; border-top: .25mm solid currentColor; padding-top: 1.6mm; z-index: 3; }}
.lines .floor b {{ display: block; font-family: "{heading}"; font-size: 14pt; }}
.pin {{ position: absolute; z-index: 3; width: 0; height: 0; }}
.pin::before {{ content: ""; position: absolute; left: -.2mm; bottom: 0; width: .4mm; height: 14mm; background: #fff; }}
.pin span {{ position: absolute; left: -.2mm; bottom: 14mm; background: var(--dark); color: {_on(c['dark'])}; font-size: 10pt; font-weight: 700; line-height: 1; padding: 1.6mm 2.4mm; white-space: nowrap; }}
.lines .north {{ position: absolute; width: 10mm; height: 10mm; }}
{LINE_CSS}{DETAIL_CSS}
.credit {{ position: absolute; right: 0; top: 0; background: var(--dark); color: {_on(c['dark'])}; font-size: 7pt; line-height: 1.3; padding: 2mm 3.5mm;
        max-width: 170mm; z-index: 4; }}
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


def _notes(notes) -> str:
    return "<ol class='notes'>" + "".join(f"<li>{esc(n)}</li>" for n in notes) + "</ol>" if notes else ""


def north(angle) -> str:
    """A north arrow; angle: how far north lies from the top of the page, clockwise in degrees."""
    return (f'<svg viewBox="-12 -12 24 24"><circle r="11" fill="#fff" stroke="#16181A"/><g transform="rotate({angle:.1f})">'
            f'<path d="M0 -9 L4.6 7 L0 4 Z" fill="#16181A"/><path d="M0 -9 L-4.6 7 L0 4 Z" fill="#fff" stroke="#16181A" stroke-width=".8"/></g></svg>')


class Booklet:
    """tone: dark, light, mid (light with a little dark), a1 or a2, the project colour under a panel, a tile or a drawing."""

    def __init__(self, ident: dict, project: str, place: str):
        self.ident, self.project, self.place = ident, project, place
        self.pages: list[str] = []

    def _add(self, inner: str, cls: str = "", tab: bool = True) -> None:
        t = f'<div class="tab">{esc(self.project)}<b>{len(self.pages) + 1}</b></div>' if tab else ""
        self.pages.append(f'<section class="page {cls}">{inner}{t}</section>')

    def _pic(self, path, caption="", at="50% 50%") -> str:
        c = caption if isinstance(caption, (tuple, list)) else ("", caption)
        words = (f"<b>{esc(c[0])}</b>" if c[0] else "") + esc(c[1])
        return img(path, "fill", f"object-position:{at}") + (f'<div class="cap">{words}</div>' if words else "")

    def cover(self, title, place_line, image, tone="dark", at="50% 50%"):
        self._add(f'{img(image, "fill", f"object-position:{at}")}<div class="plate t-{tone}"><h1>{esc(title)}</h1>'
                  f'<div class="place">{esc(place_line)}</div></div>', "cover", tab=False)

    def image(self, image, caption="", at="50% 50%"):
        self._add(self._pic(image, caption, at))

    def split(self, title, text, image, side="left", size=118, tone="dark", lead="", facts=(), caption="", notes=(), at="50% 50%"):
        """A text panel on a side (left, right, top or bottom) of a picture. size: the panel in mm. facts: [(name, value)]."""
        lead = f'<p class="lead">{esc(lead)}</p>' if lead else ""
        rows = "<dl>" + "".join(f"<dt>{esc(a)}</dt><dd>{esc(b)}</dd>" for a, b in facts) + "</dl>" if facts else ""
        words = f"{lead}{paras(text)}{_notes(notes)}{rows}"
        flat = side in ("top", "bottom")
        panel = (f'<div class="panel t-{tone}">' + (f'<div class="wide"><h2>{esc(title)}</h2><div>{words}</div></div>' if flat else f"<h2>{esc(title)}</h2>{words}") + "</div>")
        media = f'<div class="media">{self._pic(image, caption, at)}</div>'
        grid = f"{size}mm 1fr" if side in ("left", "top") else f"1fr {size}mm"
        self._add(f'<div class="split" style="grid-template-{"rows" if flat else "columns"}:{grid}">'
                  f'{panel + media if side in ("left", "top") else media + panel}</div>')

    def plan(self, title, image, frame, side="right", size=92, tone="dark", ground="light", text=(), notes=(), marks=(), labels=(), line="", angle=None,
             bar=None, bar_at=None):
        """A plan or a section that fills the page. frame: from views.json; marks: the places of the notes, labels:
        [(place, text)], places as (u, v) or (along, z)."""
        from views import spot                              # tools/render/views.py
        W, H = frame["page"]
        put = lambda p: "left:{:.2f}%;top:{:.2f}%".format(*spot(frame, *p))  # noqa: E731
        dots = "".join(f'<div class="dot t-a1" style="{put(p)}">{k + 1}</div>' for k, p in enumerate(marks))
        tags = "".join(f'<div class="lab" style="{put(p)}">{esc(t)}</div>' for p, t in labels)
        inner = self._bar(frame, bar, bar_at or ((12, 10) if side == "right" else (size + 12, 10)))
        if angle is not None:
            x = 12 if side == "right" else size + 12
            inner += f'<div class="north" style="left:{x}mm;top:11mm">{north(angle)}</div>'
        panel = (f'<div class="panel t-{tone}" style="{side}:0;width:{size}mm"><h2>{esc(title)}</h2><div class="scale">{esc(line or f"Scale 1:{frame["scale"]}")}</div>'
                 f'{paras(text)}{_notes(notes)}</div>') if title else ""
        self._add(f'<div class="draw t-{ground}">{img(image)}</div>{dots}{tags}{inner}{panel}', "plan")
        assert W and H

    def _bar(self, frame, metres=None, at=(12, 10)) -> str:
        k = 1000 / frame["scale"]
        m = metres or next(q for q in (100, 50, 40, 20, 10, 5, 2, 1, .5) if q * k <= 62)
        return f'<div class="bar" style="left:{at[0]}mm;bottom:{at[1]}mm;width:{m * k:.1f}mm"><i></i><span>{m} m</span></div>'

    def places(self, image, frame, labels, title="", text=(), tone="dark", at=(0, 0), width=150):
        """A picture with perspective and the names of places in it. labels: [((u, v, z) or (left %, top %), name)];
        frame: from views.json."""
        from views import spot as at_page
        spot = lambda f, *p: at_page(f, *p) if len(p) == 3 else p                   # noqa: E731, a pair is a place in % of the page
        tags = "".join('<div class="pin" style="left:{:.2f}%;top:{:.2f}%"><span>{}</span></div>'.format(*spot(frame, *p), esc(t)) for p, t in labels
                       if 1 < spot(frame, *p)[0] < 88 and 8 < spot(frame, *p)[1] < 98)      # a pin off the page makes the browser shrink the print
        words = f'<div class="t-{tone}" style="position:absolute;left:{at[0]}mm;top:{at[1]}mm;width:{width}mm;padding:var(--m);z-index:4"><h2>{esc(title)}</h2>' \
                f'<div style="margin-top:4mm">{paras([text] if isinstance(text, str) else text)}</div></div>' if title else ""
        self._add(f'{img(image, "fill")}{tags}{words}')

    def axon(self, title, image, frame, tone="light", text=(), floors=(), labels=(), notes=(), marks=(), size=112, side="left"):
        """An exploded view over the whole page. floors: [((u, v, z, storey), name, words)], written beside their floor at the
        page's other edge; labels: [(place, text)]; marks: the places of the notes."""
        from views import spot
        put = lambda p: "left:{:.2f}%;top:{:.2f}%".format(*spot(frame, *p))      # noqa: E731
        out = "".join(f'<div class="tag t-{tone}" style="{put(p)}">{esc(t)}</div>' for p, t in labels)
        out += "".join(f'<div class="dot t-a1" style="{put(p)}">{k + 1}</div>' for k, p in enumerate(marks))
        edge = "right" if side == "left" else "left"
        for p, name, words in floors:
            out += f'<div class="floor" style="{edge}:13mm;top:{spot(frame, *p)[1]:.2f}%"><b>{esc(name)}</b>{esc(words)}</div>'
        head = f'<div class="head" style="{side}:13mm;top:13mm;width:{size}mm"><h2>{esc(title)}</h2>{paras([text] if isinstance(text, str) else text)}{_notes(notes)}</div>'
        self._add(f'<div class="lines t-{tone}">{img(image, "fill")}{out}{head}</div>', "lined")

    def linework(self, items, tone="light", title="", text=(), notes=(), head=(13, 13, 110), head_tone="", pictures=(), blocks=(), new="a1"):
        """A page of line drawings (linework.py) on one colour. items: dicts with svg, frame, at (left and top in mm), and name,
        labels [(place, text)], marks [place], levels [(z, text)] (sections: a line at the left edge of the drawing), north, bar,
        patches [(corner, corner)] that cover a part of the drawing.
        head: left, top and width of the title and its text, head_tone: its colour when it lies on a block. pictures: [(path, caption, (left, top, width, height)[, tone])];
        blocks: [(tone, (left, top, width, height), html)] lie under everything. new: the colour of new parts in details (detail.py)."""
        from views import spot
        out = "".join(f'<div class="t-{t}" style="position:absolute;left:{x}mm;top:{y}mm;width:{w}mm;height:{h}mm">{inner}</div>' for t, (x, y, w, h), inner in blocks)
        for it in items:
            fr, (x, y) = it["frame"], it.get("at", (0, 0))
            W, H = fr["page"]
            t = it.get("tone", tone)
            tags = ""
            for a, b in it.get("patches", ()):            # covers a part of the drawing: [(corner, opposite corner)]
                (x0, y0), (x1, y1) = spot(fr, *a), spot(fr, *b)
                tags += f'<div class="t-{t}" style="position:absolute;left:{min(x0, x1):.2f}%;top:{min(y0, y1):.2f}%;width:{abs(x1 - x0):.2f}%;height:{abs(y1 - y0):.2f}%"></div>'
            tags += "".join('<div class="tag t-{}" style="left:{:.2f}%;top:{:.2f}%">{}</div>'.format(t, *spot(fr, *p), esc(q).replace("\n", "<br>")) for p, q in it.get("labels", ()))
            tags += "".join('<div class="dot t-a1" style="left:{:.2f}%;top:{:.2f}%">{}</div>'.format(*spot(fr, *p), k + it.get("first", 1)) for k, p in enumerate(it.get("marks", ())))
            for z, q in it.get("levels", ()):
                tags += f'<div class="lev" style="left:0;top:{spot(fr, fr.get("mid", 0), z)[1]:.2f}%;width:{it.get("level_width", 26)}mm">{esc(q)}</div>'
            if it.get("north") is not None:
                tags += f'<div class="north" style="right:0;top:0">{north(it["north"])}</div>'
            fill = f"t-{t}" if t != tone else ""
            out += f'<div class="dw {fill}" style="left:{x}mm;top:{y}mm;width:{W}mm;height:{H}mm">{it["svg"]}{tags}</div>'
            if it.get("name"):
                nx, ny = it.get("name_at", (x + 2, y + H + 1.5))
                out += f'<div class="name {fill}" style="left:{nx}mm;top:{ny}mm"><b>{esc(it["name"])}</b>1:{fr["scale"]}</div>'
            if it.get("bar", True):
                bx, by = it.get("bar_at", (x + 4, 297 - y - H + 4))
                out += f'<div class="{fill}" style="background:none">{self._bar(fr, it.get("bar") if isinstance(it.get("bar"), int) and it.get("bar") is not True else None, (bx, by))}</div>'
        for p in pictures:
            x, y, w, h = p[2]
            out += f'<div style="position:absolute;overflow:hidden;left:{x}mm;top:{y}mm;width:{w}mm;height:{h}mm">{self._pic(p[0], p[1])}</div>'
        if title:
            out += (f'<div class="head{" t-" + head_tone if head_tone else ""}" style="left:{head[0]}mm;top:{head[1]}mm;width:{head[2]}mm"><h2>{esc(title)}</h2>{paras([text] if isinstance(text, str) else text)}{_notes(notes)}</div>')
        self._add(f'<div class="lines t-{tone}" style="--new:var(--{new})">{out}</div>', "lined")

    def strips(self, title, text, items, tone="dark", head=True, row=()):
        """Drawings as strips of the full page width under each other. items: [(image, frame, name, labels)]; the pages of the
        frames share the height that the head leaves."""
        from views import spot
        out = ""
        for image, frame, name, labels in items:
            tags = "".join('<div class="lab" style="left:{:.2f}%;top:{:.2f}%">{}</div>'.format(*spot(frame, *p), esc(t)) for p, t in labels)
            out += (f'<div style="position:relative;height:{frame["page"][1]}mm;overflow:hidden">{img(image, "fill")}{tags}{self._bar(frame, None, (12, 14))}'
                    f'<div class="cap"><b>{esc(name)}</b>1:{frame["scale"]}</div></div>')
        body = f'<header class="t-{tone}"><h2>{esc(title)}</h2><p>{esc(text)}</p></header>' if head else "<i></i>"
        pics = "".join(f'<div style="position:relative;overflow:hidden">{self._pic(p, c)}</div>' for p, c in row)      # pictures under the drawings
        pics = f'<div style="flex:1;min-height:0;display:grid;gap:1.6mm;grid-template-columns:repeat({len(row)},1fr)">{pics}</div>' if row else ""
        self._add(f'<div class="headed">{body}<div style="display:flex;flex-direction:column;gap:1.6mm;min-height:0">{out}{pics}</div></div>')

    def floors(self, items):
        """Floor plans side by side, each on its own colour. items: [(image, frame, name, labels, tone)]; the frames' pages share
        the 420 mm of the page."""
        from views import spot
        out = ""
        for image, frame, name, labels, tone in items:
            tags = "".join('<div class="lab" style="left:{:.2f}%;top:{:.2f}%">{}</div>'.format(*spot(frame, *p), esc(t)) for p, t in labels)
            out += (f'<div class="t-{tone}" style="position:relative;overflow:hidden">{img(image, "fill")}{tags}{self._bar(frame, None, (12, 16))}'
                    f'<div class="cap"><b>{esc(name)}</b>1:{frame["scale"]}</div></div>')
        self._add(f'<div class="cols" style="grid-template-columns:{" ".join(f"{i[1]["page"][0]}fr" for i in items)}">{out}</div>')

    def mosaic(self, cells, columns="1fr 1fr", rows="1fr 1fr"):
        """A page of pictures, text, numbers and colours. cells: dicts with area (CSS "row / column / row / column" or a span), and
        image + caption (+ at), or title + text (+ tone), or number + unit + what (+ tone)."""
        out = ""
        for c in cells:
            st = f'style="grid-area:{c["area"]}"' if c.get("area") else ""
            tone = f't-{c.get("tone", "dark")}'
            if "image" in c:
                out += f'<div {st}>{self._pic(c["image"], c.get("caption", ""), c.get("at", "50% 50%"))}</div>'
            elif "number" in c:
                out += (f'<div class="tile {tone}" {st}><div class="num">{esc(c["number"])}<small>{esc(c.get("unit", ""))}</small></div>'
                        f'<div class="what">{esc(c["what"])}</div></div>')
            else:
                body = paras([c["text"]] if isinstance(c.get("text"), str) else c.get("text", ()))
                rows_ = "<dl>" + "".join(f"<dt>{esc(a)}</dt><dd>{esc(b)}</dd>" for a, b in c["facts"]) + "</dl>" if c.get("facts") else ""
                out += f'<div class="text {tone}" {st}><h2>{esc(c["title"])}</h2>{body}{rows_}</div>'
        self._add(f'<div class="mosaic" style="grid-template-columns:{columns};grid-template-rows:{rows}">{out}</div>')

    def columns(self, items, title="", text="", tone="dark"):
        """Side by side, full height. items: dicts with image (or images, stacked), name or year, text, tone, at."""
        out = ""
        for it in items:
            pics = "".join(f'<div class="pic">{img(p, "fill", f"object-position:{it.get("at", "50% 50%")}")}</div>' for p in (it.get("images") or [it["image"]]))
            name = f'<div class="num">{esc(it["year"])}</div>' if it.get("year") else f'<h3>{esc(it["name"])}</h3>'
            out += f'<div class="t-{it.get("tone", "light")}">{pics}<div class="txt">{name}<p>{esc(it["text"])}</p></div></div>'
        grid = f'<div class="cols" style="grid-template-columns:repeat({len(items)},1fr);min-height:0">{out}</div>'
        if title:
            grid = f'<div class="headed"><header class="t-{tone}"><h2>{esc(title)}</h2><p>{esc(text)}</p></header>{grid}</div>'
        self._add(grid)

    def closing(self, title, line, image, credit="", tone="dark", at="50% 50%"):
        c = f'<div class="credit">{esc(credit)}</div>' if credit else ""
        self._add(f'{img(image, "fill", f"object-position:{at}")}{c}<div class="plate t-{tone}"><h2>{esc(title)}</h2><p>{esc(line)}</p></div>', "closing")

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
