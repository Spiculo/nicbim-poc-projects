"""Plaza Independencia: the views and the booklet of revision C2.

    pixi run python -I projects/plaza-independencia/scripts/book.py views        writes render.json and views.json
    pixi run python tools/render/render.py projects/plaza-independencia          renders them
    pixi run python -I projects/plaza-independencia/scripts/book.py booklet      prints the PDF

The IFC of the plaza and of option B, the drawings and the sheets come from outputs.py exports."""
import json
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT / "tools" / "nbkit"), str(ROOT / "tools" / "render"), str(ROOT / "tools" / "geo")]
import build as b  # noqa: E402

RELEASE = os.environ.get("RELEASE", "concept-v2")
OUT = b.PROJECT / "outputs" / RELEASE
F = b.F


def views():
    from views import Views
    V = Views(F, b.ANGLE, b.IDENT["colors"]["dark"], sky=b.IDENT["colors"]["light"])
    cams = json.loads((b.PROJECT / "site" / "cameras.json").read_text())
    names = [k.split(" / ")[1] for k in cams if k.startswith("view / ") and k not in ("view / aerial", "view / north")]
    V.rooms(b.PROJECT, **{k: "view / " + k for k in names})
    V.cam("aerial", (70, -165), 150, (-4, -4), 0, 46)
    V.cam("frame", (41.5, -27.0), 1.7, (52.0, -38.5), 1.5, 66)
    V.cam("north", (66.0, 40.4), 1.65, (16.0, 34.6), 1.8, 62)
    V.cam("evening", (-63.4, 40.6), 1.7, (-20.0, 33.0), 1.9, 62)
    V.cam("lift", (-8.6, -4.0), b.COURT + 1.65, (-15.2, 15.0), b.COURT + 2.6, 74)
    V.plan("plan", 0, 30, (-104, -62, 104, 62), page=(420, 261), scale=500, sun=[300, 50])
    V.plan("plan-shade", 0, 2.6, (-62, -46, -18, -27), page=(420, 172), scale=100, sun=[300, 50])
    V.plan("plan-court", b.COURT, 2.0, (-49, -20, 22, 21), page=(420, 172), scale=250, level="Mausoleum")
    V.axon("axon", {"Mausoleum": -52, "Toilets": -52, "Ground": 0}, (-4, 0, -20), 240, look=(-68, 34), shift=(0, -12))
    V.wide("city", (0, 0), 283, 400, 210, 10, 62, side=30)
    V.section("section-long", (-104, 0.4), (104, 0.4), (-12, 40), page=(420, 126), soil=True, scale=500, shift=(0, -10))
    V.section("section-cross", (-10.8, -62), (-10.8, 62), (-12, 30), page=(420, 150), soil=True, scale=300, shift=(0, -14))
    V.save(b.PROJECT, "plaza-independencia.ifczip", RELEASE, sun=[295, 36], ground="asphalt_02", clear=[[[-100.59, -13.04], [-87.63, -11.98], [-89.02, 4.96], [-101.97, 3.91]]])
    p = b.PROJECT / "render.json"
    job = json.loads(p.read_text())
    job["scenes"] = [{"ifc": "plaza-independencia-option-B.ifczip", "views": {"option-b": dict(job["views"]["aerial"]), "option-b-axis": dict(job["views"]["axis"])}}]
    p.write_text(json.dumps(job, indent=1) + "\n")
    print(len(V.views) + 2, "views")


