"""Torre Aguada, "Vertical neighbourhood": renders, diagrams, option views, sheet PDFs, drawings, IFC and the booklet.

    tools/nbkit/run projects/torre-aguada/scripts/outputs.py renders options diagrams exports
    pixi run python -I projects/torre-aguada/scripts/outputs.py finish booklet

The first line runs in the NicBim environment: it takes the snapshots (raw images in outputs/<release>/_work/)
and exports drawings, IFC and the sheets (as SVG from NicBim, printed to PDF by the browser: root finding F24).
The second runs in the tools environment (Pillow, the map): it grades the renders, cuts out the exploded floors
and prints the booklet. Nothing here changes the model. RELEASE sets the release folder (default concept-v1).
"""
import json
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
SIZE = [1240, 877] if os.environ.get("DRAFT") else [2480, 1754]   # A3 landscape at 150 dpi (DRAFT: half)
PURPOSE = "Ceibo presentation"
F = b.F
E = b.ELEV


def ifc(s, out: pathlib.Path) -> None:
    """The model as IFC, stored as .ifczip (the standard zipped IFC): a tenth of the size."""
    import zipfile

    s.export_ifc(out)
    with zipfile.ZipFile(out.with_suffix(".ifczip"), "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.write(out, out.name)
    out.unlink()


def cam(eye_uv, eye_z, target_uv, target_z, fov=50):
    return {"eye": F(*eye_uv) + [eye_z], "target": F(*target_uv) + [target_z], "fov": fov}


def grade(raw: pathlib.Path, out: pathlib.Path, warm=True) -> None:
    """A photographic grade of the render: a gentle S-curve, a little more colour, warm highlights and cool
    shadows, a soft vignette and light sharpening."""
    import numpy as np
    from PIL import Image, ImageFilter

    a = np.asarray(Image.open(raw).convert("RGB")).astype(np.float32) / 255.0
    a = np.clip((a - 0.03) / 0.95, 0, 1)
    a = np.clip(a * 1.07 + 0.025, 0, 1)                                   # lift the shade a little
    a = a + 0.12 * (a * a * (3 - 2 * a) - a)                              # gentle S-curve
    lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    a = lum[..., None] + (a - lum[..., None]) * 1.12                     # saturation
    if warm:                                                             # split toning: soft, warm light
        hi = np.clip((lum - 0.5) * 2, 0, 1)[..., None]
        lo = np.clip((0.5 - lum) * 2, 0, 1)[..., None]
        a = a + hi * np.array([0.035, 0.016, -0.016], np.float32) + lo * np.array([-0.008, 0.0, 0.018], np.float32)
    h, w = lum.shape
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    a = a * (1 - 0.14 * np.clip(r - 0.55, 0, 1) ** 1.6)[..., None]        # vignette
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    im = im.filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=2))
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, quality=92)


def shot(s, name: str, camera: dict, cut=None, level=None, style="render", size=SIZE, **extra):
    WORK.mkdir(parents=True, exist_ok=True)
    args = {"camera": camera, "size": size, "purpose": PURPOSE, **extra}
    if cut is not None:
        args.update(cut=cut, level=level or "Ground")
    s.snapshot(WORK / f"{name}-raw.png", style=style, **args)
    print("snapshot", name, flush=True)


VIEWS = {  # name: (camera, cut, level); street cameras are set from the terrain in renders()
    "aerial": (cam((-430, 230), 150, (-60, 70), 95, 38), None, None),
    "far": (cam((-520, -420), 60, (-60, 60), 100, 34), None, None),
    "plaza": (None, None, None),
    "up": (None, None, None),
    "schoolyard": (None, None, None),
    "passage": (cam((-60.0, 2.0), 1.6, (-60.0, 60.0), 6.0, 66), None, None),
    "roofs": (cam((-95.0, 30.0), E["Level 3"] + 7.0, (-40.0, 50.0), E["Level 3"], 66), None, None),
    "garden": (cam((-78.0, 62.0), E["Sky garden 3"] + 1.6, (-45.0, 75.0), E["Sky garden 3"] + 2.0, 72), None, None),
    "balcony": (cam((-74.0, 83.6), E[b.SHOW] + 1.6, (-200.0, 400.0), E[b.SHOW] - 45.0, 70), None, None),
    "home": (cam((-74.0, 74.4), E[b.SHOW] + 1.5, (-74.0, 84.0), E[b.SHOW] + 1.0, 76), None, None),
    "view": (cam((-64.0, 82.0), E["Viewpoint"] + 1.7, (-200.0, 420.0), E["Viewpoint"] - 90.0, 72), None, None),
    "cutaway": (cam((-150, 0), E[b.SHOW] + 45, (-60, 72), E[b.SHOW], 40), 2.2, b.SHOW),
}


