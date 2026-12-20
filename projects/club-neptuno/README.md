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
| Releases | `concept-v1` (first design); `concept-v2` (revision C2); `concept-v3` (revision C3, no homes), tags `club-neptuno/concept-v1` to `club-neptuno/concept-v3` |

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
| `site/` | Site data: `site.json`, `osm.json`, `dem.json` (OpenStreetMap, Copernicus GLO-90), `context.json` (context choices and the terrain grade), `map-style.json` (the booklet map). `context/` is generated and ignored. |
| `scripts/build.py` | Builds the model, one NicBim version per milestone (M0 to M5, then M6 to M10 from `scripts/revision.py`). |
| `scripts/revision.py` | Revisions C2 (routes, public roof, homes, structure and services, documents) and C3 (rooms in place of the homes, documents). |
| `scripts/outputs.py` | Renders, option views, exploded floors, sheet PDFs, drawing SVGs, IFC and the booklet. |
| `identity.json` | Fonts, pens, purposes, surfaces, materials, types and room colours. |
| `outputs/concept-v1/` to `outputs/concept-v3/` | Per release: the booklet (A3 PDF), the A1 sheet PDFs, drawing SVGs, renders, diagrams and one IFC per facade option (`.ifczip`). `_work/` holds raw snapshots and is ignored. |

## Rebuild

```sh
pixi run python -I tools/geo/context.py projects/club-neptuno/site
tools/nbkit/run projects/club-neptuno/scripts/build.py setup existing program options facade life documents
tools/nbkit/run projects/club-neptuno/scripts/build.py routes roof homes engineering documents2
tools/nbkit/run projects/club-neptuno/scripts/build.py rooms_c3 documents3
tools/nbkit/run projects/club-neptuno/scripts/outputs.py renders options diagrams exports
pixi run python -I projects/club-neptuno/scripts/outputs.py finish booklet
```

The model is built in `~/nicbim-projects/club-neptuno` (decision P19). Remove that folder first for a clean
build: each stage adds a new NicBim version to what is there.
