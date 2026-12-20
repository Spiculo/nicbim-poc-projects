# Plaza Independencia: A plaza of shade

Plaza Independencia is the main plaza of Montevideo, between the Ciudad Vieja and Avenida 18 de Julio. It
holds the monument to José Artigas and his mausoleum. This proposal keeps the plaza's open axis and gives its
two long sides shade, water and places to sit: light shade frames with granite benches and movable chairs,
water plates round Thays' four fountains, trees at the edges, ramps and lifts, and the old public toilets
reopened.

This is an independent design study. It is not an official project of the Intendencia de Montevideo.

| Item | Value |
|---|---|
| Slug | `plaza-independencia` |
| Site | Plaza Independencia, Ciudad Vieja (real outline, OpenStreetMap way 36001728; UTM 21S) |
| Identity | Civic calm (`identity.json`) |
| Releases | `concept-v1`, tag `plaza-independencia/concept-v1` |

## Docs

- [Brief](docs/brief.md): site, the plaza as it stands, program, levels, identity
- [Decisions](docs/decisions.md): what was decided and why
- [Options tried](docs/options.md): shade on the long sides and one canopy over the centre
- [Graphic identity and changes](docs/graphic-standard.md)
- [Roadmap](docs/roadmap.md): the milestones and where each one is in the model history

## Folders

| Folder | What it holds |
|---|---|
| `model/` | The mirror of the project's local NicBim repository (`main`), added with `git subtree` at each milestone tag. NicBim owns it; do not edit it by hand. |
| `site/` | Site data: `site.json`, `osm.json`, `dem.json` (OpenStreetMap, Copernicus GLO-90), `context.json` (context choices and the terrain grade), `map-style.json` (the booklet map). `context/` is generated and ignored. |
| `scripts/build.py` | Builds the model, one NicBim version per milestone (M0 to M4) and the design option. |
| `scripts/outputs.py` | Renders, option views, exploded levels, sheet PDFs, drawing SVGs, IFC and the booklet. |
| `identity.json` | Fonts, pens, purposes, surfaces, materials, types and room colours. |
| `outputs/concept-v1/` | The booklet (A3 PDF), the A1 sheet PDFs, drawing SVGs, renders, diagrams and one IFC per design (`.ifczip`). `_work/` holds raw snapshots and is ignored. |

## Rebuild

```sh
pixi run python -I tools/geo/site.py projects/plaza-independencia/site -34.90648 -56.19976 450   # only to refresh the site data
pixi run python -I tools/geo/context.py projects/plaza-independencia/site
tools/nbkit/run projects/plaza-independencia/scripts/build.py setup existing program options life documents
tools/nbkit/run projects/plaza-independencia/scripts/outputs.py renders options diagrams exports
pixi run python -I projects/plaza-independencia/scripts/outputs.py finish booklet
```

The model is built in `~/nicbim-projects/plaza-independencia` (decision P19). Remove that folder first for a
clean build: each stage adds a new NicBim version to what is there. Set `DRAFT=1 RELEASE=draft` for quick
half-size test renders.
