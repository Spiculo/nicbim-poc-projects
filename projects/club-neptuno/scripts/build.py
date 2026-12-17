"""Club Neptuno, "Open water": build the NicBim model milestone by milestone.

    tools/nbkit/run projects/club-neptuno/scripts/build.py STAGE [STAGE...]

Stages: setup, site, existing, program, options, facade, documents. Each stage is one NicBim version
(the options stage makes the design options as NicBim branches). Coordinates in metres, origin at the
south-west corner of the block; north is +y (the port side), Piedras street is to the south.
"""
import json
import pathlib
import sys

from nbkit import Studio, box, rect

HERE = pathlib.Path(__file__).resolve().parent
IDENT = json.loads((HERE.parent / "identity.json").read_text())

W, D = 64.0, 50.0  # the block
LEVELS = [("Basin", -2.0), ("Ground", 0.0), ("Level 1", 6.0), ("Level 2", 10.0), ("Level 3", 14.0),
          ("Level 4", 17.5), ("Roof", 21.0)]
HEIGHTS = {"Ground": 6.0, "Level 1": 4.0, "Level 2": 4.0, "Level 3": 3.5, "Level 4": 3.5}
POOL = (7.0, 14.5, 57.0, 35.5)  # 50 m x 21 m
HALL = (6.0, 12.0, 58.0, 38.0)  # the pool hall, double height (Ground + Level 1)
EDGE = 0.2  # wall axis inset from the block edge (400 mm walls)


def setup(s: Studio):
    with s.milestone("M0 Project setup and identity",
                     "Levels, the Pool identity (Archivo fonts, Pool print pens, surfaces, materials, wall and "
                     "slab types, room colours) and the Montevideo summer sun."):
        s.info(number="club-neptuno", name="Club Neptuno: Open water", client="Spiculo (independent study)",
               address="Ciudad Vieja, Montevideo (approximate block, to be surveyed)")
        s.levels(LEVELS)
        s.identity(IDENT)
        s.settings(sheet_paper="A1", scales=[500, 200, 100, 50, 20])


def site(s: Studio):
    with s.milestone("M1 Site and context",
                     "Streets, sidewalks, the port quay and bay, and the neighbour blocks as plain massing: the "
                     "Hotel Nacional across Piedras to the south."):
        g = "Ground"
        # streets and sidewalks (top of paving at 0.00)
        for r in STREETS:  # (fixed in M4.2: the first build had one road slab under everything)
            s.slab(g, rect(*r), type="Road 100", offset=-0.15)
        for x0, y0, x1, y1 in [(-3, -3, W + 3, 0), (-3, D, W + 3, D + 4), (-3, -3, 0, D + 4), (W, -3, W + 3, D + 4)]:
            s.slab(g, rect(x0, y0, x1, y1), type="Paving 150")
        s.slab(g, rect(-90, 66, 160, 110), type="Paving 150")  # the port quay (Rambla 25 de Agosto side)
        s.slab(g, rect(-200, 110, 260, 420), type="Bay 1500", offset=-1.2)
        # neighbour blocks (Ciudad Vieja), massing only
        blocks = [((0, -57, 66, -12), "Massing 22m", "Hotel Nacional (1890)"),
                  ((-74, -57, -12, -12), "Massing 16m", "Block"), ((76, -57, 150, -12), "Massing 12m", "Block"),
                  ((-74, 0, -12, D), "Massing 16m", "Block"), ((76, 0, 150, D), "Massing 12m", "Block")]
        for (x0, y0, x1, y1), kind, name in blocks:
            top = float(kind.split()[1][:-1])
            guid = s.slab(g, rect(x0, y0, x1, y1), type=kind, offset=top)
            s.t("elements.rename", elements=[guid], name=name)
        # trees along Piedras and the port side
        s.trees(g, [[x, -1.6] for x in (6, 18, 46, 58)], height=7.0, width=5.0)
        s.trees(g, [[x, 70] for x in range(-60, 150, 14)], height=8.0, width=6.0)


