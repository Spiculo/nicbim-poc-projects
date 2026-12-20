"""Bahía Capurro, "Bay baths": renders, option views, sheet PDFs, drawings, IFC and the booklet.

    tools/nbkit/run projects/bahia-capurro/scripts/outputs.py renders options exports
    pixi run python -I projects/bahia-capurro/scripts/outputs.py finish booklet

The first line runs in the NicBim environment: it takes the snapshots (raw images in outputs/<release>/_work/)
and exports drawings, IFC and the sheets (as SVG from NicBim, printed to PDF by the browser: root finding F24).
The second runs in the tools environment (Pillow, the map): it grades the renders and prints the booklet.
Nothing here changes the model. RELEASE sets the release folder (default concept-v1).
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
SIZE = [1240, 877] if os.environ.get("DRAFT") else [2480, 1754]   # A3 landscape at 150 dpi (DRAFT: half)
PURPOSE = "Estuary presentation"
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
    """A photographic grade of the render: a gentle S-curve, a little more colour, warm evening highlights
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


VIEWS = {  # name: (camera, cut, level); eye-level cameras are set from the terrain in renders()
    "aerial": (cam((170, -250), 85, (20, -10), 0, 52), None, None),
    "beach": (None, None, None),
    "bath": (cam((147, -53), 1.0, (88, -82), -1.3, 62), None, None),
    "shore": (cam((175, -125), 26, (100, -40), -1.0, 50), None, None),
    "pier": (None, None, None),
    "wetland": (cam((-98, -66), 6.0, (-190, -70), -1.8, 56), None, None),
    "bridge": (None, None, None),
    "kiosks": (None, None, None),
    "lawn": (None, None, None),
    "boardwalk": (None, None, None),
}


def renders(s):
    s.load_grid(b.SITE / "context")
    e = b.PIER[1]
    VIEWS["beach"] = ({"eye": s.eye(*F(205, -14)), "target": F(20, -60) + [1.5], "fov": 60}, None, None)
    VIEWS["pier"] = ({"eye": F(-112, -107) + [1.9], "target": F(60, 20) + [2.0], "fov": 60}, None, None)
    VIEWS["bridge"] = ({"eye": s.eye(*F(-140, -36)), "target": F(-200, 20) + [6.0], "fov": 58}, None, None)
    VIEWS["kiosks"] = ({"eye": s.eye(*F(238, 12)), "target": F(236, 40) + [2.2], "fov": 62}, None, None)
    VIEWS["lawn"] = ({"eye": s.eye(*F(60, 28)), "target": F(165, 20) + [2.0], "fov": 62}, None, None)
    VIEWS["boardwalk"] = ({"eye": F(-60, b.vk(-60) - 4.0) + [s.ground(*F(-60, b.vk(-60) - 4.0)) + 1.9],
                           "target": F(60, 30) + [1.5], "fov": 60}, None, None)
    only = [v for v in os.environ.get("VIEWS", "").split(",") if v]   # VIEWS=beach,bath: only those
    for name, (camera, cut, level) in VIEWS.items():
        if not only or name in only:
            shot(s, name, camera, cut, level)


def options(s):
    """The same two views of each design for the bath, and an IFC of the option."""
    views = {"aerial": VIEWS["aerial"], "shore": VIEWS["shore"]}
    with s.option(b.OPTIONS["seapool"]):
        for view, (camera, cut, level) in views.items():
            shot(s, f"option-B-{view}", camera, cut, level)
        ifc(s, OUT / "ifc" / "bahia-capurro-option-B.ifc")
    for view, (camera, cut, level) in views.items():
        shot(s, f"option-A-{view}", camera, cut, level)


def finish(_s=None):
    """Grade every raw snapshot into outputs/<release>/renders."""
    for raw in sorted(WORK.glob("*-raw.png")):
        name = raw.name[:-len("-raw.png")]
        grade(raw, OUT / "renders" / f"{name}.jpg")
        print("render", name, flush=True)


SHEETS = ["A-100", "A-101", "A-102", "A-103", "A-201", "A-401", "A-501", "A-601"]
DRAWINGS = ["Beach Floor Plan", "Float Floor Plan", "Bath house plan", "Section A-A", "Section B-B", "Section C-C",
            "Pool edge"]
PAPER = {"A1": (841, 594), "A3": (420, 297)}


