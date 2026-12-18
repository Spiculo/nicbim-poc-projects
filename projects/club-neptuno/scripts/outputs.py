"""Club Neptuno, "Open water": renders, diagrams, option views, sheet PDFs, drawings, IFC and the booklet.

    tools/nbkit/run projects/club-neptuno/scripts/outputs.py renders options diagrams exports
    pixi run python -I projects/club-neptuno/scripts/outputs.py finish booklet

The first line runs in the NicBim environment: it takes the snapshots (raw images in outputs/<release>/_work/)
and exports drawings, IFC and the sheets (as SVG from NicBim, printed to PDF by the browser: root finding F24). The second runs in the tools environment (Pillow, the map): it grades
the renders, lays the line drawing over them, cuts out the exploded floors and prints the booklet. Nothing
here changes the model. RELEASE sets the release folder (default concept-v1).
"""
import json
import math
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for extra in (HERE, ROOT / "tools" / "nbkit", ROOT / "tools" / "geo"):
    sys.path.insert(0, str(extra))
import build as b  # noqa: E402

RELEASE = os.environ.get("RELEASE", "concept-v1")
OUT = b.PROJECT / "outputs" / RELEASE
WORK = OUT / "_work"                   # raw snapshots and the booklet HTML (ignored by git)
SIZE = [2480, 1754]                      # A3 landscape at 150 dpi
PURPOSE = "Pool presentation"
F = b.F


def ifc(s, out: pathlib.Path) -> None:
    """The model as IFC, stored as .ifczip (the standard zipped IFC): a tenth of the size."""
    import zipfile

    s.export_ifc(out)
    with zipfile.ZipFile(out.with_suffix(".ifczip"), "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.write(out, out.name)
    out.unlink()


def cam(eye_uv, eye_z, target_uv, target_z, fov=50):
    return {"eye": F(*eye_uv) + [eye_z], "target": F(*target_uv) + [target_z], "fov": fov}


def grade(raw: pathlib.Path, lines: pathlib.Path | None, out: pathlib.Path, warm=True) -> None:
    """The render, a little more contrast and colour, with the line drawing laid over it (multiply)."""
    from PIL import Image, ImageChops, ImageEnhance

    im = Image.open(raw).convert("RGB")
    im = ImageEnhance.Contrast(im).enhance(1.10)
    im = ImageEnhance.Color(im).enhance(1.12)
    if warm:
        r, g, bl = im.split()
        im = Image.merge("RGB", (r.point(lambda v: min(255, int(v * 1.03 + 2))), g, bl.point(lambda v: int(v * 0.97))))
    if lines is not None and lines.exists():
        ln = Image.open(lines).convert("L").resize(im.size)
        ln = ln.point(lambda v: 255 - int((255 - v) * 0.35))  # 35 % of the line weight
        im = ImageChops.multiply(im, Image.merge("RGB", (ln, ln, ln)))
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, quality=90)


def shot(s, name: str, camera: dict, cut=None, level=None, lines=True, style="render", size=SIZE):
    WORK.mkdir(parents=True, exist_ok=True)
    args = {"camera": camera, "size": size, "purpose": PURPOSE}
    if cut is not None:
        args.update(cut=cut, level=level or "Ground")
    s.snapshot(WORK / f"{name}-raw.png", style=style, **args)
    if lines:
        s.snapshot(WORK / f"{name}-lines.png", style="lines", **args)
    print("snapshot", name, flush=True)


VIEWS = {  # name: (camera, cut, level)
    "aerial": (cam((112, -58), 68, (26, 42), 4, 38), None, None),
    "corner": (None, None, None),        # eye level on Piedras and Cuestas: set from the terrain in renders()
    "cuestas": (None, None, None),
    "garden": (cam((37, 12), 16.8 + 0.08 + 1.6, (12, 44), 18.2, 60), None, None),
    "pool-hall": (cam((86, -34), 56, (27, 41), -2, 40), 7.2, "Ground"),
    "sports-hall": (cam((84, -30), 52, (27, 38), 9, 40), 6.0, "Level 2"),
    "homes": (cam((80, 16), 34, (46, 34), 16.8, 42), 2.4, "Level 4"),
    "day-centre": (cam((30, 112), 22, (9, 90), 0, 45), 3.0, "Ground"),
    "cafe": (cam((40, -20), 20, (16, 6), 0, 42), 3.2, "Ground"),
}