def existing(s: Studio):
    with s.milestone("M2 Existing building",
                     "The 1945 club as it stands: five floors of 400 mm masonry, the 50 m pool hall over two "
                     "floors with its roof beams, slabs and the small original windows. Status: existing."):
        new = []
        outline = rect(EDGE, EDGE, W - EDGE, D - EDGE)
        for level, h in HEIGHTS.items():
            ws = s.walls(level, outline, height=h, type="Existing wall 400")
            names = ["South", "East", "North", "West"]
            for guid, name in zip(ws, names):
                s.t("elements.rename", elements=[guid], name=f"{name} wall {level}")
            new += ws
            if level != "Ground":  # the small original windows, 4 m apart, on every side
                for guid, length in zip(ws, (W - 2 * EDGE, D - 2 * EDGE) * 2):
                    n = int(length // 4)
                    for i in range(n):
                        s.opening("window", guid, 2.0 + 4 * i, 1.2, 1.6, sill=1.0)
        # slabs: the ground floor with the pool basin cut, Level 1 with the hall void, the rest full
        ground = s.slab("Ground", rect(0, 0, W, D), type="Slab 300")
        s.t("create.slab_opening", slab=ground, points=rect(*POOL))
        l1 = s.slab("Level 1", rect(0, 0, W, D), type="Slab 300")
        s.t("create.slab_opening", slab=l1, points=rect(*HALL))
        slabs = [ground, l1] + [s.slab(lv, rect(0, 0, W, D), type="Slab 300") for lv in ("Level 2", "Level 3", "Level 4")]
        slabs.append(s.slab("Roof", rect(0, 0, W, D), type="Slab 300"))
        # the pool hall frame: columns on both long sides, beams across at Level 2
        cols, beams = [], []
        for x in [6.0 + 6.5 * i for i in range(9)]:
            for y in (HALL[1], HALL[3]):
                cols.append(s.column("Ground", [x, y], 10.0))
            beams.append(s.beam("Level 1", [x, HALL[1]], [x, HALL[3]], top=4.0))
        # the pool tank
        tank = s.walls("Basin", rect(*POOL), height=2.0, type="Pool tank 300")
        s.status(new + slabs + cols + beams + tank, "existing")
        s.surface({"kind": "window"}, "Clear glass")


def program(s: Studio):
    with s.milestone("M3 Program inside",
                     "The pool reopens: water, lobby and cafe on Piedras, changing rooms, stairs on both ends, "
                     "gyms and a gallery on Level 1, a sports hall on Level 2, studios on Level 3 and homes on "
                     "Level 4. New work is status new."):
        made = []
        made.append(s.slab("Ground", rect(*POOL), type="Water 100", offset=-0.3))
        # ground floor: glass between the lobby and the pool, changing rooms to the north
        made += s.walls("Ground", [[HALL[0], HALL[1]], [HALL[2], HALL[1]]], height=3.2, type="Glass wall 60",
                        closed=False)  # the swimmers seen from the lobby; a wall, so it bounds the rooms
        made += s.walls("Ground", [[EDGE, HALL[3]], [W - EDGE, HALL[3]]], height=3.2, type="Blue partition 150",
                        closed=False)
        made += s.walls("Ground", [[HALL[0], EDGE], [HALL[0], HALL[1]]], height=3.2, type="Partition 150", closed=False)
        made += s.walls("Ground", [[HALL[2], EDGE], [HALL[2], HALL[1]]], height=3.2, type="Partition 150", closed=False)
        made += s.walls("Ground", [[26, EDGE], [26, HALL[1]]], height=3.2, type="Partition 150", closed=False)
        for x0, x1 in ((EDGE, HALL[0]), (HALL[2], W - EDGE)):  # the plant rooms at both ends
            made += s.walls("Ground", [[x0, HALL[1]], [x1, HALL[1]]], height=3.2, type="Partition 150", closed=False)
        # stairs at both ends, Ground to Level 4
        for x in (2.0, W - 2.0):
            r = s.t("create.stair", level="Ground", start=[x, 20.0], end=[x, 30.0], width=1.4, shape="U",
                    turn="right" if x < 10 else "left", storeys=4)
            made += r.get("guids", []) if isinstance(r, dict) else []
        # Level 1: the gallery around the void, glass rail
        rail = [[HALL[0], HALL[1]], [HALL[2], HALL[1]], [HALL[2], HALL[3]], [HALL[0], HALL[3]], [HALL[0], HALL[1]]]
        s.t("create.railing", level="Level 1", points=rail, height=1.1)
        # Level 4: homes along the port side (party walls every 8 m)
        for x in range(8, 64, 8):
            made += s.walls("Level 4", [[x, 38.0], [x, D - EDGE]], height=3.5, type="Partition 150", closed=False)
        made += s.walls("Level 4", [[EDGE, 38.0], [W - EDGE, 38.0]], height=3.5, type="Partition 150", closed=False)
        # rooms
        rooms = [("Ground", [32, 25], "Pool hall"), ("Ground", [16, 6], "Café"), ("Ground", [42, 6], "Lobby"),
                 ("Ground", [32, 44], "Changing rooms"), ("Ground", [3, 6], "Plant"), ("Ground", [61, 6], "Plant"),
                 ("Level 2", [32, 25], "Sports hall"), ("Level 3", [32, 25], "Studio")]
        rooms += [("Level 4", [x + 4, 44], "Home") for x in range(0, 64, 8)]
        for level, at, name in rooms:
            try:
                s.room(level, at, name)
            except Exception as ex:  # noqa: BLE001 - an open region gets no room; note it
                print("room skipped:", name, level, str(ex)[:120])
        s.status(made, "new")


FACADES = {
    "glass": "Facade A - glass skin",
    "screen": "Facade C - tile screen",
}


def _ground_glass(s: Studio):
    """Both street fronts of the ground floor open: the old walls go, glass comes in."""
    guids = s.find(kind="wall", level="Ground", name="South wall Ground") + \
        s.find(kind="wall", level="Ground", name="North wall Ground")
    s.status(guids, "demolish")
    made = [s.curtain("Ground", [EDGE, EDGE], [W - EDGE, EDGE], 6.0, spacing=2.0),
            s.curtain("Ground", [W - EDGE, D - EDGE], [EDGE, D - EDGE], 6.0, spacing=2.0)]
    s.surface(made, "Clear glass")
    return made


def facade_fins(s: Studio):
    made = _ground_glass(s)
    for y0, y1 in ((EDGE, -0.6), (D - EDGE, D + 0.6)):
        for i in range(39):
            x = 1.6 + 1.6 * i
            made.append(s.wall("Level 1", [x, y0], [x, y1], height=15.0, type="Fin 120", join=False))
    canopy = s.slab("Ground", rect(20, -3.2, 44, 0.2), type="Canopy 250", offset=4.2)
    made.append(canopy)
    return made


def facade_glass(s: Studio):
    made = _ground_glass(s)
    for level in ("Level 1", "Level 2", "Level 3", "Level 4"):
        h = HEIGHTS[level]
        made.append(s.curtain(level, [EDGE, -0.15], [W - EDGE, -0.15], h, spacing=1.6))
        made.append(s.curtain(level, [W - EDGE, D + 0.15], [EDGE, D + 0.15], h, spacing=1.6))
    s.surface(made, "Clear glass")
    return made


def facade_screen(s: Studio):
    made = _ground_glass(s)
    for level in ("Level 1", "Level 2", "Level 3", "Level 4"):
        h = HEIGHTS[level]
        for a, b in (([EDGE, -0.5], [W - EDGE, -0.5]), ([W - EDGE, D + 0.5], [EDGE, D + 0.5])):
            cw = s.curtain(level, a, b, h, spacing=0.8, panel_thickness=0.06)
            s.t("curtain.pattern", wall=cw, pattern="checker", options={"thickness": 0.06})
            made.append(cw)
    return made


def options(s: Studio):
    """The two facades that were tried and not chosen, each a NicBim option from the M3 version."""
    for key, name in FACADES.items():
        with s.option(name):
            with s.milestone(f"M4 {name}", f"{name}: tried against the fins facade (see docs/options.md)."):
                made = facade_glass(s) if key == "glass" else facade_screen(s)
                s.status(made, "new")


def facade(s: Studio):
    with s.milestone("M4 Facade B - fins and a glass base (chosen)",
                     "Ground floor street walls out (status demolish), full-height glass in: people on Piedras "
                     "and on the port side see the swimmers. White aluminium fins on the upper floors shade the "
                     "north sun and keep privacy. A yellow entrance canopy on Piedras."):
        made = facade_fins(s)
        # Level 4 balconies over the port street, and the public roof terrace
        for x in range(0, 64, 8):
            made.append(s.slab("Level 4", rect(x + 0.6, D, x + 7.4, D + 1.8), type="Slab 300"))
        made.append(s.slab("Roof", rect(4, 4, W - 4, D - 4), type="Deck 80", offset=0.08))
        s.t("create.railing", level="Roof", points=[[2, 2], [W - 2, 2], [W - 2, D - 2], [2, D - 2], [2, 2]],
            height=1.2)
        pergola = []
        for x in range(10, 56, 4):
            for y in (14.0, 36.0):
                pergola.append(s.column("Roof", [x, y], 3.0))
            pergola.append(s.beam("Roof", [x, 14.0], [x, 36.0], top=3.2))
        s.material(pergola, "Yellow steel")
        s.status(made + pergola, "new")
        # people: on the street, in the lobby, on the terrace
        s.people("Ground", [[8, -2], [12, -2.4], [30, -1.5], [33, -2.2], [50, -1.8], [24, 6], [36, 8],
                            [20, 52], [40, 52.5], [52, 51.8]])
        s.people("Roof", [[20, 20], [22, 21], [40, 30], [44, 18], [30, 40]])
        s.trees("Roof", [[8, 8], [56, 8], [8, 42], [56, 42]], height=4.0, width=3.0)


def _hosted_windows(wall_names):
    """GlobalIds of the windows in the named walls (read from the open IFC)."""
    from kimbim import app_bridge as B

    out = []
    for window in B._model.by_type("IfcWindow"):
        for fill in window.FillsVoids or ():
            for void in fill.RelatingOpeningElement.VoidsElements or ():
                if (void.RelatingBuildingElement.Name or "") in wall_names:
                    out.append(window.GlobalId)
    return out


def refine(s: Studio):
    with s.milestone("M4.1 Facade refinement after the first render review",
                     "The first renders showed small 1945 windows and grey render behind the fins. The upper "
                     "street walls are now rendered tile white and their windows are 2.6 m x 2.3 m (status new). "
                     "The pool water reads aqua."):
        s.identity(IDENT)
        names = [f"{side} wall {level}" for side in ("North", "South") for level in ("Level 1", "Level 2", "Level 3", "Level 4")]
        walls = [g for n in names for g in s.find(kind="wall", name=n)]
        windows = _hosted_windows(set(names))
        s.t("elements.set_dimensions", elements=windows, width=2.6, height=2.3, sill=0.7)
        s.status(windows, "new")
        for side in ("Reference side", "Opposite side"):
            s.surface(walls, "Tile white", side=side)


STREETS = [(-90, -12, 160, 0), (-90, D, 160, 66), (-12, -70, 0, 66), (W, -70, W + 12, 66)]


def streets(s: Studio):
    with s.milestone("M4.2 Site fix: roads only in the streets",
                     "The M1 road was one slab under the whole area, so it showed through the pool. It is now "
                     "four street strips around the block."):
        s.t("elements.delete", elements=s.find(kind="slab", type="Road 100"))
        for r in STREETS:
            s.slab("Ground", rect(*r), type="Road 100", offset=-0.15)


def documents(s: Studio):
    with s.milestone("M5 Drawings and sheets",
                     "Plans, two sections, the street elevations, a facade study at 1:50 and the A1 sheet set in "
                     "the Pool print pens."):
        dr = s.drawings()
        for old, new in (("Ground Floor Plan", "Ground floor plan"), ("Level 1 Floor Plan", "Level 1 plan"),
                         ("Level 2 Floor Plan", "Level 2 plan"), ("Level 4 Floor Plan", "Level 4 plan"),
                         ("Roof Floor Plan", "Roof plan"), ("North Elevation", "North elevation"),
                         ("South Elevation", "South elevation"), ("East Elevation", "East elevation"),
                         ("West Elevation", "West elevation")):
            if old in dr:
                s.t("drawings.rename", drawing=old, name=new)
        s.section("Section A-A", [[32, -8], [32, D + 8]], direction="right", depth=12)
        s.section("Section B-B", [[-6, 25], [W + 6, 25]], direction="left", depth=8)
        purpose = IDENT["purpose"]["name"]
        sheets = [("A000", "Cover"), ("A101", "Ground floor plan"), ("A102", "Upper floor plans"),
                  ("A201", "Street elevations"), ("A301", "Sections"), ("A901", "Views")]
        for number, title in sheets:
            s.sheet(number, title, paper="A1", purpose=purpose)
            s.title_block(number, client="Spiculo (independent study)", revision="C1", issued="Concept")
        s.put("A101", "Ground floor plan", [40, 40], 100)
        s.put("A102", "Level 1 plan", [30, 40], 200)
        s.put("A102", "Level 4 plan", [430, 40], 200)
        s.put("A102", "Roof plan", [30, 330], 200)
        s.put("A201", "South elevation", [40, 40], 100)
        s.put("A201", "North elevation", [40, 320], 100)
        s.put("A301", "Section A-A", [40, 40], 100)
        s.put("A301", "Section B-B", [40, 320], 100)
        for number in ("A101", "A102"):
            s.t("sheets.place_symbol", sheet=number, kind="north", at=[760, 40])


CONTEXT_TYPES = ("Road 100", "Paving 150", "Bay 1500", "Massing 12m", "Massing 16m", "Massing 22m")
DOC_VIEWS = ("Ground floor plan", "Level 1 plan", "Level 2 plan", "Level 4 plan", "Roof plan", "North elevation",
             "South elevation", "Section A-A", "Section B-B")


def views(s: Studio):
    with s.milestone("M5.1 Building views without the context",
                     "The first sheet PDFs showed the 460 m bay stretching the plans and the Hotel Nacional massing "
                     "standing in front of the south elevation. The building views now hide the context (streets, "
                     "quay, bay, neighbours, street trees, people) and are cropped to the block."):
        hidden = s.context(CONTEXT_TYPES, ("IfcGeographicElement", "IfcBuildingElementProxy"))
        s.hide_in(DOC_VIEWS, hidden)
        for name in ("Ground floor plan", "Level 1 plan", "Level 2 plan", "Level 4 plan", "Roof plan"):
            s.crop_world(name, [[-1.5, -4.0, 0], [W + 1.5, D + 2.5, 0]])
        s.crop_world("South elevation", [[-1, -1, -0.5], [W + 1, D + 1, 25.5]])
        s.crop_world("North elevation", [[-1, -1, -0.5], [W + 1, D + 1, 25.5]])
        s.crop_world("Section A-A", [[32, -4, -2.5], [32, D + 3, 25.5]])
        s.crop_world("Section B-B", [[-1, 25, -2.5], [W + 1, 25, 25.5]])


def layout(s: Studio):
    with s.milestone("M5.2 Sheet layout",
                     "Tighter crops (the annotations are cropped too) and exact positions, so every drawing fits "
                     "its A1 sheet next to the title block."):
        for name in ("Ground floor plan", "Level 1 plan", "Level 2 plan", "Level 4 plan", "Roof plan"):
            s.crop_world(name, [[-0.6, -0.6, 0], [W + 0.6, D + 0.6, 0]], margin=3)
        for name in ("South elevation", "North elevation"):
            s.crop_world(name, [[-0.6, -0.6, -0.3], [W + 0.6, D + 0.6, 25.0]], margin=3)
        s.crop_world("Section A-A", [[32, -3.5, -2.2], [32, D + 2.2, 25.0]], margin=3)
        s.crop_world("Section B-B", [[-0.6, 25, -2.2], [W + 0.6, 25, 25.0]], margin=3)
        s.put("A101", "Ground floor plan", [14, 14], 100)
        s.put("A102", "Level 1 plan", [14, 14], 200)
        s.put("A102", "Level 4 plan", [430, 14], 200)
        s.put("A102", "Roof plan", [14, 305], 200)
        s.put("A201", "South elevation", [14, 14], 100)
        s.put("A201", "North elevation", [14, 300], 100)
        s.put("A301", "Section A-A", [14, 14], 100)
        s.put("A301", "Section B-B", [14, 320], 100)
        for number in ("A101", "A102"):
            s.t("sheets.place_symbol", sheet=number, kind="scalebar", at=[690, 470], drawing="Ground floor plan"
                if number == "A101" else "Level 1 plan")


STAGES = {"setup": setup, "site": site, "existing": existing, "program": program, "options": options,
          "facade": facade, "refine": refine, "streets": streets, "documents": documents,
          "views": views, "layout": layout}

if __name__ == "__main__":
    with Studio("club-neptuno", "Club Neptuno: Open water") as studio:
        for stage in sys.argv[1:]:
            STAGES[stage](studio)
