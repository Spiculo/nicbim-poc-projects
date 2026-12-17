"""Club Neptuno outputs: renders, sheets as PDF, IFC and the booklet (release concept-v1).

    tools/nbkit/run projects/club-neptuno/scripts/outputs.py [RELEASE]

Writes to projects/club-neptuno/outputs/<release>/ (decision P12): renders/, sheets/, model.ifc and
booklet.pdf. Pictures are placed on the cover and views sheet first, so the exported PDFs include them.
"""
import json
import pathlib
import subprocess
import sys

from booklet import Booklet
from nbkit import ROOT, Studio

SLUG = "club-neptuno"
RELEASE = sys.argv[1] if len(sys.argv) > 1 else "concept-v1"
HERE = pathlib.Path(__file__).resolve().parent
IDENT = json.loads((HERE.parent / "identity.json").read_text())
OUT = ROOT / "projects" / SLUG / "outputs" / RELEASE
RENDERS = OUT / "renders"
SHEETS = OUT / "sheets"
PURPOSE = IDENT["purpose"]["name"]

VIEWS = {
    "R01_aerial_port": dict(style="render", camera={"eye": [92, 122, 46], "target": [30, 22, 8], "fov": 42}),
    "R02_piedras_eye": dict(style="render", camera={"eye": [50, -9, 1.65], "target": [30, 3, 5], "fov": 62}),
    "R03_pool_cutaway": dict(style="render", camera={"eye": [-30, -45, 45], "target": [32, 25, 0], "fov": 40},
                             cut=4.5, level="Ground"),
    "R04_roof_terrace": dict(style="render", camera={"eye": [98, -34, 56], "target": [32, 25, 20.5], "fov": 36}),
}


def renders(s: Studio) -> dict:
    made = {}
    for name, view in VIEWS.items():
        r = s.snapshot(RENDERS / f"{name}.png", view="3d", purpose=PURPOSE, size=[1600, 900], **view)
        made[name] = str(RENDERS / f"{name}.png")
        print("render", name, r.get("framed"))
    r = s.snapshot(RENDERS / "R05_isometric.png", view="3d", style="textured", purpose=PURPOSE, size=[1600, 900],
                   camera={"eye": [112, -72, 62], "target": [32, 25, 8], "fov": 38})
    made["R05_isometric"] = str(RENDERS / "R05_isometric.png")
    return made


def sheets(s: Studio, made: dict) -> None:
    with s.milestone("M6 Pictures on the title sheet", "Cover render and the views sheet filled with the release renders."):
        s.t("sheets.place_picture", sheet="A000", path=made["R01_aerial_port"], at=[30, 30], width=520)
        s.t("sheets.place_picture", sheet="A000", path=made["R02_piedras_eye"], at=[580, 30], width=230)
        s.t("sheets.place_picture", sheet="A901", path=made["R01_aerial_port"], at=[30, 30], width=380)
        s.t("sheets.place_picture", sheet="A901", path=made["R02_piedras_eye"], at=[430, 30], width=380)
        s.t("sheets.place_picture", sheet="A901", path=made["R03_pool_cutaway"], at=[30, 290], width=380)
        s.t("sheets.place_picture", sheet="A901", path=made["R04_roof_terrace"], at=[430, 290], width=380)
    for sh in s.t("sheets.list")["sheets"]:
        s.export_sheet(sh["number"], SHEETS / f"{sh['number']}_{sh['title'].replace(' ', '-').lower()}.pdf")


def option_renders() -> None:
    """Renders and IFC for the two options tried (from their NicBim branches), for docs/options.md."""
    out = OUT / "options"
    for key, branch in (("facade-a-glass", "Facade A - glass skin"), ("facade-c-screen", "Facade C - tile screen")):
        with Studio(SLUG, "Club Neptuno") as s:
            s.t("versions.switch_option", name=branch)
            s.snapshot(out / f"{key}.png", view="3d", style="render", purpose=PURPOSE, size=[1600, 900],
                       camera=VIEWS["R01_aerial_port"]["camera"])
            s.snapshot(out / f"{key}_street.png", view="3d", style="render", purpose=PURPOSE, size=[1600, 900],
                       camera=VIEWS["R02_piedras_eye"]["camera"])
            s.export_ifc(out / f"{key}.ifc")
            s.t("versions.switch_option", name="main")


