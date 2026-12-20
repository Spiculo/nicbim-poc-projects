"""Plaza Independencia, "Plaza of shade": renders, diagrams, option views, sheet PDFs, drawings, IFC and the
booklet.

    tools/nbkit/run projects/plaza-independencia/scripts/outputs.py renders options diagrams exports
    pixi run python -I projects/plaza-independencia/scripts/outputs.py finish booklet

The first line runs in the NicBim environment: it takes the snapshots (raw images in outputs/<release>/_work/)
and exports drawings, IFC and the sheets (as SVG from NicBim, printed to PDF by the browser: root finding F24).
The second runs in the tools environment (Pillow, the map): it grades the renders, cuts out the exploded levels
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
PURPOSE = "Civic presentation"
F = b.F
CATALOGUE = json.loads((ROOT / "standards" / "entourage" / "catalogue.json").read_text())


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
    """A photographic grade of the render: a gentle S-curve, a little more colour, warm late-afternoon highlights
    and cool shadows, a soft vignette and light sharpening."""
    import numpy as np
    from PIL import Image, ImageFilter

    a = np.asarray(Image.open(raw).convert("RGB")).astype(np.float32) / 255.0
    a = np.clip((a - 0.03) / 0.95, 0, 1)
    a = np.clip(a * 1.06 + 0.02, 0, 1)                                    # lift the shade a little
    a = a + 0.12 * (a * a * (3 - 2 * a) - a)                              # gentle S-curve
    lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    a = lum[..., None] + (a - lum[..., None]) * 1.12                     # saturation
    if warm:                                                             # split toning, warmer than noon
        hi = np.clip((lum - 0.45) * 2, 0, 1)[..., None]
        lo = np.clip((0.5 - lum) * 2, 0, 1)[..., None]
        a = a + hi * np.array([0.045, 0.020, -0.025], np.float32) + lo * np.array([-0.010, 0.0, 0.020], np.float32)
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


VIEWS = {  # name: (camera, cut, level)
    "aerial": (cam((120, -150), 190, (0, 0), 0, 42), None, None),
    "axis": (cam((70, -6), 1.7, (-96, 0), 6, 58), None, None),
    "monument": (cam((-36, -4), 1.6, (0, 0), 11, 56), None, None),
    "shade": (cam((14, -38.6), 1.6, (60, -38), 2.5, 66), None, None),
    "water": (cam((46, 14), 1.6, (59, 23), 1.0, 62), None, None),
    "kiosk": (cam((-56, 34), 1.6, (-70, 40.5), 2.0, 62), None, None),
    "gate": (cam((-72, -1.5), 1.6, (-97, 0), 5.5, 56), None, None),
    "mausoleum": (cam((24, -7), -3.4, (-20, 2), -4.0, 70), None, None),
    "access": (cam((29, 17), 1.6, (13, 2), 3.5, 60), None, None),
}


def renders(s):
    only = [v for v in os.environ.get("VIEWS", "").split(",") if v]   # VIEWS=axis,shade: only those
    for name, (camera, cut, level) in VIEWS.items():
        if not only or name in only:
            shot(s, name, camera, cut, level)


def options(s):
    """The same two views of each design for the centre, and an IFC of the option."""
    views = {"aerial": VIEWS["aerial"], "axis": VIEWS["axis"]}
    with s.option(b.OPTIONS["canopy"]):
        for view, (camera, cut, level) in views.items():
            shot(s, f"option-B-{view}", camera, cut, level)
        ifc(s, OUT / "ifc" / "plaza-independencia-option-B.ifc")
    for view, (camera, cut, level) in views.items():
        shot(s, f"option-A-{view}", camera, cut, level)


FLOORS = [("Ground", "The plaza", "Shade, benches, water plates, palms, the monument, the kiosk"),
          ("Mausoleum", "Under the plaza", "The mausoleum hall, its stairs and lift, the reopened toilets")]
ELEV = dict(b.LEVELS)


def key_out(path: pathlib.Path, out: pathlib.Path, tol=7) -> None:
    """The snapshot's background (one colour per row) made transparent, so levels can be stacked on the page."""
    import numpy as np
    from PIL import Image

    a = np.asarray(Image.open(path).convert("RGBA")).copy()
    bg = a[:, :1, :3].astype(int)
    a[(np.abs(a[:, :, :3].astype(int) - bg) <= tol).all(axis=2), 3] = 0
    im = Image.fromarray(a)
    im.crop(im.getbbox()).save(out)


