"""Bay baths (B): build the NicBim model milestone by milestone.

    tools/nbkit/run projects/bahia-capurro/scripts/build.py STAGE [STAGE...]

Coordinates in metres: x runs west-east along the coast (0 to 160), y runs inland (0) to the bay (+y).
The land is flat (+1.20) up to y = 26 and slopes to -0.50 at y = 52; the bay water is at -0.15.
"""
import json
import pathlib
import sys

from nbkit import Studio, rect

HERE = pathlib.Path(__file__).resolve().parent
IDENT = json.loads((HERE.parent / "identity.json").read_text())
W = 160.0
DOC_VIEWS = ("Bay plan", "Section A-A", "Section B-B", "Bay elevation")
CONTEXT_TYPES = ("Context 15m",)


def height(y: float) -> float:
    return 1.2 if y <= 26 else round(1.2 - (y - 26) * 0.065, 3)


def setup(s: Studio):
    with s.milestone("M0 Project setup and identity", "One level, the Estuary identity (Bricolage Grotesque, Work Sans, "
                     "sunset orange, reed green), the Montevideo summer sunset sun."):
        s.info(number="bahia-capurro", name="Bahía Capurro: Bay baths", client="Spiculo (independent study)",
               address="Playa Capurro, Bahía de Montevideo (study strip, 160 m)")
        s.levels([("Shore", 0.0)])
        s.identity(IDENT)
        s.settings(sheet_paper="A1", scales=[500, 250, 200, 100, 50, 20])


def site(s: Studio):
    with s.milestone("M1 Coast and bay",
                     "Terrain from the park (1.20) sloping to the bay (-0.50), bay water at -0.15, the reed beds at "
                     "the stream mouth, the boardwalk, the pier and the floating bath."):
        g = "Shore"
        pts = []
        for x in range(-40, 221, 20):
            for y in range(-40, 101, 6):
                pts.append([x, y, round(max(height(y), -0.8), 3)])
        terr = s.t("terrain.create", level=g, points=pts, name="Capurro shore")["guids"][0]
        s.surface([terr], "Land grass")
        bay = s.slab(g, rect(-80, 44, 260, 230), type="Bay 400", offset=-0.15)
        s.material([bay], "Bay water")
        # boardwalk on the land edge, the pier out to the floating bath
        walk = s.slab(g, rect(0, 32, W, 36), type="Boardwalk 120", offset=1.35)
        pier = s.slab(g, rect(70, 36, 74, 56), type="Boardwalk 120", offset=1.35)
        # the floating bath: a timber deck ring with a 28 m pool inside
        deck = []
        for r in (rect(56, 54, 92, 58), rect(56, 68, 92, 72), rect(56, 58, 60, 68), rect(88, 58, 92, 68)):
            deck.append(s.slab(g, r, type="Bath deck 200", offset=0.55))
        pool = s.slab(g, rect(60, 58, 88, 68), type="Pool water 100", offset=0.45)
        s.material([pool], "Pool water")
        # reed beds at the stream mouth, west end
        reed = s.slab(g, rect(2, 44, 38, 50), type="Reed bed 300", offset=0.1)
        for i in range(36):
            x = 3.5 + 0.95 * i
            for j, y in enumerate((45.4, 47.2, 49.0)):
                s.place("hedge", g, [x + (j % 2) * 0.4, y], width=0.7, height=1.5)
        # context massing: the fishing terminal east, the park trees behind
        s.slab(g, rect(190, 0, 300, 70), type="Context 15m", offset=15.0)
        s.trees(g, [[-20 + 12 * i, -14] for i in range(17)], height=10.0, width=7.0)
        s.status([bay, walk, pier, reed, terr] + deck, "existing")


def facilities(s: Studio):
    with s.milestone("M2 Showers, changing rooms, kiosks and the open lawn",
                     "A timber pavilion on the land with showers and changing rooms; three kiosks for the local "
                     "cooperatives with orange canopies; the lawn for events; shade trees along the boardwalk. "
                     "Status new."):
        made = []
        pav = rect(40, 14, 58, 24)
        p_guide = s.slab("Shore", pav, type="Boardwalk 120", offset=0.25)
        walls = s.walls("Shore", pav, height=3.0, type="Kiosk wall 200")
        roof = s.slab("Shore", rect(39, 13, 59, 25), type="Boardwalk 120", offset=3.15)
        kiosks = []
        for x in (10.0, 100.0, 136.0):
            k = rect(x, 12, x + 6, 17)
            kiosks += s.walls("Shore", k, height=2.9, type="Kiosk wall 200")
            kiosks.append(s.slab("Shore", rect(x - 0.8, 11.2, x + 6.8, 17.8), type="Boardwalk 120", offset=3.05))
        s.material([roof] + kiosks, "Orange steel")
        s.trees("Shore", [[x, 28.0] for x in range(12, int(W) - 4, 16)], height=9.0, width=6.0)
        s.place("shrub", "Shore", [46, 28], width=2.4, height=1.2)
        s.place("shrub", "Shore", [60, 27], width=2.0, height=1.0)
        s.people("Shore", [[20, 34], [26, 34.5], [58, 30], [64, 35], [73, 38], [74.5, 44], [72, 50], [80, 63],
                           [66, 64], [104, 34], [120, 16], [50, 18], [110, 8], [30, 42], [42, 46], [84, 60]])
        s.status([p_guide, roof] + walls + kiosks, "new")


