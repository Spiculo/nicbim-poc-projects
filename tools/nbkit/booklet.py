"""The presentation booklet: A3 landscape pages in the project's identity, printed to PDF (decision P22).

Pages are HTML made from NicBim outputs: renders (PNG) and drawings (SVG, inlined so the project's fonts
apply). A Chromium browser in headless mode prints them; BROWSER overrides the path.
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


def esc(text: str) -> str:
    return html.escape(text or "")


def _faces(ident: dict) -> str:
    out = []
    for family in {*ident["booklet_fonts"]}:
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
:root {{ --dark: {c['dark']}; --light: {c['light']}; --a1: {c['accent1']}; --a2: {c['accent2']}; }}
@page {{ size: 420mm 297mm; margin: 0; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; font-family: "{body}"; color: var(--dark); font-size: 11.5pt; line-height: 1.45; }}
h1, h2, h3, .kicker, .num {{ font-family: "{heading}"; font-weight: 700; margin: 0; }}
.page {{ width: 420mm; height: 297mm; position: relative; overflow: hidden; background: var(--light);
         page-break-after: always; padding: 22mm 24mm 20mm 24mm; display: flex; flex-direction: column; }}
.page.dark {{ background: var(--dark); color: var(--light); }}
.page.dark .meta, .page.dark .caption {{ color: var(--light); opacity: .8; }}
.bar {{ position: absolute; left: 24mm; right: 24mm; bottom: 9mm; display: flex; justify-content: space-between;
        font-size: 8.5pt; letter-spacing: .04em; opacity: .75; }}
.bar .dot {{ display: inline-block; width: 3mm; height: 3mm; background: var(--a1); border-radius: 50%;
             margin-right: 2mm; vertical-align: -0.3mm; }}
.kicker {{ color: var(--a1); font-size: 11pt; letter-spacing: .12em; text-transform: uppercase; margin-bottom: 4mm; }}
h1 {{ font-size: 54pt; line-height: 1.02; }}
h2 {{ font-size: 30pt; line-height: 1.08; margin-bottom: 6mm; }}
h3 {{ font-size: 15pt; margin: 0 0 2mm 0; }}
p {{ margin: 0 0 3.2mm 0; max-width: 150mm; }}
.lead {{ font-size: 15pt; line-height: 1.35; max-width: 170mm; }}
.cols {{ display: flex; gap: 14mm; flex: 1; min-height: 0; }}
.cols > .text {{ flex: 0 0 120mm; }}
.cols > .fig {{ flex: 1; min-width: 0; display: flex; flex-direction: column; }}
.fig img, .fig svg {{ width: 100%; flex: 1; min-height: 0; object-fit: contain; }}
.fig img.cover {{ object-fit: cover; }}
.caption {{ font-size: 9pt; margin-top: 2mm; color: var(--dark); opacity: .75; }}
.hero {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }}
.hero-shade {{ position: absolute; left: 0; top: 0; bottom: 0; width: 170mm;
               background: linear-gradient(90deg, var(--dark) 0%, var(--dark) 70%, transparent 100%); opacity: .92; }}
.hero-text {{ position: relative; z-index: 2; color: var(--light); max-width: 140mm; margin-top: auto; margin-bottom: 18mm; }}
.hero-text .kicker {{ color: var(--a2); }}
.grid {{ display: grid; gap: 8mm; flex: 1; min-height: 0; }}
.grid.g2 {{ grid-template-columns: 1fr 1fr; }}
.grid.g3 {{ grid-template-columns: 1fr 1fr 1fr; }}
.grid.g22 {{ grid-template-columns: 1fr 1fr; grid-template-rows: 1fr 1fr; }}
.cell {{ display: flex; flex-direction: column; min-height: 0; }}
.cell img, .cell svg {{ width: 100%; flex: 1; min-height: 0; object-fit: cover; border-radius: 1.5mm; }}
.cell svg {{ object-fit: contain; border-radius: 0; background: #fff; }}
.drawing {{ flex: 1; min-height: 0; background: #fff; border: .3mm solid rgba(0,0,0,.12); padding: 6mm;
            display: flex; }}
.drawing svg {{ width: 100%; height: 100%; }}
table {{ border-collapse: collapse; width: 100%; font-size: 10.5pt; }}
th {{ font-family: "{heading}"; text-align: left; border-bottom: .6mm solid var(--a1); padding: 2mm 3mm; }}
td {{ border-bottom: .2mm solid rgba(0,0,0,.15); padding: 2mm 3mm; vertical-align: top; }}
.chosen {{ outline: 1.2mm solid var(--a1); outline-offset: 1.5mm; }}
.tag {{ display: inline-block; background: var(--a1); color: var(--light); font-family: "{heading}";
        font-size: 9pt; padding: .8mm 2.5mm; border-radius: 1mm; letter-spacing: .06em; }}
.tag.alt {{ background: transparent; color: var(--dark); border: .3mm solid var(--dark); }}
.num {{ font-size: 40pt; color: var(--a1); line-height: 1; }}
.stats {{ display: flex; gap: 12mm; margin: 6mm 0; }}
.stats div span {{ display: block; font-size: 9pt; opacity: .8; }}
ul {{ margin: 0; padding-left: 5mm; }} li {{ margin-bottom: 1.8mm; max-width: 150mm; }}
.swatch {{ display: inline-block; width: 16mm; height: 16mm; border-radius: 1mm; margin-right: 3mm; vertical-align: middle; }}
"""


