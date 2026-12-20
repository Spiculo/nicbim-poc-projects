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

RELEASE = os.environ.get("RELEASE", "concept-v3")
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
    """A photographic grade of the render: a gentle S-curve, a little more colour, warm highlights and cool
    shadows, a soft vignette and light sharpening. With `lines`, the line drawing is laid over it (multiply)."""
    import numpy as np
    from PIL import Image, ImageChops, ImageFilter

    a = np.asarray(Image.open(raw).convert("RGB")).astype(np.float32) / 255.0
    a = np.clip((a - 0.04) / 0.94, 0, 1)                                  # set the black and white points
    a = a + 0.10 * (a - a * a) * (2 * a - 1) * -1.0 + 0.12 * (a * a * (3 - 2 * a) - a)   # gentle S-curve
    lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    a = lum[..., None] + (a - lum[..., None]) * 1.16                     # saturation
    if warm:                                                             # split toning
        hi = np.clip((lum - 0.5) * 2, 0, 1)[..., None]
        lo = np.clip((0.5 - lum) * 2, 0, 1)[..., None]
        a = a + hi * np.array([0.030, 0.012, -0.020], np.float32) + lo * np.array([-0.015, 0.0, 0.025], np.float32)
    h, w = lum.shape
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    a = a * (1 - 0.16 * np.clip(r - 0.55, 0, 1) ** 1.6)[..., None]        # vignette
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    im = im.filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=2))
    if lines is not None and lines.exists():
        ln = Image.open(lines).convert("L").resize(im.size)
        ln = ln.point(lambda v: 255 - int((255 - v) * 0.35))
        im = ImageChops.multiply(im, Image.merge("RGB", (ln, ln, ln)))
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, quality=92)


def shot(s, name: str, camera: dict, cut=None, level=None, lines=False, style="render", size=SIZE, **extra):
    WORK.mkdir(parents=True, exist_ok=True)
    args = {"camera": camera, "size": size, "purpose": PURPOSE, **extra}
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
    "garden": (cam((36, 24), 16.8 + 0.08 + 1.6, (8, 56), 18.4, 62), None, None),
    "roof": (cam((-30, -30), 45, (25, 35), 16, 45), None, None),
    "pool-hall": (cam((86, -34), 56, (27, 41), -2, 40), 7.2, "Ground"),
    "sports-hall": (cam((84, -30), 52, (27, 38), 9, 40), 6.0, "Level 2"),
    "studios": (cam((86, 14), 38, (48, 40), 13.2, 40), 2.6, "Level 3"),
    "health-centre": (cam((86, 20), 30, (48, 44), 4.8, 40), 2.6, "Level 1"),
    "changing": (cam((30, 125), 44, (25, 72), 9.0, 42), 2.8, "Level 2"),
    "classrooms": (cam((30, 125), 40, (25, 76), 13.2, 42), 2.6, "Level 3"),
    "day-centre": (cam((30, 112), 22, (9, 90), 0, 45), 3.0, "Ground"),
    "cafe": (cam((44, -22), 20, (42, 6), 0, 44), 3.2, "Ground"),
    "balconies": (None, None, None),     # eye level on Cuestas: set from the terrain in renders()
}


CORNER_EYE = (58.5, -7.0)                 # the middle of the Piedras and Cuestas crossing


def renders(s):
    s.load_grid(b.SITE / "context")
    VIEWS["corner"] = ({"eye": s.eye(*F(*CORNER_EYE)), "target": F(36, 14) + [8.0], "fov": 58}, None, None)
    VIEWS["cuestas"] = ({"eye": s.eye(*F(b.east_u(80) + 7.5, 104)), "target": F(53, 36) + [7.0], "fov": 50}, None, None)
    VIEWS["balconies"] = ({"eye": s.eye(*F(b.east_u(30) + 7.0, 22)), "target": F(b.east_u(42), 44) + [9.0], "fov": 52},
                          None, None)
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