def plaza_elements(level: str) -> list:
    """The plaza's own elements on a level: inside its outline, no city, terrain, people or cars."""
    import ifcopenshell.util.element as E
    import ifcopenshell.util.placement as P
    from kimbim import app_bridge as B
    from shapely.geometry import Point, Polygon

    area = Polygon(b.PLAZA).buffer(14.0)                 # the gate stands just west of the outline
    out = []
    for e in B._model.by_type("IfcProduct"):
        if not e.Representation or e.is_a("IfcGeographicElement") or e.is_a("IfcSpace") or e.is_a("IfcAnnotation"):
            continue
        if (e.Name or "").startswith("Context "):
            continue
        st = E.get_container(e)
        if st is None or st.Name != level:
            continue
        m = P.get_local_placement(e.ObjectPlacement) if e.ObjectPlacement else None
        if m is None:
            continue
        x, y = m[0][3] / 1000.0, m[1][3] / 1000.0        # the model is in millimetres
        tag = next((r.RelatingType.Tag for r in e.IsTypedBy or () if r.RelatingType), None)
        if tag in b.VEHICLES or (tag in CATALOGUE and CATALOGUE[tag]["kind"] == "person"):
            continue
        if area.contains(Point(x, y)) or e.is_a("IfcWall") or e.is_a("IfcSlab"):
            if e.is_a("IfcSlab") and not area.contains(Point(x, y)) and level == "Ground":
                continue
            out.append(e.GlobalId)
    return out


def diagrams(s):
    """Exploded levels: each level alone, the same orthographic camera, its own height as the target."""
    look = (1.0, -1.0, 0.85)
    for level, _, _ in FLOORS:
        z = ELEV[level]
        target = F(0, 0) + [z]
        eye = [target[0] + 400 * (look[0] * b.CA - look[1] * b.SA), target[1] + 400 * (look[0] * b.SA + look[1] * b.CA),
               z + 400 * look[2]]
        raw = WORK / f"floor-{level.lower()}.png"
        WORK.mkdir(parents=True, exist_ok=True)
        s.snapshot(raw, camera={"eye": eye, "target": target, "fov": 0}, style="shaded", size=[2400, 1500],
                   elements=plaza_elements(level), isolate=True, purpose=PURPOSE)
        print("floor", level, flush=True)


def finish(_s=None):
    """Grade every raw snapshot into outputs/<release>/renders, cut out the levels into diagrams/."""
    for raw in sorted(WORK.glob("*-raw.png")):
        name = raw.name[:-len("-raw.png")]
        grade(raw, OUT / "renders" / f"{name}.jpg")
        print("render", name, flush=True)
    (OUT / "diagrams").mkdir(parents=True, exist_ok=True)
    for raw in sorted(WORK.glob("floor-*.png")):
        key_out(raw, OUT / "diagrams" / raw.name)


SHEETS = ["A-100", "A-101", "A-102", "A-201", "A-401", "A-501", "A-601"]
DRAWINGS = ["Ground Floor Plan", "Mausoleum Floor Plan", "Section A-A", "Section B-B", "South elevation",
            "Shade section"]
PAPER = {"A1": (841, 594), "A3": (420, 297)}
COUNT = {"chairs": ("chair",), "tables": ("tableRound", "outdoor_table_chair_set_01"), "lamps": ("street_lamp_01",),
         "trees": ("jacaranda_1", "jacaranda_2", "ash_2", "ceibo_1", "ceibo_2")}


def stats(s) -> dict:
    """What the booklet counts in the model: new trees, chairs, tables, lamps, benches and the shaded area."""
    from collections import Counter

    from kimbim import app_bridge as B
    from shapely.geometry import Polygon

    tags = Counter(r.RelatingType.Tag for e in B._model.by_type("IfcProduct") for r in e.IsTypedBy or ()
                   if r.RelatingType is not None and e.Representation)
    out = {k: sum(tags[t] for t in v) for k, v in COUNT.items()}
    out["benches"] = len(b.typed("IfcSlab", "Stone bench 450"))
    shade = sum((bb - a) for a, bb in b.SPANS) * ((b.BAND_N[1] - b.BAND_N[0]) + (b.BAND_S[1] - b.BAND_S[0]))
    out["shade"] = round(shade)
    out["plaza"] = round(Polygon(b.PLAZA).area)
    out["water"] = round(len(b.FOUNTAINS) * 3.14159 * 8.0 * 6.0)
    return out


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
        svg_to_pdf(svg, OUT / "sheets" / f"PLZ-{number} {sheet['title']}.pdf", *PAPER[sheet["paper"]], fonts)
        print("sheet", number, flush=True)
    for name in DRAWINGS:
        s.export_drawing(name, OUT / "drawings" / f"{name}.svg")
    ifc(s, OUT / "ifc" / "plaza-independencia.ifc")
    (OUT / "stats.json").write_text(json.dumps(stats(s), indent=1))


