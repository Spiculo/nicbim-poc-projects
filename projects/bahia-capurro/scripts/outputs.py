"""Bay baths outputs: renders, sheets as PDF, IFC, option render and the booklet (concept-v1)."""
import json
import pathlib
import sys

from booklet import Booklet
from nbkit import ROOT, Studio

SLUG = "bahia-capurro"
RELEASE = sys.argv[1] if len(sys.argv) > 1 else "concept-v1"
HERE = pathlib.Path(__file__).resolve().parent
IDENT = json.loads((HERE.parent / "identity.json").read_text())
OUT = ROOT / "projects" / SLUG / "outputs" / RELEASE
RENDERS, SHEETS = OUT / "renders", OUT / "sheets"
PURPOSE = IDENT["purpose"]["name"]

VIEWS = {
    "R01_bay_aerial": dict(style="render", camera={"eye": [150, 160, 55], "target": [80, 44, 0], "fov": 40}),
    "R02_boardwalk": dict(style="render", camera={"eye": [148, 34, 3.0], "target": [40, 36, 2.8], "fov": 58}),
    "R03_floating_bath": dict(style="render", camera={"eye": [125, 92, 24], "target": [74, 62, 1], "fov": 45}),
    "R04_kiosks_lawn": dict(style="render", camera={"eye": [118, 4, 4.2], "target": [104, 16, 2.2], "fov": 60}),
}


def renders(s: Studio) -> dict:
    made = {}
    for name, view in VIEWS.items():
        s.snapshot(RENDERS / f"{name}.png", view="3d", purpose=PURPOSE, size=[1600, 900], **view)
        made[name] = str(RENDERS / f"{name}.png")
        print("render", name)
    s.snapshot(RENDERS / "R05_isometric.png", view="3d", style="textured", purpose=PURPOSE, size=[1600, 900],
               camera={"eye": [210, 150, 60], "target": [80, 44, 0], "fov": 36})
    made["R05_isometric"] = str(RENDERS / "R05_isometric.png")
    return made


def sheets(s: Studio, made: dict) -> None:
    with s.milestone("M4.1 Pictures on the title sheets", "Cover render and the views sheet filled with renders."):
        s.t("sheets.place_picture", sheet="A000", path=made["R01_bay_aerial"], at=[30, 30], width=520)
        s.t("sheets.place_picture", sheet="A000", path=made["R02_boardwalk"], at=[580, 30], width=230)
        s.t("sheets.place_picture", sheet="A901", path=made["R01_bay_aerial"], at=[30, 30], width=380)
        s.t("sheets.place_picture", sheet="A901", path=made["R02_boardwalk"], at=[430, 30], width=380)
        s.t("sheets.place_picture", sheet="A901", path=made["R03_floating_bath"], at=[30, 290], width=380)
        s.t("sheets.place_picture", sheet="A901", path=made["R04_kiosks_lawn"], at=[430, 290], width=380)
    for sh in s.t("sheets.list")["sheets"]:
        s.export_sheet(sh["number"], SHEETS / f"{sh['number']}_{sh['title'].replace(' ', '-').lower()}.pdf")


def option_render() -> None:
    with Studio(SLUG, "Bay baths") as s:
        s.t("versions.switch_option", name="Option B - fixed quay")
        s.snapshot(OUT / "options" / "option-b-fixed-quay.png", view="3d", style="render", purpose=PURPOSE,
                   size=[1600, 900], camera=VIEWS["R01_bay_aerial"]["camera"])
        s.export_ifc(OUT / "options" / "option-b-fixed-quay.ifc")
        s.t("versions.switch_option", name="main")


def drawing_svg(name: str) -> pathlib.Path:
    out = OUT / "booklet-work" / "drawings"
    out.mkdir(parents=True, exist_ok=True)
    with Studio(SLUG, "Bay baths") as s:
        path = out / f"{name.replace(' ', '-').lower()}.svg"
        s.export_drawing(name, path)
    return path


