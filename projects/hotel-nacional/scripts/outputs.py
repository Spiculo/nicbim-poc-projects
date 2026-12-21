"""Hotel Nacional, "Open house": renders, diagrams, option views, sheet PDFs, drawings, IFC and the booklet.

    tools/nbkit/run projects/hotel-nacional/scripts/outputs.py renders options diagrams exports
    pixi run python -I projects/hotel-nacional/scripts/outputs.py finish booklet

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
PURPOSE = "Restored presentation"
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
    if warm:                                                             # split toning: soft, warm stone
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
    "aerial": (cam((-60, 110), 55, (27, 23), 10, 42), None, None),
    "piedras": (None, None, None),
    "monteverde": (None, None, None),
    "cerrito": (None, None, None),
    "corner": (None, None, None),
    "courtyard": (cam((16.0, 11.6), E["Ground"] + 1.7, (16.5, 36), E["Level 2"], 70), None, None),
    "terrace": (cam((38.5, 35.6), E["Ground"] + 1.7, (37.5, 12), E["Level 1"] + 1.5, 70), None, None),
    "balcony": (cam((20.6, 35.4), E["Level 2"] + 1.6, (8.0, 14.0), E["Level 1"] + 2.5, 66), None, None),
    "hall": (cam((27.2, 33.2), E["Ground"] + 1.7, (26.5, 17.0), E["Level 1"] + 2.5, 70), None, None),
    "library": (cam((5.2, 35.6), E["Ground"] + 1.7, (3.0, 12), E["Ground"] + 1.4, 70), None, None),
    "room": (cam((15.2, 5.6), E["Level 1"] + 1.6, (16.6, 1.0), E["Level 1"] + 1.1, 76), None, None),
    "cafe": (cam((33.4, 5.4), E["Ground"] + 1.7, (48.0, 3.0), E["Ground"] + 1.2, 72), None, None),
    "roof": (cam((46.0, 44.5), E["Roof"] + 1.7, (5.0, 50.0), E["Roof"] + 1.0, 66), None, None),
    "cutaway": (cam((95, -55), 72, (27, 23), 0, 40), 2.2, "Level 1"),
}


def renders(s):
    s.load_grid(b.SITE / "context")
    VIEWS["piedras"] = ({"eye": s.eye(*F(-8, 53)), "target": F(30, 47) + [11.0], "fov": 62}, None, None)
    VIEWS["monteverde"] = ({"eye": s.eye(*F(-13, 6)), "target": F(0, 30) + [11.0], "fov": 62}, None, None)
    VIEWS["corner"] = ({"eye": s.eye(*F(b.W + 4, b.D + 15)), "target": F(b.W - 16, b.D - 4) + [9.0], "fov": 60},
                       None, None)
    VIEWS["cerrito"] = ({"eye": s.eye(*F(37, -8.5)), "target": F(27.25, 0) + [7.0], "fov": 62}, None, None)
    only = [v for v in os.environ.get("VIEWS", "").split(",") if v]   # VIEWS=aerial,hall: only those
    for name, (camera, cut, level) in VIEWS.items():
        if not only or name in only:
            shot(s, name, camera, cut, level)


def options(s):
    """The same two views of each design for the roof, and an IFC of the option."""
    s.load_grid(b.SITE / "context")
    views = {"aerial": VIEWS["aerial"][0],
             "piedras": {"eye": s.eye(*F(-8, 53)), "target": F(30, 47) + [11.0], "fov": 62}}
    with s.option(b.OPTIONS["mansard"]):
        for view, camera in views.items():
            shot(s, f"option-B-{view}", camera)
        ifc(s, OUT / "ifc" / "hotel-nacional-option-B.ifc")
    for view, camera in views.items():
        shot(s, f"option-A-{view}", camera)


FLOORS = [("Roof", "Roof", "The roof terrace, its pergolas and the skylight over the stair"),
          ("Level 3", "Level 3", "26 studio flats for young workers, kitchens and common rooms"),
          ("Level 1", "Levels 1 and 2", "52 student rooms, study rooms, kitchens and the courtyard balconies"),
          ("Ground", "Ground floor", "Library, study room, café, workshops, exhibition, the courtyards")]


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
    """The building's own elements on a level: inside the block, no city, terrain, people or cars."""
    import ifcopenshell.util.element as EL
    import ifcopenshell.util.placement as P
    from kimbim import app_bridge as B
    from shapely.geometry import Point, Polygon

    area = Polygon(b.world(b.OCT)).buffer(1.5)
    out = []
    for e in B._model.by_type("IfcProduct"):
        if not e.Representation or e.is_a("IfcGeographicElement") or e.is_a("IfcSpace") or e.is_a("IfcAnnotation"):
            continue
        if (e.Name or "").startswith(("Context ", "Sea")):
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
        if area.contains(Point(x, y)) or e.is_a("IfcWall") or e.is_a("IfcSlab"):
            out.append(e.GlobalId)
    return out


