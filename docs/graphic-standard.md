# Graphic standard

How every project in this repository looks on paper and on screen. All projects follow it. A project can
change a rule in its own `docs/graphic-standard.md`, and it must give the reason.

Status: **proposed**. The owner confirms it before the first project starts (see
[open questions](open-questions.md)). Every value here must be possible in NicBim today. Where NicBim cannot
do something yet, the rule says so, and the gap goes into [findings.md](findings.md).

## Principles

1. **Black and white first.** Every sheet must read well when printed in black and white. Colour adds
   meaning; it never carries meaning alone.
2. **Line weight shows depth.** Cut is heavier than projection. Projection is heavier than hidden lines.
3. **Few sizes.** A short, fixed list of line weights, text sizes and scales. No values in between.
4. **Check at the real print size.** Look at each sheet at 100 % on screen and print one test page before a
   release.
5. **Same look in every project.** A reader who knows one project can read the next one without a legend.

## Delivery in NicBim

The standard ships as two files in [`standards/`](../standards/README.md):

| File | What it holds | Use |
|---|---|---|
| `nicbim-poc.nic` | NicBim office template: pen sets, line types, fills, element styles, purposes, layers, materials, surfaces, title block templates, levels, units | *File › New project…* (pick `nicbim-poc`) when you start a project |
| `nicbim-poc-attributes.json` | `kimbim-attributes/1` export (*Graphics › Attribute manager…*) | Bring an existing project up to date with the standard |

Neither file exists yet. Building them is phase 1 of the [roadmap](roadmap.md).

## Units

| Item | Value |
|---|---|
| Length | millimetres in drawings and sheets; metres for levels and areas |
| Area | m², two decimals |
| Angles | degrees |
| Levels | metres, three decimals, relative to the project zero (`±0.000`) |
| IFC schema | IFC4 (NicBim default for new projects) |

## Paper and sheets

| Item | Choice | Reason |
|---|---|---|
| Default paper | **A3 landscape** (420 × 297 mm) | Most POC output is read on screen or printed on an office printer. A small project fits at 1:100 and 1:50. |
| Large paper | **A1 landscape** (841 × 594 mm) | Only when a drawing does not fit A3 at its standard scale. An A1 sheet must stay readable when printed at A3 (50 %). |
| Orientation | Landscape only | NicBim makes landscape sheets. |
| Margin | 10 mm on all sides; 20 mm on the left for binding | Common office practice. |

### Sheet layout

```text
+--------------------------------------------------------------------------+
|  20 mm                                                            10 mm  |
|   +------------------------------------------------+-----------------+   |
|   |                                                |  General notes  |   |
|   |                                                |  (optional)     |   |
|   |              Drawing area                      |                 |   |
|   |                                                +-----------------+   |
|   |   [1] Level 1 plan              1:100          |  Key plan /     |   |
|   |                                                |  north arrow    |   |
|   |                                                +-----------------+   |
|   |                                                |  Title block    |   |
|   |                                                |  (NicBim)       |   |
|   +------------------------------------------------+-----------------+   |
|                                                                   10 mm  |
+--------------------------------------------------------------------------+
```

- The title block sits at the bottom right, where NicBim places it.
- Drawings align to a common baseline. Drawing titles sit below the drawing, on the left.
- The right column (notes, key plan, north arrow, title block) has the same width on every sheet.

### Sheet numbers

NicBim numbers new sheets `A01`, `A02`, ... Change the number after you create the sheet
(right-click the sheet › *Sheet settings…*). Use these series:

| Series | Content |
|---|---|
| `A000` | Cover, sheet list, project information |
| `A100` | Site plan and floor plans |
| `A200` | Elevations |
| `A300` | Sections |
| `A500` | Details |
| `A600` | Schedules (doors, windows, rooms, areas) |
| `A900` | 3D views and renders |

Number inside a series by tens when you expect to add sheets later: `A101`, `A102`, ...

### Title block

Use the built-in NicBim title block, filled from *File › Project info…*. Save it as two title block
templates: `POC A3` and `POC A1`.

| Field | Content |
|---|---|
| Project | Project name |
| Number | Project slug |
| Client | Client name, or `Spiculo` for internal studies |
| Address | Site address, or `Hypothetical site` |
| Sheet | Sheet number and title |
| Scale | Scale of the main drawing, or `As shown` |
| Revision | Revision code (*Project › New revision…*), for example `C1` |
| Version | NicGit release tag, for example `concept-v1` |
| Date | ISO date: `2026-12-16` |