def stats(s) -> dict:
    """What the booklet counts in the model and the geometry."""
    from collections import Counter

    from kimbim import app_bridge as B
    from shapely.geometry import Polygon

    tags = Counter(r.RelatingType.Tag for e in B._model.by_type("IfcProduct") for r in e.IsTypedBy or ()
                   if r.RelatingType is not None and e.Representation)
    rooms = s.t("areas.plan", level="Beach")["rooms"]
    pools = sum((u1 - u0) * (v1 - v0) for u0, v0, u1, v1 in b.POOLS)
    u0, v0, u1, v1 = b.POOL_DECK
    return {"beach": round(Polygon(b.BEACH).area), "lawn": round(Polygon(b.LAWN).area),
            "reeds": round(Polygon(b.REEDS).area), "boardwalk": round(b.U1 - b.U0 - 4),
            "pier": 150, "bridge": round(abs(b.BRIDGE[0][1] - b.BRIDGE[1][1])), "pools": round(pools),
            "deck": round((u1 - u0) * (v1 - v0) - pools), "boom": round(sum(
                math.dist(p, q) for p, q in zip(b.BOOM, b.BOOM[1:]))),
            "house": round((b.HOUSE[2] - b.HOUSE[0]) * (b.HOUSE[3] - b.HOUSE[1])),
            "kiosks": len([r for r in rooms if r["name"] == "Kiosk"]), "lamps": tags["street_lamp_02"],
            "frames": 7, "rooms": rooms}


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
        svg_to_pdf(svg, OUT / "sheets" / f"CAP-{number} {sheet['title']}.pdf", *PAPER[sheet["paper"]], fonts)
        print("sheet", number, flush=True)
    for name in DRAWINGS:
        s.export_drawing(name, OUT / "drawings" / f"{name}.svg")
    ifc(s, OUT / "ifc" / "bahia-capurro.ifc")
    (OUT / "stats.json").write_text(json.dumps(stats(s), indent=1))


