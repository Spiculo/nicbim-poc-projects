"""The station returns (C): build the NicBim model milestone by milestone.

    tools/nbkit/run projects/estacion-central/scripts/build.py STAGE [STAGE...]

Coordinates in metres: the headhouse (market hall) is x 0..90, y 0..20; the platform shed is
x -12..102, y 24..62. North is +y (the platforms), the city entry is the south facade (y = 0).
"""
import json
import pathlib
import sys

from nbkit import Studio, rect

HERE = pathlib.Path(__file__).resolve().parent
IDENT = json.loads((HERE.parent / "identity.json").read_text())
H = (0.0, 0.0, 90.0, 20.0)   # headhouse
SHED = (-12.0, 24.0, 102.0, 62.0)
CONTEXT_TYPES = ("Context 18m", "Context 158m")
DOC_VIEWS = ("Ground floor plan", "Level 1 plan", "Roof plan", "Section A-A", "Section B-B", "South elevation",
             "North elevation", "East elevation", "West elevation")


def setup(s: Studio):
    with s.milestone("M0 Project setup and identity",
                     "Three levels (Ground 0, Level 1 7.0, Roof 11.5), the Platform identity (Barlow Condensed, "
                     "Barlow, signal amber, brick red), the morning sun."):
        s.info(number="estacion-central", name="Estación Central General Artigas: The station returns",
               client="Spiculo (independent study)",
               address="Estación Central General Artigas, La Aguada, Montevideo (approximate 90 m + shed)")
        s.levels([("Ground", 0.0), ("Level 1", 7.0), ("Roof", 11.5)])
        s.identity(IDENT)
        s.settings(sheet_paper="A1", scales=[500, 200, 100, 50, 20])


def existing(s: Studio):
    with s.milestone("M1 The station as it stands (existing)",
                     "Headhouse 90 m x 20 m: stone walls on two floors (7.0 m and 4.5 m), floors and roof. Platform "
                     "shed 114 m x 38 m on two rows of iron columns 9 m high with its roof. Two platforms. Status "
                     "existing."):
        made = []
        for level, h in (("Ground", 7.0), ("Level 1", 4.5)):
            made += s.walls(level, rect(*H), height=h, type="Existing stone 600")
        made.append(s.slab("Level 1", rect(*H), type="Floor 300"))
        made.append(s.slab("Roof", rect(*H), type="Shed roof 300"))
        made.append(s.slab("Level 1", rect(-14, 22, 104, 64), type="Shed roof 300", offset=2.0))
        for x in range(-8, 103, 10):
            for y in (26.0, 60.0):
                made.append(s.column("Ground", [x, y], 9.0))
        for y0, y1 in ((28.0, 36.0), (44.0, 52.0)):
            made.append(s.slab("Ground", rect(-6, y0, 96, y1), type="Platform 900", offset=0.45))
        made.append(s.slab("Ground", rect(-20, 22, 110, 64), type="Paving 100"))
        made.append(s.slab("Ground", rect(-30, -20, 120, 22), type="Paving 100"))
        s.status(made, "existing")
        s.material(s.find(kind="column"), "Cast iron")


def market(s: Studio):
    with s.milestone("M2 Market hall, covered park and entrances (new)",
                     "Two glass screens on the south entry and two on the platform side, an amber canopy at the "
                     "city entry, 24 timber market stalls in the hall, and trees and people in the covered park "
                     "under the shed. All status new."):
        made = []
        for y in (0.0, 20.0):
            for x0 in (34.0, 48.0):
                made.append(s.wall("Ground", [x0, y], [x0 + 8.0, y], height=6.5, type="Glass screen 60", join=False))
        made.append(s.slab("Ground", rect(28, -7, 54, 0), type="Canopy 200", offset=5.6))
        stalls = []
        for y in (5.0, 15.0):
            for i in range(12):
                x = 10.0 + 6.0 * i
                stalls.append(s.slab("Ground", rect(x, y - 0.6, x + 2.4, y + 0.6), type="Stall 150", offset=0.9))
        trees = []
        for x in range(0, 92, 14):
            for y in (32.0, 48.0):
                trees.append(s.place("tree", "Ground", [x, y], height="6m", width="3.5m"))
        s.surface(trees, "Foliage")
        s.people("Ground", [[8, 8], [20, 7], [30, 12], [44, 11], [58, 6], [70, 8], [80, 14], [26, -3], [50, -3],
                            [40, 27], [42, 33], [60, 30], [64, 46], [30, 46], [80, 32], [10, 50]])
        s.status(made + stalls + trees, "new")