def renders(s):
    s.load_grid(b.SITE / "context")
    VIEWS["plaza"] = ({"eye": s.eye(*F(-80, -40)), "target": F(-60, 40) + [20.0], "fov": 66}, None, None)
    VIEWS["up"] = ({"eye": s.eye(*F(-130, 20)), "target": F(-60, 72) + [90.0], "fov": 70}, None, None)
    VIEWS["schoolyard"] = ({"eye": s.eye(*F(-14, 12)), "target": F(-40, 80) + [10.0], "fov": 66}, None, None)
    only = [v for v in os.environ.get("VIEWS", "").split(",") if v]   # VIEWS=aerial,passage: only those
    for name, (camera, cut, level) in VIEWS.items():
        if not only or name in only:
            shot(s, name, camera, cut, level)


def options(s):
    """The same two views of each design, and an IFC of the option."""
    s.load_grid(b.SITE / "context")
    views = {"far": VIEWS["far"][0],
             "plaza": {"eye": s.eye(*F(-80, -40)), "target": F(-60, 40) + [20.0], "fov": 66}}
    with s.option(b.OPTIONS["two"]):
        for view, camera in views.items():
            shot(s, f"option-B-{view}", camera)
        ifc(s, OUT / "ifc" / "torre-aguada-option-B.ifc")
    for view, camera in views.items():
        shot(s, f"option-A-{view}", camera)


FLOORS = [("Viewpoint", "The viewpoint", "Free and open to everyone, 192 m above the yard"),
          ("Sky garden 3", "A sky garden", "Trees, a kitchen, tables and a place to play, every eight floors"),
          (b.SHOW, "A floor of homes", "Eight homes round two cores, each with a deep balcony"),
          ("Level 3", "The podium roof", "The cooperatives' garden and the school's playground"),
          ("Ground", "The ground floor", "The passage, the shops, the health centre, the school and childcare")]


def key_out(path: pathlib.Path, out: pathlib.Path, tol=7) -> None:
    """The snapshot's background (one colour per row) made transparent, so floors can be stacked on the page."""
    import numpy as np
    from PIL import Image

    a = np.asarray(Image.open(path).convert("RGBA")).copy()
    bg = a[:, :1, :3].astype(int)
    a[(np.abs(a[:, :, :3].astype(int) - bg) <= tol).all(axis=2), 3] = 0
    im = Image.fromarray(a)
    im.crop(im.getbbox()).save(out)


def building_elements(level: str) -> list:
    """The project's own elements on a level: inside the lot, no city, terrain, people or cars."""
    import ifcopenshell.util.element as EL
    import ifcopenshell.util.placement as P
    from kimbim import app_bridge as B
    from shapely.geometry import Point, Polygon

    area = Polygon(b.world(b.rect(-118.0, -6.0, -3.0, 110.0)))
    out = []
    for e in B._model.by_type("IfcProduct"):
        if not e.Representation or e.is_a("IfcGeographicElement") or e.is_a("IfcSpace") or e.is_a("IfcAnnotation"):
            continue
        if (e.Name or "").startswith(("Context ", "Sea")) or (e.Name or "") in ("Plaza", "Passage"):
            continue
        st = EL.get_container(e)
        if st is None or st.Name != level:
            continue
        m = P.get_local_placement(e.ObjectPlacement) if e.ObjectPlacement else None
        if m is None:
            continue
        x, y = m[0][3] / 1000.0, m[1][3] / 1000.0        # the model is in millimetres
        tag = next((r.RelatingType.Tag for r in e.IsTypedBy or () if r.RelatingType), None)
        if tag in b.VEHICLES:
            continue
        if area.contains(Point(x, y)) or e.is_a("IfcWall") or e.is_a("IfcSlab") or e.is_a("IfcCurtainWall"):
            out.append(e.GlobalId)
    return out


