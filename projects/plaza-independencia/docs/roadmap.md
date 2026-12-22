# Roadmap

Milestones for this project. They follow the [programme milestones](../../../docs/roadmap.md#project-milestones),
merged where one NicBim version covers several of them (one build stage, one version). The model lives in the
local repository `~/nicbim-projects/plaza-independencia` (decision P19); `model/` mirrors its `main`.

| Milestone | Content | NicBim version (stage) | Status |
|---|---|---|---|
| M0 Brief | Brief, site, programme | — ([brief.md](brief.md)) | **Done** |
| M1 Site and levels | Georeference, graded terrain, Ciudad Vieja and Centro context, identity, levels | M0 Site, identity and levels (`setup`) | **Done** |
| M2 Massing and walls | The plaza as it stands: paving, lawns, fountains, palms, monument, mausoleum, toilets, gate (status existing) | M1 The plaza as it stands (`existing`) | **Done** |
| M3 Floors and roof | Shade frames, benches, water plates, ramps, lifts, pavilions, kiosk | M2 Shade, water and seats (`program`) | **Done** |
| M4 Openings | Openings in the paving and lawns for stairs, the toilets and the water plates | M1 and M2 (`existing`, `program`) | **Done** |
| M5 Rooms and areas | The mausoleum and toilet rooms, the surface schedule | M2 and M4 (`program`, `documents`) | **Done** |
| M6 Design options | Option B (one canopy over the centre) as a NicBim design option, compared in the booklet | M2 Option B (`options`) | **Done** (no NicGit proposal: NicGit is not reachable, Q10) |
| M7 Drawings | Plans 1:250 and 1:200, sections and elevation 1:250, shade section 1:50, site plan 1:1000 | M4 Drawings and sheets (`documents`) | **Done** |
| M8 Sheets | Seven A1 sheets in the Civic print pen set, with the surface schedule | M4 Drawings and sheets (`documents`) | **Done** |
| M9 Renders | Axis, shade, water, monument, gate, kiosk, mausoleum, aerial and cutaway renders; option views; exploded levels | `outputs.py renders options diagrams` | **Done** |
| M10 Release | NicBim milestone `concept-v1`, outputs, monorepo tag `plaza-independencia/concept-v1` | — | **Done** |

## Revision C2 (integral review)

`concept-v2` is built again from the start with the same stages (I13). The table above keeps the history of
`concept-v1`.

| Milestone | Content | Stage | Status |
|---|---|---|---|
| M0 to M4 | Site, existing plaza, shade and access, option B, furniture, drawings | `setup existing program options life documents` | **Done** |
| M9 Renders and booklet | Path-traced views, plans and sections | `book.py views`, `tools/render/render.py`, `book.py booklet` | **Done** |
| M10 Release | NicBim milestone `concept-v2`, outputs, monorepo tag `plaza-independencia/concept-v2` | `outputs.py exports` | **Done** |

## Design options

| Option (NicBim branch) | Question | Result |
|---|---|---|
| `Option B - one canopy over the centre` | Should the shade cover the centre? | Not chosen: it hides the monument and blocks the axis ([options.md](options.md)) |

## Findings from this project

F32 in the [shared findings log](../../../docs/findings.md).
