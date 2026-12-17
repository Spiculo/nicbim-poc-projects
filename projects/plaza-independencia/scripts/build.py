"""Plaza of shade (A): build the NicBim model milestone by milestone.

    tools/nbkit/run projects/plaza-independencia/scripts/build.py STAGE [STAGE...]

Stages: setup, site, existing, shade, documents, views. Coordinates in metres: the plaza is 200 m
east-west (x) by 60 m north-south (y). The Artigas monument is at (100, 30). North is +y.
"""
import json
import pathlib
import sys

from nbkit import Studio, rect

HERE = pathlib.Path(__file__).resolve().parent
IDENT = json.loads((HERE.parent / "identity.json").read_text())
W, D = 200.0, 60.0
CX, CY = 100.0, 30.0
CONTEXT_TYPES = ("Block 22m", "Block 28m", "Road 100")
DOC_VIEWS = ("Plaza plan", "Section A-A", "Section B-B", "East elevation", "West elevation")


def setup(s: Studio):
    with s.milestone("M0 Project setup and identity", "One level, the Civic calm identity, the Montevideo summer sun."):
        s.info(number="plaza-independencia", name="Plaza of shade: Plaza Independencia", client="Spiculo (independent study)",
               address="Plaza Independencia, Montevideo (200 m x 60 m study area)")
        s.levels([("Plaza", 0.0)])
        s.identity(IDENT)
        s.settings(sheet_paper="A1", scales=[500, 200, 100, 50, 20])


def site(s: Studio):
    with s.milestone("M1 Site and context",
                     "The 200 m x 60 m plaza, the streets around it, the neighbour blocks as massing and the 33 palms."):
        g = "Plaza"
        s.slab(g, rect(-260, -200, 460, 260), type="Road 100", offset=-0.15)
        for r in ((-260, -12, 460, 0), (-260, D, 460, D + 14), (-12, -12, 0, D + 12), (W, -12, W + 12, D + 12)):
            s.slab(g, rect(*r), type="Road 100", offset=-0.15)
        s.slab(g, rect(0, 0, W, D), type="Paving 50")
        # context: Palacio Estévez and Teatro Solís side (south), Torre Ejecutiva and Palacio Salvo side (north)
        for (x0, y0, x1, y1), kind, name in (
                ((-10, -110, 70, -14), "Block 28m", "South-west block (Teatro Solís)"),
                ((85, -130, 210, -14), "Block 22m", "South-east block (Palacio Estévez)"),
                ((-10, D + 14, 60, 170), "Block 28m", "North-west block"),
                ((75, D + 14, 190, 180), "Block 28m", "North-east block (Palacio Salvo side)"),
                ((215, -60, 320, 120), "Block 22m", "East block across 18 de Julio")):
            guid = s.slab(g, rect(x0, y0, x1, y1), type=kind, offset=float(kind.split()[1][:-1]))
            s.t("elements.rename", elements=[guid], name=name)
        # the 33 palms of the plaza (rows along the long axis, plus around the monument)
        palms = [[20 + 10 * i, 12] for i in range(17)] + [[20 + 10 * i, 48] for i in range(16)]
        s.trees(g, palms, height=11.0, width=4.0)
        s.people(g, [[30 + 8 * i, 30 + (i % 3 - 1) * 4] for i in range(14)])


def existing(s: Studio):
    with s.milestone("M2 Existing monument and steps",
                     "The Artigas monument and mausoleum plinth at the centre (8 m x 8 m, 2.5 m high) with its "
                     "steps. Status existing."):
        plinth = s.slab("Plaza", rect(CX - 4, CY - 4, CX + 4, CY + 4), type="Monument 250", offset=2.5)
        s.t("create.stair", level="Plaza", start=[CX, CY - 9.0], end=[CX, CY - 4.6], width=6.0)
        s.status([plinth], "existing")


def shade(s: Studio):
    with s.milestone("M3 Shade, water and seats",
                     "Four 36 m timber pergolas on each long side (columns and louver beams, 3.4 m high), kept off "
                     "the main east-west axis. A long water garden and mist jets near the palms, granite benches, "
                     "movable chairs. All status new."):
        made = []
        br = IDENT["colors"]["accent1"]
        for y0 in (D - 10.0, 4.0):  # north and south rows, leaving the axis clear
            for x0 in (10.0, 60.0, 110.0, 160.0):
                for x in (x0, x0 + 18.0, x0 + 36.0):
                    made.append(s.column("Plaza", [x, y0 + 3.0], 3.4))
                for i in range(25):
                    x = x0 + 0.75 + 1.45 * i
                    made.append(s.beam("Plaza", [x, y0], [x, y0 + 6.0], top=3.6))
            s.beam("Plaza", [10.0, y0], [196.0, y0 + 3.0], top=3.6)
        water = s.slab("Plaza", rect(40, 20, 160, 26), type="Water 150", offset=0.2)
        for x in range(44, 160, 8):
            made.append(s.column("Plaza", [x, 23.0], 0.35, rotation=45))  # mist jets in the water garden
        benches = []
        for i in range(18):
            x = 18 + 9.5 * i
            for y in (16.0, 40.0):
                benches.append(s.slab("Plaza", rect(x, y, x + 2.4, y + 0.6), type="Promenade 120", offset=0.45))
        for i in range(16):
            s.place("chair", "Plaza", [70 + 4 * i, 31 + (i % 2) * 4], angle=(i * 31) % 360)
        s.material(made, "Palm timber")
        # pick the ochre accents: the water garden's edge blades
        edges = []
        for x0, x1 in ((40, 160),):
            for y in (20.0, 26.0):
                edges.append(s.beam("Plaza", [x0, y], [x1, y], top=0.25))
        s.material(edges, "Ochre steel")
        s.status(made + benches + edges + [water], "new")
        s.people("Plaza", [[96, 22], [102, 22.4], [70, 33], [72, 34], [130, 32], [128, 30.5], [40, 45], [150, 14]])


