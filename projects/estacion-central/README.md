# Estación Central: The station returns

The Estación Central General Artigas is the 1897 railway station of Montevideo, in La Aguada. It has been
closed to trains since 2003. This proposal opens it again as the city's covered public room: a park under
the great iron arch, a market for local producers on Paraguay, workshops and tech studios in the old offices,
a civic hall in the booking hall, and new plazas on La Paz and on the former track land.

This is an independent design study. It is not an official project of the State or of the site owner.

| Item | Value |
|---|---|
| Slug | `estacion-central` |
| Site | La Paz and Paraguay, La Aguada (real outline, OpenStreetMap way 81685413; UTM 21S) |
| Identity | Platform (`identity.json`) |
| Releases | `concept-v2` (revision C2, integral review); `concept-v1`, tag `estacion-central/concept-v1` |

## Docs

- [Brief](docs/brief.md): site, the station as it stands, program, levels, identity
- [Decisions](docs/decisions.md): what was decided and why
- [Options tried](docs/options.md): the covered park and the market under the arch
- [Graphic identity and changes](docs/graphic-standard.md)
- [Roadmap](docs/roadmap.md): the milestones and where each one is in the model history

## Folders

| Folder | What it holds |
|---|---|
| `model/` | The mirror of the project's local NicBim repository (`main`), added with `git subtree` at each milestone tag. NicBim owns it; do not edit it by hand. |
| `site/` | Site data: `site.json`, `osm.json`, `dem.json` (OpenStreetMap, IDEuy survey, Copernicus GLO-90), `context.json` (context choices and the terrain grade), `map-style.json` (the booklet map). `context/` is generated and ignored. |
| `scripts/build.py` | Builds the model, one NicBim version per milestone (M0 to M5) and the design option. |
| `scripts/review.py` | The stages of the integral review (revision C2), called by `build.py`. |
| `scripts/book.py` | The views and the booklet. |
| `scripts/outputs.py` | Sheet PDFs, drawing SVGs, areas and IFC. |
| `render.json`, `views.json` | Written by `book.py views`: cameras, sun, and the frame of each drawing. |
| `identity.json` | Fonts, pens, purposes, surfaces, materials, types and room colours. |
| `outputs/concept-v2/` | The current release: the booklet (A3 PDF), the A1 sheet PDFs, drawing SVGs, renders and the IFC (`.ifczip`). `_work/` is ignored. |

## Rebuild

```sh
pixi run python -I tools/geo/site.py projects/estacion-central/site -34.89854 -56.19381 450   # only to refresh the site data
pixi run python -I tools/geo/context.py projects/estacion-central/site
tools/nbkit/run projects/estacion-central/scripts/build.py setup existing program options park life documents
tools/nbkit/run projects/estacion-central/scripts/build.py review finishes gables openings facing documents2
tools/nbkit/run projects/estacion-central/scripts/outputs.py exports
pixi run python -I projects/estacion-central/scripts/book.py views
pixi run python tools/render/render.py projects/estacion-central
pixi run python -I projects/estacion-central/scripts/book.py booklet
```

The model is built in `~/nicbim-projects/estacion-central` (decision P19). Remove that folder first for a
clean build: each stage adds a new NicBim version to what is there. Set `SCALE=.4 SAMPLES=32` for quick
test renders.
