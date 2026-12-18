# Entourage library

Trees, plants, people, furniture, street furniture, vehicles, boats and trains for the projects (decision
P27). Every model is CC0 1.0 (public domain); [CREDITS.md](CREDITS.md) names each source and author.

![Contact sheet](contact-sheet.png)

| File | What it holds |
|---|---|
| `trees.ifc` | Plane trees, jacarandas in flower, ceibos in flower, ash, canary and tall palms, maritime pines, poplar, young street tree |
| `plants.ifc` | Shrubs, reeds, grass tufts, flowers, potted plant, rocks |
| `people.ifc` | 47 people: eight characters standing, walking and sitting, plus young people, children and a worker |
| `furniture.ifc` | Beds, sofas, chairs, tables, kitchens, bathrooms, shelves, market displays |
| `street.ifc` | Street lamps, a wooden bench, garden seats, café sets, parasols, shelving |
| `vehicles.ifc` | Cars, taxi, vans, lorries, boats, ships, containers, trains and trams |
| `catalogue.json` | Asset id -> file, type GlobalId, kind, size in metres, triangle count |

## How it is made

`tools/entourage/fetch.py` downloads the sources listed in `tools/entourage/sources.json` (Kenney through
github.com/shorepine/kenney, Quaternius through Poly Pizza, Poly Haven through its API), and keeps each
source's licence and author. Only CC0 sources are used.

`tools/entourage/build_library.py` turns each model into flat-coloured parts (`convert.py`):

- the colour of each triangle is the material colour times its texture at the triangle's centre, so the
  low-poly atlas models keep their colours;
- skinned characters are posed with their own animations (idle, walk, sit), not left in a T-pose;
- each model is scaled to a real size (its plan size, or its height where the plan size would distort it:
  the Kenney "bench" is a one-seat garden seat, so it is scaled to 0.9 m high), turned Z-up, and its base
  centre put at the origin;
- foliage is retinted per species (`library.json`), keeping each part's light and shade.

Each asset is one IFC type (millimetres, like NicBim projects) with a Body representation map (one
triangulated face set per colour, each with its surface style) and a Plan *Annotation* map: tree canopies,
palm stars and outlines. NicBim draws that symbol in plans (D86) and the body in 3D. Each type's GlobalId
comes from its asset id, so a rebuild keeps the same ids and only changed assets differ.

For long benches, the projects use built-in benches (a slab type with an oak layer) instead of a library
object.

## Use in NicBim

`tools/nbkit` loads the files as NicBim's office library when a project opens; `Studio.ent("jacaranda_1")`
gives the object key and `Studio.place_at(asset, level, x, y, z, angle)` places one. NicBim copies a type into
the project the first time it is placed; later placements reuse it.

## Rebuild

```sh
pixi run python -I tools/entourage/fetch.py ~/poc-downloads/entourage
pixi run python -I tools/entourage/build_library.py ~/poc-downloads/entourage standards/entourage
```