def documents(s: Studio):
    with s.milestone("M4 Drawings and sheets",
                     "Site plan 1:500, plaza plan 1:200, two sections and the two end elevations, on A1 sheets in "
                     "the Civic print pens with the Cormorant Garamond and Source Sans 3 fonts."):
        s.t("drawings.rename", drawing="Plaza Floor Plan", name="Plaza plan")
        s.t("drawings.rename", drawing="North Elevation", name="North elevation")
        s.t("drawings.rename", drawing="South Elevation", name="South elevation")
        s.t("drawings.rename", drawing="East Elevation", name="East elevation")
        s.t("drawings.rename", drawing="West Elevation", name="West elevation")
        s.section("Section A-A", [[CX, -8], [CX, D + 8]], direction="left", depth=20)
        s.section("Section B-B", [[-10, CY], [W + 10, CY]], direction="left", depth=20)
        purpose = IDENT["purpose"]["name"]
        for number, title in (("A000", "Cover"), ("A101", "Site plan"), ("A102", "Plaza plan 1:200"),
                              ("A301", "Sections and elevations"), ("A901", "Views")):
            s.sheet(number, title, paper="A1", purpose=purpose)
            s.title_block(number, client="Spiculo (independent study)", revision="C1", issued="Concept")
        s.put("A101", "Plaza plan", [40, 40], 500)
        s.put("A102", "Plaza plan", [30, 60], 200)
        s.put("A301", "Section A-A", [30, 30], 200)
        s.put("A301", "Section B-B", [30, 260], 200)
        s.put("A301", "East elevation", [30, 470], 200)
        s.put("A301", "West elevation", [480, 470], 200)


def views(s: Studio):
    with s.milestone("M4.1 Drawing views without context",
                     "The site plan keeps its context; the 1:200 plan, sections and elevations hide the context "
                     "and are cropped to the plaza."):
        hidden = s.context(CONTEXT_TYPES, ("IfcGeographicElement", "IfcBuildingElementProxy", "IfcFurniture"))
        s.hide_in(("Plaza plan", "Section A-A", "Section B-B", "East elevation", "West elevation"), hidden)
        s.crop_world("Plaza plan", [[-1, -1, 0], [W + 1, D + 1, 0]], margin=3)
        for name in ("Section A-A", "Section B-B", "East elevation", "West elevation"):
            s.crop_world(name, [[-1, -1, -0.3], [W + 1, D + 1, 14.0]], margin=3)
        s.put("A101", "Plaza plan", [40, 40], 500)
        s.put("A102", "Plaza plan", [30, 60], 200)
        s.put("A301", "Section A-A", [30, 30], 200)
        s.put("A301", "Section B-B", [30, 260], 200)
        s.put("A301", "East elevation", [30, 470], 200)
        s.put("A301", "West elevation", [480, 470], 200)
        s.t("sheets.place_symbol", sheet="A101", kind="north", at=[760, 40])
        s.t("sheets.place_symbol", sheet="A102", kind="scalebar", at=[690, 470], drawing="Plaza plan")


def layout(s: Studio):
    with s.milestone("M4.2 Sheet layout at 1:250",
                     "The 200 m plaza is 1000 mm wide at 1:200, wider than an A1 sheet. The 1:200 plan and the long "
                     "section and elevations are placed at 1:250 (800 mm), so every view fits its sheet."):
        s.t("sheets.update", sheet="A102", title="Plaza plan 1:250")
        s.put("A102", "Plaza plan", [20, 50], 250)
        s.put("A301", "Section A-A", [20, 20], 250)
        s.put("A301", "Section B-B", [20, 150], 250)
        s.put("A301", "East elevation", [20, 300], 250)
        s.put("A301", "West elevation", [20, 400], 250)
        s.t("sheets.place_symbol", sheet="A102", kind="scalebar", at=[690, 470], drawing="Plaza plan")


def options(s: Studio):
    with s.option("Option B - central canopy"):
        with s.milestone("M3b Option B - central canopy",
                         "Tried and not chosen: one 7 m wide timber canopy over the monument axis, 4.6 m high, on two "
                         "rows of columns (shades the whole axis, closes the views, leaves no room for ceremonies)."):
            made = []
            for i in range(20):
                x = 10.0 + 10.0 * i
                made.append(s.column("Plaza", [x, 27.5], 4.5))
                made.append(s.column("Plaza", [x, 32.5], 4.5))
            made.append(s.slab("Plaza", rect(0, 26.5, W, 33.5), type="Deck 120", offset=4.62))
            s.material(made, "Palm timber")
            s.status(made, "new")


STAGES = {"setup": setup, "site": site, "existing": existing, "shade": shade, "documents": documents,
          "views": views, "layout": layout, "options": options}

if __name__ == "__main__":
    with Studio("plaza-independencia", "Plaza of shade") as studio:
        for stage in sys.argv[1:]:
            STAGES[stage](studio)