def inline_svg(path) -> str:
    """A NicBim SVG drawing inlined: no XML prolog, sized by its viewBox so it scales to its box."""
    svg = pathlib.Path(path).read_text(encoding="utf-8")
    svg = re.sub(r"<\?xml[^>]*\?>", "", svg)
    start = svg.find("<svg")
    end = svg.find(">", start)
    tag = svg[start:end]
    tag = re.sub(r'\s(width|height)="[^"]*"', "", tag)
    tag += ' preserveAspectRatio="xMidYMid meet"'
    return svg[:start] + tag + svg[end:]


def img(path, cls="") -> str:
    return f'<img class="{cls}" src="{pathlib.Path(path).resolve().as_uri()}">'


class Booklet:
    def __init__(self, ident: dict, project: str, subtitle: str):
        self.ident, self.project, self.subtitle = ident, project, subtitle
        self.pages: list[str] = []

    def _page(self, inner: str, cls: str = "") -> None:
        n = len(self.pages) + 1
        bar = (f'<div class="bar"><span><span class="dot"></span>{esc(self.project)} · {esc(self.subtitle)}</span>'
               f'<span>{n:02d}</span></div>')
        self.pages.append(f'<section class="page {cls}">{inner}{bar}</section>')

    def cover(self, kicker, title, lead, hero):
        self._page(f'{img(hero, "hero")}<div class="hero-shade"></div><div class="hero-text">'
                   f'<div class="kicker">{esc(kicker)}</div><h1>{esc(title)}</h1>'
                   f'<p class="lead" style="margin-top:6mm">{esc(lead)}</p></div>', "dark")

    def text_figure(self, kicker, title, paragraphs, figure, caption="", svg=False, extra=""):
        fig = inline_svg(figure) if svg else img(figure, "cover")
        body = "".join(f"<p>{esc(p)}</p>" for p in paragraphs)
        self._page(f'<div class="kicker">{esc(kicker)}</div><h2>{esc(title)}</h2><div class="cols">'
                   f'<div class="text">{body}{extra}</div><div class="fig">'
                   f'{"<div class=drawing>" + fig + "</div>" if svg else fig}'
                   f'<div class="caption">{esc(caption)}</div></div></div>')

    def drawing(self, kicker, title, svg_path, caption=""):
        self._page(f'<div class="kicker">{esc(kicker)}</div><h2>{esc(title)}</h2>'
                   f'<div class="drawing">{inline_svg(svg_path)}</div><div class="caption">{esc(caption)}</div>')

    def grid(self, kicker, title, items, layout="g2", svg=False):
        cells = []
        for path, caption in items:
            fig = inline_svg(path) if svg or str(path).endswith(".svg") else img(path)
            cells.append(f'<div class="cell">{fig}<div class="caption">{esc(caption)}</div></div>')
        self._page(f'<div class="kicker">{esc(kicker)}</div><h2>{esc(title)}</h2>'
                   f'<div class="grid {layout}">{"".join(cells)}</div>')

    def full(self, image, caption="", kicker="", title=""):
        head = f'<div class="kicker">{esc(kicker)}</div><h2>{esc(title)}</h2>' if title else ""
        self._page(f'{head}<div class="fig" style="flex:1;display:flex;flex-direction:column;min-height:0">'
                   f'{img(image, "cover")}<div class="caption">{esc(caption)}</div></div>')

    def options(self, kicker, title, options, decision):
        cells = []
        for o in options:
            chosen = o.get("chosen")
            tag = '<span class="tag">Chosen</span>' if chosen else '<span class="tag alt">Not chosen</span>'
            rows = "".join(f"<tr><td>{esc(k)}</td><td>{esc(v)}</td></tr>" for k, v in o.get("scores", []))
            cells.append(f'<div class="cell"><div class="{ "chosen" if chosen else "" }" style="flex:1;display:flex;'
                         f'min-height:0">{img(o["image"])}</div><h3 style="margin-top:4mm">{esc(o["name"])} {tag}</h3>'
                         f'<p>{esc(o["text"])}</p><table>{rows}</table></div>')
        layout = "g3" if len(options) == 3 else "g2"
        self._page(f'<div class="kicker">{esc(kicker)}</div><h2>{esc(title)}</h2>'
                   f'<div class="grid {layout}" style="flex:1">{"".join(cells)}</div>'
                   f'<p style="margin-top:4mm;max-width:none"><b>Decision.</b> {esc(decision)}</p>')

    def table(self, kicker, title, headers, rows, note="", side=None):
        head = "".join(f"<th>{esc(h)}</th>" for h in headers)
        body = "".join("<tr>" + "".join(f"<td>{esc(str(c))}</td>" for c in r) + "</tr>" for r in rows)
        table = f'<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'
        if side:
            inner = (f'<div class="cols"><div class="text" style="flex:0 0 190mm">{table}'
                     f'<p class="caption" style="margin-top:4mm">{esc(note)}</p></div>'
                     f'<div class="fig">{img(side[0], "cover")}<div class="caption">{esc(side[1])}</div></div></div>')
        else:
            inner = f'{table}<p class="caption" style="margin-top:4mm">{esc(note)}</p>'
        self._page(f'<div class="kicker">{esc(kicker)}</div><h2>{esc(title)}</h2>{inner}')

    def principles(self, kicker, title, rows, image=None):
        items = "".join(f'<tr><td style="width:55mm"><b>{esc(a)}</b></td><td>{esc(b)}</td></tr>' for a, b in rows)
        side = f'<div class="fig">{img(image, "cover")}</div>' if image else ""
        self._page(f'<div class="kicker">{esc(kicker)}</div><h2>{esc(title)}</h2><div class="cols">'
                   f'<div class="text" style="flex:0 0 200mm"><table>{items}</table></div>{side}</div>')

    def closing(self, kicker, title, paragraphs, items, stats=()):
        st = "".join(f'<div><div class="num">{esc(v)}</div><span>{esc(k)}</span></div>' for k, v in stats)
        body = "".join(f"<p>{esc(p)}</p>" for p in paragraphs)
        lis = "".join(f"<li>{esc(i)}</li>" for i in items)
        self._page(f'<div class="kicker">{esc(kicker)}</div><h2>{esc(title)}</h2>'
                   f'<div class="stats">{st}</div><div class="cols"><div class="text" style="flex:0 0 170mm">{body}</div>'
                   f'<div class="text" style="flex:1"><ul>{lis}</ul></div></div>', "dark")

    def identity_page(self, kicker, title, text):
        c = self.ident["colors"]
        roles = self.ident["fonts"]["roles"]
        sw = "".join(f'<div style="margin-bottom:4mm"><span class="swatch" style="background:{v}"></span>'
                     f'{esc(k)} <code>{esc(v)}</code></div>' for k, v in
                     (("Dark", c["dark"]), ("Light", c["light"]), ("Accent 1", c["accent1"]), ("Accent 2", c["accent2"])))
        fonts = (f'<p style="font-family:\'{roles["heading"]}\';font-size:30pt;font-weight:700;max-width:none">'
                 f'{esc(roles["heading"])}</p><p style="font-size:14pt">{esc(roles["body"])}: '
                 f'Aa Bb Cc Ññ 0123456789 m²</p>')
        self._page(f'<div class="kicker">{esc(kicker)}</div><h2>{esc(title)}</h2><div class="cols">'
                   f'<div class="text">{"".join(f"<p>{esc(p)}</p>" for p in text)}</div>'
                   f'<div class="text">{sw}</div><div class="text">{fonts}</div></div>')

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
                        "--allow-file-access-from-files", "--virtual-time-budget=10000",
                        f"--print-to-pdf={out_pdf}", source.as_uri()], check=True, capture_output=True)
        return out_pdf
