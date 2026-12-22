# Renders and booklets

How the pictures are made, and on which computer. What NicBim itself needs to make them is in the NicBim
repository: `docs/31-render-quality.md`.

## Steps

```sh
P=projects/<slug>
tools/nbkit/run $P/scripts/outputs.py exports              # IFC, sheets, drawings
tools/audit/run.sh <slug> <folder>                         # every room reached? furniture in place?
tools/render/cams.sh <slug> <folder>/<slug>.ifc            # room cameras and names; keeps the views set by hand
pixi run python -I $P/scripts/book.py views                # writes render.json and views.json
SCALE=.4 SAMPLES=32 pixi run python tools/render/render.py $P [view ...]   # drafts
pixi run python tools/render/render.py $P                  # final pictures
pixi run python -I $P/scripts/book.py booklet              # the PDF
pixi run python tools/audit/white.py "<booklet>.pdf"       # empty paper
```

First time only: install Blender 5.3 (or set `BLENDER`), and get the textures, plants and skies with
`python3 -I tools/render/assets.py` (about 1 GB, Poly Haven, CC0). They stay outside the repository, in
`~/poc-downloads`.

The far city, once for all sites and then once for each site:

```sh
pixi run python -I tools/geo/far.py region                        # heights, footprints and photo of the bay
pixi run python -I tools/geo/far.py site projects/<slug>/site     # site/context/far.*
```

## Tools

| File | What it does |
|---|---|
| `tools/render/extract.py` | IFC to a scene file: each type once, with its placements |
| `tools/render/ifcfix.py` | Repairs outlines that IfcOpenShell rejects (F43) |
| `tools/render/scene.py` | Blender: materials, sun, sky, city, trees, lamps, cuts |
| `tools/render/kit.py` | Detailed objects in place of the light ones in the model |
| `tools/render/roomcam.py` | Finds a camera in each furnished room |
| `tools/render/cams.sh` | Runs `roomcam.py` for a project and keeps the cameras set by hand |
| `tools/render/views.py` | Cameras, wide views, plans, sections and exploded views to scale, room areas and counts for the text |
| `tools/geo/far.py` | The city from the edge of the near data out to 3 km |
| `tools/nbkit/booklet.py` | The page types |
| `tools/nbkit/linework.py` | NicBim's SVG drawings as line drawings on a page, at a standard scale |
| `tools/nbkit/detail.py` | Construction details, layer by layer |

## What comes from the model, and what does not

From NicBim: every wall, floor, window, stair, object and its place, and the name of each surface.

Added by the renderer: the texture of each surface, frames in plain window panes, hand rails on glass
balustrades, white ceilings and ceiling lamps in rooms, grass near the camera, detailed plants, the measured city and its trees, sky and sun. The
facades of the city are generic. So the pictures show the design, not a survey of its neighbours.

## Far views and haze

The near data (streets, trees, buildings with roofs) ends about 500 m from each site. Beyond it `far.py` adds:

| Part | Source | Detail |
|---|---|---|
| Ground and water | IDEuy, flight of 2017 and 2018 | a grid that gets coarser with the distance |
| Buildings | outlines: Microsoft Global ML Building Footprints (ODbL); heights: IDEuy | blocks with roof steps |
| Aerial photograph | IDEuy | 1.5 m for each pixel, on the ground when the camera is more than 16 m high |

Haze takes the colour of the sky at the horizon. It starts behind the project, at 1.15 times the distance from the
camera to its target (60 to 900 m), and it hides the city before the data ends. Options for one view:

| Option | Meaning |
|---|---|
| `haze` | 0 none, 1 a clear day (default), 2 twice as thick |
| `clear_to` | Metres without haze |
| `without: ["far"]` | Leave the far city out |

Plans, sections, exploded views and single floors have no haze.

## Line drawings

`Lines(...).plan(...)` and `.section(...)` take the drawings of the release (`outputs/<release>/drawings/*.svg`), so
walls, doors, stairs and furniture are the model's own. Export the drawings again before the booklet when the model
changes. `earth=True` adds the measured ground under a section. `status(ifc, "NEW")` gives the parts to leave out of
a drawing of the building as found.

`Detail` draws what NicBim cannot show yet: the layers of a wall or a floor (F49). Its sizes and materials come from
the model's types. The parts between them, such as window frames, vaults and rails, are first ideas.

## Which computer

Measured on the Mac (M5, 10 GPU cores, 16 GB), 64 samples, full A3 page at 150 dpi (2480 × 1754):

| Picture | Time |
|---|---|
| Exterior (Bahía Capurro, footbridge) | 19 s |
| Interior (Bahía Capurro, changing room) | 40 s |

Final pictures of all six booklets, one at a time:

| Project | Pictures | Mean | Longest |
|---|---|---|---|
| Bahía Capurro | 24 | 25 s | 52 s |
| Plaza Independencia | 25 | 41 s | 77 s |
| Hotel Nacional | 30 | 53 s | 84 s |
| Estación Central | 27 | 81 s | 118 s |
| Club Neptuno | 31 | 96 s | 159 s |
| Torre Aguada | 33 | 234 s | 370 s |

Torre's times are not a clean measurement. A virtual machine, NicBim exports and software tests used the memory in part of
that run, and macOS swapped 9 to 14 GB. One more picture is left out because the lid was closed during it: a closed lid stops a render.
Close other heavy programs, connect the charger and keep the lid open.

**A GPU server is not needed for these booklets** (P38). The limit of this Mac is memory, not the GPU: a
render beside a NicBim job makes macOS swap, and both become slow. Two renders at the same time stop with "Insufficient Memory" on the
GPU. Run one at a time.

A server with an NVIDIA RTX card and 24 GB of graphics memory is worth it for:

- walkthrough videos (1,440 to 1,800 pictures for each minute);
- many versions of all six booklets in one day;
- scenes that do not fit in 16 GB.

The scripts already choose OptiX, CUDA or HIP when they find it. This was not tested on a server. It needs
Blender, `tools/render`, the `_work/` scene files, `site/context/` and the asset folder.
