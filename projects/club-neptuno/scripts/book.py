"""Club Neptuno: the views and the booklet of revision C4.

    pixi run python -I projects/club-neptuno/scripts/book.py views        writes render.json and views.json
    pixi run python tools/render/render.py projects/club-neptuno          renders them
    pixi run python -I projects/club-neptuno/scripts/book.py booklet      prints the PDF

The IFC, the drawings and the sheets come from outputs.py exports."""
import json
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT / "tools" / "nbkit"), str(ROOT / "tools" / "render"), str(ROOT / "tools" / "geo")]
import build as b  # noqa: E402

RELEASE = os.environ.get("RELEASE", "concept-v4")
OUT = b.PROJECT / "outputs" / RELEASE
F, LV = b.F, dict(b.LEVELS)
ZONE = (-2, -1, 57, 84)

SHORT = {"Library and study room": "Library", "Swim school classroom": "Class", "Club office": "Office", "Towel laundry": "Laundry", "Health centre reception": "Health centre",
         "Community classroom": "Class", "Team changing room": "Team rooms", "Lockers and showers": "Lockers", "Studio changing rooms": "Changing", "Multipurpose studio": "Studio",
         "Referees' room": "Referees"}


def views():
    from views import Views
    V = Views(F, b.ANGLE, b.IDENT["colors"]["dark"], sky=b.IDENT["colors"]["light"])
    V.rooms(b.PROJECT, **{k: "view / " + k for k in ("aerial", "corner", "cuestas", "garden", "roof")}, fins="view / balconies")
    V.rooms(b.PROJECT, cafe="Ground / Café", lobby="Ground / Club lobby", changing="Ground / Changing rooms", classroom="Level 3 / Community classroom", day_centre="Ground / Day centre",
            library="Level 1 / Library and study room", physio="Level 1 / Physiotherapy", reception="Level 1 / Health centre reception",
            team="Level 2 / Team changing room", club_room="Level 3 / Club room", spin="Level 3 / Spin studio",
            bar="Level 4 / Bar", terrace="Level 4 / Roof garden")
    big = dict(interior=True, lights=90, light_step=4, ev=.5)
    V.cam("gym", (50.2, 6.6), LV["Level 2"] + 1.6, (36.0, 3.4), LV["Level 2"] + 1.0, 76, **{**big, "light_step": 3, "ev": .8})
    V.cam("pool", (13.9, 70.0), 1.7, (33.0, 24.0), 1.6, 70, **big)
    V.cam("pool-street", (41.0, 15.6), 1.7, (18.0, 60.0), 1.4, 70, **big)
    V.cam("gallery", (43.1, 20.0), LV["Level 1"] + 1.65, (20.0, 58.0), 1.5, 66, **big)
    V.cam("court", (10.4, 17.2), LV["Level 3"] + 1.6, (33.0, 50.0), LV["Level 2"] + 1.0, 74, **big)
    V.plan("plan-ground", 0, 1.3, (-3, 0, 58, 99), turn=90, free=(0, 0, 104, 0), scale=300)
    V.plan("plan-level-4", LV["Level 4"], 1.3, (-3, 0, 58, 84), turn=90, free=(0, 0, 104, 0), scale=300, level="Level 4")
    V.axon("axon", {"Basin": -10, "Ground": 0, "Level 1": 19, "Level 2": 38, "Level 3": 57, "Level 4": 76, "Roof": 86}, (27, 46, 46), 226, look=(-38, 27), shift=(28, -8))
    V.wide("city", (28, 45), 150, 330, 170, 10, 60, side=-50)
    V.section("section-long", (26, -14), (26, 90), (-3, 25), page=(420, 124), soil=True, scale=250, shift=(0, -6), voids=[(31, 81, -2.35, 0)])
    V.section("section-cross", (-14, 40), (72, 40), (-3, 25), page=(420, 134), soil=True, scale=250, shift=(0, -6), voids=[(29, 50, -2.35, 0)])
    V.section("elevation", (58.4, -12), (58.4, 92), (-2, 25), page=(420, 130), soil=True, scale=250, shift=(0, -6))
    V.save(b.PROJECT, "club-neptuno.ifczip", RELEASE, sun=[300, 38], clear=[[F(*q) for q in ((-2, -2), (57, -2), (57, 84), (17, 84), (17, 100), (-2, 100))]])
    print(len(V.views), "views")


