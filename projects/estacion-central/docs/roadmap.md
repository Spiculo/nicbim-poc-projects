# Roadmap

Milestones for this project. They follow the [programme milestones](../../../docs/roadmap.md#project-milestones),
merged where one NicBim version covers several of them (one build stage, one version). The model lives in the
local repository `~/nicbim-projects/estacion-central` (decision P19); `model/` mirrors its `main`.

| Milestone | Content | NicBim version (stage) | Status |
|---|---|---|---|
| M0 Brief | Brief, site, programme | — ([brief.md](brief.md)) | **Done** |
| M1 Site and levels | Georeference, graded terrain, La Aguada context, identity, levels | M0 Site, identity and levels (`setup`) | **Done** |
| M2 Massing and walls | The 1897 station as it stands: walls, floors, roofs, towers, the arch and its ribs, platforms, tracks (status existing) | M1 The station as it stands (`existing`) | **Done** |
| M3 Floors and roof | Cores in the towers, the civic hall void, partitions, workshops, demolition | M2 The station returns: the program (`program`) | **Done** |
| M4 Openings | The arcade, windows, platform doors, market and workshop doors | M1 and M2 (`existing`, `program`), M3 (`park`) | **Done** |
| M5 Rooms and areas | Rooms on every floor, area plans, the room schedule | M2, M3 and M5 (`program`, `park`, `documents`) | **Done** |
| M6 Design options | Option B (market under the arch) as a NicBim design option, compared in the booklet | M3 Option B (`options`) | **Done** (no NicGit proposal: NicGit is not reachable, Q10) |
| M7 Drawings | Plans 1:400, sections and elevations 1:200 and 1:300, bay section 1:50, site plan 1:1000 | M5 Drawings and sheets (`documents`) | **Done** |
| M8 Sheets | Eight A1 sheets in the Platform print pen set, with the room schedule | M5 Drawings and sheets (`documents`) | **Done** |
| M9 Renders | Street, park, market, plaza, aerial and cutaway renders; option views; exploded floors | `outputs.py renders options diagrams` | **Done** |
| M10 Release | NicBim milestone `concept-v1`, outputs, monorepo tag `estacion-central/concept-v1` | — | **Done** |

## Revision C2 (integral review)

The table above keeps the history up to the release before it. What changed and why:
[review of December 2026](../../../docs/review-2026-12.md).

| Milestone | Content | Stage | Status |
|---|---|---|---|
| Model | The integral review | `review finishes gables openings facing` | **Done** |
| M7, M8 Drawings and sheets | Every drawing and sheet again, revision C2 | `documents2` | **Done** |
| M9 Renders and booklet | Path-traced views, plans and sections | `book.py views`, `tools/render/render.py`, `book.py booklet` | **Done** |
| M10 Release | NicBim milestone `concept-v2`, outputs, monorepo tag `estacion-central/concept-v2` | `outputs.py exports` | **Done** |

## Design options

| Option (NicBim branch) | Question | Result |
|---|---|---|
| `Option B - market under the arch` | Should the market fill the shed? | Not chosen: no free space under the arch ([options.md](options.md)) |

## Findings from this project

F29 and F30 in the [shared findings log](../../../docs/findings.md).
