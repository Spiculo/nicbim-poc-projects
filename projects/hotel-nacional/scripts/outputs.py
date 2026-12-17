"""Open house outputs: renders, sheets as PDF, IFC, option render and the booklet (concept-v1)."""
import json
import pathlib
import sys

from booklet import Booklet
from nbkit import ROOT, Studio

SLUG = "hotel-nacional"
RELEASE = sys.argv[1] if len(sys.argv) > 1 else "concept-v1"
HERE = pathlib.Path(__file__).resolve().parent
IDENT = json.loads((HERE.parent / "identity.json").read_text())
OUT = ROOT / "projects" / SLUG / "outputs" / RELEASE
RENDERS, SHEETS = OUT / "renders", OUT / "sheets"
PURPOSE = IDENT["purpose"]["name"]

VIEWS = {
    "R01_aerial_block": dict(style="render", camera={"eye": [-38, -55, 52], "target": [32, 25, 4], "fov": 44}),
    "R02_west_court_balconies": dict(style="render", camera={"eye": [18, 9, 23], "target": [18, 26, 5], "fov": 55}),
    "R03_library_atrium": dict(style="render", camera={"eye": [46, 4, 22], "target": [46, 26, 1], "fov": 52},
                               cut=5.0, level="Ground"),
    "R04_south_facade": dict(style="render", camera={"eye": [32, -46, 22], "target": [32, 0, 7], "fov": 40}),
}


def renders(s: Studio) -> dict:
    made = {}
    for name, view in VIEWS.items():
        s.snapshot(RENDERS / f"{name}.png", view="3d", purpose=PURPOSE, size=[1600, 900], **view)
        made[name] = str(RENDERS / f"{name}.png")
        print("render", name)
    s.snapshot(RENDERS / "R05_isometric.png", view="3d", style="textured", purpose=PURPOSE, size=[1600, 900],
               camera={"eye": [-60, -78, 62], "target": [32, 25, 4], "fov": 36})
    made["R05_isometric"] = str(RENDERS / "R05_isometric.png")
    return made


def sheets(s: Studio, made: dict) -> None:
    with s.milestone("M5 Pictures on the title sheets", "Cover render and the views sheet filled with renders."):
        s.t("sheets.place_picture", sheet="A000", path=made["R01_aerial_block"], at=[30, 30], width=520)
        s.t("sheets.place_picture", sheet="A000", path=made["R02_west_court_balconies"], at=[580, 30], width=230)
        s.t("sheets.place_picture", sheet="A901", path=made["R01_aerial_block"], at=[30, 30], width=380)
        s.t("sheets.place_picture", sheet="A901", path=made["R02_west_court_balconies"], at=[430, 30], width=380)
        s.t("sheets.place_picture", sheet="A901", path=made["R03_library_atrium"], at=[30, 290], width=380)
        s.t("sheets.place_picture", sheet="A901", path=made["R04_south_facade"], at=[430, 290], width=380)
    for sh in s.t("sheets.list")["sheets"]:
        s.export_sheet(sh["number"], SHEETS / f"{sh['number']}_{sh['title'].replace(' ', '-').lower()}.pdf")


def option_render() -> None:
    with Studio(SLUG, "Open house") as s:
        s.t("versions.switch_option", name="Option B - private apartments")
        s.snapshot(OUT / "options" / "option-b-private-apartments.png", view="3d", style="render", purpose=PURPOSE,
                   size=[1600, 900], camera=VIEWS["R01_aerial_block"]["camera"])
        s.export_ifc(OUT / "options" / "option-b-private-apartments.ifc")
        s.t("versions.switch_option", name="main")


def drawing_svg(name: str) -> pathlib.Path:
    out = OUT / "booklet-work" / "drawings"
    out.mkdir(parents=True, exist_ok=True)
    with Studio(SLUG, "Open house") as s:
        path = out / f"{name.replace(' ', '-').lower()}.svg"
        s.export_drawing(name, path)
    return path


