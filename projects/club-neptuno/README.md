# Club Neptuno: Open water

Club Neptuno is a 1945 sports club in Ciudad Vieja, Montevideo, with the only 50 m pool in the city. It has
been closed since 2019. This proposal opens it again as a public pool and sports club, with a new facade, a
sports health centre, studios and classrooms in the middle floors, a public roof garden with shops, a café and
a bar, and a day centre.

| Item | Value |
|---|---|
| Slug | `club-neptuno` |
| Site | Juan Lindolfo Cuestas and Piedras, Ciudad Vieja (real lot, OpenStreetMap; UTM 21S) |
| Identity | Pool (`identity.json`) |
| Releases | `concept-v1` (first design); `concept-v2` (revision C2); `concept-v3` (revision C3, no homes); `concept-v4` (revision C4, integral review), not tagged yet. Tags `club-neptuno/concept-v1` to `club-neptuno/concept-v3` |

## Docs

- [Brief](docs/brief.md): site, program, levels, identity
- [Decisions](docs/decisions.md): what was decided and why
- [Options tried](docs/options.md): the three facades and the smaller choices
- [Roadmap](docs/roadmap.md): the milestones and where each one is in the model history
- [Structure](docs/structure.md): what stays, what is added, loads and checks
- [Services](docs/services.md): plant, risers, systems, night zones

## Folders

| Folder | What it holds |
|---|---|
| `model/` | The mirror of the project's local NicBim repository (`main`), added with `git subtree` at each milestone tag. NicBim owns it; do not edit it by hand. |
| `site/` | Site data: `site.json`, `osm.json`, `dem.json` (OpenStreetMap, IDEuy survey, Copernicus GLO-90), `context.json` (context choices and the terrain grade), `map-style.json` (the booklet map). `context/` is generated and ignored. |
| `scripts/build.py` | Builds the model, one NicBim version per milestone (M0 to M5, then M6 to M10 from `scripts/revision.py`). |
| `scripts/revision.py` | Revisions C2 (routes, public roof, homes, structure and services, documents) and C3 (rooms in place of the homes, documents). |
| `scripts/review.py` | The stages of the integral review (revision C4), called by `build.py`. |
| `scripts/book.py` | The views and the booklet. |
| `scripts/outputs.py` | Sheet PDFs, drawing SVGs, areas and IFC. |
| `render.json`, `views.json` | Written by `book.py views`: cameras, sun, and the frame of each drawing. |
| `identity.json` | Fonts, pens, purposes, surfaces, materials, types and room colours. |
| `outputs/concept-v4/` | The current release: the booklet (A3 PDF), the A1 sheet PDFs, drawing SVGs, renders and the IFC (`.ifczip`). `_work/` is ignored. |

## Rebuild

```sh
pixi run python -I tools/geo/context.py projects/club-neptuno/site
tools/nbkit/run projects/club-neptuno/scripts/build.py setup existing program options facade life documents
tools/nbkit/run projects/club-neptuno/scripts/build.py routes roof homes engineering documents2
tools/nbkit/run projects/club-neptuno/scripts/build.py rooms_c3 documents3
tools/nbkit/run projects/club-neptuno/scripts/build.py review extras finishes court facing desk documents4
tools/nbkit/run projects/club-neptuno/scripts/outputs.py exports
pixi run python -I projects/club-neptuno/scripts/book.py views
pixi run python tools/render/render.py projects/club-neptuno
pixi run python -I projects/club-neptuno/scripts/book.py booklet
```

The model is built in `~/nicbim-projects/club-neptuno` (decision P19). Remove that folder first for a clean
build: each stage adds a new NicBim version to what is there.
