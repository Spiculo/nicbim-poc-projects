# Roadmap

Milestones for this project. They follow the [programme milestones](../../../docs/roadmap.md#project-milestones),
merged where one NicBim version covers several of them (one build stage, one version). The model lives in the
local repository `~/nicbim-projects/club-neptuno` (decision P19); `model/` mirrors its `main`.

| Milestone | Content | NicBim version (stage) | Status |
|---|---|---|---|
| M0 Brief | Brief, site, programme | — ([brief.md](brief.md)) | **Done** |
| M1 Site and levels | Georeference, graded terrain, Ciudad Vieja context, identity, levels | M0 Site, identity and levels (`setup`) | **Done** |
| M2 Massing and walls | The 1945 club as it stands: walls, slabs, frame, pool tanks, windows (status existing) | M1 The club as it stands (`existing`) | **Done** |
| M3 Floors and roof | Program walls, stair cores, bleachers, galleries, sports hall, homes | M2 Open water: the program (`program`) | **Done** |
| M4 Openings | Glass base, ceramic fins, ribbon windows, canopy | M3 Facade B (`facade`) | **Done** |
| M5 Rooms and areas | Rooms on every floor, area plans | M2 and M4 (`program`, `life`) | **Done** |
| M6 Design options | Facade A (glass skin) and facade C (tile screen) as NicBim design options, compared in the booklet | M3 Facade A, M3 Facade C (`options`) | **Done** (no NicGit proposal: NicGit is not reachable, Q10) |
| M7 Drawings | Plans 1:250, sections and elevations 1:200, facade section 1:50, site plan 1:1000 | M5 Drawings and sheets (`documents`) | **Done** |
| M8 Sheets | Eight A1 sheets in the Pool print pen set | M5 Drawings and sheets (`documents`) | **Done** |
| M9 Renders | Street, aerial, cutaway and option renders; exploded floors | `outputs.py renders options diagrams` | **Done** |
| M10 Release | NicBim milestone `concept-v1`, outputs, monorepo tag `club-neptuno/concept-v1` | — | **Done** |
| R1 Review | Owner review of concept-v1: roof use, routes, homes, safety, balconies, structure, services | — ([decisions.md](decisions.md) N11–N20) | **Done** |
| R2 Routes and safe edges | Public, club, residents' and service routes; 1.8 m glass at the voids | M6 (`routes`) | **Done** |
| R3 Public roof | Shops, café, bar, toilets, store, plant; garden; night grille and pool cover | M7 (`roof`) | **Done** |
| R4 Homes | 23 homes on levels 1 and 3, galleries, balconies, fins by orientation, ramp | M8 (`homes`) | **Done** |
| R5 Structure and services | Trusses, columns and pads; plant rooms, risers, pipes, ducts, fixtures | M9 (`engineering`) | **Done** |
| R6 Documents | Balcony section, plant and roof plans, revision C2 on the sheets | M10 (`documents2`) | **Done** |
| R7 Release | NicBim milestone `concept-v2`, outputs, monorepo tag `club-neptuno/concept-v2` | — | **Done** |
| S1 Review | Owner review of concept-v2: no homes, sports changing, flow, noise, access; photo renders | — ([decisions.md](decisions.md) N21–N26) | **Done** |
| S2 Rooms | Health centre, library, studios, classrooms; sports changing at court level; doors; bar toilets | M11 (`rooms_c3`) | **Done** |
| S3 Documents | Every drawing re-cropped, revision C3 on the sheets | M12 (`documents3`) | **Done** |
| S4 Release | NicBim milestone `concept-v3`, photo renders, outputs, monorepo tag `club-neptuno/concept-v3` | — | **Done** |

## Revision C4 (integral review)

The table above keeps the history up to the release before it. What changed and why:
[review of December 2026](../../../docs/review-2026-12.md).

| Milestone | Content | Stage | Status |
|---|---|---|---|
| Model | The integral review | `review extras finishes court facing desk` | **Done** |
| M7, M8 Drawings and sheets | Every drawing and sheet again, revision C4 | `documents4` | **Done** |
| M9 Renders and booklet | Path-traced views, plans and sections | `book.py views`, `tools/render/render.py`, `book.py booklet` | **Done** |
| M10 Release | NicBim milestone `concept-v4`, outputs, monorepo tag `club-neptuno/concept-v4` | `outputs.py exports` | **Done** |

## Design options

| Option (NicBim branch) | Question | Result |
|---|---|---|
| `Facade A - glass skin` | Is a fully glazed facade the most open answer? | Not chosen: no shade, no privacy ([options.md](options.md)) |
| `Facade C - tile screen` | Does a tile screen give the club a new face? | Not chosen: it closes the building again |

## Findings from this project

F16 to F26 in the [shared findings log](../../../docs/findings.md).