CORNER_EYE = (58.5, -7.0)                 # the middle of the Piedras and Cuestas crossing


def renders(s):
    s.load_grid(b.SITE / "context")
    VIEWS["corner"] = ({"eye": s.eye(*F(*CORNER_EYE)), "target": F(36, 14) + [8.0], "fov": 58}, None, None)
    VIEWS["cuestas"] = ({"eye": s.eye(*F(b.east_u(80) + 7.5, 104)), "target": F(53, 36) + [7.0], "fov": 50}, None, None)
    only = [v for v in os.environ.get("VIEWS", "").split(",") if v]   # VIEWS=corner,garden: only those
    for name, (camera, cut, level) in VIEWS.items():
        if not only or name in only:
            shot(s, name, camera, cut, level)


COMPARE = {"main": "Facade B - ceramic fins", **{v: v for v in b.OPTIONS.values()}}


def options(s):
    """The same two views of each facade, and an IFC of each option."""
    s.load_grid(b.SITE / "context")
    views = {"corner": {"eye": s.eye(*F(*CORNER_EYE)), "target": F(36, 14) + [8.0], "fov": 58},
             "aerial": VIEWS["aerial"][0]}
    for key, label in (("A", b.OPTIONS["glass"]), ("C", b.OPTIONS["screen"])):
        with s.option(label):
            for view, camera in views.items():
                shot(s, f"facade-{key}-{view}", camera)
            ifc(s, OUT / "ifc" / f"club-neptuno-facade-{key}.ifc")
    for view, camera in views.items():
        shot(s, f"facade-B-{view}", camera)


FLOORS = [("Roof", "Roof", "The roof over the homes"),
          ("Level 4", "Level 4", "Fifteen homes, the public roof garden and its splash pool"),
          ("Level 3", "Level 3", "Studios, the library, the gallery over the sports hall"),
          ("Level 2", "Level 2", "The sports hall"),
          ("Level 1", "Level 1", "Gyms on Piedras, the gallery round the pool"),
          ("Ground", "Ground floor", "Café, lobby, changing rooms, the 50 m pool, the day centre")]
ELEV = dict(b.LEVELS)


def key_out(path: pathlib.Path, out: pathlib.Path, tol=7) -> None:
    """The snapshot's background (a sky gradient, one colour per row) made transparent, so floors can be
    stacked on the page. Each row's background is the colour at its left edge."""
    import numpy as np
    from PIL import Image

    a = np.asarray(Image.open(path).convert("RGBA")).copy()
    bg = a[:, :1, :3].astype(int)
    a[(np.abs(a[:, :, :3].astype(int) - bg) <= tol).all(axis=2), 3] = 0
    im = Image.fromarray(a)
    im.crop(im.getbbox()).save(out)


def building_elements(level: str) -> list:
    """The building's own elements on a level: within 4 m of the lot, no city, terrain, sea or cars."""
    import ifcopenshell.util.element as E
    import ifcopenshell.util.placement as P
    from kimbim import app_bridge as B
    from shapely.geometry import Point

    area = b.LOT_G.buffer(4.0)
    out = []
    for e in B._model.by_type("IfcProduct"):
        if not e.Representation or e.is_a("IfcGeographicElement") or e.is_a("IfcSpace") or e.is_a("IfcAnnotation"):
            continue
        if (e.Name or "").startswith(("Context ", "Sea")):
            continue
        st = E.get_container(e)
        if st is None or st.Name != level:
            continue
        m = P.get_local_placement(e.ObjectPlacement) if e.ObjectPlacement else None
        if m is None:
            continue
        x, y = m[0][3] / 1000.0, m[1][3] / 1000.0        # the model is in millimetres
        tag = next((r.RelatingType.Tag for r in e.IsTypedBy or () if r.RelatingType), None)
        if tag in b.VEHICLES:
            continue
        if area.contains(Point(*b.G(x, y))) or e.is_a("IfcWall") or e.is_a("IfcSlab"):
            out.append(e.GlobalId)
    return out


