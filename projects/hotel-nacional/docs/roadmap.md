# Roadmap

Milestones for this project. They follow the [programme milestones](../../../docs/roadmap.md#project-milestones),
merged where one NicBim version covers several of them (one build stage, one version). The model lives in the
local repository `~/nicbim-projects/hotel-nacional` (decision P19); `model/` mirrors its `main`.

| Milestone | Content | NicBim version (stage) | Status |
|---|---|---|---|
| M0 Brief | Brief, site, programme, history | — ([brief.md](brief.md)) | **Done** |
| M1 Site and levels | Georeference, graded streets, Ciudad Vieja context, identity, levels | M0 Site, identity and levels (`setup`) | **Done** |
| M2 Massing and walls | The survey model of the building as it stands: layered street walls, inside walls, floors, the stair, the roof (status existing) | M1 The building as it stands (`existing`) | **Done** |
| M3 Floors and roof | Restored street face, courtyard balconies and stairs, lifts, roof terrace | M2 Open house: the program (`program`) | **Done** |
| M4 Openings | Street windows and portals by mark (existing); French doors to the balconies, room and shower room doors (new); old corridor windows (demolish) | M1 and M2 (`existing`, `program`) | **Done** |
| M5 Rooms and areas | 78 homes, kitchens, common rooms, the public ground floor; the room schedule | M2 and M4 (`program`, `documents`) | **Done** |
| M6 Design options | Option B (the mansards rebuilt) as a NicBim design option, compared in the booklet | M2 Option B (`options`) | **Done** (no NicGit proposal: NicGit is not reachable, Q10) |
| M7 Drawings | Six plans and two survey plans at 1:200, two sections at 1:100, four elevations at 1:200, two wall details at 1:20, site plan 1:1000 | M4 Drawings and sheets (`documents`) | **Done** |
| M8 Sheets | Eleven A1 sheets in the Restored print pen set: survey, renovation, details, room, door and window schedules | M4 Drawings and sheets (`documents`) | **Done** |
| M9 Renders | Aerial, street, courtyard, balcony, stair hall, library, café, room, roof and cutaway renders; floor diagrams; option views | `outputs.py renders options diagrams` | **Done** |
| M10 Release | NicBim milestone `concept-v1`, outputs, monorepo tag `hotel-nacional/concept-v1` | — | **Done** |

## Revision C2 (integral review)

The table above keeps the history up to the release before it. What changed and why:
[review of December 2026](../../../docs/review-2026-12.md).

| Milestone | Content | Stage | Status |
|---|---|---|---|
| Model | The integral review | `review finishes openings facing` | **Done** |
| M7, M8 Drawings and sheets | Every drawing and sheet again, revision C2 | `documents2` | **Done** |
| M9 Renders and booklet | Path-traced views, plans and sections | `book.py views`, `tools/render/render.py`, `book.py booklet` | **Done** |
| M10 Release | NicBim milestone `concept-v2`, outputs, monorepo tag `hotel-nacional/concept-v2` | `outputs.py exports` | **Done** |

## Design options

| Option (NicBim branch) | Question | Result |
|---|---|---|
| `Option B - the mansards rebuilt` | Should the mansards removed in 1912 come back? | Not chosen: the building is restored as it stands ([options.md](options.md)) |

## Findings from this project

- F34: a 1:20 section draws a layered wall as one fill.
- F35: a plan draws the room fills and stamps on every sheet, also on the survey.

See the [shared findings log](../../../docs/findings.md).
