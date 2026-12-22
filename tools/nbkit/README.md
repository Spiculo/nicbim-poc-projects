# nbkit

Small helpers that build the POC projects with NicBim's own agent tools (decision P21), and print each
project's booklet (decision P22).

| File | What it does |
|---|---|
| `run` | Runs a Python file in the NicBim pixi environment, with NicBim and this folder on the path |
| `nbkit.py` | `Studio`: opens a NicBim project folder, calls agent tools, turns each milestone into one version, makes design options, sets the project identity, makes drawings, sheets, renders and exports |
| `reviewkit.py` | Changes to an existing model: doors, rooms, furniture by use, furniture that looks the right way (P40), the measured city, clean-up |
| `layout.py` | Furnishes a room by its use and keeps the door, the window and a way through free (P35) |
| `release.py` | The files of a release: sheets, drawings, areas and the repaired IFC |
| `booklet.py` | `Booklet`: A3 landscape pages without empty paper (P37), printed to PDF by a headless Chromium browser |
| `linework.py` | `Lines`: the release's SVG drawings on a booklet page, turned to the building and at a standard scale (P41) |
| `detail.py` | `Detail`: construction details, layer by layer, with the usual hatches (P41) |

## Setup

| Variable | Default | Meaning |
|---|---|---|
| `NICBIM_HOME` | `~/nicbim-worktrees/project-fonts` | The NicBim checkout to use (it needs the project fonts change, D389, and a built app) |
| `NICBIM_ENV_MANIFEST` | `~/nicbim/pixi.toml` | The pixi environment to run in |
| `POC_WORK` | `~/nicbim-projects` | Where the NicBim project folders live (outside this repository, decision P13) |
| `NO_ROOM_REFIT` | not set | `1` skips NicBim's room update after each edit (F41). Use it for Torre Aguada and Club Neptuno |
| `BROWSER` | Brave, Chrome or Chromium in `/Applications` | The browser that prints booklets |

## Use

```sh
tools/nbkit/run projects/<slug>/scripts/build.py setup site     # milestones, one NicBim version each
tools/nbkit/run projects/<slug>/scripts/outputs.py exports       # sheets, drawings, areas, IFC
tools/nbkit/run projects/<slug>/scripts/outputs.py ifc           # only the IFC, for the renders
```

Renders and booklets: [docs/rendering.md](../../docs/rendering.md).

Each project's `scripts/build.py` lists its stages. A stage that changes the model is one task in
"direct" mode: when it ends, NicBim saves one version authored `claude (agent)`.
