"""Vertical neighbourhood outputs: renders, sheets as PDF, IFC, option render and the booklet (concept-v1)."""
import json
import pathlib
import sys

from booklet import Booklet
from nbkit import ROOT, Studio

SLUG = "torre-aguada"
RELEASE = sys.argv[1] if len(sys.argv) > 1 else "concept-v1"
HERE = pathlib.Path(__file__).resolve().parent
IDENT = json.loads((HERE.parent / "identity.json").read_text())
OUT = ROOT / "projects" / SLUG / "outputs" / RELEASE
RENDERS, SHEETS = OUT / "renders", OUT / "sheets"
PURPOSE = IDENT["purpose"]["name"]

VIEWS = {
    "R01_tower_aerial": dict(style="render", camera={"eye": [170, 150, 170], "target": [0, 0, 92], "fov": 40}),
    "R02_street": dict(style="render", camera={"eye": [-22, -40, 1.7], "target": [0, -15, 50], "fov": 70}),
    "R03_sky_garden": dict(style="render", camera={"eye": [22, -26, 71], "target": [-18, 0, 64.6], "fov": 55},
                           cut=1.5, level="Floor 18"),
    "R04_viewpoint": dict(style="render", camera={"eye": [80, -95, 216], "target": [0, 0, 196], "fov": 38}),
}


def renders(s: Studio) -> dict:
    made = {}
    for name, view in VIEWS.items():
        s.snapshot(RENDERS / f"{name}.png", view="3d", purpose=PURPOSE, size=[1600, 900], **view)
        made[name] = str(RENDERS / f"{name}.png")
        print("render", name)
    s.snapshot(RENDERS / "R05_isometric.png", view="3d", style="textured", purpose=PURPOSE, size=[1600, 900],
               camera={"eye": [160, -140, 150], "target": [0, 0, 92], "fov": 36})
    made["R05_isometric"] = str(RENDERS / "R05_isometric.png")
    return made


def sheets(s: Studio, made: dict) -> None:
    with s.milestone("M5 Pictures on the title sheets", "Cover render and the views sheet filled with renders."):
        s.t("sheets.place_picture", sheet="A000", path=made["R01_tower_aerial"], at=[30, 30], width=520)
        s.t("sheets.place_picture", sheet="A000", path=made["R02_street"], at=[580, 30], width=230)
        s.t("sheets.place_picture", sheet="A901", path=made["R01_tower_aerial"], at=[30, 30], width=380)
        s.t("sheets.place_picture", sheet="A901", path=made["R02_street"], at=[430, 30], width=380)
        s.t("sheets.place_picture", sheet="A901", path=made["R03_sky_garden"], at=[30, 290], width=380)
        s.t("sheets.place_picture", sheet="A901", path=made["R04_viewpoint"], at=[430, 290], width=380)
    for sh in s.t("sheets.list")["sheets"]:
        s.export_sheet(sh["number"], SHEETS / f"{sh['number']}_{sh['title'].replace(' ', '-').replace(':', '').lower()}.pdf")


def option_render() -> None:
    with Studio(SLUG, "Vertical neighbourhood") as s:
        s.t("versions.switch_option", name="Option B - slim tower, no podium")
        s.snapshot(OUT / "options" / "option-b-slim-tower.png", view="3d", style="render", purpose=PURPOSE,
                   size=[1600, 900], camera=VIEWS["R01_tower_aerial"]["camera"])
        s.export_ifc(OUT / "options" / "option-b-slim-tower.ifc")
        s.t("versions.switch_option", name="main")


def drawing_svg(name: str) -> pathlib.Path:
    out = OUT / "booklet-work" / "drawings"
    out.mkdir(parents=True, exist_ok=True)
    with Studio(SLUG, "Vertical neighbourhood") as s:
        path = out / f"{name.replace(' ', '-').lower()}.svg"
        s.export_drawing(name, path)
    return path