def booklet(_s=None):
    from booklet import Booklet
    import map as M  # tools/geo/map.py

    r, dr = OUT / "renders", OUT / "drawings"
    n = json.loads((OUT / "stats.json").read_text())
    style = json.loads((b.SITE / "map-style.json").read_text())
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "site-map.svg").write_text(M.render(b.site, style))
    area = lambda name: sum(x["area"] for x in n["rooms"] if x["name"] == name)

    bk = Booklet(b.IDENT, "Bahía Capurro", "Capurro, Montevideo")
    bk.cover("Bay baths", "Playa Capurro · Bahía de Montevideo · in front of Parque Capurro", r / "bath.jpg")
    bk.facts("A beach for the west of the city", [
        ("Place", "Playa Capurro, on the west side of the bay, below Parque Capurro"),
        ("Beach", f"{n['beach'] / 10000:.1f} ha of sand, {n['boardwalk']} m long, 20 to 100 m deep"),
        ("Bath", f"Two filtered pools, {n['pools']} m², on a floating deck 60 m out in the bay"),
        ("Wetland", f"{n['reeds']:,} m² of planted reeds and a {n['boom']} m floating boom"),
        ("Pier", f"{n['pier']} m towards the Cerro, with a shaded head"),
        ("Bath house", f"{n['house']:,} m²: changing rooms, showers, toilets, first aid, {n['kiosks']} kiosks"),
        ("Lawn", f"{n['lawn']:,} m² for concerts and large events, with a stage"),
        ("Crossing", f"A {n['bridge']} m footbridge with a lift from Parque Capurro"),
    ], WORK / "site-map.svg", text=[
        "Capurro was the city's favourite beach a century ago. Today the motorway cuts the neighbourhood off "
        "from its bay, and the streams bring floating waste to a narrow strip of sand.",
        "The proposal gives the west of the city a beach day again: clean water to swim in, shade, a pier, "
        "and a safe way across the motorway."])
    bk.timeline("A bathing place on the bay", [
        {"year": "1870", "text": "The horse tram reaches Capurro; families come out from the city to bathe."},
        {"year": "1900", "text": "The first bath house opens, with a large terrace out over the water."},
        {"year": "1910", "text": "Parque Capurro opens above the beach, with terraces, kiosks and a skating rink."},
        {"year": "1930s", "text": "Industry grows round the bay; bathers move to the beaches in the south and east."},
        {"year": "1980", "text": "The new motorway takes the park's esplanade and cuts it off from the shore."},
        {"year": "Bay baths", "text": "A filtered bath in the bay, a reed edge, a pier and a bridge over the motorway.",
         "now": True, "image": r / "aerial.jpg"},
    ])
    bk.chapter("01", "Clean water first", [
        "Floating waste from the Pantanoso and the Miguelete gathers in the west corner of the beach, where "
        "the port fill meets the sand. A floating boom steers it into a planted reed edge.",
        "The reeds catch the waste and clean the water as it passes. Local cooperatives empty the boom and sort "
        "what they collect in a small hut on the beach. A boardwalk crosses the reeds."],
        r / "wetland.jpg", "The reed edge and its boardwalk, in the west corner")
    bk.drawing("The beach", "Plan · 1:1000", dr / "Beach Floor Plan.svg", [
        "The reed edge and the floating boom",
        "The sorting hut",
        "The footbridge and its lift",
        "The pier towards the Cerro",
        "The boardwalk along the whole beach",
        "The floating walkway",
        "The harbour bath",
        "The lawn and the stage",
        "The bath house and kiosks"])
    bk.chapter("02", "A bath in the bay", [
        "The bay water is not always safe to swim in. The harbour bath is: a timber deck that floats 60 m out, "
        "round two pools of filtered water, one 30 × 20 m for swimming and one for children.",
        "A floating walkway joins the bath to the beach. The deck has loungers, shade sails and a lifeguard "
        "cabin. On a clear day, people swim with the Cerro and the port in view."],
        r / "bath.jpg", "On the deck of the harbour bath")
    bk.drawing("Harbour bath", "Plan · 1:250", dr / "Float Floor Plan.svg", [
        "The main pool, 30 × 20 m",
        "The children's pool",
        "The lifeguard cabin",
        "Shade sails",
        "The floating walkway to the beach"])
    bk.image(r / "beach.jpg", "The beach in the evening, looking west towards the pier and the Cerro.")
    bk.chapter("03", "A pier towards the Cerro", [
        f"A timber pier runs {n['pier']} m out into the bay, straight towards the Cerro. It is for walking, "
        "fishing and watching the sun set behind the hill.",
        "At its head, a shaded platform with benches. The pier starts from the boardwalk, so it is step-free "
        "from the Rambla to the end."],
        r / "pier.jpg", "From the pier head, looking back at the beach")
    bk.drawing("Section C-C", "Along the pier · 1:250", dr / "Section C-C.svg", [
        "The pier head and its canopy",
        "The pier on timber piles, 2.3 m over the water",
        "The water's edge",
        "The boardwalk and the sea wall"])
    bk.drawing("Bath house", "Plan · 1:200", dr / "Bath house plan.svg", [
        "Lifeguards and store",
        "Changing rooms",
        "Showers",
        "Toilets",
        "First aid",
        "Three cooperative kiosks",
        "The covered porch towards the beach"])
    bk.chapter("04", "Across the motorway", [
        "Since 1980 the motorway has stood between Parque Capurro and its beach. A footbridge now crosses it "
        "from the park's bank, at its own level, to a stair and a lift on the sand.",
        "The bridge lands next to the reed edge and the boardwalk, so the park and the beach become one place "
        "again."],
        r / "bridge.jpg", "The footbridge from Parque Capurro")
    bk.drawing("Section A-A", "Through the footbridge · 1:250", dr / "Section A-A.svg", [
        "Parque Capurro's bank",
        "The footbridge, 6 m over the road",
        "The motorway and the Rambla",
        "The stair and lift tower",
        "The beach and the bay"])
    bk.drawing("Section B-B", "Through the bath · 1:250", dr / "Section B-B.svg", [
        "The Rambla",
        "The lawn",
        "The beach",
        "The floating walkway",
        "The harbour bath and its pools"])
    bk.drawing("Pool edge", "1:50", dr / "Pool edge.svg", [
        "Timber pontoon deck, 500 mm",
        "Pool wall, tiled",
        "Filtered pool water",
        "The bay"])
    bk.compare("Where to swim", "The same two views of each design. The floating bath was chosen.", [
        {"images": [r / "option-A-aerial.jpg", r / "option-A-shore.jpg"], "name": "A floating harbour bath",
         "text": "Filtered pools in the bay, safe to swim in on any day.", "pick": True},
        {"images": [r / "option-B-aerial.jpg", r / "option-B-shore.jpg"], "name": "A sea pool at the shore",
         "text": "A walled pool filled by the bay; only as clean as the bay."}])
    bk.multiples("A day on the beach", "From the morning swim to the evening concert.", [
        (r / "kiosks.jpg", "Kiosks", "Three kiosks run by the local cooperatives, with tables on the sand."),
        (r / "lawn.jpg", "The lawn", "Room for concerts and the large events the city plans."),
        (r / "boardwalk.jpg", "The boardwalk", "Timber along the whole beach, with lamps for the evening."),
        (r / "aerial.jpg", "From the bay", "The bath, the beach, the pier and the reed edge.")])
    bk.figures("In numbers", [
        (f"{n['pools']}", "m²", "of filtered pools in the bay"),
        (f"{n['boardwalk']}", "m", "of boardwalk"),
        (f"{n['reeds']:,}", "m²", "of reed edge"),
        (f"{n['kiosks']}", "", "cooperative kiosks")],
        [("Changing rooms", f"{area('Changing room'):,.0f} m²"), ("Showers", f"{area('Showers'):,.0f} m²"),
         ("Toilets", f"{area('Toilets'):,.0f} m²"), ("First aid", f"{area('First aid'):,.0f} m²"),
         ("Lifeguards", f"{area('Lifeguards'):,.0f} m²"), ("Kiosks", f"{area('Kiosk'):,.0f} m²"),
         ("Lawn", f"{n['lawn']:,} m²"), ("Pool deck", f"{n['deck']:,} m²")],
        r / "aerial.jpg")
    bk.closing("Bahía Capurro", "A beach day again, for the west of the city.", r / "pier.jpg")
    pdf = bk.write(OUT / "Bahía Capurro - Bay baths.pdf", WORK)
    print("booklet", pdf, flush=True)


MODEL_STEPS = {"renders": renders, "options": options, "exports": exports}
FILE_STEPS = {"finish": finish, "booklet": booklet}

if __name__ == "__main__":
    steps = sys.argv[1:]
    if any(st in MODEL_STEPS for st in steps):
        from nbkit import Studio
        with Studio("bahia-capurro", "Bahía Capurro") as studio:
            for step in steps:
                MODEL_STEPS[step](studio)
    else:
        for step in steps:
            FILE_STEPS[step]()