def diagrams(s):
    """Exploded floors: each level alone, the same orthographic camera, its own height as the target."""
    look = (-1.0, -1.0, 0.95)
    for level, _, _ in FLOORS:
        z = E[level]
        target = F(27.25, 23.5) + [z]
        eye = [target[0] + 300 * (look[0] * b.CA - look[1] * b.SA), target[1] + 300 * (look[0] * b.SA + look[1] * b.CA),
               z + 300 * look[2]]
        raw = WORK / f"floor-{level.replace(' ', '-').lower()}.png"
        WORK.mkdir(parents=True, exist_ok=True)
        s.snapshot(raw, camera={"eye": eye, "target": target, "fov": 0}, style="shaded", size=[2200, 1500],
                   elements=building_elements(level), isolate=True,
                   **({"cut": 2.4, "level": level} if level != "Roof" else {}), purpose=PURPOSE)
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


SHEETS = ["A-100", "A-101", "A-102", "A-103", "A-201", "A-202", "A-301", "A-401", "A-402", "A-501", "A-601"]
DRAWINGS = [f"{lv} Floor Plan" for lv, _ in b.PLANS] + list(b.SURVEY.values()) + list(b.SECTIONS) + list(b.ELEVATIONS) + list(b.DETAILS)
PAPER = {"A1": (841, 594), "A3": (420, 297)}


SURVEY_SHEETS = {"A-401"}


def without_rooms(svg: pathlib.Path) -> None:
    """The survey sheet shows the building as it stands, so the new rooms go: their colour fills and stamps.
    NicBim draws them on every plan whatever the purpose, the renovation status or hidden elements (root F35)."""
    import re

    text = svg.read_text()
    text = re.sub(r'<polygon [^>]*stroke="none" fill-opacity="0\.45"/>\n?', "", text)
    text = re.sub(r'<g data-kind="room">.*?</g>\n?', "", text, flags=re.S)
    svg.write_text(text)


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
        if number in SURVEY_SHEETS:
            without_rooms(svg)
        svg_to_pdf(svg, OUT / "sheets" / f"HNA-{number} {sheet['title'].replace(':', ' -')}.pdf",
                   *PAPER[sheet["paper"]], fonts)
        print("sheet", number, flush=True)
    for name in DRAWINGS:
        s.export_drawing(name, OUT / "drawings" / f"{name}.svg")
    ifc(s, OUT / "ifc" / "hotel-nacional.ifc")
    areas = {lv: s.t("areas.plan", level=lv) for lv, _ in b.PLANS if lv != "Roof"}
    (OUT / "areas.json").write_text(json.dumps(areas, indent=1, ensure_ascii=False))


