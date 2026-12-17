"""The station returns: renders, sheets as PDF, IFC, option render and the booklet (concept-v1)."""
import json
import pathlib
import sys

from booklet import Booklet
from nbkit import ROOT, Studio

SLUG = "estacion-central"
RELEASE = sys.argv[1] if len(sys.argv) > 1 else "concept-v1"
HERE = pathlib.Path(__file__).resolve().parent
IDENT = json.loads((HERE.parent / "identity.json").read_text())
OUT = ROOT / "projects" / SLUG / "outputs" / RELEASE
RENDERS, SHEETS = OUT / "renders", OUT / "sheets"
PURPOSE = IDENT["purpose"]["name"]

VIEWS = {
    "R01_aerial_south": dict(style="render", camera={"eye": [150, -85, 60], "target": [45, 26, 4], "fov": 42}),
    "R02_market_hall": dict(style="render", camera={"eye": [12, 4.5, 1.7], "target": [60, 14, 3.2], "fov": 68}),
    "R03_platform_park": dict(style="render", camera={"eye": [94, 44, 2.15], "target": [10, 44, 4.2], "fov": 60}),
    "R04_south_entry": dict(style="render", camera={"eye": [10, -16, 1.65], "target": [45, 4, 4.5], "fov": 58}),
}


def renders(s: Studio) -> dict:
    made = {}
    for name, view in VIEWS.items():
        s.snapshot(RENDERS / f"{name}.png", view="3d", purpose=PURPOSE, size=[1600, 900], **view)
        made[name] = str(RENDERS / f"{name}.png")
        print("render", name)
    s.snapshot(RENDERS / "R05_isometric.png", view="3d", style="textured", purpose=PURPOSE, size=[1600, 900],
               camera={"eye": [165, -100, 70], "target": [45, 26, 4], "fov": 36})
    made["R05_isometric"] = str(RENDERS / "R05_isometric.png")
    return made


def sheets(s: Studio, made: dict) -> None:
    with s.milestone("M5 Pictures on the title sheets", "Cover render and the views sheet filled with renders."):
        s.t("sheets.place_picture", sheet="A000", path=made["R01_aerial_south"], at=[30, 30], width=520)
        s.t("sheets.place_picture", sheet="A000", path=made["R02_market_hall"], at=[580, 30], width=230)
        s.t("sheets.place_picture", sheet="A901", path=made["R01_aerial_south"], at=[30, 30], width=380)
        s.t("sheets.place_picture", sheet="A901", path=made["R02_market_hall"], at=[430, 30], width=380)
        s.t("sheets.place_picture", sheet="A901", path=made["R03_platform_park"], at=[30, 290], width=380)
        s.t("sheets.place_picture", sheet="A901", path=made["R04_south_entry"], at=[430, 290], width=380)
    for sh in s.t("sheets.list")["sheets"]:
        s.export_sheet(sh["number"], SHEETS / f"{sh['number']}_{sh['title'].replace(' ', '-').lower()}.pdf")


def option_render() -> None:
    with Studio(SLUG, "The station returns") as s:
        s.t("versions.switch_option", name="Option B - technology offices")
        s.snapshot(OUT / "options" / "option-b-technology-offices.png", view="3d", style="render", purpose=PURPOSE,
                   size=[1600, 900], camera=VIEWS["R01_aerial_south"]["camera"])
        s.export_ifc(OUT / "options" / "option-b-technology-offices.ifc")
        s.t("versions.switch_option", name="main")


def drawing_svg(name: str) -> pathlib.Path:
    out = OUT / "booklet-work" / "drawings"
    out.mkdir(parents=True, exist_ok=True)
    with Studio(SLUG, "The station returns") as s:
        path = out / f"{name.replace(' ', '-').lower()}.svg"
        s.export_drawing(name, path)
    return path


