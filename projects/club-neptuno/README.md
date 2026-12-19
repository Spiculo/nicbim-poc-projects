# Club Neptuno: Open water

Club Neptuno is a 1945 sports club in Ciudad Vieja, Montevideo, with the only 50 m pool in the city. It has
been closed since 2019. This proposal opens it again as a public pool and sports club, with a new facade, a
public roof garden, fifteen homes and a day centre.

| Item | Value |
|---|---|
| Slug | `club-neptuno` |
| Site | Juan Lindolfo Cuestas and Piedras, Ciudad Vieja (real lot, OpenStreetMap; UTM 21S) |
| Identity | Pool (`identity.json`) |
| Release | `concept-v1` (tag `club-neptuno/concept-v1`) |

## Docs

- [Brief](docs/brief.md): site, program, levels, identity
- [Decisions](docs/decisions.md): what was decided and why
- [Options tried](docs/options.md): the three facades and the smaller choices
- [Roadmap](docs/roadmap.md): the milestones and where each one is in the model history

## Folders

| Folder | What it holds |
|---|---|
| `model/` | The mirror of the project's local NicBim repository (`main`), added with `git subtree` at each milestone tag. NicBim owns it; do not edit it by hand. |
| `site/` | Site data: `site.json`, `osm.json`, `dem.json` (OpenStreetMap, Copernicus GLO-90), `context.json` (context choices and the terrain grade), `map-style.json` (the booklet map). `context/` is generated and ignored. |
| `scripts/build.py` | Builds the model, one NicBim version per milestone (M0 to M5). |
| `scripts/outputs.py` | Renders, option views, exploded floors, sheet PDFs, drawing SVGs, IFC and the booklet. |
| `identity.json` | Fonts, pens, purposes, surfaces, materials, types and room colours. |
| `outputs/concept-v1/` | The booklet (A3 PDF), the A1 sheet PDFs, drawing SVGs, renders, diagrams and one IFC per facade option (`.ifczip`). `_work/` holds raw snapshots and is ignored. |

## Rebuild

```sh
pixi run python -I tools/geo/context.py projects/club-neptuno/site
tools/nbkit/run projects/club-neptuno/scripts/build.py setup existing program options facade life documents
tools/nbkit/run projects/club-neptuno/scripts/outputs.py renders options diagrams exports
pixi run python -I projects/club-neptuno/scripts/outputs.py finish booklet
```

The model is built in `~/nicbim-projects/club-neptuno` (decision P19). Remove that folder first for a clean
build: each stage adds a new NicBim version to what is there.
