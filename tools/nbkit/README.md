# nbkit

Small helpers that build the POC projects with NicBim's own agent tools (decision P21), and print each
project's booklet (decision P22).

| File | What it does |
|---|---|
| `run` | Runs a Python file in the NicBim pixi environment, with NicBim and this folder on the path |
| `nbkit.py` | `Studio`: opens a NicBim project folder, calls agent tools, turns each milestone into one version, makes design options, sets the project identity, makes drawings, sheets, renders and exports |
| `booklet.py` | `Booklet`: A3 landscape pages in the project identity, printed to PDF by a headless Chromium browser |

## Setup

| Variable | Default | Meaning |
|---|---|---|
| `NICBIM_HOME` | `~/nicbim-worktrees/project-fonts` | The NicBim checkout to use (it needs the project fonts change, D389, and a built app) |
| `NICBIM_ENV_MANIFEST` | `~/nicbim/pixi.toml` | The pixi environment to run in |
| `POC_WORK` | `~/nicbim-projects` | Where the NicBim project folders live (outside this repository, decision P13) |
| `BROWSER` | Brave, Chrome or Chromium in `/Applications` | The browser that prints booklets |

## Use

```sh
tools/nbkit/run projects/<slug>/scripts/build.py setup site     # milestones, one NicBim version each
tools/nbkit/run projects/<slug>/scripts/outputs.py               # renders, drawings, sheets, booklet
```

Each project's `scripts/build.py` lists its stages. A stage that changes the model is one task in
"direct" mode: when it ends, NicBim saves one version authored `claude (agent)`.
