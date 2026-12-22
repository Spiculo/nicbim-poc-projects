"""Bahía Capurro: the views and the booklet of revision C2.

    pixi run python -I projects/bahia-capurro/scripts/book.py views        writes render.json and views.json
    pixi run python tools/render/render.py projects/bahia-capurro          renders them
    pixi run python -I projects/bahia-capurro/scripts/book.py booklet      prints the PDF

The IFC, the drawings and the sheets come from outputs.py exports."""
import json
import os
import pathlib
import sys

from shapely.geometry import Polygon

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT / "tools" / "nbkit"), str(ROOT / "tools" / "render"), str(ROOT / "tools" / "geo")]
import build as b  # noqa: E402

RELEASE = os.environ.get("RELEASE", "concept-v2")
OUT = b.PROJECT / "outputs" / RELEASE
F, vs, vk = b.F, b.vs, b.vk
LV = dict(b.LEVELS)


def views():
    from views import Views
    V = Views(F, b.ANGLE, b.IDENT["colors"]["dark"], sky=b.IDENT["colors"]["light"])
    V.rooms(b.PROJECT, **{k: "view / " + k for k in ("aerial", "bath", "deck", "house", "kiosks", "bridge", "wetland", "pier", "boardwalk")})
    V.rooms(b.PROJECT, changing="Beach / Women's changing room", aid="Beach / First aid", hut="Beach / Sorting hut")
    V.cam("shore", (118, -20), 26, (20, 20), 0, 58)
    V.cam("pier-head", (-100, -108), 9, (90, 10), 0, 50)
    V.cam("edge", (71.5, -92.2), LV["Float"] + 1.5, (106, -74), LV["Float"] + .2, 66)
    V.cam("beach", (20, vs(20) + 9), 1.65, (74, vs(74) + 7.5), 1.2, 62)
    V.cam("lawn", (60, 21), 2.2, (131, 29.5), 2.2, 60)
    V.cam("west", (-120, -130), 46, (-190, -10), 0, 56)
    V.plan("plan-site", 0, 30, (-250, -140, 225, 110), page=(420, 261), scale=1250, sun=[300, 45])
    V.plan("plan-bath", LV["Float"], 2.2, (62, -100, 148, -54), page=(420, 184), scale=250, shift=(0, 4))
    V.plan("plan-house", 0, 2.0, (142, 20, 214, 60), free=(0, 0, 0, 0), page=(420, 190), scale=200, shift=(36, 0))   # the depot next door stays off the page
    V.axon("axon", {"Beach": 0}, (178, 40, 6), 92, look=(-62, 36), shift=(24, -10), names={"Bath house roof": 11}, within=[F(140, 21), F(216, 21), F(216, 53), F(140, 53)])
    V.wide("city", (60, 0), 150, 420, 190, 0, 62, side=60)
    V.section("section-bath", (105, -106), (105, 92), (-6, 16), page=(420, 130), soil=True, scale=500, shift=(0, -12))
    V.section("section-bridge", (-196, -108), (-196, 90), (-6, 16), page=(420, 130), soil=True, scale=500, shift=(0, -12))
    V.save(b.PROJECT, "bahia-capurro.ifczip", RELEASE, sun=[300, 32], street_lift=.3,
           surfaces={"Ground": {"texture": "damp_beach_sand", "size": 4, "colour": [.50, .45, .36], "tint": 1, "bump": .4, "rough": .85}}, clear=[b.world(list(Polygon(b.SITE2).buffer(3).exterior.coords))])
    print(len(V.views), "views")


