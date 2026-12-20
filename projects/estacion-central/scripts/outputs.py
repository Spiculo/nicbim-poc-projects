"""Estación Central, "The station returns": renders, diagrams, option views, sheet PDFs, drawings, IFC and the
booklet.

    tools/nbkit/run projects/estacion-central/scripts/outputs.py renders options diagrams exports
    pixi run python -I projects/estacion-central/scripts/outputs.py finish booklet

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
PURPOSE = "Platform presentation"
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


def grade(raw: pathlib.Path, out: pathlib.Path, warm=True) -> None:
    """A photographic grade of the render: a gentle S-curve, a little more colour, warm highlights and cool
    shadows, a soft vignette and light sharpening."""
    import numpy as np
    from PIL import Image, ImageFilter

    a = np.asarray(Image.open(raw).convert("RGB")).astype(np.float32) / 255.0
    a = np.clip((a - 0.03) / 0.95, 0, 1)
    a = np.clip(a * 1.06 + 0.02, 0, 1)                                    # lift the shade a little
    a = a + 0.12 * (a * a * (3 - 2 * a) - a)                              # gentle S-curve
    lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    a = lum[..., None] + (a - lum[..., None]) * 1.14                     # saturation
    if warm:                                                             # split toning
        hi = np.clip((lum - 0.5) * 2, 0, 1)[..., None]
        lo = np.clip((0.5 - lum) * 2, 0, 1)[..., None]
        a = a + hi * np.array([0.032, 0.014, -0.018], np.float32) + lo * np.array([-0.012, 0.0, 0.022], np.float32)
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


VIEWS = {  # name: (camera, cut, level); eye-level cameras are set from the terrain in renders()
    "aerial": (cam((175, -125), 95, (40, 72), 4, 40), None, None),
    "corner": (None, None, None),
    "forecourt": (None, None, None),
    "park": (cam((46.5, 30), 1.7, (41, 122), 9, 66), None, None),
    "park-south": (cam((45.5, 140), 1.7, (42, 24), 11, 64), None, None),
    "stage": (cam((52, 100), 1.7, (52, 134), 4, 58), None, None),
    "plaza": (cam((28, 204), 1.7, (42, 149), 12, 62), None, None),
    "workshops": (None, None, None),
    "cutaway": (cam((160, -70), 92, (42, 76), 0, 40), 8.0, "Ground"),
    "market": (cam((128, 22), 34, (74, 70), 0, 44), 5.6, "Ground"),
    "terrace": (cam((59.5, 40), 1.7, (64.5, 96), 3, 60), None, None),
}


def renders(s):
    s.load_grid(b.SITE / "context")
    VIEWS["corner"] = ({"eye": s.eye(*F(98, -26)), "target": F(48, 18) + [11.0], "fov": 60}, None, None)
    VIEWS["workshops"] = ({"eye": s.eye(*F(-12.0, 46)), "target": F(0, 66) + [3.5], "fov": 62}, None, None)
    VIEWS["forecourt"] = ({"eye": s.eye(*F(20, -19)), "target": F(44, 0) + [13.0], "fov": 64}, None, None)
    only = [v for v in os.environ.get("VIEWS", "").split(",") if v]   # VIEWS=park,plaza: only those
    for name, (camera, cut, level) in VIEWS.items():
        if not only or name in only:
            shot(s, name, camera, cut, level)


def options(s):
    """The same two views of each design for the shed, and an IFC of the option."""
    views = {"park": VIEWS["park"], "cutaway": VIEWS["cutaway"]}
    with s.option(b.OPTIONS["market"]):
        for view, (camera, cut, level) in views.items():
            shot(s, f"option-B-{view}", camera, cut, level)
        ifc(s, OUT / "ifc" / "estacion-central-option-B.ifc")
    for view, (camera, cut, level) in views.items():
        shot(s, f"option-A-{view}", camera, cut, level)


FLOORS = [("Roof", "Roof", "The towers, the clock pavilion, the arch and its skylight"),
          ("Level 2", "Level 2", "Tech studios and meeting rooms under the headhouse roof"),
          ("Level 1", "Level 1", "Tech studios over the workshops, a reading room, the market kitchen"),
          ("Ground", "Ground floor", "Arcade, civic hall, café, market hall, workshops, the covered park")]
ELEV = dict(b.LEVELS)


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
    """The building's own elements on a level: inside the station's outline, no city, terrain, people or cars."""
    import ifcopenshell.util.element as E
    import ifcopenshell.util.placement as P
    from kimbim import app_bridge as B
    from shapely.geometry import Point, Polygon

    area = Polygon(b.FR(0, 0, b.W, b.L)).buffer(1.0)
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
        if area.contains(Point(x, y)) or e.is_a("IfcWall") or e.is_a("IfcSlab") or e.is_a("IfcRoof"):
            out.append(e.GlobalId)
    if level == "Ground":          # the arch is modelled on the ground floor: it belongs to the roof diagram
        roof = set(b.typed("IfcSlab", "Rib 400") + b.typed("IfcSlab", "Shed zinc 120") + b.typed("IfcSlab", "Shed glass 60"))
        out = [g for g in out if g not in roof]
    if level == "Roof":
        out += b.typed("IfcSlab", "Rib 400") + b.typed("IfcSlab", "Shed zinc 120") + b.typed("IfcSlab", "Shed glass 60")
    return out


def diagrams(s):
    """Exploded floors: each level alone, the same orthographic camera, its own height as the target; and the
    structure in colour."""
    look = (1.0, -1.0, 0.85)
    for level, _, _ in FLOORS:
        z = ELEV[level]
        target = F(42, 75) + [z]
        eye = [target[0] + 300 * (look[0] * b.CA - look[1] * b.SA), target[1] + 300 * (look[0] * b.SA + look[1] * b.CA),
               z + 300 * look[2]]
        raw = WORK / f"floor-{level.replace(' ', '-').lower()}.png"
        WORK.mkdir(parents=True, exist_ok=True)
        s.snapshot(raw, camera={"eye": eye, "target": target, "fov": 0}, style="shaded", size=[2200, 1500],
                   elements=building_elements(level), isolate=True,
                   **({"cut": 3.4, "level": level} if level != "Roof" else {}), purpose=PURPOSE)
        print("floor", level, flush=True)
    from kimbim import app_bridge as B
    old = [e.GlobalId for e in B._model.by_type("IfcWall") if any(
        (r.RelatingType.Name or "").startswith("Existing wall") for r in e.IsTypedBy or ())]
    shot(s, "structure", cam((128, -62), 58, (42, 74), 6, 44), style="shaded", isolate=True,
         elements=b.typed("IfcSlab", "Rib 400") + old + b.typed("IfcSlab", "Platform 900"))


def finish(_s=None):
    """Grade every raw snapshot into outputs/<release>/renders, cut out the floors into diagrams/."""
    for raw in sorted(WORK.glob("*-raw.png")):
        name = raw.name[:-len("-raw.png")]
        grade(raw, OUT / "renders" / f"{name}.jpg", warm=name != "structure")
        print("render", name, flush=True)
    (OUT / "diagrams").mkdir(parents=True, exist_ok=True)
    for raw in sorted(WORK.glob("floor-*.png")):
        key_out(raw, OUT / "diagrams" / raw.name)


SHEETS = ["A-100", "A-101", "A-102", "A-201", "A-301", "A-401", "A-501", "A-601"]
DRAWINGS = ["Ground Floor Plan", "Level 1 Floor Plan", "Level 2 Floor Plan", "Roof Floor Plan", "Section A-A",
            "Section B-B", "La Paz elevation", "Paraguay elevation", "North elevation", "Bay section"]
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
        svg_to_pdf(svg, OUT / "sheets" / f"EST-{number} {sheet['title']}.pdf", *PAPER[sheet["paper"]], fonts)
        print("sheet", number, flush=True)
    for name in DRAWINGS:
        s.export_drawing(name, OUT / "drawings" / f"{name}.svg")
    ifc(s, OUT / "ifc" / "estacion-central.ifc")
    areas = {lv: s.t("areas.plan", level=lv) for lv, _ in b.PLANS}
    (OUT / "areas.json").write_text(json.dumps(areas, indent=1, ensure_ascii=False))


def booklet(_s=None):
    from booklet import Booklet
    import map as M  # tools/geo/map.py

    r, dr, dg = OUT / "renders", OUT / "drawings", OUT / "diagrams"
    areas = json.loads((OUT / "areas.json").read_text())
    rooms = [x for lv in areas.values() for x in lv["rooms"]]
    total = lambda *names: sum(x["area"] for x in rooms if x["name"] in names)
    count = lambda name: len([x for x in rooms if x["name"] == name])
    park = (b.ARC[1] - b.ARC[0]) * (b.L - b.HEAD)
    plaza = (84.0 + 22.0) * (205.0 - b.L) + (b.W + 11.5) * 20.3
    style = json.loads((b.SITE / "map-style.json").read_text())
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "site-map.svg").write_text(M.render(b.site, style))

    bk = Booklet(b.IDENT, "Estación Central", "La Aguada, Montevideo")
    bk.cover("The station returns", "Estación Central General Artigas · La Paz and Paraguay · La Aguada, Montevideo",
             r / "park.jpg")
    bk.facts("The city's covered room", [
        ("Place", "La Paz and Paraguay, La Aguada"),
        ("Built", "1893 to 1897, engineer Luigi Andreoni, for the Central Uruguay Railway"),
        ("Station", f"{b.W:.0f} × {b.L:.0f} m: a headhouse on La Paz, two side naves, four corner towers"),
        ("Main arch", "47 m clear span, 24.5 m high, iron ribs and a glass skylight"),
        ("Covered park", f"{park:,.0f} m² under the arch, free and open in any weather"),
        ("Market", f"Market hall of {total('Market hall'):,.0f} m² on Paraguay, for local producers"),
        ("Work", f"{count('Workshop')} workshops and {count('Tech studio')} tech studios"),
        ("Plazas", f"{plaza:,.0f} m² of new plazas on La Paz and on the former track land"),
    ], WORK / "site-map.svg", text=[
        "The Estación Central was the country's largest railway station. Trains stopped in 2003, and the building "
        "stood empty for more than twenty years. In 2026 the State recovered it.",
        "The proposal opens the whole station to the city: a market, workshops, a civic hall and, under the great "
        "arch, a covered park for everyone."])
    bk.timeline("A gateway to Montevideo", [
        {"year": "1893", "text": "First stone of the new station of the Central Uruguay Railway, on 27 August."},
        {"year": "1897", "text": "The station opens: a Beaux-Arts headhouse on La Paz and a 47 m iron arch over "
                                 "four platforms and seven tracks."},
        {"year": "2003", "text": "The last trains leave. A new terminal opens further north; the station closes."},
        {"year": "2026", "text": "After twenty years of legal disputes, the State recovers the building."},
        {"year": "The station returns", "text": "A covered park, a market and workshops open the station to "
                                                "everyone, every day.", "now": True, "image": r / "aerial.jpg"},
    ])
    bk.chapter("01", "A park under the arch", [
        "The great arch stays as Andreoni built it: sixteen iron ribs and a skylight 130 m long. Under it, the "
        "track beds become gardens: a lawn with jacarandas and ash trees, a planted strip, a playground and a "
        "stage. The four stone platforms stay as the paths between them.",
        "Boardwalks cross the gardens every 24 m, so every route is step-free: from the market to the workshops, "
        "and from La Paz to the bay.",
        "Track 1 stays, with its platform and its rails. A railing keeps it apart for now, so trains can stop "
        "at the station again one day. A heritage train stands on it."],
        r / "park.jpg", "The covered park, looking towards the bay")
    bk.image(r / "park-south.jpg", "Under the arch, looking back towards the headhouse and its glass lunette.")
    bk.drawing("Ground floor", "Plan · 1:300", dr / "Ground Floor Plan.svg", [
        "The arcade on La Paz, fifteen arches",
        "The civic hall in the old booking hall, over two floors",
        "Café, bike hub, toilets and first aid in the headhouse",
        "The market hall along Paraguay, open to the street and to the park",
        "Eight workshops along Río Negro, each with its own door",
        "The covered park: gardens, lawn, playground, stage",
        "Track 1 and its platform, kept for a future stop",
        "Stairs and lifts in the four corner towers",
        "The platform plaza on the former track land"])
    bk.chapter("02", "A market on Paraguay", [
        "The east nave becomes a market hall for local producers. Its middle floor goes, so the hall rises to the "
        "old slate roof. Three rows of stalls under amber awnings: fruit and vegetables, bread, cheese and fish.",
        "Wide doors open the market to Paraguay. On the park side, the old track 7 becomes a terrace with "
        "tables under the arch.",
        "At each end, a glass room on level 1 looks down into the hall: a teaching kitchen to the south, the "
        "producers' office to the north."],
        r / "market.jpg", "The market hall, cut open at level 1")
    bk.chapter("03", "Work in the old offices", [
        "The west nave holds eight workshops on the ground floor, for makers, repairers and craftspeople. Each one "
        "opens both to Río Negro street and to platform 1.",
        "Above them, and in the headhouse round the civic hall, tech studios for young companies: small rooms "
        "for two to ten people, with meeting rooms and a reading room open to the public."],
        r / "workshops.jpg", "The workshops on Río Negro, under the ceibos")
    bk.drawing("Level 1", "Plan · 1:300", dr / "Level 1 Floor Plan.svg", [
        "Tech studios over the workshops",
        "The gallery round the civic hall",
        "Reading room, open to the public",
        "Co-working space",
        "Teaching kitchen over the market",
        "Producers' office"])
    bk.exploded("Four floors, one public room", [
        "The station keeps its order: the headhouse to the city, the naves at the sides, the great arch in the "
        "middle.",
        "Everything on the ground floor is open to the public. The upper floors hold the workshops' studios and "
        "the tech studios, reached from the four towers."],
        [(dg / f"floor-{lv.replace(' ', '-').lower()}.png", name, line) for lv, name, line in FLOORS])
    bk.chapter("04", "Plazas towards the bay", [
        "The former track land north of the station becomes the platform plaza. The old tracks run on into it as "
        "lines of plane trees, planted beds, oak benches and a long water mirror.",
        "A kiosk with a terrace serves the plaza. On La Paz, the forecourt in front of the arcade gets trees, "
        "benches and lamps, so the old entrance is a place to stay again."],
        r / "plaza.jpg", "The platform plaza and the north end of the arch")
    bk.image(r / "cutaway.jpg", "The station cut open: the market on Paraguay, the park under the arch, the "
                                "workshops on Río Negro and the headhouse on La Paz.")
    bk.drawing("Section A-A", "Cross section · 1:200", dr / "Section A-A.svg", [
        "The west nave: workshops and tech studios",
        "The main arch: 47 m clear span, 24.5 m high",
        "The skylight down the middle of the arch",
        "The park: platforms, gardens and track 1",
        "The market hall, open to the roof"])
    bk.drawing("La Paz elevation", "1:200", dr / "La Paz elevation.svg", [
        "The clock pavilion, 31 m high",
        "The arcade: fifteen arches onto the forecourt",
        "The corner towers with slate roofs",
        "The glass lunette of the arch behind the headhouse"])
    bk.compare("Two ways to use the shed", "The same two views of each design. The covered park was chosen.", [
        {"images": [r / "option-A-park.jpg", r / "option-A-cutaway.jpg"], "name": "A covered park",
         "text": "Gardens under the arch, the market in the east nave.", "pick": True},
        {"images": [r / "option-B-park.jpg", r / "option-B-cutaway.jpg"], "name": "A market under the arch",
         "text": "Stalls fill the shed, offices in the east nave."}])
    bk.figures("How it stands", [
        ("47", "m", "clear span of the main arch, without columns"),
        ("16", "", "iron ribs, 8.7 m apart"),
        ("130", "m", "of skylight down the middle of the arch"),
        ("31", "m", "the clock pavilion on La Paz")],
        [("Walls", "1897 masonry, 0.6 to 0.8 m, kept and repaired"),
         ("Arch", "Iron ribs kept; zinc renewed; new laminated glass in the skylight"),
         ("Naves", "Timber and slate roofs kept; a new floor only where the market needs height"),
         ("New work", "Light: stalls, partitions, glass rooms, boardwalks, planters")],
        r / "structure.jpg", text=[
            "The station is kept as it is. New work is light and can be taken away again: nothing new leans on "
            "the arch, and the gardens sit in the old track beds."])
    bk.multiples("Inside the station", "Every ground floor room is open to the public.", [
        (r / "stage.jpg", "Stage", "Free culture at the north end of the park, with the bay behind."),
        (r / "terrace.jpg", "Market terrace", "Tables under the arch on the old track 7, by the market doors."),
        (r / "corner.jpg", "La Paz and Paraguay", "The corner tower and the market's side on Paraguay."),
        (r / "forecourt.jpg", "Forecourt", "Trees, benches and lamps in front of the arcade on La Paz.")])
    bk.figures("In numbers", [
        (f"{park:,.0f}", "m²", "covered park, free and open every day"),
        (f"{total('Market hall'):,.0f}", "m²", "market hall for local producers"),
        (str(count("Workshop")), "", "workshops on Río Negro"),
        (f"{plaza:,.0f}", "m²", "of new plazas")],
        [(name, f"{total(name):,.0f} m²") for name in ("Civic hall", "Arcade", "Café", "Bike hub", "Market hall",
                                                       "Market kitchen", "Workshop", "Tech studio", "Gallery",
                                                       "Co-working", "Reading room", "Meeting room")],
        r / "aerial.jpg")
    bk.closing("Estación Central", "The station returns, as the city's covered room.", r / "plaza.jpg")
    pdf = bk.write(OUT / "Estación Central - The station returns.pdf", WORK)
    print("booklet", pdf, flush=True)


MODEL_STEPS = {"renders": renders, "options": options, "diagrams": diagrams, "exports": exports}
FILE_STEPS = {"finish": finish, "booklet": booklet}

if __name__ == "__main__":
    steps = sys.argv[1:]
    if any(st in MODEL_STEPS for st in steps):
        from nbkit import Studio
        with Studio("estacion-central", "Estación Central") as studio:
            for step in steps:
                MODEL_STEPS[step](studio)
    else:
        for step in steps:
            FILE_STEPS[step]()