def diagrams(s):
    """Exploded floors: each level alone, the same orthographic camera, its own height as the target."""
    look = (-1.0, -1.0, 0.95)
    for level, _, _ in FLOORS:
        z = E[level]
        target = F(-60.0, 52.0) + [z]
        eye = [target[0] + 400 * (look[0] * b.CA - look[1] * b.SA), target[1] + 400 * (look[0] * b.SA + look[1] * b.CA),
               z + 400 * look[2]]
        raw = WORK / f"floor-{level.replace(' ', '-').lower()}.png"
        WORK.mkdir(parents=True, exist_ok=True)
        s.snapshot(raw, camera={"eye": eye, "target": target, "fov": 0}, style="shaded", size=[2200, 1500],
                   elements=building_elements(level), isolate=True,
                   **({"cut": 2.4, "level": level} if level not in ("Level 3",) else {}), purpose=PURPOSE)
        print("floor", level, flush=True)


def finish(_s=None):
    """Grade every raw snapshot into outputs/<release>/renders, cut out the floors into diagrams/."""
    for raw in sorted(WORK.glob("*-raw.png")):
        name = raw.name[:-len("-raw.png")]
        grade(raw, OUT / "renders" / f"{name}.jpg")
        print("render", name, flush=True)
    (OUT / "diagrams").mkdir(parents=True, exist_ok=True)
    for raw in sorted(WORK.glob("floor-*.png")):
        key_out(raw, OUT / "diagrams" / raw.name)


SHEETS = ["A-100", "A-101", "A-102", "A-103", "A-104", "A-105", "A-201", "A-301", "A-302", "A-501", "A-601"]
DRAWINGS = [f"{lv} Floor Plan" for lv in b.PLANS] + list(b.SECTIONS) + list(b.ELEVATIONS) + list(b.DETAILS)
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
        svg_to_pdf(svg, OUT / "sheets" / f"TAG-{number} {sheet['title'].replace(':', ' -')}.pdf",
                   *PAPER[sheet["paper"]], fonts)
        print("sheet", number, flush=True)
    for name in DRAWINGS:
        s.export_drawing(name, OUT / "drawings" / f"{name}.svg")
    ifc(s, OUT / "ifc" / "torre-aguada.ifc")
    areas = {lv: s.t("areas.plan", level=lv) for lv, _ in b.LEVELS if lv != "Roof"}
    (OUT / "areas.json").write_text(json.dumps(areas, indent=1, ensure_ascii=False))