def diagrams(s):
    """Exploded floors: each level alone, the same orthographic camera, its own height as the target."""
    d = OUT / "diagrams"
    d.mkdir(parents=True, exist_ok=True)
    look = (1.0, -1.0, 0.82)
    for level, _, _ in FLOORS:
        z = ELEV[level]
        target = F(27, 46) + [z]
        eye = [target[0] + 200 * (look[0] * b.CA - look[1] * b.SA), target[1] + 200 * (look[0] * b.SA + look[1] * b.CA),
               z + 200 * look[2]]
        raw = WORK / f"floor-{level.replace(' ', '-').lower()}.png"
        s.snapshot(raw, camera={"eye": eye, "target": target, "fov": 0}, style="shaded", size=[2000, 1400],
                   elements=building_elements(level), isolate=True, cut=3.3 if level != "Roof" else 2.0, level=level,
                   purpose=PURPOSE)
        print("floor", level, flush=True)


def finish(_s=None):
    """Grade every raw snapshot into outputs/<release>/renders, cut out the floors into diagrams/."""
    for raw in sorted(WORK.glob("*-raw.png")):
        name = raw.name[:-len("-raw.png")]
        grade(raw, WORK / f"{name}-lines.png", OUT / "renders" / f"{name}.jpg")
        print("render", name, flush=True)
    (OUT / "diagrams").mkdir(parents=True, exist_ok=True)
    for raw in sorted(WORK.glob("floor-*.png")):
        key_out(raw, OUT / "diagrams" / raw.name)


SHEETS = ["A-100", "A-101", "A-102", "A-103", "A-201", "A-301", "A-401", "A-501"]
DRAWINGS = ["Ground Floor Plan", "Level 4 Floor Plan", "Section A-A", "Section B-B", "Cuestas elevation",
            "Piedras elevation", "Facade section"]


PAPER = {"A1": (841, 594), "A3": (420, 297)}


def exports(s):
    from booklet import svg_to_pdf

    sheets = {x["number"]: x for x in s.t("sheets.list")["sheets"]}
    fonts = list(b.IDENT["fonts"]["files"])
    for number in SHEETS:
        sheet = sheets[number]
        svg = WORK / f"sheet-{number}.svg"
        WORK.mkdir(parents=True, exist_ok=True)
        for attempt in range(3):  # the drawing worker can stop on a heavy drawing; a new one usually succeeds
            try:
                s.t("sheets.export", sheet=number, format="svg", out=str(svg))
                break
            except Exception as ex:  # noqa: BLE001
                if attempt == 2:
                    raise
                print("retry", number, str(ex)[:120], flush=True)
        svg_to_pdf(svg, OUT / "sheets" / f"NEP-{number} {sheet['title']}.pdf", *PAPER[sheet["paper"]], fonts)
        print("sheet", number, flush=True)
    for name in DRAWINGS:
        s.export_drawing(name, OUT / "drawings" / f"{name}.svg")
    ifc(s, OUT / "ifc" / "club-neptuno-facade-B.ifc")
    areas = {lv: s.t("areas.plan", level=lv) for lv, _ in b.PLANS}
    (OUT / "areas.json").write_text(json.dumps(areas, indent=1, ensure_ascii=False))


