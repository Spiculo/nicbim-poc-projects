# Torre Aguada: Vertical neighbourhood

A tower of about 200 m on the former rail yard north of the Estación Central, in La Aguada. It works as a
neighbourhood stacked in the air: 368 homes of every kind (cooperatives, social rent and market homes) in
groups of eight floors, each group with its own sky garden, and a free public viewpoint at the top. Its base
carries the station plaza north as a covered passage, with a school and childcare, a health centre, shops and
a café.

This is an independent design study. The lot is hypothetical: the status of the rail land must be checked.

| Item | Value |
|---|---|
| Slug | `torre-aguada` |
| Site | The former rail yard between Rambla Sud América and Paraguay, between the lines of Nueva York and Asunción, La Aguada (OpenStreetMap; UTM 21S) |
| Identity | Ceibo (`identity.json`) |
| Releases | `concept-v1`, tag `torre-aguada/concept-v1` |

## Docs

- [Brief](docs/brief.md): the site, the program, the levels, the identity
- [Decisions](docs/decisions.md): what was decided and why
- [Options tried](docs/options.md): one tower or two
- [Graphic identity and changes](docs/graphic-standard.md)
- [Roadmap](docs/roadmap.md): the milestones and where each one is in the model history

## Folders

| Folder | What it holds |
|---|---|
| `model/` | The mirror of the project's local NicBim repository (`main`), added with `git subtree` at each milestone tag. NicBim owns it; do not edit it by hand. |
| `site/` | Site data: `site.json`, `osm.json`, `dem.json` (OpenStreetMap, Copernicus GLO-90), `context.json` (context choices, written by `build.py context`), `map-style.json` (the booklet map). `context/` is generated and ignored. |
| `scripts/build.py` | Builds the model, one NicBim version per milestone (M0 to M4) and the design option; `build.py context` writes `site/context.json`. |
| `scripts/outputs.py` | Renders, option views, floor diagrams, sheet PDFs, drawing SVGs, IFC and the booklet. |
| `identity.json` | Fonts, pens, purposes, surfaces, materials, layered wall and floor types, room colours. |
| `outputs/concept-v1/` | The booklet (A3 PDF), the A1 sheet PDFs, drawing SVGs, renders, floor diagrams and one IFC per design (`.ifczip`). `_work/` holds raw snapshots and is ignored. |

## Rebuild

```sh
pixi run python -I tools/geo/site.py projects/torre-aguada/site -34.8966 -56.19421 500   # only to refresh the site data
pixi run python -I projects/torre-aguada/scripts/build.py context
pixi run python -I tools/geo/context.py projects/torre-aguada/site
tools/nbkit/run projects/torre-aguada/scripts/build.py setup base tower options life documents
tools/nbkit/run projects/torre-aguada/scripts/outputs.py renders options diagrams exports
pixi run python -I projects/torre-aguada/scripts/outputs.py finish booklet
```

The model is built in `~/nicbim-projects/torre-aguada` (decision P19). Remove that folder first for a clean
build: each stage adds a new NicBim version to what is there. Set `DRAFT=1 RELEASE=draft` for quick half-size
test renders.
