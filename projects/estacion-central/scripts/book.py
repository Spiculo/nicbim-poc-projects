"""Estación Central: the views and the booklet of revision C2.

    pixi run python -I projects/estacion-central/scripts/book.py views      writes render.json and views.json
    pixi run python tools/render/render.py projects/estacion-central        renders them
    pixi run python -I projects/estacion-central/scripts/book.py booklet    prints the PDF

The IFC, the drawings and the sheets come from outputs.py exports."""
import json
import math
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT / "tools" / "nbkit"), str(ROOT / "tools" / "render"), str(ROOT / "tools" / "geo")]
import build as b  # noqa: E402

RELEASE = os.environ.get("RELEASE", "concept-v2")
OUT = b.PROJECT / "outputs" / RELEASE
F, W, L, LV = b.F, b.W, b.L, dict(b.LEVELS)


def views():
    from views import Views
    V = Views(F, b.ANGLE, b.IDENT["colors"]["dark"], sky=b.IDENT["colors"]["light"])
    A = json.loads((b.PROJECT / "site" / "cameras.json").read_text()) if (b.PROJECT / "site" / "cameras.json").exists() else {}

    def room(name, key, ev=0.0, **k):
        V.views[name] = {**{q: A[key][q] for q in ("eye", "target", "fov", "interior")}, "ev": ev, **k}

    V.cam("aerial", (-115, 230), 95, (W / 2, 70), 4, 42)
    V.cam("park", (39.0, 27.0), 1.7, (40.0, 120.0), 6.5, 66)
    V.cam("park-south", (45.6, 118.0), 1.7, (42.0, 40.0), 6.0, 66)
    V.cam("stage", (56.5, 106.0), 1.7, (50.0, 136.0), 3.0, 62)
    V.cam("market", b.G(33.64, -44.06), 1.7, b.G(32.94, 38.13), 3.6, 64, interior=True, lights=60, light_step=4)
    V.cam("plaza", (39.5, 176.0), 1.7, (41.5, 149.0), 7.5, 80)
    V.cam("la-paz", (-22.0, -21.0), 1.7, (46.0, 0.0), 8.5, 66)
    V.cam("clock", (41.0, -30.0), 1.7, (42.0, 0.0), 12.5, 74)
    V.cam("arch-over", (175, -75), 78, (44, 66), 4, 42)
    room("market-north", "Ground / Market hall", .3)
    room("hall", "Ground / Civic hall", .55)
    room("cafe", "Ground / Café", .55)
    room("bike", "Ground / Bike hub", .55)
    room("workshop", "Ground / Workshop", .55)
    room("studio", "Level 1 / Tech studio", .55)
    room("coworking", "Level 1 / Co-working", .55)
    room("reading", "Level 1 / Reading room", .55)
    room("kitchen", "Level 1 / Market kitchen", .55)
    room("office", "Level 1 / Producers' office", .55)
    room("training", "Level 2 / Training room", .55)
    room("gallery", "Level 1 / Gallery", .55)
    V.plan("plan-ground", 0, 1.3, (-6, -7, W + 6, L + 7), turn=90, free=(0, 0, 100, 0), scale=500, ev=1.0)
    V.axon("axon", {"Ground": 0, "Level 1": 26, "Level 2": 46, "Roof": 64}, (W / 2, L / 2, 46), 285, look=(-60, 28), shift=(36, 0),
           names={"Iron rib": 26, "Shed roof": 86, "Shed skylight": 96, "Lunette": 26, "Gable wall": 46, **{f"Curtain wall {q}": 26 for q in ("mullion", "top rail", "bottom rail")}})
    V.wide("city", (W / 2, L / 2), 325, 430, 190, 10, 60, side=70)
    V.section("section-cross", (-12, 62), (W + 12, 62), (-1.5, 27), page=(420, 128), soil=True, scale=250, shift=(0, -6))
    V.section("section-long", (42, L + 28), (42, -28), (-1.5, 31), page=(420, 126), soil=True, scale=500, shift=(0, -10))
    V.section("elevation", (-10, -7.4), (W + 10, -7.4), (-1.5, 33), page=(420, 160), soil=True, scale=250, shift=(0, -4))
    clear = [[F(-4, -4), F(W + 4, -4), F(W + 4, L + 3), F(-4, L + 3)]]
    V.save(b.PROJECT, "estacion-central.ifczip", RELEASE, sun=[300, 40], clear=clear, ground="gravel_concrete_03",
           surfaces={"Soil": {"texture": "leafy_grass", "size": 3.0, "colour": [.33, .36, .20], "tint": 0.0, "bump": .8, "rough": .95}})
    print(len(V.views), "views")