def booklet(_s=None):
    from booklet import Booklet

    r, dr, dg = OUT / "renders", OUT / "drawings", OUT / "diagrams"
    areas = json.loads((OUT / "areas.json").read_text())
    rooms = [x for lv in areas.values() for x in lv["rooms"]]
    total = lambda *names: sum(x["area"] for x in rooms if x["name"] in names)
    homes = [x for x in rooms if x["name"] == "Home"]
    gross = sum(lv["gross"] for k, lv in areas.items() if k != "Ground") + b.MAIN_G.area + b.ANNEX_G.area
    import map as M  # tools/geo/map.py  # noqa: E402
    style = json.loads((b.SITE / "map-style.json").read_text())
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "site-map.svg").write_text(M.render(b.site, style))

    bk = Booklet(b.IDENT, "Club Neptuno", "Ciudad Vieja, Montevideo")
    bk.cover("Open water", "Club Neptuno · Piedras and Juan Lindolfo Cuestas · Ciudad Vieja, Montevideo",
             r / "aerial.jpg")
    bk.facts("The pool on Piedras street", [
        ("Place", "Juan Lindolfo Cuestas and Piedras, Ciudad Vieja"),
        ("Lot", f"{b.LOT_G.area:,.0f} m², a full block front on three streets"),
        ("Built", "From 1945"),
        ("Floors", "Five, over the pool basin"),
        ("Floor area", f"{gross:,.0f} m²"),
        ("Pools", "50 × 21 m, eight lanes · learner pool 12 × 8 m"),
        ("Homes", f"{len(homes)}, from {min(h['area'] for h in homes):.0f} to {max(h['area'] for h in homes):.0f} m²"),
        ("Roof garden", "Public, with a splash pool and a view of the port"),
    ], WORK / "site-map.svg", text=[
        "Club Neptuno had the only 50 m pool in Montevideo. It has been closed since 2019, one block from the "
        "port and across Piedras street from the Hotel Nacional.",
        "The proposal opens it again as a public pool and sports club, with homes and a garden on the roof."])
    bk.timeline("Seventy years of swimming in Ciudad Vieja", [
        {"year": "1945", "text": "The club opens its block on Piedras: a 50 m pool, courts and gyms on five floors."},
        {"year": "1960s–2000s", "text": "Generations of swimmers from the Old Town learn in its water and race in its galas."},
        {"year": "2019", "text": "The club closes for its debts. The Intendencia takes the building. Windows break; "
                                 "people without a home sleep against its walls."},
        {"year": "Open water", "text": "The pool, the courts and the roof open to everyone, with homes above and a "
                                       "day centre with its own door.", "now": True, "image": r / "corner.jpg"},
    ])
    bk.chapter("01", "Open to the street", [
        "On Piedras and Cuestas the closed walls of the ground floor give way to glass. From the pavement you see "
        "the swimmers; from the water you see the street.",
        "A yellow canopy runs along Piedras and round the corner. Under it, long oak benches and drinking water, "
        "open to anyone, day and night.",
        "Above, white ceramic fins every 1.6 m shade the sports hall and the homes from the low sun and keep "
        "them private, while the 1945 walls behind them stay."],
        r / "corner.jpg", "The Piedras and Cuestas corner")
    bk.image(r / "cuestas.jpg", "Juan Lindolfo Cuestas: two floors of glass onto the pool hall, jacarandas and "
                                "benches on the pavement.")
    bk.chapter("02", "The pool returns", [
        "The 50 m pool is filled again: eight lanes for clubs, schools and anyone who wants to swim. Four rows of "
        "seats on the west side serve races and galas.",
        "A learner pool at the north end, for children and for water therapy. The changing rooms run along "
        "Monteverde, with showers onto the pool deck.",
        "Over the pool, a gallery with gyms on level 1, and the sports hall on levels 2 and 3."],
        r / "pool-hall.jpg", "The pool hall, cut open at level 1")
    bk.exploded("Five floors, one club", [
        "The public uses rise through the building: water at the bottom, sport in the middle, homes and the "
        "garden at the top.",
        "Two stair and lift cores, on the Piedras corner and at the north-east corner, serve every floor."],
        [(dg / f"floor-{lv.replace(' ', '-').lower()}.png", name, line) for lv, name, line in FLOORS],
        key=[("Water", "#3DB7C4"), ("Sports floor", "#D98C5F"), ("Gyms", "#5C6A7E"), ("Garden deck", "#BF946A"),
             ("Planting", "#7E9A5C")])
    bk.drawing("Ground floor", "Plan · 1:250", dr / "Ground Floor Plan.svg", [
        "Café on the Piedras corner, under the canopy",
        "Lobby and the main entrance on Piedras",
        "The 50 m pool, eight lanes, and seats for races",
        "Changing rooms along Monteverde",
        "Learner pool and first aid",
        "Day centre, with its own entrance from Monteverde"])
    bk.chapter("03", "A garden over the pool", [
        "The roof over the sports hall becomes a public garden: timber decks, planters with jacarandas, a "
        "splash pool for children and a yellow pergola with tables in its shade.",
        f"{len(homes)} homes line Cuestas and the north side, each with a balcony to the street and windows "
        "onto the garden. They keep the block alive after the pool closes."],
        r / "garden.jpg", "The roof garden, looking towards the port")
    bk.drawing("Level 4 and the roof garden", "Plan · 1:250", dr / "Level 4 Floor Plan.svg", [
        "Homes on Cuestas, with balconies to the street",
        "Homes on the north side, towards the port",
        "The splash pool",
        "The yellow pergola, tables and benches",
        "Planters with jacarandas along the parapet"])
    bk.drawing("Section A-A", "Long section through the pool · 1:200", dr / "Section A-A.svg", [
        "The pool basin, 2.2 m deep at its deepest",
        "The pool hall over two floors, with the gallery",
        "The sports hall over two floors",
        "The roof garden and the homes"])
    bk.compare("Three facades", "The same corner with each of the three facades studied. The fins were chosen.", [
        {"images": [r / "facade-A-corner.jpg", r / "facade-A-aerial.jpg"], "name": "Glass skin", "text": "Glass on every floor."},
        {"images": [r / "facade-B-corner.jpg", r / "facade-B-aerial.jpg"], "name": "Ceramic fins", "text": "Glass at street level, white fins "
                                                                             "above, a yellow canopy.", "pick": True},
        {"images": [r / "facade-C-corner.jpg", r / "facade-C-aerial.jpg"], "name": "Tile screen", "text": "A perforated tile screen over "
                                                                             "levels 1 to 3."}])
    bk.drawing("Cuestas elevation", "1:200", dr / "Cuestas elevation.svg", [
        "Glass over the ground floor and level 1, onto the pool hall",
        "White ceramic fins, 1.6 m apart, 0.9 m deep",
        "Balconies of the homes on level 4",
        "The yellow canopy on the Piedras corner"])
    bk.drawing("The facade, close up", "Section · 1:50", dr / "Facade section.svg", [
        "Ceramic fin, white glazed, fixed to the slab edges",
        "The 1945 brick wall, kept and rendered",
        "Window opened to 2.6 m, double glazed",
        "Yellow steel canopy, 4.2 m above the pavement",
        "Glass wall of the café, full height",
        "Oak bench against the glass"])
    bk.multiples("Inside the club", "Every floor is open to the public, except the homes.", [
        (r / "sports-hall.jpg", "Sports hall", "Basketball, futsal and volleyball, with a gallery for the public."),
        (r / "cafe.jpg", "Café and lobby", "On the Piedras corner, open to the street and to the pool."),
        (r / "homes.jpg", "Homes", "One and two bedrooms, a balcony each, onto Cuestas or the port."),
        (r / "day-centre.jpg", "Day centre", "Beds, showers and a table, with its own entrance on Monteverde.")])
    bk.figures("In numbers", [
        ("1,050", "m²", "of pool water, the 50 m pool"),
        (f"{total('Sports hall'):,.0f}", "m²", "sports hall"),
        (str(len(homes)), "", "homes"),
        (f"{b.Polygon([b.G(*p) for p in b.ring_world(b.MAIN_G, 0.4)]).difference(b.box(b.HOMES_EAST, -5, 60, 90)).difference(b.box(-5, b.HOMES_NORTH, 60, 90)).area:,.0f}", "m²", "public roof garden")],
        [(name, f"{total(name):,.0f} m²") for name in ("Pool hall", "Learner pool", "Changing rooms", "Café",
                                                       "Lobby", "Day centre", "First aid", "Sports hall",
                                                       "Studio", "Library", "Home")],
        r / "pool-hall.jpg")
    bk.closing("Club Neptuno", "Open water, in the heart of Ciudad Vieja.", r / "garden.jpg")
    pdf = bk.write(OUT / "Club Neptuno - Open water.pdf", WORK)
    print("booklet", pdf, flush=True)


MODEL_STEPS = {"renders": renders, "options": options, "diagrams": diagrams, "exports": exports}
FILE_STEPS = {"finish": finish, "booklet": booklet}

if __name__ == "__main__":
    steps = sys.argv[1:]
    if any(st in MODEL_STEPS for st in steps):
        from nbkit import Studio
        with Studio("club-neptuno", "Club Neptuno") as studio:
            for step in steps:
                MODEL_STEPS[step](studio)
    else:
        for step in steps:
            FILE_STEPS[step]()