def booklet(out_pdf: pathlib.Path) -> None:
    b = Booklet(IDENT, "Torre Aguada: Vertical neighbourhood", "La Aguada, Montevideo")
    b.cover("Ceibo", "A neighbourhood stacked in the air",
            "On the empty rail land next to the Estación Central, a 200 m tower gives La Aguada homes of every "
            "kind, a public podium with a school and a health centre, six sky gardens, and a free viewpoint at the "
            "top.", RENDERS / "R01_tower_aerial.png")
    b.text_figure("The place", "Empty rail land in La Aguada",
                  ["The tallest building in Uruguay is the Torre de las Telecomunicaciones (about 158 m, 2002), on "
                   "the same rail land. The area still has large empty plots and very good access to the centre "
                   "and the port.",
                   "This study puts a 32 m × 32 m tower on a hypothetical 32 m × 32 m lot next to the station. It "
                   "reaches 200 m.",
                   "This is an independent design study. It is not an official project of the city; the land "
                   "status must be checked."],
                  RENDERS / "R05_isometric.png", "The 200 m tower and its 48 m podium in the La Aguada context.")
    b.principles("The idea", "Make architecture human",
                 [("People first", "Homes of every kind (cooperative, social rent, market), with the school and "
                   "health centre at the door."),
                  ("Open ground floor", "The podium is public: school, health centre, shops and a covered "
                   "passage."),
                  ("Shade, water, a place to sit", "Six sky gardens every nine floors, 4 m out on both sides, "
                   "with trees and benches."),
                  ("Use what is there", "Build on empty rail land next to the station; no demolition."),
                  ("Free and for everyone", "The roof viewpoint at 200 m is free and open to anyone."),
                  ("Day and night", "Shops and homes keep the podium and the gardens alive at all hours.")],
                 RENDERS / "R02_street.png")
    b.text_figure("The proposition", "Public base, sky gardens, free top",
                  ["The podium, 48 m × 48 m on three levels, holds a school, a health centre, shops and a covered "
                   "passage. Its glass base opens to the street.",
                   "Above it, the tower: 53 floors of 3.30 m around a 16 m × 12 m core. A glass curtain wall wraps "
                   "the four sides with a 1.6 m grid, one tall skin from floor 3 to the roof.",
                   "Every nine floors the floor plate grows 4 m on both sides into a timber sky garden with trees "
                   "and a railing: small squares in the air for the people who live there.",
                   "At 200 m the roof is a free public viewpoint: a railing, trees and the whole bay in view."],
                  RENDERS / "R03_sky_garden.png", "A sky garden on floor 18, seen in a cutaway: timber deck, trees "
                  "and the glass skin below.")
    b.drawing("The drawings", "South elevation", drawing_svg("South elevation"),
              "South elevation at 1:500 (sheet A201): podium, 53 floors, sky gardens and the roof viewpoint.")
    b.options("The choice", "Why the tower needs a base and a top",
              [{"name": "A. Tower with public podium and sky gardens", "chosen": True,
                "image": RENDERS / "R02_street.png",
                "text": "School, health centre and shops at the base; six sky gardens; free roof viewpoint.",
                "scores": [("Public ground", "5 / 5"), ("Shared outdoor space", "4 / 5"), ("Cost", "3 / 5"),
                           ("Structural simplicity", "3 / 5"), ("Total", "15 / 20")]},
               {"name": "B. Slim tower on bare columns", "chosen": False,
                "image": OUT / "options" / "option-b-slim-tower.png",
                "text": "The tower alone on columns, empty at the base, no sky gardens, no podium. Cheaper and "
                        "simpler, but gives the street nothing.",
                "scores": [("Public ground", "1 / 5"), ("Shared outdoor space", "1 / 5"), ("Cost", "4 / 5"),
                           ("Structural simplicity", "5 / 5"), ("Total", "11 / 20")]}],
              "Option A gives the tower a public base and shared gardens. Option B stays in the NicBim project as a "
              "design option (`Option B - slim tower, no podium`).")
    b.identity_page("Identity", "The Ceibo identity",
                    ["Modern and vertical: slim lines, concrete and glass, green terraces. Named after the ceibo, "
                     "the national flower.",
                     "Space Grotesk sets titles; Inter carries the text. Night blue and river mist hold the drawing; "
                     "ceibo red is the accent for marks and structure; garden green is the sky gardens and openings.",
                     "The sheets print in the Ceibo print pen set; elevations and the section are at 1:500 so the "
                     "full 200 m fits A1."])
    b.closing("Next", "What comes next",
              ["This release fixes the massing, the podium and the sky gardens. Next: wind and structure studies, "
               "and unit layouts.", "The tower from the street: podium and glass base at eye level."],
              ["Check the land status of the rail plots with AFE and the Intendencia.",
               "Test wind at the base and on the sky gardens.",
               "Draw typical unit plans at 1:50 for the cooperative, social rent and market homes.",
               "Detail the sky garden edge and the curtain wall at 1:20."],
              [("200 m", "to the public viewpoint"), ("55", "floors"), ("6", "sky gardens"), ("48 m", "public podium")])
    b.write(out_pdf, OUT / "booklet-work")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    with Studio(SLUG, "Vertical neighbourhood") as s:
        made = renders(s)
        sheets(s, made)
        s.export_ifc(OUT / "model.ifc")
    option_render()
    booklet(OUT / "Torre-Aguada_concept-v1.pdf")
    print("outputs in", OUT)