FLOORS = [("Roof", "Roof", "Plant for the pool hall, roofs over the shops"),
          ("Level 4", "Level 4", "The public garden: shops, café, bar, splash pool"),
          ("Level 3", "Level 3", "Studios, classrooms, the club room, the gallery over the court"),
          ("Level 2", "Level 2", "The sports hall and its changing rooms, a fitness gym"),
          ("Level 1", "Level 1", "Health centre, library, classroom, gyms, the gallery round the pool"),
          ("Ground", "Ground floor", "Café, club and roof entrances, the 50 m pool, the day centre")]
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
    # structure and services, in colour over a white building
    from kimbim import app_bridge as B

    def guids(*classes):
        out = []
        for c in classes:
            try:
                out += [e.GlobalId for e in B._model.by_type(c) if not (e.Name or "").startswith("Curtain wall")]
            except RuntimeError:
                pass
        return out
    camera = cam((112, -58), 68, (26, 42), 6, 38)
    pools = [e.GlobalId for e in B._model.by_type("IfcSlab")
             if any((r.RelatingType.Name or "") in ("Water 100", "Pool floor 200") for r in e.IsTypedBy or ())]
    shot(s, "structure", camera, style="shaded", lines=True, isolate=True,
         elements=guids("IfcBeam", "IfcColumn", "IfcMember", "IfcFooting", "IfcElementAssembly") + pools)
    shot(s, "services", camera, style="shaded", lines=True, isolate=True,
         elements=guids("IfcPipeSegment", "IfcDuctSegment", "IfcCableCarrierSegment", "IfcPump",
                        "IfcUnitaryEquipment", "IfcSanitaryTerminal", "IfcAirTerminal",
                        "IfcElectricDistributionBoard", "IfcPipeFitting", "IfcDuctFitting",
                        "IfcElectricAppliance") + pools)


def finish(_s=None):
    """Grade every raw snapshot into outputs/<release>/renders, cut out the floors into diagrams/."""
    for raw in sorted(WORK.glob("*-raw.png")):
        name = raw.name[:-len("-raw.png")]
        grade(raw, WORK / f"{name}-lines.png", OUT / "renders" / f"{name}.jpg")
        print("render", name, flush=True)
    (OUT / "diagrams").mkdir(parents=True, exist_ok=True)
    for raw in sorted(WORK.glob("floor-*.png")):
        key_out(raw, OUT / "diagrams" / raw.name)


