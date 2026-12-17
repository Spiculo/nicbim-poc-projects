"""Open house (E): build the NicBim model milestone by milestone.

    tools/nbkit/run projects/hotel-nacional/scripts/build.py STAGE [STAGE...]

Coordinates in metres: the Hotel Nacional block is x 0..64, y 0..50, four floors (Ground 4.5,
Level 1 4.5, Level 2 4.5, Level 3 3.5; roof at 15.0) around two courtyards: the west court
(x 10..26, y 16..34) and the east court (x 38..54, y 16..34), which gets a glass roof.
"""
import json
import pathlib
import sys

from nbkit import Studio, rect

HERE = pathlib.Path(__file__).resolve().parent
IDENT = json.loads((HERE.parent / "identity.json").read_text())
W, D = 64.0, 50.0
WEST = (10.0, 16.0, 26.0, 34.0)   # open courtyard in this release
EAST = (38.0, 16.0, 54.0, 34.0)   # library atrium, glass roof
HEIGHTS = {"Ground": 4.5, "Level 1": 4.5, "Level 2": 4.5, "Level 3": 3.5}
DOC_VIEWS = ("Ground plan", "Level 1 plan", "Roof plan", "Section A-A", "Section B-B", "South elevation", "East elevation")
CONTEXT_TYPES = ("Context 18m",)


def inset(r, d=0.225):
    return (r[0] + d, r[1] + d, r[2] - d, r[3] - d)


def setup(s: Studio):
    with s.milestone("M0 Project setup and identity",
                     "Four levels, the Restored identity (Playfair Display, IBM Plex Sans, bougainvillea, faded "
                     "ochre), the late afternoon sun."):
        s.info(number="hotel-nacional", name="Hotel Nacional: Open house", client="Spiculo (independent study)",
               address="Hotel Nacional, Ciudad Vieja, Montevideo (approximate block 64 m x 50 m)")
        s.levels([("Ground", 0.0), ("Level 1", 4.5), ("Level 2", 9.0), ("Level 3", 13.5), ("Roof", 17.0)])
        s.identity(IDENT)
        s.settings(sheet_paper="A1", scales=[500, 200, 100, 50, 20])


def existing(s: Studio):
    with s.milestone("M1 The hotel as it stands (existing)",
                     "The 1890 perimeter block on four floors: outer stone walls 450 mm, two courtyards open to "
                     "the sky, floors and roof. Status existing."):
        made = []
        for level, h in HEIGHTS.items():
            made += s.walls(level, rect(0.225, 0.225, W - 0.225, D - 0.225), height=h, type="Existing stone 450")
            made += s.walls(level, rect(*inset(WEST)), height=h, type="Existing stone 450")
            made += s.walls(level, rect(*inset(EAST)), height=h, type="Existing stone 450")
        # floors with the two courtyard voids
        for level in ("Level 1", "Level 2", "Level 3", "Roof"):
            sl = s.slab(level, rect(0, 0, W, D), type="Floor 300")
            s.t("create.slab_opening", slab=sl, points=rect(*WEST))
            s.t("create.slab_opening", slab=sl, points=rect(*EAST))
            made.append(sl)
        s.status(made, "existing")


def open_house(s: Studio):
    with s.milestone("M2 Open house: library, café, balconies, glass roof (new)",
                     "The east courtyard gets a glass roof over a public library; balconies ring the open west "
                     "courtyard on Levels 1 to 3, new living facades inside the courts; café tables and sofas on "
                     "the ground floor; a public roof terrace with railing and pergola. Status new."):
        made = []
        glass = s.slab("Roof", rect(*EAST), type="Glass roof 80", offset=0.3)
        library = s.slab("Ground", rect(*EAST), type="Library floor 60", offset=0.06)
        # balconies around the open west courtyard on Levels 1..3
        for level in ("Level 1", "Level 2", "Level 3"):
            x0, y0, x1, y1 = WEST
            for r in ((x0, y0, x0 + 1.4, y1), (x1 - 1.4, y0, x1, y1), (x0, y0, x1, y0 + 1.4), (x0, y1 - 1.4, x1, y1)):
                made.append(s.slab(level, rect(*r), type="Balcony 150"))
        # new glazed library walls facing the east court, ground and Level 1
        for level in ("Ground", "Level 1"):
            x0, y0, x1, y1 = EAST
            for a, b in (([x0, y0], [x1, y0]), ([x1, y0], [x1, y1]), ([x1, y1], [x0, y1]), ([x0, y1], [x0, y0])):
                made.append(s.wall(level, a, b, height=3.2, type="Glass screen 60", join=False))
        # café and reading room furniture on the ground floor (south side and in the courts)
        furn = []
        for x in (14, 20, 26, 32, 40, 46, 52):
            furn.append(s.place("table", "Ground", [x, 7.0], width="1.4m", depth="0.8m"))
            for dx in (-0.8, 0.8):
                furn.append(s.place("chair", "Ground", [x + dx, 7.0], angle=90 if dx < 0 else 270))
        for x in (44, 48):
            furn.append(s.place("sofa", "Ground", [x, 24.0], angle=0))
        # perambulatory furniture and trees in the west court
        for y in (20, 25, 30):
            made.append(s.slab("Ground", rect(17.0, y - 0.3, 19.4, y + 0.3), type="Deck 100", offset=0.45))
        trees = []
        for p in ([13, 19], [23, 19], [13, 31], [23, 31]):
            trees.append(s.place("tree", "Ground", p, height="5m", width="3m"))
        # public roof terrace: railing, ochre pergola and deck
        s.t("create.railing", level="Roof", points=[[0.5, 0.5], [W - 0.5, 0.5], [W - 0.5, D - 0.5], [0.5, D - 0.5],
                                                    [0.5, 0.5]], height=1.1)
        deck = s.slab("Roof", rect(4, 38, 36, 46), type="Deck 100", offset=0.1)
        perg = []
        for x in range(6, 36, 5):
            perg.append(s.column("Roof", [x, 39.5], 2.6))
            perg.append(s.column("Roof", [x, 44.5], 2.6))
            perg.append(s.beam("Roof", [x, 39.5], [x, 44.5], top=2.7))
        s.material(perg, "Ochre timber")
        s.material([library], "Library parquet")
        s.surface(trees, "Foliage")
        s.people("Ground", [[16, 8], [22, 8], [28, 6], [40, 8], [48, 26], [52, 28], [18, 22], [21, 27], [10, 24],
                            [32, 2], [56, 44], [14, 42], [30, 42], [8, 14], [36, 40]])
        s.status(made + furn + trees + perg + [deck, glass, library], "new")


