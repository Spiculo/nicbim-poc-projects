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
| Releases | `concept-v1`, tag `estacion-central/concept-v1` |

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
| `site/` | Site data: `site.json`, `osm.json`, `dem.json` (OpenStreetMap, Copernicus GLO-90), `context.json` (context choices and the terrain grade), `map-style.json` (the booklet map). `context/` is generated and ignored. |
| `scripts/build.py` | Builds the model, one NicBim version per milestone (M0 to M5) and the design option. |
| `scripts/outputs.py` | Renders, option views, exploded floors, sheet PDFs, drawing SVGs, IFC and the booklet. |
| `identity.json` | Fonts, pens, purposes, surfaces, materials, types and room colours. |
| `outputs/concept-v1/` | The booklet (A3 PDF), the A1 sheet PDFs, drawing SVGs, renders, diagrams and one IFC per design (`.ifczip`). `_work/` holds raw snapshots and is ignored. |

## Rebuild

```sh
pixi run python -I tools/geo/site.py projects/estacion-central/site -34.89854 -56.19381 450   # only to refresh the site data
pixi run python -I tools/geo/context.py projects/estacion-central/site
tools/nbkit/run projects/estacion-central/scripts/build.py setup existing program options park life documents
tools/nbkit/run projects/estacion-central/scripts/outputs.py renders options diagrams exports
pixi run python -I projects/estacion-central/scripts/outputs.py finish booklet
```

The model is built in `~/nicbim-projects/estacion-central` (decision P19). Remove that folder first for a
clean build: each stage adds a new NicBim version to what is there. Set `DRAFT=1 RELEASE=draft` for quick
half-size test renders.
