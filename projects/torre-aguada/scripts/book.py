"""Torre Aguada: the views and the booklet of revision C2.

    pixi run python -I projects/torre-aguada/scripts/book.py views        writes render.json and views.json
    pixi run python tools/render/render.py projects/torre-aguada          renders them
    pixi run python -I projects/torre-aguada/scripts/book.py booklet      prints the PDF

The IFC, the drawings and the sheets come from outputs.py exports."""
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
F, LV = b.F, b.ELEV


def views():
    from views import Views
    V = Views(F, b.ANGLE, b.IDENT["colors"]["dark"], sky=b.IDENT["colors"]["light"])
    V.rooms(b.PROJECT, **{k: "view / " + k for k in ("far", "up", "schoolyard", "passage", "roofs", "garden", "view")})
    V.views["garden"]["ev"] = -.35
    z30 = LV["Level 30"]
    V.cam("aerial", (-420, 170), 150, (-20, 77), 92, 58)
    V.cam("plaza", (-62.5, -44.0), 1.65, (-59.5, 60), 26, 72)
    V.cam("west", (-215, -150), 30, (-62, 60), 88, 58)
    s0 = b.FAC[0]                                           # the glass of the south homes of level 30, laid out in review.py
    home = dict(interior=True, lights=60, light_step=2.5, ev=.35)
    V.cam("home", (-72.1, s0 + 8.3), z30 + 1.5, (-75.6, s0 + .2), z30 + 1.0, 74, **home)
    V.cam("home-b", (-64.0, s0 + 6.4), z30 + 1.5, (-66.8, s0 + .2), z30 + 1.0, 74, **home)
    V.cam("home-c", (-76.9, s0 + 4.6), z30 + 1.5, (-79.2, s0 + .4), z30 + .9, 76, **home)
    V.cam("balcony", (-67.4, 61.7), z30 + 1.55, (-60.6, 60.9), z30 + 1.1, 78)
    V.rooms(b.PROJECT, cafe="Ground / Café", childcare="Ground / Childcare", dining="Ground / School dining room", workshop="Ground / School workshop",
            health="Ground / Health centre reception", lobby="Ground / Residents' lobby", classroom="Level 1 / Classroom", library="Level 1 / Library", physio="Level 1 / Physiotherapy",
            assembly="Level 2 / Assembly hall", tools="Level 2 / Workshop", kitchen="Level 2 / Shared kitchen",
            viewpoint="Viewpoint / Viewpoint",
            garden_room="Sky garden 3 / Sky garden")
    V.plan("plan-ground", 0, 1.3, (-94, 4, -6, 100), free=(0, 0, 104, 0), scale=400)
    V.plan("plan-homes", LV["Level 30"], 1.3, (-92, 58, -28, 87), page=(420, 172), scale=200, level="Level 30")
    V.plan("plan-garden", LV["Sky garden 3"], 1.3, (-92, 58, -28, 87), page=(420, 172), scale=200, level="Sky garden 3")
    V.axon("axon", {"Level 30": 0, "Sky garden 3": 26}, (-60, 72, LV["Level 30"] + 14), 106, look=(-60, 34), shift=(-62, -24))
    V.wide("city", (-30, 60), 205, 520, 260, 60, 62, side=-120)
    V.section("section", (-190, 66), (70, 66), (-8, 214), free=(0, 0, 150, 0), soil=True, scale=750)
    V.save(b.PROJECT, "torre-aguada.ifczip", RELEASE, glazed=["D9", "D10"], surfaces={"Terrazzo": {"texture": "terrazzo_tiles", "size": 1.6, "tint": .8, "bump": 0, "rough": .6}}, sun=[300, 38], clear=[[F(*q) for q in ((-92, 6), (-8, 6), (-8, 98), (-92, 98))]])
    print(len(V.views), "views")


