# nicbim-poc-projects

Proof-of-concept building projects made with [NicBim](https://github.com/Spiculo/nicbim) and hosted on
[NicGit](https://github.com/Spiculo/nicgit).

Each project has its own repository on NicGit. This GitHub repository is a monorepo that collects all of
them, with their docs, in one place.

## Status

Set-up phase. The workflow, the graphic standard and the roadmap are written. The projects are not chosen
yet (see [open questions](docs/open-questions.md)).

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
  graphic-standard.md    how every project looks on paper and on screen
  roadmap.md             phases of the programme
  decisions.md           record of decisions (P1, P2, ...)
  open-questions.md      what is not decided yet
  findings.md            gaps and bugs found in NicBim and NicGit
standards/               shared NicBim template and attribute files (planned)
templates/project/       starting docs for a new project
projects/                one folder per project (none yet)
```

## Projects

| Project | Slug | NicGit | Status |
|---|---|---|---|
| To be chosen | | | |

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
