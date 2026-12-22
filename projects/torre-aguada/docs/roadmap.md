# Roadmap

Milestones for this project. They follow the [programme milestones](../../../docs/roadmap.md#project-milestones),
merged where one NicBim version covers several of them (one build stage, one version). The model lives in the
local repository `~/nicbim-projects/torre-aguada` (decision P19); `model/` mirrors its `main`.

| Milestone | Content | NicBim version (stage) | Status |
|---|---|---|---|
| M0 Brief | Brief, site, programme | — ([brief.md](brief.md)) | **Done** |
| M1 Site and levels | Georeference, the yard graded flat, La Aguada context, identity, 56 levels, the structure grid | M0 Site, identity and levels (`setup`) | **Done** |
| M2 Massing and walls | The base bars, the passage, the cores; the tower's floors copied up | M1 The base (`base`), M2 The tower (`tower`) | **Done** |
| M3 Floors and roof | Floors and balconies, sky gardens, the viewpoint, the crown, podium roofs | M1, M2 | **Done** |
| M4 Openings | Windows and doors by mark in the base and the cores; home doors on the corridors | M1, M2 | **Done** |
| M5 Rooms and areas | 368 homes as rooms by tenure; the base rooms; homes per floor and shared rooms schedules | M2, M4 (`tower`, `documents`) | **Done** |
| M6 Design options | Option B (two towers) as a NicBim design option, compared in the booklet | M2 Option B (`options`) | **Done** (no NicGit proposal: NicGit is not reachable, Q10) |
| M7 Drawings | Eight plans, two sections, four elevations, the balcony at 1:20, a sky garden section | M4 Drawings and sheets (`documents`) | **Done** |
| M8 Sheets | Eleven A1 sheets in the Ceibo print pen set | M4 Drawings and sheets (`documents`) | **Done** |
| M9 Renders | Aerial, street, passage, roofs, sky garden, balcony, home, viewpoint and cutaway renders; floor diagrams; option views | `outputs.py renders options diagrams` | **Done** |
| M10 Release | NicBim milestone `concept-v1`, outputs, monorepo tag `torre-aguada/concept-v1` | — | **Done** |

## Revision C2 (integral review)

The table above keeps the history up to the release before it. What changed and why:
[review of December 2026](../../../docs/review-2026-12.md).

| Milestone | Content | Stage | Status |
|---|---|---|---|
| Model | The integral review | `review finishes trim base_rooms greengrocer pergola homes facades openings facing` | **Done** |
| M7, M8 Drawings and sheets | Every drawing and sheet again, revision C2 | `documents2` | **Done** |
| M9 Renders and booklet | Path-traced views, plans and sections | `book.py views`, `tools/render/render.py`, `book.py booklet` | **Done** |
| M10 Release | NicBim milestone `concept-v2`, outputs, monorepo tag `torre-aguada/concept-v2` | `outputs.py exports` | **Done** |

## Design options

| Option (NicBim branch) | Question | Result |
|---|---|---|
| `Option B - two towers` | One tower of 200 m or two of about 105 m? | Not chosen: one tower leaves more ground in the sun ([options.md](options.md)) |

## Findings from this project

- F36: curtain walls do not bound rooms.
- F37: deleting a drawing fits every room again; glass makes elevations heavy.

See the [shared findings log](../../../docs/findings.md).
