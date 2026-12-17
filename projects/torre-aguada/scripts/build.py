"""Vertical neighbourhood (D): build the NicBim model milestone by milestone.

    tools/nbkit/run projects/torre-aguada/scripts/build.py STAGE [STAGE...]

Coordinates in metres: the tower is 32 m x 32 m centred on (0, 0) (x, y in -16..16); the podium is
48 m x 48 m (-24..24). Ground, Podium 1 and Podium 2 reach 15.0 m; floors 3 to 55 are 3.30 m high up to
186.6 m; the roof viewpoint is at 200.0 m. Sky gardens sit on floors 9, 18, 27, 36, 45 and 54.
"""
import json
import pathlib
import sys

from nbkit import Studio, rect

HERE = pathlib.Path(__file__).resolve().parent
IDENT = json.loads((HERE.parent / "identity.json").read_text())
FLOORS = [("Ground", 0.0), ("Podium 1", 5.0), ("Podium 2", 10.0)] + \
         [(f"Floor {i}", round(15.0 + 3.3 * (i - 3), 2)) for i in range(3, 56)] + [("Roof", 200.0)]
PODIUM = rect(-24, -24, 24, 24)
TOWER = rect(-16, -16, 16, 16)
CORE = rect(-8, -6, 8, 6)
GARDENS = (9, 18, 27, 36, 45, 54)
DOC_VIEWS = ("Ground floor plan", "Typical tower plan", "Sky garden plan", "Roof viewpoint plan", "Section A-A",
             "South elevation")
CONTEXT_TYPES = ("Context 24m", "Context 40m")


def setup(s: Studio):
    with s.milestone("M0 Project setup and identity",
                     "57 levels (Ground to Roof at 200.0 m), the Ceibo identity (Space Grotesk, Inter, ceibo red, "
                     "garden green), the summer evening sun."):
        s.info(number="torre-aguada", name="Torre Aguada: Vertical neighbourhood", client="Spiculo (independent study)",
               address="Former rail land next to Estacion Central, La Aguada (hypothetical lot, 32 m x 32 m)")
        s.levels(FLOORS)
        s.identity(IDENT)
        s.settings(sheet_paper="A1", scales=[500, 200, 100, 50, 20], plan_cut_height=1.2)


def podium(s: Studio):
    with s.milestone("M1 Public podium and tower",
                     "The 48 m x 48 m podium (three levels: school, health centre, shops) with a glass base; the "
                     "32 m x 32 m tower: core walls and floor slabs on floors 3 to 55, a glass curtain-wall skin on "
                     "four sides up to 200 m, and the roof slab."):
        made = []
        for level, h in (("Ground", 5.0), ("Podium 1", 5.0), ("Podium 2", 5.0)):
            made += s.walls(level, rect(-23.8, -23.8, 23.8, 23.8), height=h, type="Podium stone 400")
            made.append(s.slab(level, rect(-24, -24, 24, 24), type="Slab 300"))
        made.append(s.slab("Ground", rect(-24, -24, 24, 24), type="Podium paving 150"))
        # glass base in front of the podium's south side
        for x0 in (-14.0, 2.0):
            made.append(s.wall("Ground", [x0, -24.2], [x0 + 12.0, -24.2], height=4.6, type="Glass wall 60", join=False))
        # tower floor 3: slab and core, then copied up every floor
        slab = s.slab("Floor 3", TOWER, type="Slab 300")
        core = s.walls("Floor 3", CORE, height=3.3, type="Core wall 300")
        slabs = [slab]
        for level, _z in FLOORS[4:-1]:
            r = s.t("elements.copy_to_level", elements=[slab], level=level)
            slabs.append(r.get("guids", [None])[0])
            s.t("elements.copy_to_level", elements=core, level=level)
        made.append(s.slab("Roof", TOWER, type="Slab 300"))
        # the tower skin: one tall curtain wall per side from Floor 3 to Roof (185 m)
        for a, b in (((-16, -16), (16, -16)), ((16, -16), (16, 16)), ((16, 16), (-16, 16)), ((-16, 16), (-16, -16))):
            made.append(s.curtain("Floor 3", a, b, 185.0, spacing=1.6))
        s.status(made + [m for m in slabs if m] + core, "new")


def gardens(s: Studio):
    with s.milestone("M2 Sky gardens, public viewpoint and people",
                     "Six sky gardens on floors 9, 18, 27, 36, 45 and 54: timber decks 4 m out on both sides with "
                     "trees and a railing, a small square in the air. The roof at 200 m is a free public viewpoint. "
                     "Trees and people at the base and on the gardens."):
        made = []
        for i, f in enumerate(GARDENS):
            level = f"Floor {f}"
            for x0, x1 in ((-20.0, -16.0), (16.0, 20.0)):
                made.append(s.slab(level, rect(x0, -12, x1, 12), type="Garden deck 200"))
                s.t("create.railing", level=level, points=[[x0, -12], [x0, 12]] if x0 < 0 else [[x1, -12], [x1, 12]],
                    height=1.1)
            s.trees(level, [[-18, -6], [-18, 6], [18, -6], [18, 6]], height=4.0, width=2.8)
        s.t("create.railing", level="Roof", points=[[-16, -16], [16, -16], [16, 16], [-16, 16], [-16, -16]], height=1.1)
        s.trees("Roof", [[-10, -10], [10, -10], [-10, 10], [10, 10]], height=4.0, width=3.0)
        s.people("Ground", [[-18, -20], [-6, -21], [4, -20], [12, -22], [18, -12], [-12, -6], [0, -2], [10, 2],
                            [-18, 10], [6, 18]])
        for f in GARDENS:
            s.people(f"Floor {f}", [[-18, -2], [-18, 3], [18, 0], [18, -4]])
        s.people("Roof", [[-8, 0], [8, 2], [0, 8], [4, -8], [-6, -6]])
        # a few indoor garden planters at the base
        made += s.trees("Podium 1", [[-12, -12], [12, -12]], height=5.0, width=3.0)
        s.status(made, "new")


