# Plaza Independencia: A plaza of shade

Plaza Independencia is the main plaza of Montevideo, between the Ciudad Vieja and Avenida 18 de Julio. It
holds the monument to José Artigas and his mausoleum. This proposal keeps the plaza as it is and gives its two
long sides shade and places to sit: sixteen shade frames that stand on their own granite benches, movable
chairs, trees between the frames, ramps at the crossings, a step-free way to the mausoleum, and the old public
toilets reopened. Nothing is dug and nothing is bolted down.

This is an independent design study. It is not an official project of the Intendencia de Montevideo.

| Item | Value |
|---|---|
| Slug | `plaza-independencia` |
| Site | Plaza Independencia, Ciudad Vieja (real outline, OpenStreetMap way 36001728; UTM 21S) |
| Identity | Civic calm (`identity.json`) |
| Releases | `concept-v2` (revision C2); `concept-v1`, tag `plaza-independencia/concept-v1` |

## Docs

- [Feasibility](docs/feasibility.md): limits of the site, the check of one frame, the order of work
- [Brief](docs/brief.md): site, the plaza as it stands, program, levels, identity
- [Decisions](docs/decisions.md): what was decided and why
- [Options tried](docs/options.md): shade on the long sides and one canopy over the centre
- [Graphic identity and changes](docs/graphic-standard.md)
- [Roadmap](docs/roadmap.md): the milestones and where each one is in the model history

## Folders

| Folder | What it holds |
|---|---|
| `model/` | The mirror of the project's local NicBim repository (`main`), added with `git subtree` at each milestone tag. NicBim owns it; do not edit it by hand. |
| `site/` | Site data: `site.json`, `osm.json`, `dem.json` (OpenStreetMap, IDEuy survey), `context.json` (context choices and the terrain grade), `map-style.json` (the booklet map). `context/` is generated and ignored. |
| `scripts/build.py` | Builds the model, one NicBim version per milestone (M0 to M4) and the design option. |
| `scripts/book.py` | The views and the booklet. |
| `scripts/outputs.py` | Sheet PDFs, drawing SVGs, areas and IFC. |
| `render.json`, `views.json` | Written by `book.py views`: cameras, sun, and the frame of each drawing. |
| `identity.json` | Fonts, pens, purposes, surfaces, materials, types and room colours. |
| `outputs/concept-v2/` | The booklet (A3 PDF), the A1 sheet PDFs, drawing SVGs, renders and one IFC per design (`.ifczip`). `_work/` is ignored. |

## Rebuild

```sh
pixi run python -I tools/geo/site.py projects/plaza-independencia/site -34.90648 -56.19976 450   # only to refresh the site data
pixi run python -I tools/geo/context.py projects/plaza-independencia/site
tools/nbkit/run projects/plaza-independencia/scripts/build.py setup existing program options life facing documents
tools/nbkit/run projects/plaza-independencia/scripts/outputs.py exports
pixi run python -I projects/plaza-independencia/scripts/book.py views
pixi run python tools/render/render.py projects/plaza-independencia
pixi run python -I projects/plaza-independencia/scripts/book.py booklet
```

The model is built in `~/nicbim-projects/plaza-independencia` (decision P19). Remove that folder first for a
clean build: each stage adds a new NicBim version to what is there. Set `SCALE=.4 SAMPLES=32` for quick
test renders.