If NicBim cannot print the NicGit release tag in the title block, write it in the revision description and
log a finding.

## Scales

| Drawing | Scale |
|---|---|
| Location plan | 1:1000 or 1:500 |
| Site plan | 1:200 |
| Floor plans, elevations, sections (general) | 1:100 |
| Floor plans, elevations, sections (small building) | 1:50 |
| Partial plans, stairs, wet rooms | 1:50 or 1:20 |
| Details | 1:20, 1:10 or 1:5 |

Do not use other scales.

## Pens and line weights

Line weights follow the ISO 128 series. NicBim stores each pen's weight in millimetres on paper and keeps it
at every scale (decision D176 in NicBim). The pen set is named **POC Print**.

| Pen | Use | Weight (mm) | Colour |
|---|---|---|---|
| 1 | Cut structure: concrete walls, columns, slabs | 0.70 | `#000000` |
| 2 | Cut walls: masonry and other walls | 0.50 | `#000000` |
| 3 | Cut light elements: partitions, door and window frames | 0.35 | `#000000` |
| 4 | Near projection: slab edges, stairs, outlines in elevation | 0.25 | `#000000` |
| 5 | Far projection: furniture, fixtures, background | 0.18 | `#404040` |
| 6 | Hidden and overhead lines (dashed) | 0.18 | `#404040` |
| 7 | Fine detail and hatch lines | 0.13 | `#808080` |
| 8 | Dimensions and leaders | 0.13 | `#000000` |
| 9 | Text | 0.18 | `#000000` |
| 10 | Grid lines (dash-dot) | 0.13 | `#404040` |
| 11 | Section, elevation and detail markers | 0.35 | `#000000` |
| 12 | Site, terrain and context | 0.18 | `#606060` |
| 13 | Accent: revision clouds, issue marks | 0.35 | `#C8553D` |

### Line types

| Name | Pattern (mm on paper) | Use |
|---|---|---|
| Continuous | — | Default |
| Dashed | 2 dash, 1 gap | Hidden and overhead |
| Dash-dot | 6 dash, 1 gap, 0.5 dot, 1 gap | Grid lines, axes, property lines |
| Dotted | 0.5 dot, 1 gap | Demolition (renovation only) |

## Cut fills

| Material | Fill | Fill colour |
|---|---|---|
| Reinforced concrete | Solid | `#4D4D4D` |
| Masonry (brick, block) | 45° hatch, 1.5 mm spacing | `#808080` lines |
| Insulation | Solid | `#E6E6E6` |
| Timber | Solid | `#B3B3B3` |
| Earth (in section) | 45° hatch, 3 mm spacing | `#808080` lines |
| Glass | No fill, one line | — |

At 1:100 and smaller scales, show walls as one solid fill (`#4D4D4D`) with no layers inside. At 1:50 and
larger, show the wall layers with the fills above. If NicBim cannot switch fills by scale, use the 1:100
rule for the POC and log a finding.

## Text

Sizes follow ISO 3098. They are heights on paper, in millimetres (NicBim *KIMBIM_Annotation › Size*).

| Size (mm) | Use |
|---|---|
| 2.5 | Notes, dimensions, tags, schedule rows. **Minimum size.** |
| 3.5 | Room names, grid tags, schedule titles |
| 5.0 | Drawing titles |
| 7.0 | Sheet number in the title block |

- Case: sentence case for everything ("Level 1 plan", "Living room"). Grid tags are upper case letters and
  numbers.
- Font: NicBim prints sheets with the generic `sans-serif` font. There is no font choice in NicBim today.
  Accept the default and log a finding.
- Room tags show the name on the first line and the area on the second line: `Living room` /
  `24.50 m²`.

## Names

| Item | Format | Example |
|---|---|---|
| Levels | `Level <n>`, plus `Roof` and `Site` | `Level 1`, `Level 2`, `Roof` |
| Plans | `<level> plan` | `Level 1 plan` |
| Elevations | `<direction> elevation` | `South elevation` |
| Sections | `Section <letter>-<letter>` | `Section A-A` |
| Details | `Detail <n> - <subject>` | `Detail 3 - Roof edge` |
| 3D views | `R<nn> <subject>` | `R01 Aerial south-east` |
| Design options | short noun phrase, sentence case | `Glazed south wall` |

## Layers

Use layer names in the AIA CAD layer style. NicBim's DXF export already uses this style
(`A-ANNO-SCHD`, `A-ANNO-LIST`).

