"""Plaza of shade outputs: renders, sheets as PDF, IFC, option render and the booklet (concept-v1).

    tools/nbkit/run projects/plaza-independencia/scripts/outputs.py [RELEASE]
"""
import json
import pathlib
import sys

from booklet import Booklet
from nbkit import ROOT, Studio

SLUG = "plaza-independencia"
RELEASE = sys.argv[1] if len(sys.argv) > 1 else "concept-v1"
HERE = pathlib.Path(__file__).resolve().parent
IDENT = json.loads((HERE.parent / "identity.json").read_text())
OUT = ROOT / "projects" / SLUG / "outputs" / RELEASE
RENDERS, SHEETS = OUT / "renders", OUT / "sheets"
PURPOSE = IDENT["purpose"]["name"]

VIEWS = {
    "R01_aerial_axis": dict(style="render", camera={"eye": [230, 95, 48], "target": [100, 30, 2], "fov": 42}),
    "R02_promenade": dict(style="render", camera={"eye": [175, 30, 1.65], "target": [100, 30, 3.2], "fov": 55}),
    "R03_water_garden": dict(style="render", camera={"eye": [128, 14, 6.5], "target": [100, 25, 1.5], "fov": 60}),
    "R04_pergola": dict(style="render", camera={"eye": [52, 8, 1.65], "target": [75, 53, 2.6], "fov": 62}),
}


def renders(s: Studio) -> dict:
    made = {}
    for name, view in VIEWS.items():
        s.snapshot(RENDERS / f"{name}.png", view="3d", purpose=PURPOSE, size=[1600, 900], **view)
        made[name] = str(RENDERS / f"{name}.png")
        print("render", name)
    s.snapshot(RENDERS / "R05_isometric.png", view="3d", style="textured", purpose=PURPOSE, size=[1600, 900],
               camera={"eye": [240, -110, 70], "target": [100, 30, 2], "fov": 38})
    made["R05_isometric"] = str(RENDERS / "R05_isometric.png")
    return made


def sheets(s: Studio, made: dict) -> None:
    with s.milestone("M5 Pictures on the title sheets", "Cover render and the views sheet filled with the release renders."):
        s.t("sheets.place_picture", sheet="A000", path=made["R01_aerial_axis"], at=[30, 30], width=520)
        s.t("sheets.place_picture", sheet="A000", path=made["R02_promenade"], at=[580, 30], width=230)
        s.t("sheets.place_picture", sheet="A901", path=made["R01_aerial_axis"], at=[30, 30], width=380)
        s.t("sheets.place_picture", sheet="A901", path=made["R02_promenade"], at=[430, 30], width=380)
        s.t("sheets.place_picture", sheet="A901", path=made["R03_water_garden"], at=[30, 290], width=380)
        s.t("sheets.place_picture", sheet="A901", path=made["R04_pergola"], at=[430, 290], width=380)
    for sh in s.t("sheets.list")["sheets"]:
        s.export_sheet(sh["number"], SHEETS / f"{sh['number']}_{sh['title'].replace(' ', '-').replace(':', '').lower()}.pdf")


def option_render() -> None:
    with Studio(SLUG, "Plaza of shade") as s:
        s.t("versions.switch_option", name="Option B - central canopy")
        s.snapshot(OUT / "options" / "option-b-central-canopy.png", view="3d", style="render", purpose=PURPOSE,
                   size=[1600, 900], camera=VIEWS["R01_aerial_axis"]["camera"])
        s.export_ifc(OUT / "options" / "option-b-central-canopy.ifc")
        s.t("versions.switch_option", name="main")


def drawing_svg(name: str) -> pathlib.Path:
    out = OUT / "booklet-work" / "drawings"
    out.mkdir(parents=True, exist_ok=True)
    with Studio(SLUG, "Plaza of shade") as s:
        path = out / f"{name.replace(' ', '-').lower()}.svg"
        s.export_drawing(name, path)
    return path