def site(s: Studio):
    with s.milestone("M3 Site context",
                     "Streets and the La Aguada context: neighbour blocks as massing and the Torre de las "
                     "Telecomunicaciones (158 m) to the north-east."):
        made = []
        for r in ((-140, -140, 230, -20), (-140, -20, -30, 80), (120, -20, 230, 80), (-30, 64, 120, 80)):
            made.append(s.slab("Ground", rect(*r), type="Paving 100", offset=-0.05))
        for r, kind in (((-120, -120, -40, -30), "Context 18m"), ((130, -120, 220, -30), "Context 18m"),
                        ((126, 70, 160, 104), "Context 158m"), ((-120, 0, -40, 70), "Context 18m"),
                        ((130, 0, 220, 26), "Context 18m")):
            made.append(s.slab("Ground", rect(*r), type=kind, offset=float(kind.split()[1][:-1])))
        s.trees("Ground", [[-24 + 12 * i, -12] for i in range(13)], height=8.0, width=5.0)
        s.status(made, "existing")


def documents(s: Studio):
    with s.milestone("M4 Drawings and sheets",
                     "Ground floor plan, Level 1 plan, roof plan, two sections and the elevations on A1 sheets in "
                     "the Platform print pens with Barlow Condensed and Barlow."):
        for old, new in (("Ground Floor Plan", "Ground floor plan"), ("Level 1 Floor Plan", "Level 1 plan"),
                         ("Roof Floor Plan", "Roof plan"), ("North Elevation", "North elevation"),
                         ("South Elevation", "South elevation"), ("East Elevation", "East elevation"),
                         ("West Elevation", "West elevation")):
            try:
                s.t("drawings.rename", drawing=old, name=new)
            except Exception:  # noqa: BLE001 - a level without its own drawing
                pass
        s.section("Section A-A", [[45, -8], [45, 70]], direction="left", depth=18)
        s.section("Section B-B", [[-20, 12], [112, 12]], direction="left", depth=18)
        purpose = IDENT["purpose"]["name"]
        for number, title in (("A000", "Cover"), ("A101", "Ground floor plan"), ("A102", "Level 1 and roof plans"),
                              ("A201", "South elevation"), ("A301", "Sections"), ("A901", "Views")):
            s.sheet(number, title, paper="A1", purpose=purpose)
            s.title_block(number, client="Spiculo (independent study)", revision="C1", issued="Concept")
        s.t("sheets.place_symbol", sheet="A101", kind="north", at=[760, 40])


def views(s: Studio):
    with s.milestone("M4.1 Drawing views without the context",
                     "Context massing, street trees and people are hidden in the drawings; the views are cropped "
                     "to the building and placed at 1:200."):
        hidden = s.context(CONTEXT_TYPES, ("IfcGeographicElement", "IfcBuildingElementProxy", "IfcFurniture"))
        s.hide_in(DOC_VIEWS, hidden)
        for name in ("Ground floor plan", "Level 1 plan", "Roof plan"):
            s.crop_world(name, [[-14, -1, 0], [104, 65, 0]], margin=3)
            s.put("A101" if name == "Ground floor plan" else "A102", name, [20, 20] if name != "Roof plan" else [430, 20],
                  200)
        s.crop_world("Section A-A", [[-1, -1, -1], [91, 65, 13]], margin=3)
        s.crop_world("Section B-B", [[-15, -1, -1], [105, 64, 13]], margin=3)
        s.crop_world("South elevation", [[-15, -1, -1], [105, 64, 13]], margin=3)
        s.crop_world("North elevation", [[-15, -1, -1], [105, 64, 13]], margin=3)
        s.crop_world("East elevation", [[-15, -1, -1], [105, 64, 13]], margin=3)
        s.crop_world("West elevation", [[-15, -1, -1], [105, 64, 13]], margin=3)
        s.put("A301", "Section A-A", [20, 20], 200)
        s.put("A301", "Section B-B", [20, 300], 200)
        s.put("A201", "South elevation", [20, 20], 200)
        s.put("A102", "Roof plan", [430, 20], 250)
        s.t("sheets.place_symbol", sheet="A102", kind="scalebar", at=[690, 470], drawing="Ground floor plan")


def options(s: Studio):
    with s.option("Option B - technology offices"):
        with s.milestone("M2b Option B - technology offices",
                         "Tried and not chosen: the hall and shed as private technology offices: brick partitions "
                         "every 12 m and rows of desks, no market and no public covered park."):
            made = []
            for x in range(4, 90, 4):
                for y in (5.0, 12.0):
                    made.append(s.place("desk", "Ground", [x, y], angle=0))
            for x in range(12, 92, 12):
                made.append(s.wall("Ground", [x, 0.0], [x, 20.0], height=3.2, type="Market brick 300", join=False))
            s.status(made, "new")


STAGES = {"setup": setup, "existing": existing, "market": market, "site": site, "documents": documents,
          "views": views, "options": options}

if __name__ == "__main__":
    with Studio("estacion-central", "The station returns") as studio:
        for stage in sys.argv[1:]:
            STAGES[stage](studio)