def booklet():
    from booklet import Booklet
    from linework import Lines
    from detail import Detail
    from views import places
    L, P = Lines(F, b.ANGLE, OUT / "drawings"), places(b.PROJECT, b.G)
    r, fr = OUT / "renders", json.loads((b.PROJECT / "views.json").read_text())
    n = len(b.FRAMES)
    shade = n * 6.2 * 4.4
    bk = Booklet(b.IDENT, "Plaza Independencia", "Ciudad Vieja, Montevideo")
    bk.cover("A plaza of shade", "Plaza Independencia, between Ciudad Vieja and Avenida 18 de Julio, Montevideo", r / "shade.jpg")
    bk.split("The city's main plaza", [
        "Plaza Independencia joins the old city and the new. New presidents take office here, and big marches end here. On an ordinary day people cross it fast: the paving is hot and there is little shade.",
        "The proposal keeps the plaza as it is and repairs it. It adds shade and seats along the two long sides, level crossings, and a step-free way to the mausoleum."],
        r / "aerial.jpg", size=126, facts=[
            ("Laid out", "1837, by Carlo Zucchi"), ("Gardens", "1905, by Charles Thays"), ("Monument", "José Artigas, by Angelo Zanelli, 1923"), ("Mausoleum", "1977, under the monument"),
            ("New shade", f"{n} free-standing frames, {shade:,.0f} m²"), ("Foundations", "None"), ("Protection", "Monument, axes, palms, fountains and kiosks stay in place")])
    bk.places(r / "city.jpg", fr["city"], [((43, 50), "Plaza Independencia"), ((*P["Teatro Solís"], 24), "Teatro Solís"), ((*P["Ciudad Vieja"], 30), "Ciudad Vieja"), ((*P["Port"], 12), "Port")])
    bk.mosaic([
        {"area": "1 / 1 / 3 / 2", "image": r / "gate.jpg", "caption": ("Puerta de la Ciudadela", "all that stands of the citadel")},
        {"number": "1746", "what": "Work starts on the Spanish citadel.", "tone": "light"},
        {"number": "1837", "what": "Carlo Zucchi lays out a plaza on the citadel's ground.", "tone": "a2"},
        {"number": "1905", "what": "Charles Thays plants gardens, fountains and palms.", "tone": "a1"},
        {"number": "1923", "what": "Zanelli's monument to Artigas opens in the middle.", "tone": "dark"},
        {"number": "1977", "what": "The mausoleum opens under the monument.", "tone": "light"},
        {"number": "Now", "what": "Shade and seats on the long sides; the axis stays open.", "tone": "a2"}], columns="1.3fr 1fr 1fr 1fr")
    bk.strips("Keep the centre, use the edges", "Nothing new stands on the axis from 18 de Julio to the gate, or on the cross axis.", [
        (r / "plan.jpg", fr["plan"], "The plaza", [((-1, -1), "Monument"), ((-34.6, 9), "Skylight"), ((-41, -37), "Shade"), ((44, -37), "Shade"), ((-45, 38), "Shade"), ((44, 38), "Shade"), ((-60, 17), "Fountain"),
                                                    ((-80.3, 17), "Kiosk"), ((82.6, -15), "Kiosk"), ((-97, -10), "Gate"), ((-70, -44), "Toilets"), ((92, 8), "18 de Julio"), ((-15, 20.5), "Lift")])])
    svg, f = L.plan("Ground Floor Plan", (-104, -62, 104, 62), page=(420, 297), scale=500)
    bk.linework([{"svg": svg, "frame": f, "bar_at": (13, 10), "name": "Ground floor", "name_at": (13, 9), "north": b.ANGLE, "labels": [
        ((-60, 17), "Fountain"), ((60, 17), "Fountain"), ((-60, -17), "Fountain"), ((60, -17), "Fountain"), ((-41, -41.5), "Four frames"), ((44, -41.5), "Four frames"), ((-45, 42), "Four frames"), ((44, 42), "Four frames")]}], tone="mid")
    bk.strips("", "", [(r / "plan-shade.jpg", fr["plan-shade"], "Four of the sixteen frames", [((-57, -37), "Tables"), ((-51.5, -37), "Tree"), ((-46, -39.4), "Granite bench"), ((-35, -34.6), "Granite bench")])], head=False,
              row=[(r / "under.jpg", ("Under the slats", "a broken shade, like the palms")), (r / "north.jpg", ("North side", "room to walk beside the seats"))])
    s, f = L.section("Shade section", (49, -41.6), (49, -32.4), (-.7, 4.4), page=(310, 170), scale=25, shift=(0, -8))
    d = Detail((-1.2, -.62, 1.9, .65), page=(310, 127), scale=10)
    d.rect(-1.3, -.15, 2.0, 0, "Granite")
    d.rect(-1.3, -.70, 2.0, -.15, "Earth")
    d.rect(-.30, 0, .30, .45, "Pale granite", new=True)
    for k in range(5):
        d.rect(-.27 + k * .11, .45, -.17 + k * .11, .51, "Oak", new=True)
    d.rect(-.05, .51, .05, .70, "Steel", new=True)
    d.line((1.15, 0), (1.15, .43), new=False)
    d.line((1.60, 0), (1.60, .43), new=False)
    d.rect(1.10, .43, 1.65, .46, "Timber")
    d.size(-.30, .30, -.25, "0.60")
    bk.linework([{"svg": s, "frame": f, "at": (110, 0), "name": "One frame", "name_at": (123, 13), "bar_at": (330, 282), "marks": [(4.6, 3.42), (2.65, 2.0), (6.55, .25), (4.6, .95)]},
                 {"svg": d.svg(), "frame": d.frame, "at": (110, 170), "tone": "mid", "name": "The bench holds it down", "name_at": (123, 176), "bar_at": (123, 9), "first": 5, "marks": [(.18, .20), (.0, .62), (-.8, -.075), (.9, -.4)]}],
                tone="light", title="Held by its own weight", head=(13, 13, 86), head_tone="dark", blocks=[("dark", (0, 0, 110, 297), "")], notes=[
                    "Timber slats, 140 mm deep: shade at noon, light in the morning", "Steel posts, 100 mm, painted ochre", "Benches of pale granite with an oak seat", "Tables that can move",
                    "Granite blocks: most of the 95 kN of each frame", "The post stands on the block, not in the ground", "Paving of the plaza, whole", "Remains of the citadel, not touched"])
    bk.mosaic([
        {"area": "1 / 1 / 3 / 3", "image": r / "frame.jpg", "caption": ("Shade that stands on its own", "nothing is dug, nothing is fixed to the plaza")},
        {"number": "95", "unit": "kN", "what": "the weight of one frame with its two granite benches", "tone": "a1"},
        {"number": "14", "unit": "kN", "what": "the wind's pull on it in a storm", "tone": "light"},
        {"number": "0", "what": "foundations over the remains of the citadel", "tone": "light"},
        {"number": "0", "what": "bolts in the paving: a crane sets each part down, and can take it out", "tone": "a2"},
        {"area": "3 / 1 / 4 / 5", "title": "Built in stages, with the plaza open", "tone": "dark", "facts": [
            ("First", "Paving repaired stone by stone, ramps at four crossings, new column lamps, fountains running again"),
            ("Second", "Frames and trees, one side at a time, made in a workshop and set down by crane from the street"),
            ("Third", "The old toilets reopened, a small pavilion with two accessible toilets"),
            ("Last", "The lift to the mausoleum, once the heritage commission approves its place")]}],
        columns="1fr 1fr .8fr .8fr", rows="1fr 1fr .82fr")
    bk.mosaic([
        {"area": "1 / 1 / 3 / 2", "image": r / "monument.jpg", "caption": ("Artigas", "the monument, its court and the skylight stay as they are")},
        {"image": r / "fountain.jpg", "caption": ("Fountains", "four, repaired and running")},
        {"image": r / "kiosk.jpg", "caption": ("Kiosks", "both kept, coffee and flowers")}], columns="1.4fr 1fr")
    bk.axon("What lies under the plaza", r / "axon.png", fr["axon"], tone="mid", size=118, text=["The crypt and its court of 1977 lie below Artigas, seven metres down. The old public toilets lie below the south-west corner."], labels=[
        ((-1, 0, 19, "Ground"), "Artigas"), ((-94, -8, 13, "Ground"), "Gate"), ((-34, 0, -1, "Mausoleum"), "Crypt"), ((-1, 0, -1, "Mausoleum"), "Court"), ((-70, -44, 1, "Toilets"), "Old toilets")])
    bk.strips("", "", [(r / "plan-court.png", fr["plan-court"], "Mausoleum", [((-22, 0), "Crypt"), ((-35.2, 6.6), "Urn, under the skylight"), ((0, -8), "Court"), ((8, 13.6), "Stair"), ((8, -14), "Stair"), ((-13, 17), "Lift")])], head=False,
              row=[(r / "court.jpg", ("Down to the court", "the two granite stairs stay")), (r / "lift.jpg", ("Lift", "in the corner of the court, away from the doors")), (r / "crypt.jpg", ("Crypt", "kept in every part"))])
    bk.strips("One level for everyone", "Ramps at four crossings, a level floor from street to street, and a lift to the court.", [
        (r / "section-cross.jpg", fr["section-cross"], "Across the plaza", [((25, 5.4), "Shade"), ((62, 16), "Monument"), ((95, 5.4), "Shade"), ((62, -5), "Court")]),
        (r / "section-long.jpg", fr["section-long"], "Along the axis", [((8, 11), "Gate"), ((69, 4), "Skylight"), ((75, -4.6), "Crypt"), ((104, 16), "Monument"), ((196, 6), "18 de Julio")])][::-1])
    s, f = L.section("Section A-A", (-104, .4), (98, .4), (-10.5, 24.5), page=(420, 70), scale=500, earth=True, voids=[(57, 107, -7, 0)])
    s2, f2 = L.section("Section B-B", (-10.8, -56), (-10.8, 56), (-10.5, 16.5), page=(420, 90), scale=300, earth=True, voids=[(42, 77, -7, 0)])
    bk.linework([{"svg": s, "frame": f, "at": (0, 0), "name": "Along the axis", "name_at": (13, 9), "bar_at": (90, 285)}, {"svg": s2, "frame": f2, "at": (0, 70), "name": "Across the axis", "name_at": (13, 79), "bar_at": (90, 215)}],
                tone="dark", title="Low, light and in line", head=(13, 173, 116), head_tone="a1", blocks=[("a1", (0, 160, 140, 137), "")],
                text="Every frame is 3.5 m high, below the crowns of the palms, so the monument and the gate stay in view.",
                pictures=[(r / "axis.jpg", ("From 18 de Julio", "the view to the gate stays open"), (140, 160, 280, 137))])
    bk.split("Why not one large canopy", [
        "A single canopy of 64 × 44 m over the centre gives more shade at once. It hides the monument from both ends of the axis.",
        "It also needs eight columns with deep foundations, in the ground over the citadel and beside the crypt."],
        r / "option-b.jpg", side="left", size=112, tone="a1", caption="The canopy that was studied and set aside")
    bk.mosaic([
        {"area": "1 / 1 / 3 / 3", "image": r / "toilets.jpg", "caption": ("Toilets", "a pavilion on the level, and the old rooms below")},
        {"number": str(n), "what": "shade frames with granite benches", "tone": "a1"},
        {"number": f"{shade:,.0f}", "unit": "m²", "what": "of new shade", "tone": "light"},
        {"number": "4", "what": "fountains running again", "tone": "light"},
        {"number": "4", "what": "crossings without a kerb", "tone": "a2"},
        {"area": "3 / 1 / 4 / 5", "title": "What stays, what is new", "tone": "dark", "facts": [
            ("Kept", "Paving pattern, lawns, palms, fountains, kiosks, monument, mausoleum, gate"),
            ("New", "Ochre steel frames with timber slats, granite benches, trees between the frames"),
            ("Light", "Plain column lamps with shielded light, warm and low"),
            ("Care", "Frames, tables and lamps can all be repaired or replaced one by one")]}],
        columns="1fr 1fr .8fr .8fr", rows="1fr 1fr .82fr")
    bk.closing("Plaza Independencia", "A plaza to cross, and now a plaza to stay.", r / "evening.jpg", credit="Surroundings: IDEuy, national aerial survey 2017-2018, © OpenStreetMap contributors, and Microsoft building footprints (ODbL)")
    print("booklet", bk.write(OUT / "Plaza Independencia - A plaza of shade.pdf", OUT / "_work"), len(bk.pages), "pages")


if __name__ == "__main__":
    for step in sys.argv[1:]:
        {"views": views, "booklet": booklet}[step]()
