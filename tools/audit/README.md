# audit

Checks on a finished model and booklet (decisions P35, P37, P40, P42).

| File | What it does |
|---|---|
| `audit.py` | Reads an IFC. Walks in from the street through doors, stairs and lifts, and lists the rooms, closed places and furniture with a fault. `--maps` draws each storey |
| `facing.py <model.ifc>` | Does every piece of furniture look the right way? `--list 40` names the wrong ones, `--plan <folder>` draws each floor with arrows, `--json` writes them for the build stage `facing` |
| `openings.py <model.ifczip ...>` | Doors and windows that overlap in one wall (elements to demolish do not count), and elements that have no shape (F53) |
| `run.sh <slug> [folder]` | Exports the project's model from NicBim and audits it |
| `redo.sh <slug> <backup> <stage ...>` | Puts a project back to a copy in `~/nicbim-projects-backup` and runs its review stages again. **It overwrites the project's folder in `~/nicbim-projects`** |
| `white.py <booklet.pdf ...>` | The share of empty paper on each page |

A release needs: no room without a way in, no room blocked by furniture, no people models, no
furniture that looks the wrong way, no doors or windows that overlap, no
element without a shape.

The build stage `facing` (`tools/nbkit/reviewkit.py`) turns what `facing.py` finds and removes what a turn cannot
help. It checks again until nothing changes:

```sh
tools/nbkit/run projects/<slug>/scripts/build.py facing
```

Known false findings: roofs, water, floor strips inside walls, shafts, railings on voids, chamfered corners.
