# Roadmap

Milestones for this project. They follow the [programme milestones](../../../docs/roadmap.md#project-milestones),
merged where one NicBim version covers several of them (one build stage, one version). The model lives in the
local repository `~/nicbim-projects/bahia-capurro` (decision P19); `model/` mirrors its `main`.

| Milestone | Content | NicBim version (stage) | Status |
|---|---|---|---|
| M0 Brief | Brief, site, programme | — ([brief.md](brief.md)) | **Done** |
| M1 Site and levels | Georeference, graded beach and road corridor, Capurro context, the bay, identity, levels | M0 Site, identity and levels (`setup`) | **Done** |
| M2 Massing and walls | The beach as it stands: sea wall, stairs, riprap (status existing) | M1 The beach as it stands (`existing`) | **Done** |
| M3 Floors and roof | Boardwalk, reed bed, boom, pier, harbour bath, bath house, lawn, stage, shade frames, footbridge | M2 Bay baths (`program`) | **Done** |
| M4 Openings | Doors and kiosk hatches of the bath house; the pool openings in the pontoon | M2 Bay baths (`program`) | **Done** |
| M5 Rooms and areas | The bath house rooms and the room schedule | M2 and M4 (`program`, `documents`) | **Done** |
| M6 Design options | Option B (a sea pool at the shore) as a NicBim design option, compared in the booklet | M2 Option B (`options`) | **Done** (no NicGit proposal: NicGit is not reachable, Q10) |
| M7 Drawings | Beach plan 1:1000, bath 1:250, bath house 1:200, three sections 1:250, pool edge 1:50, site plan 1:1500 | M4 Drawings and sheets (`documents`) | **Done** |
| M8 Sheets | Eight A1 sheets in the Estuary print pen set, with the room schedule | M4 Drawings and sheets (`documents`) | **Done** |
| M9 Renders | Bath, beach, pier, wetland, footbridge, kiosks, lawn, boardwalk and aerial renders; option views | `outputs.py renders options` | **Done** |
| M10 Release | NicBim milestone `concept-v1`, outputs, monorepo tag `bahia-capurro/concept-v1` | — | **Done** |

## Revision C2 (integral review)

The table above keeps the history up to the release before it. What changed and why:
[review of December 2026](../../../docs/review-2026-12.md).

| Milestone | Content | Stage | Status |
|---|---|---|---|
| Model | The integral review | `review facing` | **Done** |
| M7, M8 Drawings and sheets | Every drawing and sheet again, revision C2 | `documents2` | **Done** |
| M9 Renders and booklet | Path-traced views, plans and sections | `book.py views`, `tools/render/render.py`, `book.py booklet` | **Done** |
| M10 Release | NicBim milestone `concept-v2`, outputs, monorepo tag `bahia-capurro/concept-v2` | `outputs.py exports` | **Done** |

## Design options

| Option (NicBim branch) | Question | Result |
|---|---|---|
| `Option B - a sea pool at the shore` | Can the bay itself give a safe swim? | Not chosen: only as clean as the bay ([options.md](options.md)) |

## Findings from this project

F33 in the [shared findings log](../../../docs/findings.md); root decision P33 (beach grade).