def booklet(out_pdf: pathlib.Path) -> None:
    b = Booklet(IDENT, "Plaza of shade", "Plaza Independencia, Montevideo")
    b.cover("Civic calm", "A square to stay in",
            "Plaza Independencia is the main square of Montevideo and mostly paved. This study adds shade, "
            "water and seats on both long sides, and keeps the great view from 18 de Julio to the Puerta de la "
            "Ciudadela.", RENDERS / "R01_aerial_axis.png")
    b.text_figure("The place", "A civic room with little shade",
                  ["Carlo Zucchi planned the square in 1837 on the place of the old Ciudadela. Carlos Thays "
                   "designed its gardens in 1905 and its 33 palms. The Artigas monument and mausoleum stand at "
                   "the centre.",
                   "Palacio Salvo, Teatro Solís, Palacio Estévez and the Torre Ejecutiva face it. In 2026 the "
                   "Intendencia announced new pavements, ramps, lighting, fountain repairs, new planting and the "
                   "reopening of the old public toilets.",
                   "This is an independent design study, not an official project of the city."],
                  RENDERS / "R05_isometric.png", "The square and its surroundings, north at the back.")
    b.principles("The idea", "Make architecture human",
                 [("People first", "Shade, seats and water at the scale of the person, not the monument."),
                  ("Open ground floor", "The whole square is public and step-free from every side."),
                  ("Shade, water, a place to sit", "Eight 36 m timber pergolas on the two long sides, a 120 m "
                   "water garden with mist jets, 36 granite benches and movable chairs."),
                  ("Use what is there", "The axis, the monument, the 33 palms and the view to the Puerta de la "
                   "Ciudadela stay."),
                  ("Free and for everyone", "Everything added is public and free."),
                  ("Day and night", "Warm low lighting on paths and pergolas (specified, not modelled).")],
                 RENDERS / "R02_promenade.png")
    b.text_figure("The proposition", "Shade on both sides, water on the north",
                  ["Four timber pergolas on each long side, 3.4 m high, columns and louver beams, sit off the main "
                   "east-west axis. The view from 18 de Julio to the Puerta de la Ciudadela stays open.",
                   "A 120 m water garden with mist jets lies north of the axis, between the palm rows. It cools "
                   "the air and gives children something to play with.",
                   "Granite benches face the water and the monument. Movable chairs let people choose sun or "
                   "shade.",
                   "The pergolas use palm timber colour (`#3F6B4A`) with ochre steel edges (`#C9A66B`)."],
                  RENDERS / "R03_water_garden.png", "The water garden and mist jets, north of the axis.")
    b.drawing("The drawings", "Plaza plan", drawing_svg("Plaza plan"),
              "Plaza plan at 1:250 (see sheet A102): pergolas on both long sides, water garden, benches, palms.")
    b.options("The choice", "Why shade at the edges",
              [{"name": "A. Edge pergolas and water garden", "chosen": True, "image": RENDERS / "R04_pergola.png",
                "text": "Shades both paths and keeps the civic views and the ceremonies' axis.",
                "scores": [("Shade", "4 / 5"), ("Views kept", "5 / 5"), ("Cost", "4 / 5"), ("Ceremonies", "5 / 5"),
                           ("Total", "18 / 20")]},
               {"name": "B. Central canopy over the axis", "chosen": False,
                "image": OUT / "options" / "option-b-central-canopy.png",
                "text": "One 7 m canopy along the axis shades the whole walk but closes the view of the monument "
                        "and leaves no room for official ceremonies.",
                "scores": [("Shade", "5 / 5"), ("Views kept", "1 / 5"), ("Cost", "2 / 5"), ("Ceremonies", "2 / 5"),
                           ("Total", "10 / 20")]}],
              "Option A wins on the civic view and on ceremonies, which matter most in this square. Option B stays "
              "in the NicBim project as a design option (`Option B - central canopy`).")
    b.identity_page("Identity", "The Civic calm identity",
                    ["Granite and paper stone, classical order with modern lightness: the square is calm and "
                     "symmetric.",
                     "Cormorant Garamond sets titles; Source Sans 3 carries the text. Palm green is the one "
                     "accent (pen 26, tree crowns), salvo ochre marks the water edge and grids.",
                     "The sheets print in the Civic print pen set; cut lines are granite grey, structure palm "
                     "green."])
    b.closing("Next", "What comes next",
              ["This release fixes the shade layout and the chosen option. Next: the heritage review and the "
               "coordination with the works the Intendencia announced in 2026.",
               "The promenade from 18 de Julio, looking west to the Puerta de la Ciudadela."],
              ["Present to the Comisión del Patrimonio Cultural de la Nación for comment.",
               "Coordinate with the Intendencia's pavement, lighting and toilet works.",
               "Detail the pergola column base and the mist jets at 1:20.",
               "Check the 33 palms against the current survey."],
              [("8", "timber pergolas"), ("120 m", "water garden"), ("36", "granite benches"), ("33", "palms kept")])
    b.write(out_pdf, OUT / "booklet-work")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    with Studio(SLUG, "Plaza of shade") as s:
        made = renders(s)
        sheets(s, made)
        s.export_ifc(OUT / "model.ifc")
    option_render()
    booklet(OUT / "Plaza-of-shade_concept-v1.pdf")
    print("outputs in", OUT)