def booklet(_s=None):
    from booklet import Booklet
    import map as M  # tools/geo/map.py

    r, dr, dg = OUT / "renders", OUT / "drawings", OUT / "diagrams"
    areas = json.loads((OUT / "areas.json").read_text())
    rooms = [x for lv in areas.values() for x in lv["rooms"]]
    total = lambda *names: sum(x["area"] for x in rooms if x["name"] in names)
    count = lambda name: len([x for x in rooms if x["name"] == name])
    gross = sum(x["area"] for x in rooms)
    style = json.loads((b.SITE / "map-style.json").read_text())
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "site-map.svg").write_text(M.render(b.site, style))
    homes = count("Student room") + count("Studio flat")

    bk = Booklet(b.IDENT, "Hotel Nacional", "Ciudad Vieja, Montevideo")
    bk.cover("Open house", "Hotel Nacional · Cerrito, Piedras, Monteverde and Juan Lindolfo Cuestas · Ciudad Vieja, "
                           "Montevideo", r / "courtyard.jpg")
    bk.facts("A house for learning", [
        ("Place", "The whole block of Cerrito, Piedras, Monteverde and Juan Lindolfo Cuestas"),
        ("Built", "1888 to 1890, architect Juan Tosi, for Emilio Reus; it never opened as a hotel"),
        ("Building", f"A raised basement and four floors round two courtyards, {b.W:.0f} × {b.D:.0f} m"),
        ("Protection", "Monumento Histórico Nacional since 1996"),
        ("Homes", f"{count('Student room')} student rooms and {count('Studio flat')} studio flats for young workers"),
        ("Ground floor", f"A library of {total('Library'):,.0f} m², a study room, a café, workshops and an "
                         "exhibition, open to everyone"),
        ("Courtyards", "Two courtyards with balconies: a reading garden and a café terrace"),
    ], WORK / "site-map.svg", text=[
        "The Hotel Nacional fills a whole block of Ciudad Vieja, across Piedras from the Club Neptuno. It was "
        "built as a grand hotel and never opened. For most of the 20th century it was the University's house; "
        "it has stood empty since the 1970s.",
        "The proposal restores its street facades and gives the building back to students and young workers: "
        "homes round the courtyards, and a ground floor open to the neighbourhood."])
    bk.timeline("A hotel that became a university", [
        {"year": "1888", "text": "Emilio Reus asks the architect Juan Tosi for a grand hotel, part of a sea-water "
                                 "bath business for visitors from Buenos Aires."},
        {"year": "1890", "text": "A financial crisis stops the works when the hotel is almost finished. It never "
                                 "opens."},
        {"year": "1890s", "text": "The State finishes the building. The University moves in: law, then the Faculty "
                                  "of Mathematics, where Uruguay's first engineers and architects study."},
        {"year": "1912", "text": "The mansards that crowned the corners and the middle of each facade are taken "
                                 "down."},
        {"year": "1947", "text": "Architecture moves to its new building; the Faculty of Humanities and Sciences "
                                 "takes the house."},
        {"year": "1970s", "text": "The faculty leaves and the building closes. Later its windows are closed up."},
        {"year": "Open house", "text": "Students and young workers live round the courtyards; the ground floor opens "
                                       "to everyone.", "now": True, "image": r / "aerial.jpg"},
    ])
    bk.chapter("01", "The facades as they were", [
        "The street facades are restored exactly as they are: the rusticated base, the tall windows, the iron "
        "balconies on the first two floors, the pilasters of the middle bays, the cornice and the balustrade.",
        "The closed-up windows open again, with new timber frames to the old design. The stucco is repaired in "
        "lime, in its stone colour. The three portals on Cerrito, Piedras and Cuestas open again, each with a "
        "platform lift beside its steps."],
        r / "piedras.jpg", "The facade on Piedras, from the corner of Monteverde")
    bk.drawing("Cerrito elevation", "1:200", dr / "Cerrito elevation.svg", [
        "The main portal and the stone balcony over it",
        "Iron balconies on levels 1 and 2",
        "The attic over the middle bays",
        "The rusticated base and the basement windows",
        "The cornice and the roof balustrade",
        "The chamfered corners"])
    bk.chapter("02", "A ground floor for everyone", [
        "The great salon on Monteverde was built as the hotel's ballroom and later held the faculties' library. "
        "It becomes a library again, open to the neighbourhood, with a study room on Piedras.",
        "On Cerrito, the main hall leads to the marble stair, with an exhibition on the building's story to one "
        "side and a café to the other. The café opens onto the east courtyard. Workshops on Cuestas and Piedras "
        "are for repair, making and teaching, each with tables and tools for the neighbours."],
        r / "library.jpg", "The library in the old ballroom on Monteverde")
    bk.drawing("Ground floor", "Plan · 1:200", dr / "Ground Floor Plan.svg", [
        "The main hall and portal on Cerrito",
        "The library in the old ballroom",
        "The study room on Piedras",
        "The café and its terrace in the east courtyard",
        "Workshops on Cuestas and Piedras",
        "The exhibition",
        "The reading garden in the west courtyard",
        "The stair hall and its marble stair"])
    bk.image(r / "cafe.jpg", "The café on Cerrito, open to the courtyard.")
    bk.chapter("03", "Homes round the courtyards", [
        f"The upper floors hold {homes} homes. Levels 1 and 2 have {count('Student room')} rooms for students, "
        f"one to each window; level 3 has {count('Studio flat')} studio flats for young workers. Every home has "
        "its own shower room and a window to the street.",
        "Under the University the top floor was already a residence for students from the interior. Now every "
        "floor has two shared kitchens and a common room in the corners, a study room or a laundry over the "
        "portals, and the courtyards as a garden."],
        r / "room.jpg", "A student room on level 1, at the window on Cerrito")
    bk.drawing("Level 1", "Plan · 1:200", dr / "Level 1 Floor Plan.svg", [
        "Student rooms, each with a shower room",
        "Shared kitchens in two corners",
        "Common rooms in the other two",
        "The study room over the main portal",
        "The corridors along the courtyards",
        "The new courtyard balconies",
        "The lifts and the marble stair"])
    bk.chapter("04", "New faces inside", [
        "The courtyard facades get a new, simple layer: steel and oak balconies on three sides of each courtyard, French doors from every corridor bay, and plants on "
        "the railings.",
        "The balconies shade the rooms below and become the house's galleries, where neighbours meet. An open "
        "steel stair in each courtyard links them to the garden and to the roof. A slatted pergola over the "
        "middle of each courtyard gives summer shade."],
        r / "courtyard.jpg", "The reading garden in the west courtyard")
    bk.image(r / "terrace.jpg", "The café terrace in the east courtyard.")
    bk.drawing("Courtyard wall", "Section · 1:20", dr / "Courtyard wall detail.svg", [
        "The 1888 masonry wall with lime plaster",
        "The vaulted floor on iron beams, with oak boards",
        "The new French door",
        "The balcony: a steel frame with an oak deck",
        "The railing"])
    bk.exploded("Four floors and a roof", [
        "The house keeps Tosi's order: rooms on the street, corridors along the courtyards, the marble stair in "
        "the middle.",
        "The ground floor belongs to the neighbourhood. The floors above are homes. The roof is a terrace for "
        "everyone who lives here."],
        [(dg / f"floor-{lv.replace(' ', '-').lower()}.png", name, line) for lv, name, line in FLOORS])
    bk.chapter("05", "The marble stair", [
        "The Carrara marble stair stands in the middle of the house, between the two courtyards, under a glass "
        "lantern. It is kept and restored as the building's heart.",
        "Two new lifts at its north end serve every floor, from the basement to the roof terrace."],
        r / "hall.jpg", "The stair hall and the marble stair")
    bk.drawing("Section A-A", "Cross section · 1:100", dr / "Section A-A.svg", [
        "The wing on Monteverde: the library and rooms above",
        "The west courtyard and its balconies",
        "The stair hall and the lantern",
        "The east courtyard",
        "The wing on Cuestas: workshops and rooms above"])
    bk.image(r / "cutaway.jpg", "The house cut open at level 1: rooms on the street, corridors and balconies on "
                                "the courtyards, the stair in the middle.")
    bk.drawing("Street wall", "Section · 1:20", dr / "Street wall detail.svg", [
        "Stucco on the 1888 masonry, 700 mm",
        "The French window and its iron balcony",
        "The belt cornice",
        "The vaulted floor on iron beams, with oak boards"])
    bk.compare("What crowns the house", "The same two views of each design. The open roof terrace was chosen.", [
        {"images": [r / "option-A-aerial.jpg", r / "option-A-piedras.jpg"], "name": "The roof as it is",
         "text": "The balustrade and a roof terrace for the residents.", "pick": True},
        {"images": [r / "option-B-aerial.jpg", r / "option-B-piedras.jpg"], "name": "The mansards rebuilt",
         "text": f"Eight zinc pavilions on the corners and the middle bays, about {b.mansard_area():,.0f} m² "
                 "more."}])
    bk.multiples("A day in the house", "From the library in the morning to the roof at sunset.", [
        (r / "balcony.jpg", "The balconies", "Galleries along the courtyards, where neighbours meet."),
        (r / "roof.jpg", "The roof terrace", "Pergolas and planters, with views of the bay and the port."),
        (r / "monteverde.jpg", "Monteverde", "The long facade of the library in the afternoon sun."),
        (r / "cerrito.jpg", "Cerrito", "The main portal, open again.")])
    bk.figures("In numbers", [
        (str(homes), "", "homes for students and young workers"),
        (f"{total('Library', 'Study room'):,.0f}", "m²", "library and study room, open to everyone"),
        (f"{total('Courtyard'):,.0f}", "m²", "of courtyards"),
        (f"{gross:,.0f}", "m²", "of rooms on five floors")],
        [(name, f"{total(name):,.0f} m²") for name in ("Student room", "Studio flat", "Shared kitchen", "Common room",
                                                       "Study room", "Library", "Café", "Workshop", "Exhibition",
                                                       "Laundry")],
        r / "aerial.jpg")
    bk.closing("Hotel Nacional", "Open again, as a house for learning.", r / "corner.jpg")
    pdf = bk.write(OUT / "Hotel Nacional - Open house.pdf", WORK)
    print("booklet", pdf, flush=True)


MODEL_STEPS = {"renders": renders, "options": options, "diagrams": diagrams, "exports": exports}
FILE_STEPS = {"finish": finish, "booklet": booklet}

if __name__ == "__main__":
    steps = sys.argv[1:]
    if any(st in MODEL_STEPS for st in steps):
        from nbkit import Studio
        with Studio("hotel-nacional", "Hotel Nacional") as studio:
            for step in steps:
                MODEL_STEPS[step](studio)
    else:
        for step in steps:
            FILE_STEPS[step]()