def booklet(out_pdf: pathlib.Path) -> None:
    b = Booklet(IDENT, "Club Neptuno: Open water", "Ciudad Vieja, Montevideo")
    b.cover("Open water", "The pool is open to the street",
            "Club Neptuno has been empty since 2019 with the only 50 m Olympic pool in Montevideo inside. "
            "This study gives the 1945 block a new skin and gives the block back to the city.",
            RENDERS / "R01_aerial_port.png")
    b.text_figure("The place", "A full block, closed since 2019",
                  ["Club Neptuno was built from 1945. It fills a whole block of Ciudad Vieja between the port "
                   "and Piedras street, five floors and more than 5,000 m².",
                   "It holds the only 50 m Olympic pool in Montevideo, a football court, a basketball court and "
                   "gyms. The Intendencia took it over in 2019 for debts. Since then it has been empty, and "
                   "people without homes sleep against its outer walls.",
                   "This is an independent design study, not an official project of the city."],
                  RENDERS / "R05_isometric.png",
                  "The 1945 block in its context. South-east isometric, tile white against the grey massing. ")
    b.principles("The idea", "Make architecture human",
                 [("People first", "Glass at street level on both fronts: from the sidewalk on Piedras you see "
                   "people swimming."),
                  ("Open ground floor", "Lobby and café on Piedras, free to enter. A covered entrance with seats "
                   "and drinking water."),
                  ("Shade, water, a place to sit", "The yellow canopy shades the entrance. A pergola and trees "
                   "shade the public roof terrace."),
                  ("Use what is there", "Keep the 1945 structure, the pool and the floors. Change the skin and "
                   "the use."),
                  ("Free and for everyone", "A public pool at city prices, and a free roof terrace with a view "
                   "of the port."),
                  ("Day and night", "Eight homes on the top floor and the café keep the block alive after the "
                   "pool closes.")], RENDERS / "R02_piedras_eye.png")
    b.text_figure("The proposition", "What changes",
                  ["The ground floor opens: the old masonry walls on both long sides come away and full-height "
                   "glass brings the pool hall to the street.",
                   "On the upper floors, white aluminium fins sit 1.6 m apart in front of the large windows. "
                   "They cut the north sun, keep privacy and give the block a rhythm that belongs to a sports "
                   "building.",
                   "Inside, the pool hall stays where it was, over two floors. The lobby and a café face "
                   "Piedras; the changing rooms face north. Level 1 is a gallery around the void over the pool.",
                   "Level 2 holds the sports hall above the pool. Level 3 is studios and club rooms. The top "
                   "floor has eight homes facing the port, with balconies over the street.",
                   "The roof is a public terrace: a timber deck, a yellow pergola, trees and a view across to "
                   "the port."], RENDERS / "R03_pool_cutaway.png",
                  "The pool hall and lobby seen in a cutaway render: old walls, new glass, the water.")
    b.drawing("The drawings", "Ground floor plan", _drawing_svg("Ground floor plan"),
              "Ground floor at 1:100: pool hall, lobby and café on Piedras, changing rooms to the port side, the "
              "two stair cores. Rooms in their scheme colours.")
    b.text_figure("The choice", "Why fins and a glass base",
                  ["Three facades were modelled and compared on the same model, with the same views and the same "
                   "light: a full glass skin, the fins with a glass base, and a perforated tile screen.",
                   "The glass skin is the most open at street level, but on the upper floors it gives no shade "
                   "and no privacy to the homes behind it, and the hall reads as a glass box.",
                   "The tile screen is quiet and protects the 1940s character, but it closes the pool back up "
                   "and cuts the daylight the gyms need.",
                   "The fins keep the openness where it matters, at eye level, and give the upper floors a "
                   "second layer that shades and frames the view. It is the option built in this release."],
                  RENDERS / "R04_roof_terrace.png", "The public roof terrace: deck, pergola and trees above the "
                  "roofscape of Ciudad Vieja.")
    b.grid("The numbers", "Programme in this release",
           [(RENDERS / "R05_isometric.png", "One block, five floors, about 13,000 m² gross."),
            (RENDERS / "R03_pool_cutaway.png", "Pool hall: 50 m pool, 21 m wide, sports hall above.")],
           "g2")
    b.table("Schedule", "Areas by use (this release)",
            ["Use", "Area (m²)", "Floor"], [
                ["Pool hall and deck", "1,350", "Ground, Level 1"],
                ["Lobby and café on Piedras", "600", "Ground"],
                ["Changing rooms", "570", "Ground"],
                ["Gyms and gallery", "1,500", "Level 1"],
                ["Sports hall", "800", "Level 2"],
                ["Studios and club rooms", "1,500", "Level 3"],
                ["Homes (8 × 90)", "720", "Level 4"],
                ["Public roof terrace", "2,300", "Roof"],
            ], "Target programme of the brief. Floor areas of the model are checked on the sheets and in the "
               "IFC. The block outline is approximate (64 m × 50 m) and must be surveyed.", (RENDERS / "R04_roof_terrace.png",
                                                          "The roof terrace is free and open to anyone."))
    b.identity_page("Identity", "The Pool identity",
                    ["The graphic identity comes from the building's own world: 1940s sports modernism, white "
                     "tile planes, round corners and water.",
                     "Archivo Expanded sets the titles; Archivo carries the text. Neptune blue and tile white "
                     "hold the drawing; pool aqua is the one accent used for marks, glazing and room lines; "
                     "sun yellow is the canopy and the pergola.",
                     "The sheets print in the Pool print pen set: cut lines are Neptune blue, glazing is a dark "
                     "aqua, room fills stay pale."])
    b.closing("Next", "What comes next",
              ["This release fixes the programme, the chosen facade and the sheet set. The next step is the "
               "municipal heritage review and a full survey of the block.",
               "The afternoon entrance from Piedras: what people see first is the water."],
              ["Send to the Intendencia and the Comisión Especial Permanente de Ciudad Vieja for comment.",
               "Survey the 64 m × 50 m block and the pool structure.",
               "Open the day centre with showers for the people who sleep around the building today.",
               "Detail the glass base and the fin fixing at 1:20."],
              [("50 m", "Olympic pool reopened"), ("8", "homes on the top floor"), ("13,000", "m² gross in one block"),
               ("free", "roof terrace open to all")], )
    b.write(out_pdf, OUT / "booklet-work")


def _drawing_svg(drawing: str) -> pathlib.Path:
    """The NicBim SVG of one drawing as placed, written next to the booklet for inlining."""
    out = OUT / "booklet-work" / "drawings"
    out.mkdir(parents=True, exist_ok=True)
    with Studio(SLUG, "Club Neptuno") as s:
        path = out / f"{drawing.replace(' ', '-').lower()}.svg"
        s.export_drawing(drawing, path)
    return path


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    with Studio(SLUG, "Club Neptuno: Open water") as s:
        made = renders(s)
        sheets(s, made)
        s.export_ifc(OUT / "model.ifc")
    option_renders()
    booklet(OUT / "Club-Neptuno_Open-water_concept-v1.pdf")
    print("outputs in", OUT)