def booklet():
    from booklet import Booklet
    from linework import Lines
    from detail import Detail
    from views import places
    D, P = Lines(F, b.ANGLE, OUT / "drawings"), places(b.PROJECT, b.G)
    r, fr = OUT / "renders", json.loads((b.PROJECT / "views.json").read_text())
    areas = json.loads((OUT / "areas.json").read_text())
    rooms = [x for lv in areas.values() for x in lv["rooms"]]
    total = lambda *n: f"{sum(x['area'] for x in rooms if x['name'] in n):,.0f}"  # noqa: E731
    count = lambda n: str(len([x for x in rooms if x["name"] == n]))  # noqa: E731
    park = (b.ARC[1] - b.ARC[0]) * (L - b.HEAD)
    plaza = (84.0 + 22.0) * (205.0 - L) + (W + 11.5) * 20.3
    bk = Booklet(b.IDENT, "Estación Central", "La Aguada, Montevideo")
    bk.cover("The station returns", "Estación Central General Artigas, La Paz and Paraguay, La Aguada, Montevideo", r / "park.jpg")
    bk.split("The city's covered room", [
        "The Estación Central was the country's largest railway station. The last trains left in 2003, and the building stood empty "
        "for more than twenty years. In 2026 the State recovered it.",
        "The proposal opens it to the city: a market, workshops, a civic hall and, under the great arch, a covered park."],
        r / "aerial.jpg", size=124, facts=[
            ("Built", "1893 to 1897, engineer Luigi Andreoni"), ("Station", f"{W:.0f} × {L:.0f} m"), ("Main arch", "47 m clear span, 24.5 m high"),
            ("Covered park", f"{park:,.0f} m²"), ("Market hall", f"{total('Market hall')} m²"),
            ("Work", f"{count('Workshop')} workshops, {count('Tech studio')} tech studios"), ("New plazas", f"{plaza:,.0f} m²")])
    bk.places(r / "city.jpg", fr["city"], [((35, 45), "Estación Central"), ((58, 30), "Rail yard"), ((14, 36), "Port"), ((*P["Torre Antel"], 150), "Torre Antel"), ((8, 22), "Bay of Montevideo")])
    bk.mosaic([
        {"area": "1 / 1 / 3 / 3", "image": r / "clock.jpg", "caption": ("La Paz", "the arcade and the clock pavilion")},
        {"number": "1893", "what": "First stone of the new station of the Central Uruguay Railway, on 27 August.", "tone": "light"},
        {"number": "1897", "what": "The station opens: a headhouse on La Paz and an iron arch over four platforms and seven tracks.", "tone": "a1"},
        {"number": "2003", "what": "The last trains leave for a new terminal further north. The station closes.", "tone": "dark"},
        {"number": "2026", "what": "After twenty years of legal disputes, the State recovers the building.", "tone": "a2"}],
        columns="1fr 1fr .8fr .8fr")
    bk.plan("Ground floor", r / "plan-ground.jpg", fr["plan-ground"], size=100, notes=[
        "Arcade on La Paz, fifteen arches", "Civic hall in the old booking hall", "Café", "Bike hub, toilets and first aid",
        "Market hall, open to Paraguay and to the park", "Eight workshops, each with a door to Río Negro and one to the park",
        "Gardens between the old platforms", "Playground", "Stage", "Track 1, kept for a future stop", "Stairs and lifts in the four towers", "Platform plaza"],
        marks=[(28, 2.5), (42, 11), (22, 10), (69, 11), (74, 70), (9, 70), (37, 60), (52, 62), (52, 134), (24, 90), (6, 6), (57, 152)], angle=90 + b.ANGLE)
    bk.split("A park under the arch", [
        "The arch stays as Andreoni built it: sixteen iron ribs and a skylight 130 m long. The track beds become gardens, a playground and a "
        "stage. The stone platforms stay as the paths between them.",
        "Boardwalks cross the gardens every 24 m, so every route is step-free: from the market to the workshops, and from La Paz to the bay."],
        r / "park-south.jpg", side="bottom", size=64, tone="dark")
    bk.mosaic([
        {"area": "1 / 1 / 2 / 3", "image": r / "market.jpg", "caption": ("Market hall", "three rows of stalls under the old timber roof")},
        {"title": "A market on Paraguay", "tone": "a1", "text": [
            "The middle floor of the east nave goes, so the hall rises to the old roof. Local producers sell fruit, vegetables, bread, cheese and fish.",
            "Wide doors open to Paraguay on one side and to tables under the arch on the other."]},
        {"image": r / "kitchen.jpg", "caption": ("Market kitchen", "classes and dinners over the hall")},
        {"image": r / "office.jpg", "caption": ("Producers' office", "over the north end")},
        {"image": r / "stage.jpg", "caption": ("Stage", "the north end of the park")}], columns="1fr 1fr 1fr", rows="1.45fr 1fr")
    bk.mosaic([
        {"title": "Work in the old offices", "tone": "dark", "text": [
            "The west nave holds eight workshops for makers, repairers and craftspeople. Each one opens to Río Negro and to the park.",
            "Above them, tech studios for young companies share meeting rooms, a co-working floor and a public reading room."]},
        {"image": r / "workshop.jpg", "caption": ("Workshop", "about 260 m² with its own street door")},
        {"image": r / "studio.jpg", "caption": ("Tech studio", "level 1, over the workshops")},
        {"image": r / "coworking.jpg", "caption": ("Co-working", "a desk for a day or a month")},
        {"image": r / "reading.jpg", "caption": ("Reading room", "open to everyone")},
        {"image": r / "training.jpg", "caption": ("Training room", "level 2")}], columns="1fr 1fr 1fr")
    plans = []
    for k, (lv, tone, labels) in enumerate((
            ("Level 1", "a1", [((9, 40), "Tech studio"), ((9, 70), "Tech studio"), ((9, 100), "Tech studio"), ((42, 9), "Gallery"), ((22, 13), "Reading"), ((64, 13), "Co-working"), ((74, 27), "Kitchen"), ((74, 138), "Producers"), ((74, 78), "Open to\nthe market")]),
            ("Level 2", "light", [((22, 10), "Events"), ((62, 10), "Training"), ((42, 80), "Over the park")]))):
        svg, f = D.plan(f"{lv} Floor Plan", (0, 0, W, b.L), page=(210, 297), scale=600)
        plans.append({"svg": svg, "frame": f, "at": (210 * k, 0), "tone": tone, "name": lv, "name_at": (210 * k + 13, 9), "bar": k == 0, "bar_at": (13, 9), "labels": labels})
    bk.linework(plans, tone="light")
    bk.mosaic([
        {"area": "1 / 1 / 3 / 2", "image": r / "hall.jpg", "caption": ("Civic hall", "assemblies, concerts and weddings in the old booking hall"), "at": "40% 50%"},
        {"image": r / "cafe.jpg", "caption": ("Café", "between the arcade and the park")},
        {"image": r / "bike.jpg", "caption": ("Bike hub", "racks and repairs at the corner of Paraguay")}], columns="1.3fr 1fr")
    bk.axon("Lift the roof off", r / "axon.png", fr["axon"], tone="mid", size=112, text=["The arch carries itself, so everything below it can change. Two naves and a headhouse hold the rooms; the park lies between them."], floors=[
        ((W / 2, 90, 24, "Shed roof"), "Arch", "Zinc and glass on sixteen iron ribs"), ((W, 90, LV["Roof"], "Roof"), "Naves", "Timber and slate roofs, kept"), ((W, 60, LV["Level 1"], "Level 1"), "Level 1", "Studios, co-working, kitchen"), ((W, 60, 0, "Ground"), "Ground", "Market, workshops, civic hall, park")])
    bk.strips("One room, 47 metres wide", "The naves carry the work and the market. The arch between them covers the park, without columns.", [
        (r / "section-cross.jpg", fr["section-cross"], "Across the park", [((21, 3), "Workshops"), ((21, 9), "Tech studios"), ((54, 3.4), "Park"), ((86, 5), "Market hall")]),
        (r / "section-long.jpg", fr["section-long"], "From the bay to La Paz", [((12, 4.5), "Plaza"), ((100, 16), "Arch"), ((187, 3.3), "Civic hall")])])
    bk.strips("", "", [(r / "elevation.jpg", fr["elevation"], "La Paz", [((66, 28.5), "Clock pavilion, 31 m"), ((16, 23.5), "Tower"), ((88, 23.5), "Tower")])], head=False,
              row=[(r / "la-paz.jpg", ("Forecourt", "trees, benches and lamps")), (r / "gallery.jpg", ("Gallery", "round the civic hall, level 1"))])
    s, f = D.section("La Paz elevation", (-12, -24), (96, -24), (-7, 34), page=(420, 164), scale=250, earth=True)
    s2, f2 = D.section("Paraguay elevation", (90, -6), (90, 156), (-10, 30), page=(420, 92), scale=500, earth=True)
    bk.linework([{"svg": s, "frame": f, "at": (0, 41), "name": "La Paz", "name_at": (13, 191), "bar_at": (90, 98)}, {"svg": s2, "frame": f2, "at": (0, 205), "tone": "mid", "name": "Paraguay", "name_at": (13, 283), "bar_at": (90, 11)}],
                tone="light", title="The station and its streets", head=(13, 14, 400), head_tone="dark", blocks=[("dark", (0, 0, 420, 41), "")])
    s, f = D.section("Bay section", (-8, 68), (30, 68), (-3, 26), page=(290, 184), scale=150)
    d = Detail((22.3, -1.55, 32.8, 1.27), page=(420, 113), scale=25)
    d.rect(22, -.9, 23.5, 0, "Platform stone")
    d.rect(31.1, -.9, 33, 0, "Platform stone")
    d.rect(22, -1.2, 33, -.9, "Ballast")
    d.rect(22, -1.7, 33, -1.2, "Earth")
    d.rect(23.5, -.9, 27.3, -.3, "Lawn on soil", new=True)
    d.rect(27.3, -.9, 27.55, -.02, "Concrete", new=True)
    d.rect(27.55, -.9, 30.85, -.12, "Soil and planting", new=True)
    d.rect(30.85, -.9, 31.1, -.02, "Concrete", new=True)
    d.rect(23.2, -.15, 23.9, 0, "Oak", new=True)
    for x in (24.65, 26.09):
        d.rect(x, -.33, x + .07, -.18, "Rail")
    for k in range(17):
        x, h = 27.75 + k * .185, .25 + .42 * abs(math.sin(k * 2.3))
        d.line((x, -.12), (x + .03, -.12 + h), thin=True, new=True)
        d.circle(x + .03, -.12 + h, .09 + .05 * abs(math.sin(k * 1.7)), new=True)
    d.line((31.9, 0), (31.9, .42), (32.5, .42), (32.5, 0))
    d.line((31.85, .45), (32.55, .45))
    bk.linework([{"svg": s, "frame": f, "at": (130, 0), "name": "Through the west nave", "name_at": (143, 13), "bar_at": (143, 122), "marks": [(8.2, 1.7), (17, 3.2), (17, 8.6), (17, 15.4), (31.5, 17.8)]},
                 {"svg": d.svg(), "frame": d.frame, "at": (0, 184), "tone": "mid", "name": "Between two platforms", "name_at": (13, 189), "bar_at": (13, 9), "first": 6, "marks": [(22.8, -.45), (25.4, -.6), (29.2, -.5), (24.68, -.05)]}],
                tone="light", title="The old station holds the new one", head=(13, 13, 106), head_tone="dark", blocks=[("dark", (0, 0, 130, 184), "")], notes=[
                    "Masonry of 1897, 0.6 to 0.8 m thick", "Workshop, with a door to the street and one to the park", "Tech studio", "Slate roof, kept", "The arch springs from the top of the wall",
                    "Platform stone, kept as the path", "Lawn on the track bed", "Planting in 0.8 m of soil", "Rails, left in the grass"], new="a2")
    bk.split("Plazas towards the bay", [
        "The former track land becomes the platform plaza. The old tracks run on into it as lines of trees, planted beds, benches and a long water mirror.",
        "On La Paz, the forecourt gets trees, benches and lamps, so the old entrance is a place to stay again."], r / "plaza.jpg", side="right", size=110, tone="a1")
    bk.mosaic([
        {"area": "1 / 1 / 3 / 3", "image": r / "market-north.jpg", "caption": "New work is light and can be taken away: nothing new leans on the arch"},
        {"number": "47", "unit": "m", "what": "clear span of the arch, on sixteen iron ribs", "tone": "a1"},
        {"number": f"{park:,.0f}", "unit": "m²", "what": "of covered park, open every day", "tone": "light"},
        {"number": total("Market hall"), "unit": "m²", "what": "of market hall for local producers", "tone": "light"},
        {"number": count("Workshop"), "what": "workshops on Río Negro", "tone": "a2"},
        {"area": "3 / 1 / 4 / 5", "title": "What stays, what is new", "tone": "dark", "facts": [
            ("Walls", "1897 masonry, 0.6 to 0.8 m thick, kept and repaired"),
            ("Arch", "Iron ribs kept, new zinc, new laminated glass in the skylight"),
            ("Naves", "Timber and slate roofs kept; one floor taken out over the market"),
            ("New", "Stalls, partitions, boardwalks and planters, all without new foundations in the walls")]}],
        columns="1fr 1fr .8fr .8fr", rows="1fr 1fr .82fr")
    bk.closing("Estación Central", "The station returns, as the city's covered room.", r / "arch-over.jpg",
               credit="Surroundings: IDEuy, national aerial survey 2017-2018, © OpenStreetMap contributors, and Microsoft building footprints (ODbL)")
    print("booklet", bk.write(OUT / "Estación Central - The station returns.pdf", OUT / "_work"), len(bk.pages), "pages")


if __name__ == "__main__":
    for step in sys.argv[1:]:
        {"views": views, "booklet": booklet}[step]()
