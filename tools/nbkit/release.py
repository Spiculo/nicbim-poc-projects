"""The files of a release, taken from the NicBim model: drawings (SVG), sheets (PDF), the IFC and the areas.

Each project's scripts/outputs.py names its sheets and drawings and calls run(). The pictures and the booklet come from
its scripts/book.py. Nothing here changes the model."""
from __future__ import annotations

import json
import pathlib
import sys
import zipfile

PAPER = {"A1": (841, 594), "A3": (420, 297)}


def ifc(s, out: pathlib.Path) -> None:
    """The model as .ifczip (the standard zipped IFC, a tenth of the size), with outlines every program can read."""
    import ifcopenshell
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "render"))
    import ifcfix

    s.export_ifc(out)
    model = ifcopenshell.open(str(out))
    print(out.name, "outlines repaired:", ifcfix.repair(model), flush=True)
    model.write(str(out))
    with zipfile.ZipFile(out.with_suffix(".ifczip"), "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.write(out, out.name)
    out.unlink()


def sheet(s, info: dict, out: pathlib.Path, work: pathlib.Path, prefix: str, fonts: list, change=None) -> None:
    from booklet import svg_to_pdf

    svg = work / f"sheet-{info['number']}.svg"
    for attempt in range(8):              # the drawing worker can stop on a heavy drawing; a new one usually succeeds
        try:
            s.t("sheets.export", sheet=info["number"], format="svg", out=str(svg))
            break
        except Exception as ex:  # noqa: BLE001
            if attempt == 7:
                raise
            print("retry", info["number"], str(ex)[:120], flush=True)
    if change:
        change(svg)
    svg_to_pdf(svg, out / "sheets" / f"{prefix}-{info['number']} {info['title'].replace(':', ' -')}.pdf", *PAPER[info["paper"]], fonts)
    print("sheet", info["number"], flush=True)


def run(b, slug: str, name: str, out: pathlib.Path, prefix: str, sheets: list, drawings: list, levels=(), options=None, change=None) -> None:
    """b: the project's build module. levels: whose areas go to areas.json. options: {file name: design option}.
    change: {sheet number: function that edits the sheet's SVG}."""
    from nbkit import Studio

    steps = sys.argv[1:] or ["exports"]
    if steps not in (["exports"], ["ifc"]):
        raise SystemExit("outputs.py has two steps: exports (everything) and ifc (the model only). The renders and the booklet are in book.py.")
    work = out / "_work"
    work.mkdir(parents=True, exist_ok=True)
    with Studio(slug, name) as s:
        if steps == ["ifc"]:
            sheets, drawings, levels = (), (), ()
        there = {x["number"]: x for x in s.t("sheets.list")["sheets"]}
        for number in sheets:
            sheet(s, there[number], out, work, prefix, list(b.IDENT["fonts"]["files"]), (change or {}).get(number))
        for d in drawings:
            s.export_drawing(d, out / "drawings" / f"{d}.svg")
        ifc(s, out / "ifc" / f"{slug}.ifc")
        for file, option in (options or {}).items():
            with s.option(option):
                ifc(s, out / "ifc" / f"{file}.ifc")
        if levels:
            areas = {lv: s.t("areas.plan", level=lv) for lv in levels}
            (out / "areas.json").write_text(json.dumps(areas, indent=1, ensure_ascii=False))