def site(s: Studio):
    with s.milestone("M3 Site context",
                     "Piedras street to the south, the Club Neptuno block across it, neighbouring blocks as "
                     "massing, street trees and the entrance paving."):
        made = []
        made.append(s.slab("Ground", rect(-10, -14, W + 10, -0.5), type="Paving 100", offset=0.01))
        for r in ((-40, -40, -8, D + 20), (72, -40, 104, D + 20), (-10, D + 6, W + 10, D + 40)):
            made.append(s.slab("Ground", rect(*r), type="Paving 100", offset=-0.05))
        for r, kind in (((-40, -38, -12, D + 10), "Context 18m"), ((76, -38, 104, D + 10), "Context 18m"),
                        ((0, -36, W, -14), "Context 18m")):
            made.append(s.slab("Ground", rect(*r), type=kind, offset=18.0))
        s.trees("Ground", [[6 + 10 * i, -8] for i in range(6)], height=7.0, width=4.5)
        s.status(made, "existing")


def documents(s: Studio):
    with s.milestone("M4 Drawings and sheets",
                     "Ground, upper and roof plans, two sections, south and east elevations on A1 sheets in the "
                     "Restored print pens."):
        for old, new in (("Ground Floor Plan", "Ground plan"), ("Level 1 Floor Plan", "Level 1 plan"),
                         ("Level 2 Floor Plan", "Level 2 plan"), ("Level 3 Floor Plan", "Level 3 plan"),
                         ("Roof Floor Plan", "Roof plan"), ("South Elevation", "South elevation"),
                         ("North Elevation", "North elevation"), ("East Elevation", "East elevation"),
                         ("West Elevation", "West elevation")):
            try:
                s.t("drawings.rename", drawing=old, name=new)
            except Exception:  # noqa: BLE001
                pass
        s.section("Section A-A", [[32, -6], [32, D + 6]], direction="left", depth=12)
        s.section("Section B-B", [[-6, 25], [W + 6, 25]], direction="left", depth=12)
        purpose = IDENT["purpose"]["name"]
        for number, title in (("A000", "Cover"), ("A101", "Ground plan"), ("A102", "Upper floor and roof plans"),
                              ("A201", "Elevations"), ("A301", "Sections"), ("A901", "Views")):
            s.sheet(number, title, paper="A1", purpose=purpose)
            s.title_block(number, client="Spiculo (independent study)", revision="C1", issued="Concept")
        s.t("sheets.place_symbol", sheet="A101", kind="north", at=[760, 40])


def views(s: Studio):
    with s.milestone("M4.1 Drawing views without the context",
                     "Context, street trees and furniture are hidden in the drawings; views are cropped to the "
                     "block and placed at 1:200."):
        hidden = s.context(CONTEXT_TYPES, ("IfcGeographicElement", "IfcBuildingElementProxy", "IfcFurniture"))
        s.hide_in(DOC_VIEWS, hidden)
        box = [[-1, -1, 0], [W + 1, D + 1, 0]]
        for name in ("Ground plan", "Level 1 plan", "Level 2 plan", "Level 3 plan", "Roof plan"):
            s.crop_world(name, box, margin=3)
        for name in ("Section A-A", "Section B-B", "South elevation", "East elevation", "North elevation",
                     "West elevation"):
            s.crop_world(name, [[-1, -1, -0.5], [W + 1, D + 1, 18.5]], margin=3)
        s.put("A101", "Ground plan", [20, 20], 200)
        s.put("A102", "Level 1 plan", [20, 20], 200)
        s.put("A102", "Roof plan", [430, 20], 200)
        s.put("A201", "South elevation", [20, 20], 200)
        s.put("A201", "East elevation", [20, 300], 200)
        s.put("A301", "Section A-A", [20, 20], 200)
        s.put("A301", "Section B-B", [20, 300], 200)


def options(s: Studio):
    with s.option("Option B - private apartments"):
        with s.milestone("M2b Option B - private apartments",
                         "Tried and not chosen: the block as private apartments, with partitions every 8 m on every "
                         "floor and a closed glass roof over both courtyards. No public library, no open court."):
            made = []
            for level in ("Level 1", "Level 2", "Level 3"):
                for x in range(8, int(W), 8):
                    made.append(s.wall(level, [x, 0.3], [x, 16.0], height=3.2, type="Partition 150", join=False))
                    made.append(s.wall(level, [x, 34.0], [x, D - 0.3], height=3.2, type="Partition 150", join=False))
            made.append(s.slab("Roof", rect(*WEST), type="Glass roof 80", offset=0.3))
            s.status(made, "new")


STAGES = {"setup": setup, "existing": existing, "open_house": open_house, "site": site, "documents": documents,
          "views": views, "options": options}

if __name__ == "__main__":
    with Studio("hotel-nacional", "Open house") as studio:
        for stage in sys.argv[1:]:
            STAGES[stage](studio)