def booklet(out_pdf: pathlib.Path) -> None:
    b = Booklet(IDENT, "Hotel Nacional: Open house", "Ciudad Vieja, Montevideo")
    b.cover("Restored", "An 1890 landmark open again",
            "The Hotel Nacional has been empty for more than 50 years. This study restores its street facades "
            "and fills the block with student and young-worker homes around two courtyards: one open, one under "
            "glass as a public library.", RENDERS / "R01_aerial_block.png")
    b.text_figure("The place", "Empty for more than 50 years",
                  ["Emilio Reus built the Hotel Nacional in 1890. It never opened as a hotel. It housed faculties "
                   "of the Universidad de la República (Mathematics, Engineering, Architecture, then Humanities) "
                   "until the dictatorship closed it.",
                   "It has the highest heritage protection in Uruguay. Recent studies say its structure can be "
                   "used again. Ciudad Vieja lost more than half its population since the middle of the 20th "
                   "century; the city plans to bring people back.",
                   "This is an independent design study, not an official project of the owners or the city."],
                  RENDERS / "R05_isometric.png", "The 1890 block around its two courtyards, Lime stone against "
                  "the wrought iron of the new work.")
    b.principles("The idea", "Make architecture human",
                 [("People first", "Homes for students and young workers around shared courtyards, with a "
                   "library at the door."),
                  ("Open ground floor", "Library, reading room, café and workshops open to the neighbourhood."),
                  ("Shade, water, a place to sit", "Trees and deck in the west court; the library in the shade "
                   "of its glass roof; the roof terrace."),
                  ("Use what is there", "Restore the 1890 walls; the courtyards and floors stay."),
                  ("Free and for everyone", "The library and the roof terrace are public and free."),
                  ("Day and night", "Housing on every floor; the café and library keep the ground floor alive.")],
                 RENDERS / "R02_west_court_balconies.png")
    b.text_figure("The proposition", "Two courtyards, two characters",
                  ["The street facades are restored where they are, in lime stone. Inside, the west courtyard "
                   "stays open to the sky and gets new balconies on Levels 1 to 3: a vertical garden of small "
                   "homes looking into a court with trees and deck.",
                   "The east courtyard gets a glass roof. Under it, a public library with its own timber floor "
                   "and glazed walls rising through the ground and first floors. The reading tables on the "
                   "south side open to the street.",
                   "The roof becomes a public terrace with a railing, an ochre timber pergola and a view of the "
                   "old city.",
                   "On the upper floors, homes face both the streets and the courts."],
                  RENDERS / "R03_library_atrium.png", "The library under its glass roof, seen in a cutaway: glazed "
                  "walls, timber floor, reading room.")
    b.drawing("The drawings", "Ground plan", drawing_svg("Ground plan"),
              "Ground plan at 1:200 (sheet A101): library in the east court, café on the south side, west court "
              "open, existing 1890 walls drawn as existing.")
    b.options("The choice", "Why the house opens to the city",
              [{"name": "A. Open house: library and student housing", "chosen": True,
                "image": RENDERS / "R02_west_court_balconies.png",
                "text": "West court open with balconies; east court under glass as a public library; homes around "
                        "both.",
                "scores": [("Public gain", "5 / 5"), ("Light and air", "4 / 5"), ("Heritage kept", "5 / 5"),
                           ("Cost", "3 / 5"), ("Total", "17 / 20")]},
               {"name": "B. Private apartments", "chosen": False,
                "image": OUT / "options" / "option-b-private-apartments.png",
                "text": "Apartments behind partitions every 8 m, both courts under glass. Cheaper to divide but "
                        "closes both courtyards and gives the neighbourhood nothing.",
                "scores": [("Public gain", "1 / 5"), ("Light and air", "2 / 5"), ("Heritage kept", "3 / 5"),
                           ("Cost", "4 / 5"), ("Total", "10 / 20")]}],
              "Option A brings people back to the block and gives Ciudad Vieja a public library in a covered "
              "courtyard. Option B stays in the NicBim project as a design option (`Option B - private apartments`).")
    b.identity_page("Identity", "The Restored identity",
                    ["Late 19th century elegance with a light modern touch: fine lines, lime stone and wrought "
                     "iron, careful details.",
                     "Playfair Display sets titles; IBM Plex Sans carries the text. Wrought iron and lime stone "
                     "hold the drawing; bougainvillea is the accent for marks and openings; faded ochre is the "
                     "roof pergola and the library floor.",
                     "The sheets print in the Restored print pen set; existing walls read as existing."])
    b.closing("Next", "What comes next",
              ["This release fixes the two courtyards and the public use. Next: the structural survey and an "
               "agreement with the owner and the heritage commission.",
               "The glass-roofed library atrium seen from above."],
              ["Agree with the Comisión del Patrimonio the scope of the restoration of the street facades.",
               "Survey the structure, closed for more than 50 years.",
               "Detail the balconies and the glass roof fixing at 1:20.",
               "Define the cooperative or public operator for the homes and the library."],
              [("1890", "facades restored"), ("2", "courtyards"), ("50+", "years empty, open again"),
               ("free", "library and roof terrace")])
    b.write(out_pdf, OUT / "booklet-work")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    with Studio(SLUG, "Open house") as s:
        made = renders(s)
        sheets(s, made)
        s.export_ifc(OUT / "model.ifc")
    option_render()
    booklet(OUT / "Hotel-Nacional_concept-v1.pdf")
    print("outputs in", OUT)
