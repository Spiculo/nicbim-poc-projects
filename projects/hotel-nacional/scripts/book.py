"""Hotel Nacional: the views and the booklet of revision C2.

    pixi run python -I projects/hotel-nacional/scripts/book.py views        writes render.json and views.json
    pixi run python tools/render/render.py projects/hotel-nacional          renders them
    pixi run python -I projects/hotel-nacional/scripts/book.py booklet      prints the PDF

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
F, W, D, LV = b.F, b.W, b.D, dict(b.LEVELS)


def views():
    from views import Views
    V = Views(F, b.ANGLE, b.IDENT["colors"]["dark"], sky=b.IDENT["colors"]["light"])
    V.rooms(b.PROJECT, **{k: "view / " + k for k in ("aerial", "piedras", "monteverde", "cerrito", "corner", "terrace", "balcony", "hall", "library")})
    V.cam("roof", (13.0, 8.5), LV["Roof"] + 1.65, (33.0, 40.0), LV["Roof"] + 1.9, 68)
    V.cam("garden", (11.4, 36.0), LV["Ground"] + 1.6, (19.0, 14.0), LV["Ground"] + 2.6, 72)
    V.rooms(b.PROJECT, courtyard="Ground / Courtyard", cafe="Ground / Café #2", reception="Ground / Reception", workshop="Ground / Workshop", exhibition="Ground / Exhibition",
            study="Ground / Study room", student="Level 1 / Student room", flat="Level 3 / Studio flat", kitchen="Level 3 / Shared kitchen", common="Level 1 / Common room",
            laundry="Level 1 / Laundry")
    V.plan("plan-ground", LV["Ground"], 1.3, (-1, -1, W + 1, D + 1), free=(0, 0, 100, 0), scale=200)
    V.plan("plan-level-1", LV["Level 1"], 1.3, (-1, -1, W + 1, D + 1), free=(0, 0, 100, 0), scale=200, level="Level 1")
    V.plan("plan-level-3", LV["Level 3"], 1.3, (-1, -1, W + 1, D + 1), page=(209.2, 297), level="Level 3")
    V.plan("plan-roof", LV["Roof"], 6, (-1, -1, W + 1, D + 1), page=(209.2, 297), level="Roof")
    V.axon("axon", {"Ground": 0, "Level 1": 17, "Level 2": 34, "Level 3": 51, "Roof": 68}, (W / 2, D / 2, 44), 172, look=(-118, 27), shift=(28, 0))
    V.wide("city", (W / 2, D / 2), 345, 330, 170, 10, 60, side=60)
    V.section("section", (-3, 23.0), (W + 3, 23.0), (-2.5, 25), page=(420, 172), soil=True, scale=150, shift=(0, -4))
    V.section("elevation", (-4, -2.4), (W + 4, -2.4), (-1, 24), page=(420, 166), soil=True, scale=150, shift=(0, -2))
    V.save(b.PROJECT, "hotel-nacional.ifczip", RELEASE, sun=[300, 38], glazed=["D7", "D8", "D4"], clear=[[F(-1, -1), F(W + 1, -1), F(W + 1, D + 1), F(-1, D + 1)]])
    print(len(V.views), "views")


def booklet():
    from booklet import Booklet
    from views import Rooms
    from linework import Lines
    from detail import Detail
    L = Lines(F, b.ANGLE, OUT / "drawings")
    r, fr, R = OUT / "renders", json.loads((b.PROJECT / "views.json").read_text()), Rooms(b.PROJECT, b.G)
    rooms, flats = R.count("Student room"), R.count("Studio flat")
    m2 = lambda *n: f"{R.total(*n):,.0f}"  # noqa: E731
    bk = Booklet(b.IDENT, "Hotel Nacional", "Ciudad Vieja, Montevideo")
    bk.cover("Open house", "Hotel Nacional, the block of Cerrito, Piedras, Monteverde and Cuestas, Ciudad Vieja, Montevideo", r / "terrace.jpg")
    bk.split("A house for learning", [
        "The Hotel Nacional fills a whole block of Ciudad Vieja. It was built as a grand hotel and never opened. For most of the 20th century it was the "
        "University's house. It has stood empty since the 1970s.",
        "The proposal restores the street facades and gives the building to students and young workers, with a ground floor open to the neighbourhood."],
        r / "aerial.jpg", size=126, facts=[
            ("Built", "1888 to 1890, architect Juan Tosi"), ("Protection", "National Historic Monument since 1996"),
            ("Building", f"{W:.0f} × {D:.0f} m, a basement and four floors"), ("Homes", f"{rooms} student rooms, {flats} studio flats"), ("Library", f"{m2('Library')} m²"),
            ("Courtyards", f"{m2('Courtyard')} m²")])
    bk.places(r / "city.jpg", fr["city"], [((35, 44), "Hotel Nacional"), ((39, 34), "Club Neptuno"), ((14, 24), "Port"), ((82, 42), "Ciudad Vieja")])
    bk.mosaic([
        {"area": "1 / 1 / 3 / 2", "image": r / "cerrito.jpg", "caption": ("Cerrito", "the main portal, open again")},
        {"number": "1888", "what": "Emilio Reus asks Juan Tosi for a grand hotel, part of a business of sea-water baths.", "tone": "light"},
        {"number": "1890", "what": "A financial crisis stops the works. The hotel never opens.", "tone": "a1"},
        {"number": "1912", "what": "The University is in the house. The mansards on the corners are taken down.", "tone": "dark"},
        {"number": "1947", "what": "Architecture moves out. Humanities and Sciences moves in.", "tone": "a2"},
        {"number": "1970s", "what": "The faculty leaves and the building closes.", "tone": "dark"},
        {"number": "Now", "what": "Students and young workers live round the courtyards. The ground floor opens to everyone.", "tone": "light"}],
        columns="1.25fr 1fr 1fr 1fr")
    bk.strips("", "", [(r / "elevation.jpg", fr["elevation"], "Cerrito", [((31.2, 9.4), "Main portal"), ((51, 6.6), "Iron balconies, repaired"), ((8, 21.8), "Balustrade")])], head=False,
              row=[(r / "corner.jpg", ("Corner", "the rusticated base in shade")), (r / "monteverde.jpg", ("Monteverde", "the library's long front")),
                   (r / "piedras.jpg", ("Piedras", "windows open again in timber"))])
    fronts = []
    for k, (name, p, q) in enumerate((("Cerrito", (-4, -8), (W + 4, -8)), ("Cuestas", (W + 8, -4), (W + 8, D + 4)), ("Piedras", (W + 4, D + 8), (-4, D + 8)), ("Monteverde", (-8, D + 4), (-8, -4)))):
        svg, f = L.section(f"{name} elevation", p, q, (-7.5, 32), page=(210, 128), scale=300, earth=True)
        x, y = 210 * (k % 2), 41 + 128 * (k // 2)
        fronts.append({"svg": svg, "frame": f, "at": (x, y), "name": name, "name_at": (x + 13, y + 116), "bar": k == 0, "bar_at": (x + 60, 297 - y - 122)})
    bk.linework(fronts, tone="light", title="Four streets, four fronts", head=(13, 14, 390), head_tone="a1", blocks=[("a1", (0, 0, 420, 41), "")])
    bk.plan("Ground floor", r / "plan-ground.jpg", fr["plan-ground"], size=100, notes=[
        "Main hall on Cerrito", "Reception", "Library in the old ballroom", "Study room", "Hall on Piedras", "Workshops", "Café", "Exhibition", "Reading garden", "Café terrace",
        "Marble stair and two lifts"], marks=[(32.6, 4), (5, 5), (4, 22), (13, 43), (24, 43), (50, 26), (50, 5), (18, 4), (16, 22), (38.6, 27), (27.3, 30)], angle=b.ANGLE)
    bk.mosaic([
        {"area": "1 / 1 / 2 / 3", "image": r / "library.jpg", "caption": ("Library", "in the hotel's ballroom on Monteverde")},
        {"title": "A ground floor for everyone", "tone": "a1", "text": [
            "The ballroom becomes a library again, with a study room beside it. The café opens onto the east courtyard.",
            "Workshops on Cuestas and Piedras are for repair, making and teaching. Each portal has a platform lift beside its steps."]},
        {"image": r / "cafe.jpg", "caption": ("Café", "on the corner of Cerrito and Cuestas")},
        {"image": r / "workshop.jpg", "caption": ("Workshop", "tables and tools for the neighbours")},
        {"image": r / "reception.jpg", "caption": ("Reception", "one desk for residents and visitors")}], columns="1fr 1fr 1fr", rows="1.3fr 1fr")
    pairs, new = [], L.status(OUT / "ifc" / "hotel-nacional.ifczip", "NEW")
    for k, (drawing, name) in enumerate((("Ground floor survey", "Ground floor, as found"), ("Ground Floor Plan", "Ground floor, new"), ("Level 1 survey", "Level 1, as found"), ("Level 1 Floor Plan", "Level 1, new"))):
        L.without = set() if k % 2 else new
        svg, f = L.plan(drawing, (-1, -1, W + 1, D + 1), page=(210, 148.5), scale=400, shift=(0, 5))
        x, y = 210 * (k % 2), 148.5 * (k // 2)
        pairs.append({"svg": svg, "frame": f, "at": (x, y), "tone": "dark" if k % 2 else "light", "patches": [] if k % 2 else [((23.0, 31.4), (31.5, 34.2))], "name": name, "name_at": (x + 13, y + 137), "bar": False})
    bk.linework(pairs, tone="light")
    bk.split("Balconies round the courtyards", [
        "The courtyard walls get one new layer: steel and oak balconies on three sides, with a French door from every bay of the corridor.",
        "They shade the rooms below and become the galleries of the house. An open stair in each courtyard links them to the garden and to the roof."],
        r / "balcony.jpg", side="bottom", size=66, tone="a1")
    bk.plan("Levels 1 and 2", r / "plan-level-1.png", fr["plan-level-1"], size=100, ground="light", text=[
        f"{rooms} student rooms on two floors, one to each window. Every room has its own shower room.",
        "Kitchens and common rooms stand in the corners, where two streets meet. The balconies are the second way round the house."],
        labels=R.labels("Level 1", 30, skip=("Corridor", "Stair hall")) + [((14, 43), "Student rooms"), ((14, 3.6), "Student rooms"), ((3.8, 22), "Student rooms"), ((50.8, 24), "Student rooms")],
        angle=b.ANGLE)
    bk.mosaic([
        {"image": r / "student.jpg", "caption": ("Student room", "a desk at the window, its own shower room")},
        {"image": r / "flat.jpg", "caption": ("Studio flat", "for young workers, on level 3")},
        {"title": f"{rooms + flats} homes", "tone": "dark", "text": [
            "Under the University the top floor was already a residence. Now every floor has two shared kitchens, common rooms and a laundry or a study room."]},
        {"area": "2 / 1 / 3 / 3", "image": r / "kitchen.jpg", "caption": ("Shared kitchen", "two on every floor")},
        {"image": r / "common.jpg", "caption": ("Common room", "in the corners of levels 1 to 3")}], columns="1fr 1fr 1fr")
    bk.floors([(r / "plan-level-3.png", fr["plan-level-3"], "Level 3", R.labels("Level 3", 30, skip=("Corridor", "Stair hall")) + [((27, 3.6), "Studio flats"), ((3.8, 23), "Studio flats")], "a1"),
               (r / "plan-roof.png", fr["plan-roof"], "Roof terrace", [((16, 23), "Pergola"), ((38.6, 23), "Pergola"), ((27.3, 23), "Lantern")], "light")])
    bk.axon("Four floors round two courtyards", r / "axon.png", fr["axon"], tone="mid", size=112, text=["The old bearing walls stay on every floor. New partitions are light and follow the windows."], floors=[
        ((W / 2, 0, LV["Roof"], "Roof"), "Roof terrace", "Pergolas and planters, open to all residents"), ((W / 2, 0, LV["Level 3"], "Level 3"), "Level 3", f"{flats} studio flats for young workers"),
        ((W / 2, 0, LV["Level 2"], "Level 2"), "Level 2", "Student rooms, kitchens, a study room"), ((W / 2, 0, LV["Level 1"], "Level 1"), "Level 1", "Student rooms, kitchens, a laundry"),
        ((W / 2, 0, LV["Ground"], "Ground"), "Ground floor", "Library, café, workshops and exhibition")])
    bk.strips("", "", [(r / "section.jpg", fr["section"], "Across the courtyards", [((6.5, 4), "Library"), ((19, 3.4), "Reading garden"), ((30.4, 12), "Marble stair"), ((41.6, 3.4), "Café terrace"),
                                                                                  ((53.6, 4), "Workshops"), ((6.5, 8.6), "Homes"), ((53.6, 8.6), "Homes")])], head=False,
              row=[(r / "hall.jpg", ("Stair hall", "the Carrara marble stair under its lantern")), (r / "courtyard.jpg", ("Courtyard", "tables under the trees")),
                   (r / "roof.jpg", ("Roof terrace", "pergolas and a view of the bay"))])
    svg, f = L.section("Section B-B", (16.5, D + 6), (16.5, -6), (-6.4, 23.6), page=(420, 200), scale=150, earth=True, voids=[(6, D + 6, -1.6, 1.6)])
    at = lambda v: D + 6 - v  # noqa: E731
    bk.linework([{"svg": svg, "frame": f, "at": (0, 0), "name": "Along the west courtyard", "name_at": (13, 187), "bar_at": (100, 105), "marks": [(at(3.4), 3.4), (at(23), 3.6), (at(12.2), 9.2), (at(43), 3.6), (at(43), 13.6), (at(23), 21.6)]}],
                tone="light", title="From Piedras to Cerrito", head=(13, 210, 128), head_tone="dark", blocks=[("dark", (0, 200, 420, 97), "")],
                text="Rooms look at the street, corridors at the courtyard.",
                notes=["Exhibition", "Reading garden", "Balconies", "Study room", "Homes", "Pergola"],
                pictures=[(r / "exhibition.jpg", ("Exhibition", "beside the main hall"), (154, 200, 132, 97)), (r / "laundry.jpg", ("Laundry", "on level 1"), (288, 200, 132, 97))])
    old = [("Lime plaster", 20), ("Old masonry", 460), ("Lime plaster", 20)]
    s1, s2 = Detail((-.75, -.9, 2.25, 5.04), page=(150, 297), scale=20), Detail((-.8, -.95, 2.2, 4.99), page=(150, 297), scale=20)
    for z in (0, 4.7):
        s1.rect(.70, z - .03, 2.3, z, "Oak boards")
        s1.rect(.70, z - .13, 2.3, z - .03, "Gravel")
        s1.vaults(.70, 2.3, z - .40)
        s1.rect(.70, z - .42, 2.3, z - .40, "Lime plaster")
        s1.rect(-.30, z - .15, 0, z, "Iron")
        s1.line((-.28, z), (-.28, z + 1.0), (-.02, z + 1.0))
        for k in range(1, 9):
            s1.line((-.28, z + k * .11), (-.02, z + k * .11), thin=True)
    s1.wall(0, -.95, 0, [("Stucco", 30), ("Old masonry", 640), ("Lime plaster", 30)])
    s1.wall(0, 3.2, 4.7, [("Stucco", 30), ("Old masonry", 640), ("Lime plaster", 30)])
    s1.shape([(-.16, 3.42), (0, 3.36), (0, 3.62), (-.22, 3.62), (-.22, 3.55)], "Stucco")
    for z in (.0, 3.12):
        s1.rect(.30, z, .40, z + .08, "Oak", new=True)
    s1.rect(.34, .08, .36, 3.12, "Glazing", new=True)
    s1.line((0, 0), (0, 3.2), thin=True)
    s1.line((.70, 0), (.70, 3.2), thin=True)
    s1.size(0, .70, 2.2)
    for z in (0, 4.5):
        s2.rect(-.9, z - .03, 0, z, "Oak boards")
        s2.rect(-.9, z - .13, .5, z - .03, "Gravel")
        s2.vaults(-.9, 0, z - .40)
        s2.rect(-.9, z - .42, 0, z - .40, "Lime plaster")
        s2.rect(.50, z - .04, 2.1, z, "Oak deck", new=True)
        s2.shape([(.50, z - .18), (2.1, z - .18), (2.1, z - .165), (.50, z - .165)], "Steel", new=True)
        s2.shape([(.50, z - .055), (2.1, z - .055), (2.1, z - .04), (.50, z - .04)], "Steel", new=True)
        s2.line((.62, z - .165), (.62, z - .055), new=True)
        s2.rect(2.03, z, 2.09, z + 1.1, "Steel", new=True)
        s2.rect(1.99, z + 1.1, 2.13, z + 1.14, "Oak", new=True)
        s2.wall(0, z - 1.2, z - .13, old)
        s2.rect(.20, z, .30, z + .08, "Oak", new=True)
    s2.rect(.24, .08, .26, 3.22, "Glazing", new=True)
    s2.rect(.20, 3.22, .30, 3.30, "Oak", new=True)
    s2.line((0, 0), (0, 3.3), thin=True)
    s2.line((.5, 0), (.5, 3.3), thin=True)
    s2.size(.50, 2.1, 2.2, "1.60")
    bk.linework([{"svg": s1.svg(), "frame": s1.frame, "at": (0, 0), "name": "Street wall", "name_at": (82, 108), "bar_at": (13, 11), "marks": [(.36, 4.3), (.35, 1.6), (-.15, .55), (1.75, -.28)]},
                 {"svg": s2.svg(), "frame": s2.frame, "at": (150, 0), "tone": "mid", "name": "Courtyard wall", "name_at": (222, 108), "bar": False, "first": 5, "marks": [(1.2, -.11), (2.06, .75), (.25, 2.8)]}],
                tone="light", title="Old walls, one new layer", head=(312, 13, 96), head_tone="dark", blocks=[("dark", (300, 0, 120, 297), "")], text="In colour: what is new.", notes=[
                    "Masonry of 640 mm in lime plaster and stucco, repaired with lime", "New timber windows to the old design", "Iron balconies, cleaned and repaired", "Brick vaults on iron beams, kept, with new oak boards",
                    "Balcony of oak on ochre steel, fixed to the wall at each floor", "Steel rail with an oak handrail", "French door in an old window opening"])
    bk.mosaic([
        {"area": "1 / 1 / 3 / 3", "image": r / "study.jpg", "caption": ("Study room", "open late, on Piedras")},
        {"number": str(rooms + flats), "what": "homes for students and young workers", "tone": "a1"},
        {"number": m2("Library", "Study room"), "unit": "m²", "what": "of library and study rooms, open to everyone", "tone": "light"},
        {"number": m2("Workshop"), "unit": "m²", "what": "of workshops", "tone": "light"},
        {"number": m2("Courtyard"), "unit": "m²", "what": "of courtyards", "tone": "a2"},
        {"area": "3 / 1 / 4 / 5", "title": "What stays, what is new", "tone": "dark", "facts": [
            ("Facades", "Stucco repaired in lime, balconies repaired, new timber windows to the old design"),
            ("Floors", "Vaulted brick on iron beams, kept, with oak boards"),
            ("Stair", "Carrara marble, kept; two new lifts at its north end"),
            ("New", "Steel and oak balconies in the courtyards, shower rooms, platform lifts at the portals")]}],
        columns="1fr 1fr .8fr .8fr", rows="1fr 1fr .82fr")
    bk.closing("Hotel Nacional", "Open again, as a house for learning.", r / "garden.jpg", credit="Surroundings: IDEuy, national aerial survey 2017-2018, © OpenStreetMap contributors, and Microsoft building footprints (ODbL)")
    print("booklet", bk.write(OUT / "Hotel Nacional - Open house.pdf", OUT / "_work"), len(bk.pages), "pages")


if __name__ == "__main__":
    for step in sys.argv[1:]:
        {"views": views, "booklet": booklet}[step]()