def booklet(out_pdf: pathlib.Path) -> None:
    b = Booklet(IDENT, "Bahía Capurro: Bay baths", "Playa Capurro, Montevideo")
    b.cover("Estuary", "Give the west back its beach day",
            "Playa Capurro lost its bay to the motorway and receives the waste of two streams. This study "
            "cleans the water with reed beds, floats a safe bath in the bay and brings the neighbourhood back to "
            "the shore.", RENDERS / "R01_bay_aerial.png")
    b.text_figure("The place", "A beach cut off from its bay",
                  ["The motorway access to the city separates Capurro from the water. Floating waste from the "
                   "Pantanoso and Miguelete streams lands on this beach; local cooperatives clean it every day.",
                   "The Cerro and the port stand across the bay. In 2026 the Intendencia announced the future "
                   "Parque Bahía Capurro and a special plan for Capurro, Bella Vista and La Teja.",
                   "This is an independent design study, not an official project of the city."],
                  RENDERS / "R05_isometric.png", "The study strip: park and trees to the south, boardwalk, beach and the bay.")
    b.principles("The idea", "Make architecture human",
                 [("People first", "A filtered pool in the bay, showers and changing rooms, a boardwalk to walk on."),
                  ("Open ground floor", "The pavilion, kiosks and boardwalk are open and public."),
                  ("Shade, water, a place to sit", "Trees along the boardwalk, orange canopies on the kiosks, the "
                   "water to swim in."),
                  ("Use what is there", "The beach and the park edge stay; the two streams feed the reed beds."),
                  ("Free and for everyone", "Public beach and bath; kiosks run by the local cooperatives."),
                  ("Day and night", "Events on the lawn at sunset; the boardwalk is lit.")],
                 RENDERS / "R02_boardwalk.png")
    b.text_figure("The proposition", "Reed beds, boardwalk, floating bath",
                  ["A timber boardwalk runs 160 m along the land edge at +1.35. Trees shade it every 16 m. The "
                   "beach stays open between the boardwalk and the water.",
                   "At the stream mouth, 36 m of reed beds catch the floating waste before it reaches the beach.",
                   "A 4 m pier walks out to a floating timber deck ring with a filtered 28 m pool inside. People "
                   "swim in clean water and see the Cerro from the water.",
                   "A timber pavilion near the lawn has showers and changing rooms. Three kiosks, with orange "
                   "canopies, are run by the cooperatives. The lawn is open for events."],
                  RENDERS / "R03_floating_bath.png", "The floating bath: deck ring, pool and pier to the boardwalk.")
    b.drawing("The drawings", "Bay plan", drawing_svg("Bay plan"), "Bay plan at 1:250 (sheet A101) and section "
              "through the bath and boardwalk (sheet A301).")
    b.options("The choice", "Why a floating bath",
              [{"name": "A. Floating bath and beach access", "chosen": True, "image": RENDERS / "R03_floating_bath.png",
                "text": "Clean, filtered water inside the bay; the beach stays open.",
                "scores": [("Swimming safety", "5 / 5"), ("Beach access", "5 / 5"), ("Cost", "3 / 5"),
                           ("Fit with floods", "4 / 5"), ("Total", "17 / 20")]},
               {"name": "B. Fixed quay", "chosen": False, "image": OUT / "options" / "option-b-fixed-quay.png",
                "text": "A concrete quay wall and solid promenade with a fixed pier. Cheaper, but walls off the "
                        "beach and is exposed to storm surge.",
                "scores": [("Swimming safety", "3 / 5"), ("Beach access", "1 / 5"), ("Cost", "4 / 5"),
                           ("Fit with floods", "2 / 5"), ("Total", "10 / 20")]}],
              "Option A keeps the beach and gives clean water to swim in. Option B stays in the NicBim project as a "
              "design option (`Option B - fixed quay`).")
    b.identity_page("Identity", "The Estuary identity",
                    ["Timber, reeds and concrete, loose and organic: the project looks like the place it serves.",
                     "Bricolage Grotesque sets the titles; Work Sans carries the text. Bay grey-blue and sand "
                     "hold the drawing; sunset orange is the accent for marks and kiosk canopies; reed green is "
                     "structure and planting.",
                     "The sheets print in the Estuary print pen set."])
    b.closing("Next", "What comes next",
              ["This release fixes the layout. Next: water quality data, flood levels and the agreement with "
               "the cooperatives.", "Sunset over the bay from the boardwalk, the Cerro to the west."],
              ["Request water quality data from the Intendencia and the Dinama for the bay.",
               "Agree the kiosks with the beach cooperatives.",
               "Check flood levels and storm surge before detailing the floating deck.",
               "Coordinate with the Intendencia's Parque Bahía Capurro project."],
              [("160 m", "timber boardwalk"), ("28 m", "floating filtered pool"), ("3", "cooperative kiosks"),
               ("36 m", "reed beds")])
    b.write(out_pdf, OUT / "booklet-work")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    with Studio(SLUG, "Bay baths") as s:
        made = renders(s)
        sheets(s, made)
        s.export_ifc(OUT / "model.ifc")
    option_render()
    booklet(OUT / "Bahia-Capurro_concept-v1.pdf")
    print("outputs in", OUT)