def booklet(_s=None):
    from booklet import Booklet
    import map as M  # tools/geo/map.py

    r, dr, dg = OUT / "renders", OUT / "drawings", OUT / "diagrams"
    areas = json.loads((OUT / "areas.json").read_text())
    rooms = [dict(x, level=lv) for lv, a in areas.items() for x in a["rooms"]]
    homes = [x for x in rooms if x["name"].endswith("home")]
    count = lambda name: len([x for x in rooms if x["name"] == name])
    total = lambda *names: sum(x["area"] for x in rooms if x["name"] in names)
    style = json.loads((b.SITE / "map-style.json").read_text())
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "site-map.svg").write_text(M.render(b.site, style))
    coop, social, market = count("Cooperative home"), count("Social rent home"), count("Market home")
    height = round(b.ELEV["Roof"] + 3.0)

    bk = Booklet(b.IDENT, "Torre Aguada", "La Aguada, Montevideo")
    bk.cover("Vertical neighbourhood", "Torre Aguada · the former rail yard between Rambla Sud América and Paraguay · "
                                       "La Aguada, Montevideo", r / "aerial.jpg")
    bk.facts("A neighbourhood stacked in the air", [
        ("Place", "The former rail yard north of the Estación Central, between Nueva York and Asunción"),
        ("Lot", "About 103 × 88 m of State rail land; the lot is a study, its status must be checked"),
        ("Tower", f"{height} m, 46 floors of homes, five sky gardens and a viewpoint"),
        ("Homes", f"{len(homes)}: {coop} in cooperatives, {social} for social rent, {market} on the market"),
        ("Base", "A covered passage, a school and childcare, a health centre, shops and a café"),
        ("Viewpoint", f"Free and open to everyone, {b.ELEV['Viewpoint']:.0f} m above the yard"),
    ], WORK / "site-map.svg", text=[
        "North of the Estación Central the old rail yard runs towards the bay and the Antel tower: about four "
        "hectares of empty land, ten minutes on foot from the Ciudad Vieja and the port.",
        "The proposal stacks a neighbourhood on one corner of it: homes of every kind round shared gardens in the "
        "air, and a base that gives the street a school, a health centre and shops."])
    bk.timeline("From rail yard to neighbourhood", [
        {"year": "1897", "text": "The Estación Central opens. Its yard fills the land between the Rambla and "
                                 "Paraguay up to the port."},
        {"year": "2002", "text": "The Torre de las Telecomunicaciones, by Carlos Ott, rises at the north end of "
                                 "the yard: at about 158 m, the tallest building in Uruguay."},
        {"year": "2003", "text": "The trains leave the old station for a new terminal further north. The yard "
                                 "falls quiet."},
        {"year": "2026", "text": "The State takes back the station and its plots. Proposals for the area ask for "
                                 "housing and public uses."},
        {"year": "Vertical neighbourhood", "text": f"{len(homes)} homes, a school, a health centre and a free "
                                                    "viewpoint on the old yard.", "now": True,
         "image": r / "up.jpg"},
    ])
    bk.chapter("01", "A gate on the rail land", [
        "The station's plaza runs on north as a covered passage between two low bars. The tower stands over the "
        "passage like a gate, on two concrete cores, so the street goes on under it to Asunción and the Antel "
        "tower.",
        "Nueva York and Asunción are carried across the yard to the Rambla. A park with trees and a sports court "
        "lines the Rambla; the schoolyard and the childcare garden face Paraguay."],
        r / "plaza.jpg", "From the station plaza: the passage and the tower over it")
    bk.drawing("Ground floor", "Plan · 1:200", dr / "Ground Floor Plan.svg", [
        "The covered passage", "The tower's two lobbies", "Shops and the café on the passage",
        "The health centre", "Childcare and its garden", "The school's entrance and dining hall",
        "The bike store"])
    bk.chapter("02", "Everyday life at the door", [
        "The base holds what a neighbourhood needs every day: a school on two floors with its playground on the "
        "roof, childcare on the ground floor, a health centre, shops and a café. The cooperatives meet in their "
        "own hall over the health centre.",
        "The passage is covered by glass between red steel frames: a street for markets, games and shade."],
        r / "passage.jpg", "The covered passage between the school and the health centre")
    bk.image(r / "roofs.jpg", "The podium roofs: the cooperatives' garden and the school's playground.")
    bk.chapter("03", "Homes of every kind", [
        f"The tower holds {len(homes)} homes on 46 floors, eight to a floor: three-bedroom homes of about 106 m² "
        "and two-bedroom homes of about 70 m². Every home has a deep balcony between concrete fins, with "
        "planters on its rail, facing the north sun or the south light.",
        f"Cooperatives, Uruguay's own way of building homes together, take the lowest sixteen floors ({coop} "
        f"homes). Social rent takes the next sixteen ({social} homes) and market homes the top fourteen "
        f"({market} homes). Everyone shares the same gardens, lifts and viewpoint."],
        r / "home.jpg", f"A three-bedroom home on {b.SHOW.lower()}")
    bk.drawing("A floor of homes", "Plan · 1:100", dr / f"{b.SHOW} Floor Plan.svg", [
        "Three-bedroom homes at the ends", "Two-bedroom homes in the middle", "The corridor",
        "The west core: a stair and three lifts", "The east core", "Balconies between concrete fins"])
    bk.image(r / "balcony.jpg", "From a balcony on level 30: the yard, the Rambla and the bay.")
    bk.exploded("One building, five layers", [
        "The ground floor belongs to the street. The podium roof is a garden and a playground.",
        "Above, the homes come in groups of eight floors, each group with its own sky garden. At the top, "
        "the viewpoint is free."],
        [(dg / f"floor-{lv.replace(' ', '-').lower()}.png", name, line) for lv, name, line in FLOORS])
    bk.chapter("04", "A garden every eight floors", [
        "After every eight floors of homes comes a sky garden: a double-height floor open to the air, behind "
        "glass screens that break the wind. It has trees and planting, a kitchen and tables in a glass garden "
        "room, benches and a place for children to play.",
        "Each garden is the square of about 64 homes: the place to meet the neighbours without going down to "
        "the street."],
        r / "garden.jpg", "The third sky garden, 109 m above the yard")
    bk.drawing("A sky garden", "Plan · 1:100", dr / "Sky garden 3 Floor Plan.svg", [
        "The glass garden room and its kitchen", "Planting and trees", "The lawn", "The place to play",
        "Glass wind screens", "The two cores"])
    bk.drawing("Section A-A", "Section along the passage · 1:500", dr / "Section A-A.svg", [
        "The station plaza", "The covered passage", "The tower over the passage", "The sky gardens",
        "The viewpoint", "Asunción"])
    bk.chapter("05", "The city from the top", [
        f"The top floor is a viewpoint, free and open to anyone, {b.ELEV['Viewpoint']:.0f} m above the yard. A "
        "lift from the passage goes straight up to it.",
        "From there the whole bay is in view: the port, the Cerro, the Ciudad Vieja and the coast to the east. "
        "A red steel crown marks the top of the tower by day and by night."],
        r / "view.jpg", "The viewpoint at the top of the tower")
    bk.image(r / "cutaway.jpg", f"The tower cut open at {b.SHOW.lower()}: eight homes round two cores.")
    bk.compare("One tower or two", "The same two views of each design. One tower was chosen.", [
        {"images": [r / "option-A-far.jpg", r / "option-A-plaza.jpg"], "name": "One tower of 200 m",
         "text": "A small footprint, more sun on the plaza and the yard, the viewpoint at the top.", "pick": True},
        {"images": [r / "option-B-far.jpg", r / "option-B-plaza.jpg"], "name": "Two towers of about 105 m",
         "text": f"{b.two_homes()} homes in two towers one behind the other: more shade on the base and the "
                 "plaza, no high viewpoint."}])
    bk.multiples("Around the tower", "The base, the yards and the tower from the street.", [
        (r / "schoolyard.jpg", "The schoolyard", "On Paraguay, with the childcare garden beside it."),
        (r / "up.jpg", "From the Rambla", "The west face, its fins and the sky gardens."),
        (r / "far.jpg", "From the south", "The tower over the rail land, the bay beyond."),
        (r / "roofs.jpg", "The podium roofs", "A garden for the cooperatives, a playground for the school.")])
    bk.figures("In numbers", [
        (str(len(homes)), "", "homes, from cooperatives to the market"),
        ("5", "", "sky gardens, one for every eight floors"),
        (f"{height}", "m", "to the top of the crown"),
        (f"{sum(x['area'] for x in homes):,.0f}", "m²", "of homes")],
        [(name, f"{total(name):,.0f} m²") for name in ("Cooperative home", "Social rent home", "Market home",
                                                       "Sky garden", "Viewpoint", "School", "Childcare",
                                                       "Health centre", "Shop", "Café", "Cooperative hall")],
        r / "aerial.jpg")
    bk.closing("Torre Aguada", "A neighbourhood stacked in the air.", r / "far.jpg")
    pdf = bk.write(OUT / "Torre Aguada - Vertical neighbourhood.pdf", WORK)
    print("booklet", pdf, flush=True)


MODEL_STEPS = {"renders": renders, "options": options, "diagrams": diagrams, "exports": exports}
FILE_STEPS = {"finish": finish, "booklet": booklet}

if __name__ == "__main__":
    steps = sys.argv[1:]
    if any(st in MODEL_STEPS for st in steps):
        from nbkit import Studio
        with Studio("torre-aguada", "Torre Aguada") as studio:
            for step in steps:
                MODEL_STEPS[step](studio)
    else:
        for step in steps:
            FILE_STEPS[step]()
