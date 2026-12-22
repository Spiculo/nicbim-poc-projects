# Hotel Nacional: Open house

The Hotel Nacional fills a whole block of Ciudad Vieja, across Piedras street from the Club Neptuno. Emilio
Reus had it built as a grand hotel from 1888 to 1890, to the design of Juan Tosi; a financial crisis stopped
the works and it never opened. For most of the 20th century it was the University's house, and it has stood
empty since the 1970s. This proposal restores its street facades and gives it back to students and young
workers: 78 homes round the two courtyards, new balconies on the courtyard facades, and a ground floor open to
the neighbourhood, with a library in the old ballroom, a study room, a café and workshops.

This is an independent design study. It is not a project of the building's owner.

| Item | Value |
|---|---|
| Slug | `hotel-nacional` |
| Site | The block of Cerrito, Piedras, Ingeniero Monteverde and Juan Lindolfo Cuestas, Ciudad Vieja (outline from OpenStreetMap, relation 11291065; UTM 21S) |
| Identity | Restored (`identity.json`) |
| Releases | `concept-v2` (revision C2, integral review); `concept-v1`, tag `hotel-nacional/concept-v1` |

## Docs

- [Brief](docs/brief.md): the site, the building as it stands, the program, the levels, the identity
- [Decisions](docs/decisions.md): what was decided and why
- [Options tried](docs/options.md): the open roof and the mansards rebuilt
- [Graphic identity and changes](docs/graphic-standard.md)
- [Roadmap](docs/roadmap.md): the milestones and where each one is in the model history

## Folders

| Folder | What it holds |
|---|---|
| `model/` | The mirror of the project's local NicBim repository (`main`), added with `git subtree` at each milestone tag. NicBim owns it; do not edit it by hand. |
| `site/` | Site data: `site.json`, `osm.json`, `dem.json` (OpenStreetMap, IDEuy survey, Copernicus GLO-90), `context.json` (context choices and the street grade, written by `build.py context`), `map-style.json` (the booklet map). `context/` is generated and ignored. |
| `scripts/build.py` | Builds the model, one NicBim version per milestone (M0 to M4) and the design option; `build.py context` writes `site/context.json`. |
| `scripts/review.py` | The stages of the integral review (revision C2), called by `build.py`. |
| `scripts/book.py` | The views and the booklet. |
| `scripts/outputs.py` | Sheet PDFs, drawing SVGs, areas and IFC. |
| `render.json`, `views.json` | Written by `book.py views`: cameras, sun, and the frame of each drawing. |
| `identity.json` | Fonts, pens, purposes, surfaces, materials, layered wall and floor types, room colours. |
| `outputs/concept-v2/` | The current release: the booklet (A3 PDF), the A1 sheet PDFs, drawing SVGs, renders and the IFC (`.ifczip`). `_work/` is ignored. |

## Rebuild

```sh
pixi run python -I tools/geo/site.py projects/hotel-nacional/site -34.90755 -56.21410 400   # only to refresh the site data
pixi run python -I projects/hotel-nacional/scripts/build.py context
pixi run python -I tools/geo/context.py projects/hotel-nacional/site
tools/nbkit/run projects/hotel-nacional/scripts/build.py setup existing program options life documents
tools/nbkit/run projects/hotel-nacional/scripts/build.py review finishes openings facing documents2
tools/nbkit/run projects/hotel-nacional/scripts/outputs.py exports
pixi run python -I projects/hotel-nacional/scripts/book.py views
pixi run python tools/render/render.py projects/hotel-nacional
pixi run python -I projects/hotel-nacional/scripts/book.py booklet
```

The model is built in `~/nicbim-projects/hotel-nacional` (decision P19). Remove that folder first for a clean
build: each stage adds a new NicBim version to what is there. Set `SCALE=.4 SAMPLES=32` for quick
test renders.