def booklet(out_pdf: pathlib.Path) -> None:
    b = Booklet(IDENT, "Estación Central: The station returns", "La Aguada, Montevideo")
    b.cover("Platform", "The city's covered public room",
            "The largest station in Uruguay has been empty for more than 20 years. Returned to the State in "
            "March 2026, it becomes a market hall in the 1897 headhouse and a covered park under the iron "
            "platform shed.", RENDERS / "R01_aerial_south.png")
    b.text_figure("The place", "Empty since 2003, recovered in 2026",
                  ["Engineer Luis Andreoni designed the station for the Central Uruguay Railway. It opened in "
                   "1897 with a Beaux-Arts facade and statues of Stephenson, Watt, Volta and Papin, and closed "
                   "to trains in 2003.",
                   "It stayed empty through more than 20 years of legal disputes. In March 2026 the State "
                   "recovered the lot; the government plans a commercial, cultural and technology centre.",
                   "This is an independent design study, not an official project of the State."],
                  RENDERS / "R05_isometric.png", "The headhouse and the iron shed, from the city entry.")
    b.principles("The idea", "Make architecture human",
                 [("People first", "A free, covered public room for rain and sun, all year."),
                  ("Open ground floor", "Market stalls, a civic hall and the covered park are open to anyone."),
                  ("Shade, water, a place to sit", "The shed roof gives shade; trees, benches and a water point."),
                  ("Use what is there", "Keep the 1897 walls, the iron shed and the platforms."),
                  ("Free and for everyone", "Free entry; affordable stalls for local producers."),
                  ("Day and night", "Market, workshops and the park keep the station used from morning to evening.")],
                 RENDERS / "R03_platform_park.png")
    b.text_figure("The proposition", "A market hall and a covered park",
                  ["Two glass screens on the south entry and two on the platform side open the headhouse to the "
                   "city. An amber canopy marks the city entry.",
                   "Inside the hall, 24 timber stalls sit in two rows, leaving a wide central lane for people. "
                   "The old offices on the upper floor become technology workshops.",
                   "The iron platform shed becomes a covered park: trees in planters on the platforms, seats, "
                   "and a free space for culture in any weather. One platform stays free for a future rail stop."],
                  RENDERS / "R02_market_hall.png", "The market hall: timber stalls under the 1897 walls.")
    b.drawing("The drawings", "Ground floor plan", drawing_svg("Ground floor plan"),
              "Ground floor at 1:200 (sheet A101): market hall, entries, canopy, platforms under the shed.")
    b.options("The choice", "Why the station goes back to the city",
              [{"name": "A. Market hall and covered park", "chosen": True, "image": RENDERS / "R01_aerial_south.png",
                "text": "Stalls inside the headhouse and a free covered park under the shed. Keeps the 1897 walls "
                        "and gives the city a covered public room.",
                "scores": [("Heritage kept", "5 / 5"), ("Public gain", "5 / 5"), ("Cost", "4 / 5"),
                           ("All-weather use", "5 / 5"), ("Total", "19 / 20")]},
               {"name": "B. Technology offices", "chosen": False,
                "image": OUT / "options" / "option-b-technology-offices.png",
                "text": "The hall and shed as private offices: brick partitions every 12 m and rows of desks. "
                        "Closer to the government brief, but the platforms stay private.",
                "scores": [("Heritage kept", "4 / 5"), ("Public gain", "2 / 5"), ("Cost", "3 / 5"),
                           ("All-weather use", "2 / 5"), ("Total", "11 / 20")]}],
              "Option A returns the station to the city. Option B stays in the NicBim project as a design option "
              "(`Option B - technology offices`) and the upper floor still leaves room for technology workshops.")
    b.identity_page("Identity", "The Platform identity",
                    ["Iron, glass and stucco, with a strong grid and clear signs: the station looks like what it "
                     "was built for.",
                     "Barlow Condensed sets titles; Barlow carries the text. Iron green and stucco cream hold the "
                     "drawing; signal amber is the accent (canopy, glazing); brick red marks structure and stalls.",
                     "The sheets print in the Platform print pen set; existing walls are drawn as existing, not "
                     "removed."])
    b.closing("Next", "What comes next",
              ["This release fixes the public use of the hall and the shed. Next: the structural survey and the "
               "agreement with the State and the heritage commission.",
               "The south entry from the street: the 1897 facade and the amber canopy."],
              ["Survey the headhouse and the iron shed, closed for more than 20 years.",
               "Agree the market operation with local producers and the Intendencia.",
               "Keep one platform and track space free for a future rail stop.",
               "Detail the glass screens and the canopy fixing at 1:20."],
              [("1897", "headhouse kept"), ("114 m", "iron shed"), ("24", "market stalls"), ("1", "platform kept for trains")])
    b.write(out_pdf, OUT / "booklet-work")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    with Studio(SLUG, "The station returns") as s:
        made = renders(s)
        sheets(s, made)
        s.export_ifc(OUT / "model.ifc")
    option_render()
    booklet(OUT / "Estacion-Central_concept-v1.pdf")
    print("outputs in", OUT)