def booklet():
    from booklet import Booklet
    from views import Rooms
    from linework import Lines
    from detail import Detail
    from views import places
    L, P = Lines(F, b.ANGLE, OUT / "drawings"), places(b.PROJECT, b.G)
    z30 = LV["Level 30"]
    r, fr, R = OUT / "renders", json.loads((b.PROJECT / "views.json").read_text()), Rooms(b.PROJECT, b.G)
    m2 = lambda *n: f"{R.total(*n):,.0f}"  # noqa: E731
    coop, social, market = (R.count(f"{k} home") for k in ("Cooperative", "Social rent", "Market"))
    homes, height, top = coop + social + market, round(LV["Roof"] + 3), round(LV["Viewpoint"])
    bk = Booklet(b.IDENT, "Torre Aguada", "La Aguada, Montevideo")
    bk.cover("Vertical neighbourhood", "Torre Aguada, the former rail yard between Rambla Sud América and Paraguay, La Aguada, Montevideo", r / "aerial.jpg")
    bk.split("A neighbourhood stacked in the air", [
        "North of the Estación Central the old rail yard runs towards the bay and the Antel tower: about four hectares of empty land between the port and the city.",
        "The proposal stacks a neighbourhood on one corner of it: homes of every kind round shared gardens in the air, over a school, a health centre and shops."],
        r / "far.jpg", size=126, facts=[
            ("Lot", "103 × 88 m of State rail land"), ("Tower", f"{height} m, {len(b.HOMES)} floors of homes, five sky gardens"), ("Homes", f"{homes}: {coop} cooperative, {social} social rent, {market} market"),
            ("Base", "School, childcare, health centre, shops, café"), ("Viewpoint", f"Free and open to everyone, {top} m above the yard")])
    bk.places(r / "city.jpg", fr["city"], [((*P[k], z), k) for k, z in (("Estación Central", 28), ("Palacio Salvo", 100))] + [((-60, 72, 204), "Torre Aguada")])
    bk.mosaic([
        {"area": "1 / 1 / 3 / 3", "image": r / "plaza.jpg", "caption": ("A gate on the rail land", "the tower stands over the passage")},
        {"number": "1897", "what": "The Estación Central opens. Its yard fills the land between the Rambla and Paraguay.", "tone": "light"},
        {"number": "2002", "what": "The Antel tower, by Carlos Ott, rises at the north end of the yard.", "tone": "a1"},
        {"number": "2003", "what": "The trains leave the old station. The yard falls quiet.", "tone": "dark"},
        {"number": "Now", "what": f"{homes} homes, a school, a health centre and a free viewpoint on the old yard.", "tone": "a2"}], columns="1fr 1fr .8fr .8fr")
    bk.plan("Ground floor", r / "plan-ground.jpg", fr["plan-ground"], size=104, notes=[
        "Covered passage, from the station plaza to Asunción", "Residents' lobbies, each with a lounge", "Lifts and stairs", "Café", "Bakery, bookshop, pharmacy and greengrocer", "Health centre reception",
        "Vaccination, blood tests and emergency care", "School entrance and dining room", "Schoolyard, with a gate on Paraguay", "Childcare and its garden", "Stationery shop", "Bike store and repair shop"],
        marks=[(-60, 40), (-72, 72), (-85, 72), (-72, 15), (-72, 38), (-85, 22), (-85, 49), (-35, 49), (-20, 72), (-20, 26), (-48, 31), (-85, 90)], angle=b.ANGLE)
    short = {"Health classroom": "Health class", "School stair": "Stair", "Physiotherapy": "Physio", "Head's office": "Office", "Homework club": "Homework", "Shared kitchen": "Kitchen", "Cooperative office": "Office",
             "Meeting room": "Meetings", "Waiting room": "Waiting", "Health office": "Office", "Computer room": "Computers", "Science room": "Science", "Reading room": "Reading", "Toy library": "Toys", "Tool library": "Tools"}
    base = {}
    for k, name in enumerate(("Level 1", "Level 2")):
        svg, f = L.plan(f"{name} Floor Plan", (-92, 5, -28, 99), page=(162, 246), scale=400)
        base[k] = {"svg": svg, "frame": f, "at": (95 + 163 * k, 50), "name": name, "name_at": (154 + 163 * k, 53), "bar": k == 0, "bar_at": (196, 242), "north": b.ANGLE if k else None,
                   "labels": [((-72 if q == "Corridor" else p[0], p[1]), q) for p, q in R.labels(name, 40, skip=("Corridor", "Toilets"), short=short, apart=10)]}
    bk.linework(list(base.values()), tone="mid", title="A school and a clinic under the tower", head=(13, 15, 390), head_tone="dark", blocks=[("dark", (0, 0, 420, 48), "")],
                pictures=[(r / "classroom.jpg", ("Classroom", ""), (0, 48, 92, 83)), (r / "physio.jpg", ("Physiotherapy", ""), (0, 131, 92, 83)), (r / "kitchen.jpg", ("Shared kitchen", ""), (0, 214, 92, 83))])
    bk.split("Everyday life at the door", [
        "The passage is a street under glass, between red steel frames. The café, the shops, the school and both lobbies open onto it.",
        "The school has its own entrance, its own stair to the playground on the roof, and a yard on Paraguay."],
        r / "passage.jpg", side="bottom", size=66, tone="a1")
    bk.mosaic([
        {"area": "1 / 1 / 2 / 3", "image": r / "schoolyard.jpg", "caption": ("Schoolyard", "on Paraguay, beside the childcare garden")},
        {"image": r / "classroom.jpg", "caption": ("Classroom", f"{R.count('Classroom')} on two floors")},
        {"image": r / "childcare.jpg", "caption": ("Childcare", "on the ground floor, with its own garden")},
        {"image": r / "dining.jpg", "caption": ("School dining room", "on the yard")},
        {"image": r / "library.jpg", "caption": ("School library", "level 1")}], columns="1fr 1fr 1fr", rows="1.3fr 1fr")
    bk.mosaic([
        {"title": "Open to the neighbourhood", "tone": "dark", "text": [
            "The west bar holds the health centre: reception, vaccination and emergency care on the ground floor, eight small clinics and physiotherapy above.",
            "The cooperatives run level 2: an assembly hall, a kitchen, workshops, a tool library and a homework club."]},
        {"image": r / "health.jpg", "caption": ("Health centre", "reception")},
        {"image": r / "cafe.jpg", "caption": ("Café", "on the passage")},
        {"image": r / "assembly.jpg", "caption": ("Assembly hall", "for the cooperatives")},
        {"image": r / "tools.jpg", "caption": ("Workshop", "with shared tools")},
        {"image": r / "roofs.jpg", "caption": ("On the roofs", "a vegetable garden and the school's playground")}], columns="1fr 1fr 1fr")
    bk.strips("", "", [(r / "plan-homes.png", fr["plan-homes"], "A floor of homes", [((-74.5, 78), "106 m²"), ((-45.5, 78), "106 m²"), ((-74.5, 66.5), "106 m²"),
        ((-45.5, 66.5), "106 m²"), ((-64.5, 78), "70 m²"), ((-55.5, 78), "70 m²"), ((-64.5, 66.5), "70 m²"), ((-55.5, 66.5), "70 m²"),
        ((-85, 72), "Lifts and stair"), ((-35, 72), "Lifts and stair"), ((-60, 83.8), "Balconies"), ((-60, 61), "Balconies")])], head=False,
        row=[(r / "home.jpg", ("Living room", "from the kitchen to the balcony")), (r / "home-c.jpg", ("Bedroom", "with its own window on the balcony")), (r / "balcony.jpg", ("Balcony", "over the yard and the bay"))])
    svg, f = L.plan("Level 30 Floor Plan", (-80.15, 58.4, -57.65, 76.4), page=(300, 297), scale=75)
    bk.linework([{"svg": svg, "frame": f, "at": (120, 0), "bar_at": (13, 14), "marks": [(-75.3, 61.0), (-74.0, 64.6), (-79.2, 63.4), (-69.0, 63.4), (-69.4, 70.0), (-78.2, 70.2), (-65.6, 65.4)]}], tone="a2", title="Two homes",
                text=["106 m² on the left, 70 m² on the right. Every bedroom and every living room opens onto its own balcony, 2.4 m deep."],
                notes=["Balcony", "Living room, kitchen and table", "Bedroom", "Bedroom", "Study", "Bathrooms", "Living room of the smaller home"], head=(13, 13, 104))
    bk.mosaic([
        {"area": "1 / 1 / 3 / 2", "image": r / "up.jpg", "caption": ("From the Rambla", "concrete cores, balconies between fins")},
        {"number": str(coop), "what": "cooperative homes, on the lowest floors, over their own hall and garden", "tone": "a1"},
        {"number": str(social), "what": "homes for social rent, in the middle of the tower", "tone": "light"},
        {"number": str(market), "what": "market homes, on the top floors", "tone": "a2"},
        {"title": "Homes of every kind", "tone": "dark", "text": ["Eight homes to a floor: four of about 106 m² with two bedrooms and a study, four of about 70 m² with one bedroom and a study. Everyone shares the gardens, the lifts and the viewpoint."]}],
        columns="1.3fr 1fr 1fr")
    bk.axon("Homes below, a garden above", r / "axon.png", fr["axon"], tone="mid", size=108, text=[
        "The wide corridor runs from core to core, so every home has two ways out. The walls between the homes carry the tower.",
        "One floor up, the same slab is a garden."], floors=[((-60, 72, LV["Sky garden 3"], "Sky garden 3"), "Sky garden", "Lawn, trees, a glass room with a kitchen, a place to play"), ((-60, 72, z30, "Level 30"), "Homes", "Eight to a floor, a balcony along every room")])
    bk.split("A garden every eight floors", [
        "After every eight floors of homes comes a garden two floors high, open to the air behind glass screens that break the wind.",
        "It has lawn and trees, a kitchen and long tables in a glass room, benches and a place to play. Each one is the square of 64 homes."],
        r / "garden.jpg", side="bottom", size=66, tone="a2")
    bk.strips("", "", [(r / "plan-garden.png", fr["plan-garden"], "Sky garden", [((-60, 74.6), "Kitchen and tables"), ((-73.5, 74.4), "Play"), ((-46, 72.4), "Lawn"), ((-85, 72), "Lifts and stair"), ((-35, 72), "Lifts and stair")])],
        head=False, row=[(r / "garden-room.jpg", ("Under the trees", f"{LV['Sky garden 3']:.0f} m above the yard")), (r / "viewpoint.jpg", ("Viewpoint", "free and open to everyone"))])
    bk.plan("From the street to the sky", r / "section.jpg", fr["section"], size=150, text=[
        "The street goes on under the tower. The school, the clinics, the shops and the cooperatives' halls fill the first three floors. Above them come six stacks of homes, with a shared garden between each two.",
        f"The top floor, {top} m above the yard, is a viewpoint. It is free and open to everyone."],
        notes=["Viewpoint", "Sky gardens", "Market homes", "Homes for social rent", "Cooperative homes", "School, health centre and halls", "Covered passage", "Paraguay", "Rambla Sud América"],
        marks=[(130, LV["Viewpoint"] + 2.5), (130, LV["Sky garden 3"] + 3), (130, LV["Level 42"]), (130, LV["Level 30"]), (130, LV["Level 10"]), (109, 7), (130, 4), (184, 5), (69, 5)])
    tall = []
    for k, (name, p, q, words) in enumerate((("South elevation", (-118, 4), (-3, 4), "South front"), ("Section B-B", (-118, 72.4), (-3, 72.4), "Along the corridor"), ("West elevation", (-115, 100), (-115, 4), "West front"))):
        svg, f = L.section(name, p, q, (-13, 209), page=(140, 297), scale=750, earth=True)
        tall.append({"svg": svg, "frame": f, "at": (140 * k, 0), "name": words, "name_at": (140 * k + 13, 281), "bar": k == 0, "bar_at": (80, 12)})
    bk.linework(tall, tone="dark")
    d = Detail((-3.3, -.75, 1.7, 5.0), page=(250, 297), scale=20)
    for z in (0, 3.2):
        d.floor(-2.52, 2.4, z, [("Terrazzo", 50), ("Concrete", 250)])
        d.rect(-.03, z, .03, z + .06, "Red steel")
        d.rect(-2.46, z, -2.40, z + 1.1, "Glazing")
        d.rect(-2.49, z + 1.1, -2.37, z + 1.14, "Red steel")
    d.rect(-.03, .06, .03, 2.84, "Glazing")
    d.rect(-.03, 2.84, .03, 2.9, "Red steel")
    d.line((-2.52, 0), (-2.52, 2.9), thin=True)
    d.line((-.35, 0), (-.35, 2.9), thin=True)
    d.line((1.1, 0), (1.1, .42), (2.4, .42))
    d.line((1.1, .42), (1.1, .78), (1.32, .78), (1.32, .42))
    d.line((-1.75, .72), (-.95, .72))
    d.line((-1.35, .72), (-1.35, 0))
    d.size(-2.4, -.03, 2.2, "2.40")
    s2, f2 = L.section("Sky garden section", (-63, 57), (-63, 88), (LV["Sky garden 3"] - 7.5, LV["Sky garden 3"] + 11.5), page=(170, 190), scale=200)
    bk.linework([{"svg": d.svg(), "frame": d.frame, "at": (0, 0), "name": "Balcony", "name_at": (13, 13), "marks": [(-1.6, -.15), (-2.43, .8), (.0, 1.6), (-1.0, 2.35), (1.6, 3.07)]},
                 {"svg": s2, "frame": f2, "at": (250, 107), "tone": "a1", "name": "Sky garden", "name_at": (263, 97), "bar": False, "labels": []}],
                tone="light", blocks=[("a1", (250, 0, 170, 297), "")], head=(263, 13, 146), head_tone="a1", title="One slab from room to rail", notes=[
                    "Terrazzo of 50 mm on a concrete slab of 250 mm", "Glass rail, 1.1 m high", "Glass wall from floor to ceiling", "2.4 m of shade in front of every room", "Party walls every 8 or 12 m carry the slab"])
    bk.mosaic([
        {"area": "1 / 1 / 3 / 3", "image": r / "view.jpg", "caption": ("The city from the top", "the port, the Cerro and Ciudad Vieja")},
        {"number": str(homes), "what": "homes, from cooperatives to the market", "tone": "a1"},
        {"number": str(height), "unit": "m", "what": "to the top of the crown", "tone": "light"},
        {"number": m2("Sky garden"), "unit": "m²", "what": "of sky gardens", "tone": "light"},
        {"number": m2("Schoolyard", "Garden"), "unit": "m²", "what": "of yards for the school and the childcare", "tone": "a2"},
        {"area": "3 / 1 / 4 / 5", "title": "How it stands", "tone": "dark", "facts": [
            ("Cores", "Two concrete cores with a stair and three lifts each, tied by the walls between the homes"),
            ("Floors", "Floors of 300 mm from wall to wall: 250 mm of concrete and 50 mm of terrazzo, stiffened at every sky garden"),
            ("Facade", "Glass set back 2.4 m behind balconies; fins every two homes break the sun and the wind"),
            ("Ground", "Reclaimed land by the bay: piles to rock and a study of the soil come first")]}],
        columns="1fr 1fr .8fr .8fr", rows="1fr 1fr .82fr")
    bk.closing("Torre Aguada", "A neighbourhood stacked in the air.", r / "west.jpg", credit="Surroundings: IDEuy, national aerial survey 2017-2018, © OpenStreetMap contributors, and Microsoft building footprints (ODbL)")
    print("booklet", bk.write(OUT / "Torre Aguada - Vertical neighbourhood.pdf", OUT / "_work"), len(bk.pages), "pages")


if __name__ == "__main__":
    for step in sys.argv[1:]:
        {"views": views, "booklet": booklet}[step]()