def documents(s: Studio):
    with s.milestone("M3 Drawings and sheets",
                     "Bay plan, two sections and the bay elevation on A1 sheets in the Estuary print pens."):
        s.t("drawings.rename", drawing="Shore Floor Plan", name="Bay plan")
        s.t("drawings.rename", drawing="North Elevation", name="Bay elevation")
        s.t("drawings.rename", drawing="South Elevation", name="Park elevation")
        s.t("drawings.rename", drawing="East Elevation", name="East elevation")
        s.t("drawings.rename", drawing="West Elevation", name="West elevation")
        s.section("Section A-A", [[76, -6], [76, 80]], direction="left", depth=10)
        s.section("Section B-B", [[-6, 50], [W + 6, 50]], direction="left", depth=40)
        purpose = IDENT["purpose"]["name"]
        for number, title in (("A000", "Cover"), ("A101", "Bay plan"), ("A301", "Sections"), ("A901", "Views")):
            s.sheet(number, title, paper="A1", purpose=purpose)
            s.title_block(number, client="Spiculo (independent study)", revision="C1", issued="Concept")
        s.put("A101", "Bay plan", [30, 40], 250)
        s.put("A301", "Section A-A", [30, 30], 100)
        s.put("A301", "Section B-B", [30, 260], 100)
        s.put("A301", "Bay elevation", [30, 400], 100)
        s.t("sheets.place_symbol", sheet="A101", kind="north", at=[760, 40])


def views(s: Studio):
    with s.milestone("M3.1 Drawing views without the far context",
                     "The context massing and the far park trees are hidden in the drawings; the views are cropped "
                     "to the study strip."):
        hidden = s.context(CONTEXT_TYPES, ("IfcGeographicElement", "IfcBuildingElementProxy", "IfcFurniture"))
        s.hide_in(("Bay plan", "Section A-A", "Section B-B", "Bay elevation", "Park elevation", "East elevation",
                   "West elevation"), hidden)
        s.crop_world("Bay plan", [[-1, 26, 0], [W + 1, 78, 0]], margin=3)
        s.crop_world("Section A-A", [[60, -1, -1], [92, 79, 4]], margin=3)
        s.crop_world("Section B-B", [[-1, 46, -1], [W + 1, 54, 4]], margin=3)
        for name in ("Bay elevation", "Park elevation", "East elevation", "West elevation"):
            s.crop_world(name, [[-1, 26, -1], [W + 1, 78, 4]], margin=3)
        s.put("A101", "Bay plan", [30, 40], 250)
        s.put("A301", "Section A-A", [30, 30], 100)
        s.put("A301", "Section B-B", [30, 260], 100)
        s.put("A301", "Bay elevation", [30, 400], 100)


def options(s: Studio):
    with s.option("Option B - fixed quay"):
        with s.milestone("M2b Option B - fixed quay",
                         "Tried and not chosen: a concrete quay wall along the shore with a solid promenade and a "
                         "fixed concrete pier, no floating bath, no beach access."):
            made = []
            for i in range(16):
                x0 = i * 10.0
                made.append(s.slab("Shore", rect(x0, 32, x0 + 10, 48), type="Boardwalk 120", offset=1.3))
            made.append(s.column("Shore", [73, 56], 1.3))
            made.append(s.slab("Shore", rect(69, 48, 77, 66), type="Boardwalk 120", offset=1.3))
            s.material(made, "Render")
            s.status(made, "new")


STAGES = {"setup": setup, "site": site, "facilities": facilities, "documents": documents, "views": views,
          "options": options}

if __name__ == "__main__":
    with Studio("bahia-capurro", "Bay baths") as studio:
        for stage in sys.argv[1:]:
            STAGES[stage](studio)
