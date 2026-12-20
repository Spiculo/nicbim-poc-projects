# Bahía Capurro: Bay baths

Playa Capurro is the narrow beach on the west side of the Bahía de Montevideo, below Parque Capurro. A century
ago it was the city's favourite beach; since 1980 the motorway has cut it off from its neighbourhood, and the
streams bring floating waste to its sand. This proposal gives the west of the city a beach day again: a planted
reed edge and a floating boom that catch the waste, a floating harbour bath with filtered pools, a pier towards
the Cerro, a boardwalk, a bath house with cooperative kiosks, a lawn for concerts, and a footbridge with a lift
from Parque Capurro over the motorway.

This is an independent design study. It is not an official project of the Intendencia de Montevideo.

| Item | Value |
|---|---|
| Slug | `bahia-capurro` |
| Site | Playa Capurro, Capurro (real shore and streets from OpenStreetMap; UTM 21S) |
| Identity | Estuary (`identity.json`) |
| Releases | `concept-v1`, tag `bahia-capurro/concept-v1` |

## Docs

- [Brief](docs/brief.md): site, the beach as it stands, program, levels, identity
- [Decisions](docs/decisions.md): what was decided and why
- [Options tried](docs/options.md): the floating bath and the sea pool at the shore
- [Graphic identity and changes](docs/graphic-standard.md)
- [Roadmap](docs/roadmap.md): the milestones and where each one is in the model history

## Folders

| Folder | What it holds |
|---|---|
| `model/` | The mirror of the project's local NicBim repository (`main`), added with `git subtree` at each milestone tag. NicBim owns it; do not edit it by hand. |
| `site/` | Site data: `site.json`, `osm.json`, `dem.json` (OpenStreetMap, Copernicus GLO-90), `context.json` (context choices and the terrain grade, written by `build.py context`), `map-style.json` (the booklet map). `context/` is generated and ignored. |
| `scripts/build.py` | Builds the model, one NicBim version per milestone (M0 to M4) and the design option; `build.py context` writes `site/context.json`. |
| `scripts/outputs.py` | Renders, option views, sheet PDFs, drawing SVGs, IFC and the booklet. |
| `identity.json` | Fonts, pens, purposes, surfaces, materials, types and room colours. |
| `outputs/concept-v1/` | The booklet (A3 PDF), the A1 sheet PDFs, drawing SVGs, renders and one IFC per design (`.ifczip`). `_work/` holds raw snapshots and is ignored. |

## Rebuild

```sh
pixi run python -I tools/geo/site.py projects/bahia-capurro/site -34.8730 -56.2125 650   # only to refresh the site data
pixi run python -I projects/bahia-capurro/scripts/build.py context
pixi run python -I tools/geo/context.py projects/bahia-capurro/site
tools/nbkit/run projects/bahia-capurro/scripts/build.py setup existing program options life documents
tools/nbkit/run projects/bahia-capurro/scripts/outputs.py renders options exports
pixi run python -I projects/bahia-capurro/scripts/outputs.py finish booklet
```

The model is built in `~/nicbim-projects/bahia-capurro` (decision P19). Remove that folder first for a clean
build: each stage adds a new NicBim version to what is there. Set `DRAFT=1 RELEASE=draft` for quick half-size
test renders.