def booklet(_s=None):
    from booklet import Booklet
    import map as M  # tools/geo/map.py

    r, dr, dg = OUT / "renders", OUT / "drawings", OUT / "diagrams"
    n = json.loads((OUT / "stats.json").read_text())
    style = json.loads((b.SITE / "map-style.json").read_text())
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "site-map.svg").write_text(M.render(b.site, style))

    bk = Booklet(b.IDENT, "Plaza Independencia", "Ciudad Vieja, Montevideo")
    bk.cover("A plaza of shade", "Plaza Independencia · between the Ciudad Vieja and 18 de Julio · Montevideo",
             r / "shade.jpg")
    bk.facts("The city's main plaza", [
        ("Place", "Between the Ciudad Vieja and Avenida 18 de Julio"),
        ("Laid out", "1837, by Carlo Zucchi, on the ground of the old citadel"),
        ("Gardens", "1905, by Charles Thays: four parterres, four fountains, 33 palms"),
        ("Monument", "José Artigas on horseback, by Angelo Zanelli, 1923"),
        ("Mausoleum", "Under the monument since 1977, reached by two granite stairs"),
        ("Size", f"About {n['plaza'] / 10000:.1f} ha, 175 × 95 m"),
        ("New shade", f"{n['shade']:,} m² under light frames on the two long sides"),
        ("Seats", f"{n['benches']} stone benches and {n['chairs']} movable chairs"),
    ], WORK / "site-map.svg", text=[
        "Plaza Independencia joins the old city and the new. Every president takes office here, and every big "
        "march ends here. On an ordinary day, people cross it fast: the paving is hot and there is little shade.",
        "The proposal keeps the plaza's great open axis and gives its two long sides shade, water and seats, "
        "so people stay."])
    bk.timeline("From citadel to plaza", [
        {"year": "1746", "text": "Work starts on the Spanish citadel. Its gate is all that stands today."},
        {"year": "1837", "text": "Carlo Zucchi lays out a plaza on the citadel's ground, with arcaded fronts."},
        {"year": "1905", "text": "Charles Thays plants four French parterres, four fountains and 33 palms."},
        {"year": "1923", "text": "Zanelli's monument to Artigas opens in the middle of the plaza."},
        {"year": "1977", "text": "The mausoleum opens under the monument."},
        {"year": "A plaza of shade", "text": "Shade, water and seats along the long sides; the axis stays open.",
         "now": True, "image": r / "aerial.jpg"},
    ])
    bk.chapter("01", "Keep the axis open", [
        "From Avenida 18 de Julio, the eye runs past Artigas to the Puerta de la Ciudadela. The proposal adds "
        "nothing within 11 m of that line, and nothing on the cross axis. Ceremonies, marches and the crowds of "
        "the first of March keep all their room. The only exception is a small glass lift beside the "
        "mausoleum's east stair.",
        "The new work goes to the edges: under the palms and along the two long sides, where people already walk."],
        r / "axis.jpg", "The axis from 18 de Julio towards the Puerta de la Ciudadela")
    bk.drawing("The plaza", "Plan · 1:250", b.PROJECT / "outputs" / RELEASE / "drawings" / "Ground Floor Plan.svg", [
        "The open axis, from 18 de Julio to the Puerta",
        "The monument and its raised granite square",
        "Thays' four lawns and the 33 palms, kept",
        "Water plates round the four fountains",
        "Shade frames and benches on the north side",
        "Shade frames and benches on the south side",
        "The kiosk and its tables",
        "The lift to the mausoleum",
        "The toilet pavilion and its lift"])
    bk.chapter("02", "Shade on the long sides", [
        "Light frames of ochre steel run along both long sides, in four lengths of about 50 m. Thin slats give "
        "a moving, broken shade, like the palms, and let the breeze through.",
        "Long granite benches stand under the frames, and movable chairs and small tables stand between them. "
        "People can sit in the shade, in the sun or in a group, as they like.",
        "Jacarandas, ceibos and ash trees line the outer edge, so the plaza is green on its streets too."],
        r / "shade.jpg", "Under the south shade, looking east")
    bk.chapter("03", "Water near the palms", [
        "Each of Thays' fountains gets a shallow water plate, flush with the lawn, and a low ring of mist jets. "
        "On a hot afternoon the air near the palms is cooler, and children play in the water.",
        "The water is a few centimetres deep and drains in seconds, so the plates can be dry for events."],
        r / "water.jpg", "A water plate round one of the four fountains")
    bk.image(r / "monument.jpg", "The monument from the west, with its granite square and the new ramps.")
    bk.exploded("Two levels, one plaza", [
        "Above, the plaza: shade on the long sides, the lawns, the water and the monument.",
        "Below, the mausoleum under the monument and the old public toilets under the south-east lawn, "
        "both reached by stairs and now by lifts."],
        [(dg / f"floor-{lv.lower()}.png", name, line) for lv, name, line in FLOORS])
    bk.chapter("04", "Step-free for everyone", [
        "Two ramps reach the monument's raised square from the north and the south. A glass lift beside the "
        "monument goes down to the mausoleum, next to the two granite stairs.",
        "The old public toilets under the south-east lawn reopen, with a small glass pavilion and a lift."],
        r / "access.jpg", "The glass lift to the mausoleum, beside the east stair")
    bk.drawing("Section A-A", "Long section · 1:250", dr / "Section A-A.svg", [
        "The Puerta de la Ciudadela",
        "The mausoleum hall under the monument",
        "The monument: base and horseman",
        "The two stairs down to the mausoleum",
        "Avenida 18 de Julio side"])
    bk.drawing("Shade section", "1:50", dr / "Shade section.svg", [
        "Ochre steel slats, 140 mm, at 550 mm",
        "Beams and columns of the frame, 6 m apart",
        "Granite bench, 450 mm high",
        "Granite paving"])
    bk.compare("Where the shade goes", "The same two views of each design. Shade on the long sides was chosen.", [
        {"images": [r / "option-A-aerial.jpg", r / "option-A-axis.jpg"], "name": "Shade on the long sides",
         "text": "Light frames along the edges; the axis and the monument stay open to the sky.", "pick": True},
        {"images": [r / "option-B-aerial.jpg", r / "option-B-axis.jpg"], "name": "One canopy over the centre",
         "text": "A single canopy 64 × 44 m over the monument; it blocks the view of the horseman."}])
    bk.multiples("A day in the plaza", "Places to stay, from morning to night.", [
        (r / "kiosk.jpg", "Kiosk", "Coffee and tables at the west end, under the north shade."),
        (r / "gate.jpg", "Puerta de la Ciudadela", "The 1746 gate, the way into the Ciudad Vieja."),
        (r / "mausoleum.jpg", "Mausoleum", "The hall under the monument, with stone benches along its walls."),
        (r / "aerial.jpg", "From above", "The shade frames keep to the edges of Thays' plan.")])
    bk.figures("In numbers", [
        (f"{n['shade']:,}", "m²", "of new shade on the long sides"),
        (str(n["benches"]), "", "granite benches"),
        (str(n["chairs"]), "", "movable chairs"),
        (str(n["trees"]), "", "new trees at the edges")],
        [("Kept", "Paving, lawns, palms, fountains, monument, mausoleum, gate"),
         ("Shade", "Ochre steel frames and slats, 4.3 m high"),
         ("Water", f"Four water plates, about {n['water']} m², and mist rings"),
         ("Access", "Two ramps, two lifts, reopened toilets"),
         ("Light", f"{n['lamps']} warm lamps along the paths and under the shade")],
        r / "aerial.jpg")
    bk.closing("Plaza Independencia", "A plaza to cross, and now a plaza to stay.", r / "water.jpg")
    pdf = bk.write(OUT / "Plaza Independencia - A plaza of shade.pdf", WORK)
    print("booklet", pdf, flush=True)


MODEL_STEPS = {"renders": renders, "options": options, "diagrams": diagrams, "exports": exports}
FILE_STEPS = {"finish": finish, "booklet": booklet}

if __name__ == "__main__":
    steps = sys.argv[1:]
    if any(st in MODEL_STEPS for st in steps):
        from nbkit import Studio
        with Studio("plaza-independencia", "Plaza Independencia") as studio:
            for step in steps:
                MODEL_STEPS[step](studio)
    else:
        for step in steps:
            FILE_STEPS[step]()