| Layer | Content |
|---|---|
| `A-WALL` | Walls |
| `A-DOOR` | Doors |
| `A-GLAZ` | Windows and curtain walls |
| `A-FLOR` | Slabs and floors |
| `A-ROOF` | Roofs |
| `A-STRS` | Stairs and ramps |
| `A-FURN` | Furniture |
| `A-AREA` | Rooms and areas |
| `A-ANNO-TEXT` | Text |
| `A-ANNO-DIMS` | Dimensions |
| `S-COLS` | Columns |
| `S-BEAM` | Beams |
| `S-GRID` | Grid lines |
| `C-TOPO` | Terrain and site |

## Purposes

NicBim purposes switch the pen set, visibility, overrides and layers in one step.

| Purpose | Use |
|---|---|
| Working | Day-to-day modelling. Screen colours are allowed. |
| Presentation | Client sheets and release PDFs. Uses **POC Print** plus room colour fills. |
| Permit | Only if a project needs a permit set. Renovation colours follow the local authority (decide per project). |

## Colour

Colour appears in room fills, renders and diagrams. It never appears in cut or projection lines.

### Room fills (Presentation purpose)

| Room use | Fill | Hex |
|---|---|---|
| Living (living, dining, kitchen) | Warm sand | `#F2E3C6` |
| Sleeping (bedrooms) | Soft blue | `#D6E4F0` |
| Wet rooms (bath, laundry) | Pale teal | `#CFE8E2` |
| Circulation (hall, stair, corridor) | Light grey | `#ECECEC` |
| Service (storage, plant) | Mid grey | `#D9D9D9` |
| Commercial | Pale coral | `#F6D5C8` |
| Work (office, studio) | Pale green | `#DDEBCF` |
| Outdoor (terrace, patio) | Pale olive | `#E8ECD2` |

The fills are light, so text and lines on top stay readable in black and white.

### Accent

One accent colour for marks that need attention (revision clouds, issue marks, the active design option in
diagrams): terracotta `#C8553D`. Use it sparingly.

## Renders

NicBim renders on the local GPU. `kimbim nicgit render --style render` uploads the image to the NicGit
version. On macOS, the ray-traced styles use the GPU studio profile: shadows, a sky gradient, no
annotations and 2x supersampling.

| Item | Choice |
|---|---|
| Style | `render` |
| Size for review | 1920 × 1080 |
| Size for release | 3840 × 2160 |
| Set per release | 1 aerial view, 2 eye-level views, 1 interior view per main space |
| Aerial view | From the south-east (or the main approach), about 30° down |
| Eye-level view | Camera at 1.60 m above the ground, lens close to human view (no wide-angle distortion) |
| Context | Terrain and neighbours as plain massing in light grey |
| People, cars, trees | None in the POC (no entourage library is chosen) |

### Surfaces

The template defines these NicBim surfaces. Projects use them first, and add new ones only with a reason.

| Surface | Colour | Notes |
|---|---|---|
| White render | `#F4F1EA` | Outer and inner walls |
| Exposed concrete | `#A7A39A` | Structure, slabs |
| Brick | `#9C5A3C` | Masonry |
| Timber | `#B48A5A` | Floors, cladding, joinery |
| Dark metal | `#3B3D40` | Frames, railings |
| Glass | `#8FA9B8`, 70 % transparency | Glazing |
| Ground | `#C9C2B0` | Paving |
| Grass | `#8FA36B` | Planted areas |
| Context | `#DADADA` | Neighbour massing |

## File names

| Output | Format | Example |
|---|---|---|
| Sheet PDF | `<slug>_<sheet>_<revision>.pdf` | `casa-ejemplo_A101_C1.pdf` |
| Sheet set | `<slug>_<release>_sheets.pdf` | `casa-ejemplo_concept-v1_sheets.pdf` |
| IFC | `<slug>_<release>.ifc` | `casa-ejemplo_concept-v1.ifc` |
| Render | `<slug>_<view>_<release>.png` | `casa-ejemplo_R01_concept-v1.png` |

Use lowercase slugs and no spaces. NicBim exports one PDF per sheet. Joining them into a set is a manual
step for now.

## Checklist before a release

- [ ] Every sheet uses a `POC A3` or `POC A1` title block, and every title block field is filled.
- [ ] Sheet numbers follow the series.
- [ ] Every scale is in the scale list.
- [ ] No text is smaller than 2.5 mm.
- [ ] Each sheet reads well printed in black and white.
- [ ] Renders use the `render` style and the release size.
- [ ] Output files follow the file names.