def booklet():
    from booklet import Booklet
    from views import Rooms
    from linework import Lines
    from detail import Detail
    L = Lines(F, b.ANGLE, OUT / "drawings")
    r, fr, R = OUT / "renders", json.loads((b.PROJECT / "views.json").read_text()), Rooms(b.PROJECT, b.G)
    m2 = lambda *n: f"{R.total(*n):,.0f}"  # noqa: E731
    area = lambda pts: Polygon(pts).area  # noqa: E731
    pools = sum((q[2] - q[0]) * (q[3] - q[1]) for q in b.POOLS)
    sand = area(b.band(0.0, b.SITE_U1, vs, lambda u: vk(u) - 6.5)) - area(b.LAWN2) - (b.HOUSE2[2] - b.HOUSE2[0]) * (b.HOUSE2[3] - b.HOUSE2[1])
    house = (b.HOUSE2[2] - b.HOUSE2[0]) * (b.HOUSE2[3] - b.HOUSE2[1])
    walk, reeds, lawn = b.SITE_U1 - b.U0, area(b.REEDS), area(b.LAWN2)
    bk = Booklet(b.IDENT, "Bahía Capurro", "Capurro, Montevideo")
    bk.cover("Bay baths", "Playa Capurro, on the bay of Montevideo, below Parque Capurro", r / "deck.jpg")
    bk.split("A beach for the west of the city", [
        "Capurro was the city's favourite beach a century ago. Today the motorway cuts the neighbourhood off from its bay, and the streams bring floating waste to a narrow strip of sand.",
        "The proposal gives the west of the city a beach day again: clean water to swim in, shade, a pier, and a safe way across the motorway."],
        r / "aerial.jpg", size=126, facts=[
            ("Beach", "170 m of sand, at the east end of a rock shore"), ("Bath", f"Two filtered pools, {pools:,.0f} m², on a floating deck"), ("Boardwalk", f"{walk:.0f} m without a step, from the reeds to the bath house"),
            ("Pier", "146 m towards the Cerro"), ("Bath house", f"{house:,.0f} m² with three cooperative kiosks"), ("Lawn", f"{lawn:,.0f} m², with a stage"), ("Crossing", "A footbridge with a lift from Parque Capurro")])
    bk.places(r / "city.jpg", fr["city"], [((27, 40), "Bath house"), ((48, 42), "Harbour bath"), ((20, 24), "Rambla"), ((77, 64), "Pier"), ((80, 77), "Reed edge"), ((66, 91), "Footbridge"), ((43, 57), "Playa Capurro")])
    bk.mosaic([
        {"area": "1 / 1 / 3 / 3", "image": r / "shore.jpg", "caption": ("Playa Capurro", "sand in the east, rocks in the west")},
        {"number": "1870", "what": "The horse tram reaches Capurro. Families come out from the city to bathe.", "tone": "light"},
        {"number": "1910", "what": "Parque Capurro opens above the beach, with terraces, kiosks and a skating rink.", "tone": "a1"},
        {"number": "1980", "what": "The new motorway takes the park's esplanade and cuts it off from the shore.", "tone": "dark"},
        {"number": "Now", "what": "A bath in the bay, a reed edge, a pier and a bridge over the motorway.", "tone": "a2"}], columns="1fr 1fr .8fr .8fr")
    bk.strips("The shore", "From the bridge and the reeds in the west to the bath house in the east, on one walk without steps.", [
        (r / "plan-site.jpg", fr["plan-site"], "Site", [((-176, -70), "Reed edge"), ((-196, 44), "Footbridge"), ((-140, -12), "Sorting hut"), ((-84, -70), "Pier"), ((22, 6), "Beach"), ((90, 24), "Lawn and stage"),
                                                         ((178, 41), "Bath house"), ((105, -30), "Ramp and walkway"), ((92, -80), "Harbour bath")])])
    bk.split("A bath in the bay", [
        "The bay is not always safe to swim in. The harbour bath is: a timber deck that floats 60 m out, round two pools of filtered water.",
        "It rises and falls with the bay on eight mooring piles. A ramp of 1 in 17 and a floating walkway bring everyone to it without a step."], r / "bath.jpg", side="bottom", size=66, tone="a1")
    bk.strips("", "", [(r / "plan-bath.jpg", fr["plan-bath"], "Harbour bath", [((89, -80), "Pool, 30 × 20 m"), ((124, -79), "Children's pool"), ((139.8, -86), "Lifeguards, toilets, filters"), ((89, -63.2), "Loungers"), ((105, -57), "Walkway")])],
              head=False, row=[(r / "beach.jpg", ("Beach", "parasols and loungers on the dry sand")), (r / "lawn.jpg", ("Lawn", "for concerts, with trees on the Rambla side")), (r / "kiosks.jpg", ("Kiosks", "run by cooperatives"))])
    d = Detail((-2.3, -2.72, 3.7, 1.22), page=(300, 197), scale=20)
    d.rect(-2.4, -2.8, .0, -.75, "Water")
    d.rect(.0, -2.8, 3.9, -2.3, "Water")
    d.rect(-2.2, -.50, .0, -.45, "Oak", new=True)
    d.rect(-2.2, -.05, .0, .0, "Oak deck", new=True)
    d.shape([(-2.2, -.95), (-.05, -.95), (-.05, -.50), (-2.2, -.50)], "Concrete", new=True)
    for x in (-2.2, -1.5, -.8, -.13):
        d.rect(x, -.45, x + .08, -.05, "Timber", new=True)
    d.wall(0, -2.3, 0, [("Pool tile", 200)], new=True)
    d.rect(.2, -2.3, 3.9, -2.0, "Pool tile", new=True)
    d.rect(.2, -2.0, 3.9, -.20, "Pool water", new=True)
    d.rect(-2.05, -2.7, -1.70, 1.1, "Steel")
    d.rect(-2.14, -.62, -1.61, -.52, "Steel", new=True)
    d.line((-.5, 0), (-.5, 1.1), new=True)
    d.line((-.55, 1.1), (3.9, 1.1), thin=True, new=True)
    bk.linework([{"svg": d.svg(), "frame": d.frame, "at": (120, 100), "tone": "light", "name": "Edge of the pool", "name_at": (228, 107), "bar_at": (228, 9), "marks": [(-1.1, -.03), (-1.1, -.72), (.1, -1.0), (2.0, -.8), (-1.87, .6), (2.6, -2.55)]}],
                tone="mid", title="A pool that floats", head=(13, 13, 94), head_tone="dark", blocks=[("dark", (0, 0, 120, 297), "")], pictures=[(r / "edge.jpg", ("", ""), (120, 0, 300, 100))], notes=[
                    "Timber deck", "Floats of concrete carry the deck and the pools", "Pool wall of 200 mm, tiled", "Filtered water, 1.8 m deep", "Mooring pile: the deck slides up and down on it", "The bay"])
    bk.axon("Under one roof", r / "axon.png", fr["axon"], tone="mid", size=112, text=["Three timber blocks stand under one roof, with open passages between them. You see the bay from the Rambla through the building."], floors=[], labels=[])
    bk.strips("", "", [(r / "plan-house.jpg", fr["plan-house"], "Bath house", [((151, 37.8), "Lifeguards"), ((148.8, 45.8), "First aid"), ((153.9, 43.4), "Staff"), ((166, 37.4), "Women"), ((182, 37.4), "Men"), ((174, 38.4), "Family rooms"),
                                                                               ((201, 38.8), "Kiosks"), ((201, 46.2), "Stores"), ((178, 28), "Terrace"), ((178, 54), "Boardwalk")])], head=False,
              row=[(r / "house.jpg", ("Bath house", "one roof over three timber blocks, with passages to the beach")), (r / "changing.jpg", ("Changing room", "in from the beach, showers and toilets behind"))])
    bk.mosaic([
        {"area": "1 / 1 / 3 / 3", "image": r / "wetland.jpg", "caption": ("Reed edge", "a loop walk without steps, over the water")},
        {"title": "Clean water first", "tone": "a1", "text": [
            "Floating waste from the Pantanoso and the Miguelete gathers in the west corner. A floating boom steers it into a planted reed edge.",
            "Local cooperatives empty the boom and sort what they collect in a hut beside the boardwalk."]},
        {"image": r / "hut.jpg", "caption": ("Sorting hut", "open to the boardwalk")}], columns="1fr 1fr 1.1fr", rows="1fr 1fr")
    bk.mosaic([
        {"area": "1 / 1 / 2 / 3", "image": r / "bridge.jpg", "caption": ("Footbridge", "from the park's own footpath, with a lift and a stair")},
        {"title": "Across the motorway", "tone": "dark", "text": [
            "Since 1980 the motorway has stood between Parque Capurro and its beach. A footbridge crosses it at the level of the park and lands beside the boardwalk, not on it."]},
        {"area": "2 / 1 / 3 / 2", "image": r / "boardwalk.jpg", "caption": ("Boardwalk", "on piles over the rocks")},
        {"area": "2 / 2 / 3 / 4", "image": r / "pier.jpg", "caption": ("Pier", "towards the Cerro, level from end to end")}], columns="1fr 1fr 1fr", rows="1.25fr 1fr")
    bk.strips("From the bay to the park", "The bay is on the left, the city on the right.", [
        (r / "section-bridge.jpg", fr["section-bridge"], "Through the footbridge", [((36, 4), "Reed edge"), ((82, 13.6), "Lift and stair"), ((128, 11.6), "Footbridge"), ((186, 14), "Parque Capurro")]),
        (r / "section-bath.jpg", fr["section-bath"], "Through the bath", [((30, 4), "Harbour bath"), ((66, 3.4), "Walkway"), ((98, 4.4), "Ramp"), ((132, 6), "Lawn"), ((166, 8), "Rambla")])])
    svg, f = L.plan("Bath house plan", (142, 20, 214, 60), page=(420, 175), scale=200)
    s2, f2 = L.plan("Float Floor Plan", (62, -100, 148, -54), page=(240, 122), scale=400)
    bk.linework([{"svg": svg, "frame": f, "at": (0, 0), "name": "Bath house", "name_at": (13, 9), "bar_at": (13, 130), "labels": [((151, 37.8), "Lifeguards"), ((148.8, 45.8), "First aid"), ((166, 37.4), "Women"), ((182, 37.4), "Men"), ((174, 38.4), "Families"),
                    ((201, 46.2), "Stores"), ((201, 38.8), "Kiosks"), ((178, 26), "Terrace")]},
                 {"svg": s2, "frame": f2, "at": (0, 175), "tone": "dark", "name": "Harbour bath", "name_at": (13, 181), "bar_at": (13, 9), "labels": [((89, -80), "Pool"), ((124, -79), "Children")]}],
                tone="light", pictures=[(r / "aid.jpg", ("First aid", "beside the lifeguards"), (240, 175, 180, 122))])
    bk.mosaic([
        {"area": "1 / 1 / 3 / 3", "image": r / "pier-head.jpg", "caption": ("From the pier", "back to the beach and the city")},
        {"number": f"{pools:,.0f}", "unit": "m²", "what": "of filtered pools in the bay", "tone": "a1"},
        {"number": f"{walk:.0f}", "unit": "m", "what": "of boardwalk without a step", "tone": "light"},
        {"number": f"{reeds:,.0f}", "unit": "m²", "what": "of reed edge", "tone": "light"},
        {"number": f"{sand:,.0f}", "unit": "m²", "what": "of beach, kept as it is", "tone": "a2"},
        {"area": "3 / 1 / 4 / 5", "title": "Made for the bay", "tone": "dark", "facts": [
            ("Water", "Pool water is filtered and tested on the deck; nobody swims in the bay itself until its water is tested"),
            ("Storms", "The deck rides on piles; loungers, shades and boom come in before a strong south wind"),
            ("Shore", "Boardwalk, pier and hut stand on piles over the rocks, so the shore keeps its shape"),
            ("Neighbours", "Nothing is built on the depot in the east; the rock armour under the Rambla stays")]}],
        columns="1fr 1fr .8fr .8fr", rows="1fr 1fr .82fr")
    bk.closing("Bahía Capurro", "A beach day again, for the west of the city.", r / "west.jpg", credit="Surroundings: IDEuy, national aerial survey 2017-2018, © OpenStreetMap contributors, and Microsoft building footprints (ODbL)")
    print("booklet", bk.write(OUT / "Bahía Capurro - Bay baths.pdf", OUT / "_work"), len(bk.pages), "pages")


if __name__ == "__main__":
    for step in sys.argv[1:]:
        {"views": views, "booklet": booklet}[step]()