def booklet():
    from booklet import Booklet
    from views import Rooms
    import revision as rv
    from linework import Lines
    from detail import Detail
    L = Lines(F, b.ANGLE, OUT / "drawings")
    r, fr, R = OUT / "renders", json.loads((b.PROJECT / "views.json").read_text()), Rooms(b.PROJECT, b.G)
    m2 = lambda *n: f"{R.total(*n):,.0f}"  # noqa: E731
    shops, garden = R.count("Shop"), m2("Roof garden", "Bar terrace")
    loads = {k: sum(v.values()) for k, v in rv.LOADS.items()}
    bk = Booklet(b.IDENT, "Club Neptuno", "Ciudad Vieja, Montevideo")
    bk.cover("Open water", "Club Neptuno, Piedras and Juan Lindolfo Cuestas, Ciudad Vieja, Montevideo", r / "pool.jpg")
    bk.split("The pool on Piedras street", [
        "Club Neptuno had the only 50 m pool in Montevideo. It has been closed since 2019, one block from the port.",
        "The proposal opens it again as a public pool and sports club, with a health centre, classrooms and studios in the middle floors and a public garden on the roof."],
        r / "aerial.jpg", size=126, facts=[
            ("Built", "From 1945"), ("Lot", f"{b.LOT_G.area:,.0f} m², on three streets"), ("Pools", "50 × 21 m, eight lanes; learner pool 12 × 8 m"),
            ("Sport", "Sports hall, gym, four studios"), ("Health", "Reception, three consulting rooms, physiotherapy"),
            ("Roof", f"Public garden of {garden} m², {shops} shops, a café, a bar"), ("Day centre", "With its own door on Monteverde")])
    bk.places(r / "city.jpg", fr["city"], [((62, 42), "Club Neptuno"), ((63, 32), "Hotel Nacional"), ((86, 40), "Port"), ((24, 24), "Ciudad Vieja")])
    bk.mosaic([
        {"area": "1 / 1 / 3 / 3", "image": r / "corner.jpg", "caption": ("Piedras and Cuestas", "glass at street level, fins above")},
        {"number": "1945", "what": "The club opens its block on Piedras: a 50 m pool, courts and gyms.", "tone": "light"},
        {"number": "1960", "what": "Generations of the Old Town learn to swim here.", "tone": "a1"},
        {"number": "2019", "what": "The club closes for its debts. The city takes the building.", "tone": "dark"},
        {"number": "Now", "what": "The pool, the courts and the roof open to everyone.", "tone": "a2"}], columns="1fr 1fr .8fr .8fr")
    bk.plan("Ground floor", r / "plan-ground.jpg", fr["plan-ground"], size=104, notes=[
        "Club lobby, stair and lift", "Roof entrance: a public stair and two lifts", "Café on the corner", "50 m pool, eight lanes", "Changing rooms: in from the dry corridor, out to the pool",
        "Dry corridor", "Service and bins", "First aid", "Learner pool", "Health centre entrance on Cuestas", "Day centre, with its own door"],
        marks=[(6, 11), (24, 8), (46, 10), (25.5, 42), (9, 32), (2.6, 36), (6, 63), (8, 74), (28, 77.5), (47, 77), (7, 91)], angle=90 + b.ANGLE)
    bk.split("The pool returns", [
        "Eight lanes for clubs, schools and anyone who wants to swim. Loungers and seats stand on both sides, and the glass front lets the street see the water.",
        "Dry shoes and wet feet do not cross: swimmers go in from the corridor along Monteverde, change, shower and come out at the pool."], r / "pool-street.jpg", side="bottom", size=66, tone="a1")
    bk.mosaic([
        {"area": "1 / 1 / 2 / 3", "image": r / "cafe.jpg", "caption": ("Café", "on the corner, open to the street")},
        {"title": "From the door to the water", "tone": "a2", "text": [
            "The lobby has one desk for swimmers, teams and classes. The café has its own door and stays open when the pool is closed.",
            "Upstairs, the club room is a place to wait, to meet and to watch a match."]},
        {"image": r / "lobby.jpg", "caption": ("Club lobby", "at the corner of Piedras and Monteverde")},
        {"image": r / "changing.jpg", "caption": ("Changing rooms", "beside the pool")},
        {"image": r / "club-room.jpg", "caption": ("Club room", "level 3")}], columns="1fr 1fr 1fr", rows="1.35fr 1fr")
    plans = []
    for k, (lv, tone, least, apart, skip) in enumerate((("Level 1", "a2", 40, 16, ("Service", "Corridor", "Staff room", "Meeting room")), ("Level 2", "light", 80, 24, ("Service", "Corridor", "Stair")),
                                                        ("Level 3", "a2", 58, 12, ("Service", "Studio store", "Corridor", "Stair", "Club gallery")))):
        svg, f = L.plan(f"{lv} Floor Plan", (-3, 0, 58, 98), page=(140, 297), scale=450)
        plans.append({"svg": svg, "frame": f, "at": (140 * k, 0), "tone": tone, "name": lv, "name_at": (140 * k + 13, 10), "bar": k == 0, "bar_at": (13, 10), "north": b.ANGLE if k == 2 else None,
                      "labels": R.labels(lv, least, skip=skip, short=SHORT, apart=apart)})
    bk.linework(plans, tone="light")
    bk.mosaic([
        {"area": "1 / 1 / 2 / 3", "image": r / "court.jpg", "caption": ("Sports hall", "futsal, basketball and volleyball on level 2")},
        {"title": "Sport on every floor", "tone": "a1", "text": [
            "The court has four team changing rooms at its own level, a referees' room and a first aid room.",
            "The gym looks onto Piedras. Studios for spin, dance and yoga open from one glass corridor on level 3."]},
        {"image": r / "gym.jpg", "caption": ("Gym", "level 2")},
        {"image": r / "spin.jpg", "caption": ("Spin studio", "level 3")},
        {"image": r / "team.jpg", "caption": ("Team changing room", "lockers, showers and benches")}], columns="1fr 1fr 1fr", rows="1.35fr 1fr")
    bk.mosaic([
        {"title": "Health and learning", "tone": "dark", "text": [
            "Level 1 has two quiet sides. On Cuestas, a health centre with its own street door. To the north, the library, a swim-school classroom and the club office.",
            "The day centre keeps its own entrance on Monteverde, with a workshop above it."]},
        {"image": r / "reception.jpg", "caption": ("Health centre", "reception on level 1")},
        {"image": r / "physio.jpg", "caption": ("Physiotherapy", "over Cuestas")},
        {"image": r / "library.jpg", "caption": ("Library", "open to the neighbourhood")},
        {"image": r / "classroom.jpg", "caption": ("Classroom", "for schools and evening courses")},
        {"image": r / "day-centre.jpg", "caption": ("Day centre", "a living room by day")}], columns="1fr 1fr 1fr")
    bk.plan("The public roof", r / "plan-level-4.png", fr["plan-level-4"], size=104, ground="a2", text=[
        f"A garden of {garden} m², reached straight from Piedras by a public stair and two lifts."], notes=[
        "Lawn", "Pergola and tables", "Splash pool", "Night grille: the garden closes, the bar stays open", "Shops on Cuestas", "Planters with trees"],
        marks=[(26, 34), (24, 58), (36, 7), (24, 17), (51, 48), (6, 50)], angle=90 + b.ANGLE)
    bk.mosaic([
        {"area": "1 / 1 / 3 / 2", "image": r / "terrace.jpg", "caption": ("Roof garden", "tables under a light yellow pergola")},
        {"image": r / "bar.jpg", "caption": ("Bar", "open late, over Piedras")},
        {"image": r / "garden.jpg", "caption": ("Lawn", "with the port behind it")}], columns="1.5fr 1fr")
    bk.axon("One club, five floors", r / "axon.png", fr["axon"], tone="mid", size=108, text=["Water at the bottom, sport and health in the middle, a garden at the top. The pool hall and the sports hall are both two floors high."], floors=[
        ((28, 0, LV["Level 4"], "Level 4"), "Level 4", "Public garden, café, bar and shops"), ((28, 0, LV["Level 3"], "Level 3"), "Level 3", "Studios, club room, community classrooms"),
        ((28, 0, LV["Level 2"], "Level 2"), "Level 2", "Sports hall, team rooms and gym"), ((28, 0, LV["Level 1"], "Level 1"), "Level 1", "Health centre, library, gallery over the pool"),
        ((28, 0, 0, "Ground"), "Ground floor", "Pool, changing rooms, café, two entrances")])
    bk.strips("Two halls, one above the other", "The sports hall stands over the pool. The street rooms wrap round both.", [
        (r / "section-long.jpg", fr["section-long"], "Along the pool", [((56, 1.8), "Pool"), ((56, 11.5), "Sports hall"), ((50, 18.6), "Roof garden"), ((22, 6.4), "Gym")]),
        (r / "section-cross.jpg", fr["section-cross"], "Across the pool", [((39.5, 1.8), "Pool"), ((41, 11.5), "Sports hall"), ((66, 6.4), "Health"), ((66, 18.4), "Shops"), ((19, 1.8), "Changing")])])
    bk.strips("", "", [(r / "elevation.jpg", fr["elevation"], "Cuestas", [((30, 3), "Glass onto the pool"), ((70, 12), "Ceramic fins")])], head=False,
              row=[(r / "fins.jpg", ("Fins", "their depth changes in a slow wave")), (r / "cuestas.jpg", ("Cuestas", "shade for the studios, light for the pool"))])
    s, f = L.section("Section A-A", (26, -14), (26, 104), (-5.2, 23.6), page=(420, 96), scale=300, earth=True, voids=[(14, 98, -2.65, 0)])
    s2, f2 = L.plan("Basin Floor Plan", (-2, -14, 57, 104), page=(420, 201), scale=300, turn=90)
    bk.linework([{"svg": s, "frame": f, "at": (0, 0), "name": "Along the pool", "name_at": (346, 9), "bar": False}, {"svg": s2, "frame": f2, "at": (0, 96), "tone": "a1", "name": "Below the water", "name_at": (13, 280), "bar_at": (90, 11), "labels": [((25.5, 42), "Pool, 50 × 21 m"), ((28, 77.5), "Learner pool"), ((4.5, 36), "Pool plant"), ((4.5, 20.5), "Balance tank")]}], tone="dark")
    s, f = L.section("Facade section", (33, -6), (33, 9), (-2.6, 25), page=(150, 297), scale=100, shift=(6, 0))
    s2, f2 = L.section("Piedras elevation", (-6, -7), (60, -7), (-8, 24), page=(168, 110), scale=400, earth=True)
    d = Detail((-.95, -1.95, 3.25, 2.7), page=(168, 187), scale=25)
    d.floor(-.30, 3.4, 0, [("Concrete", 300)])
    d.floor(1.05, 3.4, .15, [("Lawn on substrate", 150)], new=True)
    d.rect(.05, 0, .30, .60, "Concrete", new=True)
    d.rect(.80, 0, 1.05, .60, "Concrete", new=True)
    d.rect(.30, 0, .80, .54, "Soil and planting", new=True)
    d.rect(-.32, -.30, -.12, 1.0, "Ceramic")
    d.rect(-.26, 1.0, -.24, 1.35, "Glazing", new=True)
    d.rect(-.85, -1.95, -.70, 1.1, "Ceramic", new=True)
    d.rect(-.70, -.22, -.32, -.10, "Steel", new=True)
    for z in (-.42, -1.90):
        d.rect(.2, z - .06, 3.4, z + .06, "Steel", new=True)
    for k in range(4):
        x = .3 + k * 1.05
        d.line((x, -.48), (x + .52, -1.84), (x + 1.05, -.48), new=True)
        d.line((x + .07, -.48), (x + .52, -1.72), (x + .98, -.48), new=True)
    for x, h in ((.42, .5), (.52, .8), (.62, .62), (.70, .4)):
        d.line((x, .6), (x - .04, .6 + h), thin=True, new=True)
        d.circle(x - .04, .6 + h, .13, new=True)
    bk.linework([{"svg": s, "frame": f, "at": (102, 0), "name": "Facade on Piedras", "name_at": (112, 13), "bar_at": (112, 11), "marks": [(5.6, 3.3), (5.75, 9.3), (4.9, 14.6), (6.3, 17.75)]},
                 {"svg": s2, "frame": f2, "at": (252, 0), "tone": "a2", "name": "Piedras", "name_at": (265, 13), "bar": False},
                 {"svg": d.svg(), "frame": d.frame, "at": (252, 110), "tone": "mid", "name": "Edge of the roof garden", "name_at": (265, 116), "bar_at": (265, 11), "first": 5, "marks": [(2.4, .07), (.55, .3), (2.0, -1.15), (-.78, -.8)]}],
                tone="light", title="Fins outside, a garden on top", head=(13, 13, 82), head_tone="dark", blocks=[("dark", (0, 0, 102, 297), "")], notes=[
                    "Clear glass at street level, so people see the water", "The wall of 1945 stays, with its windows between the fins", "Ceramic fins, 150 mm thick, on a light steel frame", "Glass rail round the garden",
                    "Lawn on 150 mm of substrate: light enough for the old slab", "Planters 600 mm high stand on the edge beams", "New steel trusses between the old beams", "Each fin has its own depth"])
    bk.mosaic([
        {"area": "1 / 1 / 3 / 3", "image": r / "gallery.jpg", "caption": ("Gallery", "steel trusses between the 1945 beams")},
        {"number": "31", "unit": "m", "what": "span over the pool, halved by steel trusses 1.6 m deep", "tone": "a1"},
        {"number": "36", "unit": "m", "what": "span over the sports hall, on six trusses", "tone": "light"},
        {"number": "9", "what": "new columns on their own footings under the splash pool", "tone": "light"},
        {"number": f"{loads['splash pool']:.0f}", "unit": "kN/m²", "what": "the splash pool, the heaviest load on the roof", "tone": "a2"},
        {"area": "3 / 1 / 4 / 5", "title": "How it stands", "tone": "dark", "facts": [
            ("Old frame", "The 1945 columns, beams and walls stay; tests come before any new load"),
            ("Trusses", "New steel between the old beams, so new loads do not rest on the old structure alone"),
            ("Heavy loads", "Pool and trees stand on the edges and on new columns; the middle is lawn on 150 mm of substrate"),
            ("Plant", "Pool plant below the changing rooms, air plant on the roof over the shops")]}],
        columns="1fr 1fr .8fr .8fr", rows="1fr 1fr .82fr")
    bk.closing("Club Neptuno", "Open water, in the heart of Ciudad Vieja.", r / "roof.jpg", credit="Surroundings: IDEuy, national aerial survey 2017-2018, © OpenStreetMap contributors, and Microsoft building footprints (ODbL)")
    print("booklet", bk.write(OUT / "Club Neptuno - Open water.pdf", OUT / "_work"), len(bk.pages), "pages")


if __name__ == "__main__":
    for step in sys.argv[1:]:
        {"views": views, "booklet": booklet}[step]()
