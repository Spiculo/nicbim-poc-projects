# nicbim-poc-projects

Proof-of-concept building projects made with [NicBim](https://github.com/Spiculo/nicbim) and hosted on
[NicGit](https://github.com/Spiculo/nicgit).

Each project has its own repository on NicGit. This GitHub repository is a monorepo that collects all of
them, with their docs, in one place.

Our motto: **make architecture human.** The projects are real places in Montevideo: welcoming to people,
built around their surroundings, each with its own character.

## Status

Building the projects. All six projects were reviewed in December 2026
([review](docs/review-2026-12.md)). All six projects in [docs/project-proposals.md](docs/project-proposals.md) go ahead
(decision P24). NicBim now prints each project's own fonts (NicBim D389). NicGit is not reachable yet, so
the mirror reads each project's local NicBim repository (decision P19).

## How it works

- You model a project in NicBim. Every *Save version* is a commit in the project's own git repository.
- You push the project to NicGit: `https://nicgit.com/Spiculo/<project-slug>`. NicGit is the source of
  truth for the model, its design options, reviews and releases.
- This monorepo pulls each project's `main` branch into `projects/<project-slug>/model/` with
  `git subtree`. The pull only goes in one direction: from NicGit to GitHub.
- Docs live next to the model, in `projects/<project-slug>/docs/`. They cannot live inside the NicGit
  repository, because NicBim rebuilds the version tree on every save.

Full steps: [docs/workflow.md](docs/workflow.md).

## The main rule

**One scope per commit.** A scope is the repository root or one project folder. A commit changes files in
the root scope only, or in `projects/<one-slug>/` only. Never both. Never two projects. See
[CONTRIBUTING.md](CONTRIBUTING.md).

## Layout

```text
README.md                this file
CONTRIBUTING.md          commit rules and message format
docs/
  workflow.md            NicBim -> NicGit -> GitHub, step by step
  project-proposals.md   candidate projects, design principles and identities
  graphic-standard.md    shared technical base and project identity
  roadmap.md             phases of the programme
  decisions.md           record of decisions (P1, P2, ...)
  open-questions.md      what is not decided yet
  findings.md            gaps and bugs found in NicBim and NicGit
  rendering.md           how the pictures and booklets are made, and on which computer
  review-2026-12.md      the integral review of all six projects
standards/fonts/         the identity fonts (SIL Open Font License)
tools/fonts/             fetch and cut the fonts
tools/nbkit/             build the models with NicBim's agent tools, print the booklets
tools/render/            path-traced renders from the IFC export (Blender Cycles)
tools/audit/             access and furniture audit, empty paper in a booklet
tools/geo/               terrain, buildings, trees and streets round each site, and the city out to 3 km
tools/entourage/         furniture, plants and street objects
standards/entourage/     the object library
templates/project/       starting docs for a new project
projects/                one folder per project
```

## Projects

| Project | Slug | NicGit | Status |
|---|---|---|---|
| [F. Club Neptuno, "Open water"](projects/club-neptuno/README.md) | `club-neptuno` | local (P19, Q10) | `concept-v3` released; `concept-v4` ready (revision C4) |
| [A. Plaza Independencia, "A plaza of shade"](projects/plaza-independencia/README.md) | `plaza-independencia` | local (P19, Q10) | `concept-v1` released; `concept-v2` ready (revision C2) |
| [B. Bahía Capurro, "Bay baths"](projects/bahia-capurro/README.md) | `bahia-capurro` | local (P19, Q10) | `concept-v1` released; `concept-v2` ready (revision C2) |
| [C. Estación Central, "The station returns"](projects/estacion-central/README.md) | `estacion-central` | local (P19, Q10) | `concept-v1` released; `concept-v2` ready (revision C2) |
| [E. Hotel Nacional, "Open house"](projects/hotel-nacional/README.md) | `hotel-nacional` | local (P19, Q10) | `concept-v1` released; `concept-v2` ready (revision C2) |
| [D. Torre Aguada, "Vertical neighbourhood"](projects/torre-aguada/README.md) | `torre-aguada` | local (P19, Q10) | `concept-v1` released; `concept-v2` ready (revision C2) |

Add a project: [projects/README.md](projects/README.md).

## Configuration

| Item | Value |
|---|---|
| NicGit host | `https://nicgit.com` |
| NicGit owner | `Spiculo` |
| Project repository | `https://nicgit.com/Spiculo/<project-slug>.git` |
| Mirrored branch | `main` |
| GitHub default branch | `main` |

## Language

All docs use simplified technical English: short sentences, common words, exact technical terms.

## License

GPL-3.0 (see [LICENSE](LICENSE)). The license for the building designs is an open question.
