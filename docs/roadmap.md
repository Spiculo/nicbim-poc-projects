# Roadmap

The phases of the programme. Each project also has its own roadmap in `projects/<slug>/docs/roadmap.md`
(start from [the template](../templates/project/docs/roadmap.md)).

## Goals

1. Show that a real architectural project can be made from start to finish with NicBim and NicGit.
2. Find the gaps in both tools and report them (see [findings.md](findings.md)).
3. Leave a public set of example projects: model, history, drawings, renders and the decisions behind
   them.

## Phases

| Phase | Name | Scope | Exit criteria | Status |
|---|---|---|---|---|
| 0 | Set-up | Workflow, rules, decisions, graphic standard, project template | These docs are on `main` | **Done** |
| 1 | Graphic standard in NicBim | Project fonts in NicBim (D389); identity fonts in `standards/fonts`; each project sets its identity from `identity.json` (the shared template was replaced by per-project identities, P16) | Fonts print in sheet PDFs | **Done** |
| 2 | Choose the projects | All six go ahead (P24) | Q1 closed | **Done** |
| 3 | Repository tooling | `tools/nbkit` (build scripts, renders, booklets, sheet PDFs) and `tools/geo` (site, survey data, context, maps), `tools/render` (path-traced pictures) and `tools/audit` (access and furniture) done; still planned: `.gitattributes` for `projects/*/model/**`, a scope check for commits | A commit that breaks the scope rule fails the check | In progress |
| 4 | First project | F, Club Neptuno: model, options, drawings, sheets, renders, booklet | Release `concept-v1` mirrored (from the local repository, P19), outputs committed, tagged | **Done** (tag `club-neptuno/concept-v1`) |
| 5 | Next projects | One after the other, each larger than the last; each reuses what the previous one taught | Release `concept-v1` of each project mirrored and tagged | Done (A, Plaza Independencia, B, Bahía Capurro, C, Estación Central, D, Torre Aguada, and E, Hotel Nacional, released) |
| 6 | Review | Compare the projects; sort the findings; update the standard. The integral review of all six projects is written in [review-2026-12.md](review-2026-12.md) | The new releases are committed and tagged; a findings summary goes to the NicBim and NicGit teams | In progress |

Phases 4 and 5 can overlap: the next project can start once the previous one has passed milestone M3.

## Timeline

Dates are not set yet. Each phase starts when the previous one meets its exit criteria.

```text
Phase    0 Set-up     1 Standard   2 Projects   3 Tooling    4 First project    5 Next projects    6 Review
         [done]-----> [........] > [........] > [........]
                                                 [.................]---->
                                                                      [..................]-->
                                                                                           [........]
```

## Project milestones

Every project uses the same milestones. Each milestone ends with a pull into the monorepo (see
[workflow step 5](workflow.md#5-pull-the-model-into-the-monorepo)).

| Milestone | Content | NicBim tools it tests |
|---|---|---|
| M0 Brief | Brief, site, programme, area targets | — (docs only) |
| M1 Site and levels | Terrain, building pad, levels, grid, georeferencing | Terrain, building pad, levels, grid lines, georeferencing |
| M2 Massing and walls | Outer walls, main inner walls, structure | Walls, columns, beams, sketch conversion |
| M3 Floors and roof | Slabs, roof, stairs | Slabs, roofs, stairs, openings in slabs |
| M4 Openings | Doors, windows, curtain walls | Doors, windows, curtain walls |
| M5 Rooms and areas | Rooms, areas, room schedule | Rooms, areas, schedules |
| M6 Design options | At least one option, compared and combined through a NicGit proposal | Branches, compare, proposals, record merge |
| M7 Drawings | Plans, elevations, sections, one detail | Drawings, annotation, dimensions, details |
| M8 Sheets | Sheet set per the graphic standard | Sheets, title block templates, schedules on sheets, PDF export |
| M9 Renders | Release render set | Renders, NicGit render upload |
| M10 Release | NicGit release, checks, outputs, monorepo tag | Releases, checks, IFC export |

## Not in scope (for now)

- Structural or MEP engineering design beyond simple placeholders.
- Permit sets for a real authority.
- Live collaboration (NicBim live sessions are still in development).
- Automatic sync from NicGit to GitHub. Pulls are manual until phase 3 adds a script.
