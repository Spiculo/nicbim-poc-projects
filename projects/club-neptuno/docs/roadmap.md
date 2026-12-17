# Roadmap

Milestones for this project. They follow the [programme milestones](../../../docs/roadmap.md#project-milestones),
adapted to a remodel: M2 is the existing building. Each milestone is one NicBim version
(`scripts/build.py <stage>`).

| Milestone | Content | Stage | Status |
|---|---|---|---|
| M0 Setup and identity | Levels, the Pool identity, the Montevideo sun | `setup` | Done |
| M1 Site and context | Streets, port quay, bay, neighbour massing, trees | `site` | Done |
| M2 Existing building | The 1945 club as it stands (status existing) | `existing` | Done |
| M3 Program inside | Pool, lobby, cafe, changing rooms, stairs, gyms, sports hall, studios, homes, rooms | `program` | Done |
| M4 Design options | Facade A (glass skin) and C (tile screen) as NicBim options | `options` | Done |
| M4 Facade (chosen) | Facade B: glass base, white fins, canopy, balconies, roof terrace, people | `facade`, `refine` | Done |
| M5 Drawings and sheets | Sections, renamed views, the A1 sheet set in the Pool pens | `documents`, `views`, `layout` | Done |
| M6 Outputs | Renders, sheet PDFs, IFC, booklet | `outputs.py` | Done |
| M7 Release | Tag `club-neptuno/concept-v1` | — | Done |

## Design options

| Option (NicBim branch) | Question | Result |
|---|---|---|
| Facade A - glass skin | Is a fully glazed front the most open answer? | Not chosen (16/30) |
| Facade C - tile screen | Does a perforated tile screen keep the 1940s character better? | Not chosen (22/30), fallback |
| Facade B - fins and glass base | Chosen: open at eye level, shade and privacy above | Chosen (25/30) |

## Findings from this project

F7 (multi-storey stairs), F9 (curtain walls and rooms), F10 (grey library objects).

Also found: F8 (graphics tables replace built-ins), F11 (tool results) and the NicBim fixes in D389 and the crop fixes.