SHEETS = ["A-100", "A-101", "A-102", "A-103", "A-201", "A-301", "A-401", "A-501", "A-502", "A-601"]
DRAWINGS = ["Ground Floor Plan", "Level 1 Floor Plan", "Level 2 Floor Plan", "Level 3 Floor Plan", "Level 4 Floor Plan", "Section A-A",
            "Section B-B", "Cuestas elevation", "Piedras elevation", "Facade section", "Balcony section",
            "Basin Floor Plan"]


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
    import revision as rv

    r, dr, dg = OUT / "renders", OUT / "drawings", OUT / "diagrams"
    areas = json.loads((OUT / "areas.json").read_text())
    rooms = [x for lv in areas.values() for x in lv["rooms"]]
    total = lambda *names: sum(x["area"] for x in rooms if x["name"] in names)
    changing = [x for x in rooms if x["name"] == "Team changing room"]
    studios = [x for x in rooms if x["name"].endswith("studio") or x["name"] == "Studio"]
    shops = [x for x in rooms if x["name"] == "Shop"]
    garden = total("Roof garden", "Bar terrace")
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
        ("Pools", "50 × 21 m, eight lanes · learner pool 12 × 8 m · a splash pool on the roof"),
        ("Sport", f"Sports hall {total('Sports hall'):,.0f} m², gyms, studios, a library"),
        ("Health and learning", "A sports health centre, a library, classrooms and the club office"),
        ("Studios", f"{len(studios)} studios for spin, dance, yoga and classes"),
        ("Roof", f"A public garden of {garden:,.0f} m² with {len(shops)} shops, a café and a bar"),
        ("Day centre", "With its own door on Monteverde"),
    ], WORK / "site-map.svg", text=[
        "Club Neptuno had the only 50 m pool in Montevideo. It has been closed since 2019, one block from the "
        "port and across Piedras street from the Hotel Nacional.",
        "The proposal opens it again as a public pool and sports club, with a health centre, studios and "
        "classrooms in the middle floors and a public garden with shops on the roof."])
    bk.timeline("Seventy years of swimming in Ciudad Vieja", [
        {"year": "1945", "text": "The club opens its block on Piedras: a 50 m pool, courts and gyms on five floors."},
        {"year": "1960s–2000s", "text": "Generations of swimmers from the Old Town learn in its water and race in its galas."},
        {"year": "2019", "text": "The club closes for its debts. The Intendencia takes the building. Windows break; "
                                 "people without a home sleep against its walls."},
        {"year": "Open water", "text": "The pool, the courts and the roof open to everyone, with a health centre, "
                                       "studios and a day centre with its own door.", "now": True, "image": r / "corner.jpg"},
    ])
    bk.chapter("01", "Open to the street", [
        "On Piedras and Cuestas the closed walls of the ground floor give way to glass. From the pavement you see "
        "the swimmers; from the water you see the street.",
        "Each one has its own door. The club's lobby is on the Monteverde corner. In the middle of Piedras a public "
        "stair and two lifts go straight up to the roof garden. The café takes the corner with Cuestas. The "
        "residents come in from Cuestas, up a ramp from the pavement.",
        "A yellow canopy runs along Piedras and round the corner, with long oak benches under it."],
        r / "corner.jpg", "The Piedras and Cuestas corner")
    bk.image(r / "cuestas.jpg", "Juan Lindolfo Cuestas: glass onto the pool hall, studios with terraces above, "
                                "jacarandas and benches on the pavement.")
    bk.chapter("02", "The pool returns", [
        "The 50 m pool is filled again: eight lanes for clubs, schools and anyone who wants to swim. Four rows of "
        "seats on the west side serve races and galas. A learner pool and first aid at the north end.",
        "The galleries round the pool and the sports hall stay open, so the whole club sees the water. Their "
        "edges have glass 1.8 m high, with nothing to climb: the water is for swimming, not for jumping from "
        "the floors above.",
        "Over the pool, gyms on level 1 and the sports hall on levels 2 and 3."],
        r / "pool-hall.jpg", "The pool hall, cut open at level 1")
    bk.exploded("Five floors, one club", [
        "Water at the bottom, sport and health in the middle, and a public garden at the top.",
        "Four cores keep the routes apart: the club's on the Monteverde corner, the public stair to the roof on "
        "Piedras, the health centre's on the Cuestas corner, and a service lift from the plant room to the roof."],
        [(dg / f"floor-{lv.replace(' ', '-').lower()}.png", name, line) for lv, name, line in FLOORS],
        key=[("Water", "#3DB7C4"), ("Sports floor", "#D98C5F"), ("Rooms", "#F2E3C6"), ("Garden deck", "#BF946A"),
             ("Planting", "#7E9A5C")])
    bk.drawing("Ground floor", "Plan · 1:250", dr / "Ground Floor Plan.svg", [
        "Club lobby, with the club's stair and lift",
        "Roof entrance: a public stair and two lifts, Piedras to the roof",
        "Café on the corner, under the canopy",
        "The 50 m pool, eight lanes, and seats for races",
        "Changing rooms along Monteverde; service and bins at their end",
        "First aid by the learner pool",
        "Residents' entrance on Cuestas, with its own stair and lift",
        "Day centre, with its own entrance from Monteverde"])
    bk.chapter("03", "A garden for everyone", [
        f"The roof is a public garden of {garden:,.0f} m², reached straight from Piedras. Round it: six shops and a "
        "café on Cuestas, two more shops, public toilets and a store on the north side, and a bar on Piedras "
        "with a terrace over the street.",
        "The heavy things stand where the old structure is strongest. The splash pool sits on the Piedras side "
        "on nine new columns, and the trees grow in deep planters along Monteverde and the north side. The "
        "middle, over the sports hall, is a lawn under a light yellow pergola.",
        "At night a folding steel grille closes the garden and a cover rolls over the splash pool. The public "
        "stair, its lobby and the bar stay open late."],
        r / "garden.jpg", "The roof garden, looking towards the port")
    bk.image(r / "roof.jpg", "The roof from the Monteverde corner: planters, lawn and pergola; shops on Cuestas; "
                             "the bar, the public stair and the splash pool on Piedras.")
    bk.drawing("Level 4, the public roof", "Plan · 1:250", dr / "Level 4 Floor Plan.svg", [
        "Six shops and the café along Cuestas",
        "Two shops, public toilets and the store on the north side",
        "Plant for the pool hall in the north-east corner",
        "The bar, next to the public stair",
        "The splash pool, its cover rolled up at one end",
        "The night grille: the garden closes, the bar and its terrace stay open",
        "Planters with jacarandas and ceibos on the edges; lawn and pergola in the middle"])
    bk.chapter("04", "Sport, health and learning", [
        "The edges of the middle floors hold everything a club needs besides water and courts, in places "
        "where its noise is welcome.",
        "Level 1, round the pool: a sports health centre on Cuestas, with its own door on the street, three "
        "consulting rooms and a physiotherapy room; the library, a swim-school classroom and the club office "
        "on the quiet north side.",
        "Level 2, at court level: four team changing rooms with lockers and showers, the referees' room, public "
        "lockers and showers, first aid and the equipment store, on a corridor round the court. Level 3: spin, "
        "dance and yoga studios over Cuestas, community classrooms and a club room to the north."],
        r / "studios.jpg", "Studios on level 3 over Cuestas, cut open")
    bk.drawing("Level 2, the court and its changing rooms", "Plan · 1:250", dr / "Level 2 Floor Plan.svg", [
        "The sports hall: futsal, basketball, volleyball training",
        "Four team changing rooms: lockers, four showers, a WC each",
        "Referees' room",
        "Public lockers and showers, toilets",
        "Sports first aid and the equipment store",
        "The corridor round the court, with doors onto it",
        "A fitness gym on Piedras"])
    bk.drawing("Level 1, health and learning round the pool", "Plan · 1:250", dr / "Level 1 Floor Plan.svg", [
        "Health centre reception, from the Cuestas entrance",
        "Three consulting rooms",
        "Physiotherapy",
        "Library and study room",
        "Swim-school classroom and club office",
        "Towel laundry",
        "Gyms on Piedras and the club gallery, behind 1.8 m glass"])
    bk.image(r / "balconies.jpg", "The terraces on Cuestas, framed by deep fins.")
    bk.drawing("A terrace, close up", "Section · 1:50", dr / "Balcony section.svg", [
        "Terrace slab, 1.5 m deep, with a glass and steel railing 1.1 m high",
        "French window, 2.6 m wide, in the 1945 wall",
        "Deep fin at each side of the balcony",
        "The gallery inside the sports hall",
        "Full-height glass between the gallery and the hall"])
    bk.drawing("Section A-A", "Long section through the pool · 1:200", dr / "Section A-A.svg", [
        "The pool basin, 2.2 m deep at its deepest",
        "The pool hall over two floors, with the gallery",
        "The sports hall over two floors",
        "The public garden on the roof"])
    bk.compare("Three facades", "The same corner with each of the three facades studied. The fins were chosen.", [
        {"images": [r / "facade-A-corner.jpg", r / "facade-A-aerial.jpg"], "name": "Glass skin",
         "text": "Glass on every floor."},
        {"images": [r / "facade-B-corner.jpg", r / "facade-B-aerial.jpg"], "name": "Ceramic fins",
         "text": "Glass at street level, white fins above, a yellow canopy.", "pick": True},
        {"images": [r / "facade-C-corner.jpg", r / "facade-C-aerial.jpg"], "name": "Tile screen",
         "text": "A perforated tile screen over levels 1 to 3."}])
    bk.drawing("Cuestas elevation", "1:200", dr / "Cuestas elevation.svg", [
        "Glass over the ground floor, onto the pool hall",
        "White ceramic fins, 1.6 m apart: 0.9 m deep on Cuestas, 1.2 m on Monteverde, 0.6 m on Piedras",
        "Terraces of the studios and classrooms on levels 1 and 3, between deep fins",
        "The yellow canopy on the Piedras corner"])
    loads = {k: sum(v.values()) for k, v in rv.LOADS.items()}
    bk.figures("How it stands", [
        ("31", "m", "span over the pool, halved by eight steel trusses 2.4 m deep"),
        ("36", "m", "span over the sports hall, carried by six trusses 1.8 m deep"),
        ("9", "", "new columns on their own footings under the splash pool"),
        (f"{loads['splash pool']:.1f}", "kN/m²", "the splash pool, the heaviest load on the roof")],
        [(name.capitalize(), f"{v:.1f} kN/m²") for name, v in loads.items()],
        r / "structure.jpg", text=[
            "The 1945 frame and walls stay. New steel trusses go between the old beams, so the new loads never "
            "rely on the old structure alone. Heavy loads stand on the perimeter and on new columns, light ones "
            "over the long spans."])
    bk.figures("What runs inside", [
        ("2", "", "air handling units on the roof dry and heat the pool hall"),
        ("4", "", "risers for water, drainage and power next to the cores"),
        ("90", "m³", "balance tank in the plant room under the changing rooms"),
        ("26", "", "showers for the court, the studios and the public lockers")],
        [("Pool water", "Filters, pumps, heat pumps; ring main round the pool; up to the splash pool"),
         ("Air", "Supply along Cuestas, return along Monteverde, under level 2"),
         ("Water and drainage", "Cold and hot water up, waste down, in four risers by the changing rooms"),
         ("Power", "Main boards in the electrical room, a cable riser by the public stair")],
        r / "services.jpg", text=[
            "The plant sits where it is easy to reach and to replace: the pool plant and the electrical room "
            "below the changing rooms, with the service lift; the air plant on the roof over the shops."])
    bk.multiples("Inside the club", "Every floor is open to the public.", [
        (r / "sports-hall.jpg", "Sports hall", "Futsal, basketball and volleyball training, with a gallery."),
        (r / "cafe.jpg", "Café", "On the corner, open to the street and to the pool."),
        (r / "changing.jpg", "Team changing rooms", "Lockers, showers and benches at court level."),
        (r / "day-centre.jpg", "Day centre", "Beds, showers and a table, with its own entrance on Monteverde.")])
    bk.figures("In numbers", [
        ("1,050", "m²", "of pool water, the 50 m pool"),
        (str(len(changing)), "", "team changing rooms at court level"),
        (str(len(shops) + 2), "", "shops, café and bar on the roof"),
        (f"{garden:,.0f}", "m²", "public roof garden")],
        [(name, f"{total(name):,.0f} m²") for name in ("Pool hall", "Learner pool", "Changing rooms", "Café",
                                                       "Club lobby", "Day centre", "Sports hall", "Studio",
                                                       "Library and study room", "Physiotherapy",
                                                       "Team changing room", "Shop", "Bar")],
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