def site(s: Studio):
    with s.milestone("M3 Site context",
                     "La Aguada context: former rail land paving, neighbour massing and the Torre de las "
                     "Telecomunicaciones (158 m) to the north-west as context only."):
        made = []
        made.append(s.slab("Ground", rect(-60, -60, 60, 60), type="Podium paving 150", offset=-0.05))
        for r, h in (((-70, -70, -30, -10), 24.0), ((28, -70, 70, -15), 24.0), ((30, 5, 70, 65), 40.0),
                     ((-80, 20, -40, 70), 40.0)):
            made.append(s.slab("Ground", rect(*r), type="Context 24m" if h == 24.0 else "Context 40m", offset=h))
        s.trees("Ground", [[-28, -28], [-18, -28], [18, -28], [28, -28]], height=8.0, width=5.0)
        s.status(made, "existing")


def documents(s: Studio):
    with s.milestone("M4 Drawings and sheets",
                     "Ground floor plan (podium), typical tower floor, a sky garden, the roof viewpoint, a full "
                     "section and the south elevation on A1 sheets in the Ceibo print pens."):
        ren = {"Ground Floor Plan": "Ground floor plan", "Floor 10 Floor Plan": "Typical tower plan",
               "Floor 9 Floor Plan": "Sky garden plan", "Roof Floor Plan": "Roof viewpoint plan",
               "Floor 55 Floor Plan": "Floor 55 plan"}
        have = s.drawings()
        for old, new in ren.items():
            if old in have:
                s.t("drawings.rename", drawing=old, name=new)
            else:  # draw it from the level: create a dependent-style copy is not needed; add plan by copying
                pass
        s.section("Section A-A", [[0, -30], [0, 34]], direction="left", depth=40)
        purpose = IDENT["purpose"]["name"]
        for number, title in (("A000", "Cover"), ("A101", "Ground floor plan 1:200"), ("A102", "Tower floor and sky garden 1:200"),
                              ("A103", "Roof viewpoint 1:200"), ("A201", "South elevation 1:500"),
                              ("A301", "Section A-A 1:500"), ("A901", "Views")):
            s.sheet(number, title, paper="A1", purpose=purpose)
            s.title_block(number, client="Spiculo (independent study)", revision="C1", issued="Concept")
        s.t("sheets.place_symbol", sheet="A101", kind="north", at=[760, 40])


def views(s: Studio):
    with s.milestone("M4.1 Drawing views without the context",
                     "Context, trees and people are hidden in the drawings; plans crop to the podium or the tower, "
                     "the section and elevation to the full 200 m height."):
        hidden = s.context(CONTEXT_TYPES, ("IfcGeographicElement", "IfcBuildingElementProxy", "IfcFurniture"))
        s.hide_in(DOC_VIEWS, hidden)
        have = s.drawings()
        if "Sky garden plan" in have:
            s.crop_world("Sky garden plan", [[-24, -24, 0], [24, 24, 0]], margin=3)
            s.put("A102", "Sky garden plan", [430, 20], 200)
        if "Typical tower plan" in have:
            s.crop_world("Typical tower plan", [[-20, -20, 0], [20, 20, 0]], margin=3)
            s.put("A102", "Typical tower plan", [20, 20], 200)
        if "Roof viewpoint plan" in have:
            s.crop_world("Roof viewpoint plan", [[-20, -20, 0], [20, 20, 0]], margin=3)
            s.put("A103", "Roof viewpoint plan", [20, 20], 200)
        s.crop_world("Ground floor plan", [[-26, -26, 0], [26, 26, 0]], margin=3)
        s.put("A101", "Ground floor plan", [20, 20], 200)
        s.crop_world("Section A-A", [[-25, -1, -1], [25, 33, 201]], margin=3)
        s.put("A301", "Section A-A", [20, 20], 500)
        s.crop_world("South elevation", [[-25, -1, -1], [25, 33, 201]], margin=3)
        s.put("A201", "South elevation", [20, 20], 500)


def options(s: Studio):
    with s.option("Option B - slim tower, no podium"):
        with s.milestone("M2b Option B - slim tower without the podium or sky gardens",
                         "Tried and not chosen: a tower on bare columns with no public podium and no sky gardens "
                         "(podium and garden decks set to demolish; the tower stands alone)."):
            for g in s.find(kind="wall", name=""):
                pass
            podium_ids = []
            for level in ("Ground", "Podium 1", "Podium 2"):
                podium_ids += s.find(kind="wall", level=level)
                podium_ids += s.find(kind="slab", level=level)
            s.status(podium_ids, "demolish")
            decks = []
            for f in GARDENS:
                decks += s.find(kind="slab", level=f"Floor {f}", type="Garden deck 200")
            s.status(decks, "demolish")


def names(s: Studio):
    with s.milestone("M4.1 Drawing names", "The default elevation names get sentence case."):
        have = s.drawings()
        for old, new in (("South Elevation", "South elevation"), ("North Elevation", "North elevation"),
                         ("East Elevation", "East elevation"), ("West Elevation", "West elevation")):
            if old in have:
                s.t("drawings.rename", drawing=old, name=new)


STAGES = {"setup": setup, "podium": podium, "gardens": gardens, "site": site, "documents": documents,
          "views": views, "options": options, "names": names}

if __name__ == "__main__":
    with Studio("torre-aguada", "Vertical neighbourhood") as studio:
        for stage in sys.argv[1:]:
            STAGES[stage](studio)
