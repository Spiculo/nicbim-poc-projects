# Graphic standard

How every project in this repository looks on paper and on screen. The standard has two parts (decision
P16):

- **Shared base:** the technical rules that make a drawing readable: paper, scales, pens, line types, fills,
  text sizes, names, layers and file names. All projects follow it. A project can change a rule in its own
  `docs/graphic-standard.md`, and it must give the reason.
- **Project identity:** the character of each project: style, fonts, base and accent colours, render mood
  and cover sheet. Each project sets its own (see [Project identity](#project-identity)).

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
5. **Same rules, own character.** A reader who knows one project can read the next one's drawings without a
   legend. The identity changes the mood, not the meaning of a line.
6. **Lines stay black.** Identity colours appear in fills, renders, covers and diagrams. Cut and projection
   lines are always black or grey.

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
- The site plan is a map of 800 × 500 mm that fills an A1 sheet above the title block. Choose a scale that stays
  inside the map data: 1:1000, or 1:1500 for a large site.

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
| 13 | Accent: revision clouds, issue marks | 0.35 | the project's accent 1 |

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
- Font: each project chooses a heading font and a body font (see [Project identity](#project-identity)).
  NicBim prints every drawing and sheet with the generic `sans-serif` font, and has no font setting yet
  (finding F1). Until NicBim can do it, the project fonts apply to covers, boards and docs made outside
  NicBim, and sheets keep the default. Open question Q8 asks how to close the gap.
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
| Public (plaza, hall, passage, market) | Pale lavender | `#E7E2F1` |
| Learning and culture (library, school, workshop) | Pale rose | `#F5DCE3` |
| Sport (pool, court, gym) | Pale lime | `#EEF3C8` |

The fills are light, so text and lines on top stay readable in black and white. They are the same in every
project, so a reader can compare programmes across projects.

### Accent

Each project has two accent colours (see [Project identity](#project-identity)). Accent 1 marks what needs
attention: revision clouds, issue marks, the active design option in diagrams. Use it sparingly.

## Renders

Renders are path-traced from the project's IFC export ([rendering.md](rendering.md), decision P34).

| Item | Choice |
|---|---|
| Size for release | 2480 px on the long side of a full A3 page (150 dpi) |
| Eye-level view | Camera at 1.55 to 1.60 m above the floor or the ground |
| Aerial view | From the main approach |
| Context | The measured city: buildings, roofs, terrain, trees |
| People | Never |
| Trees | Always, where the model or the survey has them |
| Cars | Only parked cars, where the street needs them |
| Rooms | Furnished by use; lamps on |
| Mood | Set by the project identity: time of day and light |

## Booklets

Decisions P37, P39 and P41. A3 landscape.

- Every page is a picture or a project colour from edge to edge. No paper margins.
- Plans and sections are rendered cuts at a standard scale. Names and notes lie on the drawing.
- Each booklet also shows the building as line drawings on a project colour: plans, sections or elevations, each with its
  scale and a scale bar.
- At least one construction detail shows its layers. New work is in the accent colour, kept work in the dark one.
- One exploded view shows the floors or the parts, with their use.
- One view of the city shows where the project is. Far views fade into haze; no edge of the city model is visible.
- No drawing is mirrored, and drawings of the same part on one page line up.
- Text stands on a solid panel in a project colour: two short paragraphs at most.
- No page repeats a picture. No page shows an option that was not chosen, except where the client must decide.
- `tools/audit/white.py` measures the empty paper. The mean must stay under 5 %.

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

## Project identity

Each project has its own character, set by what the project is: a heritage station does not look like a
beach park. The identity is written in the project's `docs/graphic-standard.md`, in the **Identity**
section. Proposed identities for the candidate projects are in [project-proposals.md](project-proposals.md).

### What an identity defines

| Item | Rule |
|---|---|
| Name | One or two words that sum up the character, for example "Platform" or "Estuary". |
| Style | One or two sentences: materials, forms, mood. |
| Heading font | Free font under the SIL Open Font License (for example from Google Fonts), so it can be shared. |
| Body font | Same licence rule. Must be easy to read at small sizes. |
| Base colours | Two: one dark, one light. The dark one is for text on covers and boards. |
| Accent 1 | Marks what needs attention (pen 13, revision clouds, the active option in diagrams). |
| Accent 2 | A second colour for boards, diagrams and render highlights. |
| Render mood | Time of day, light and the human activity the images show. |

### Where the identity appears

| Output | Uses the identity | Uses the shared base |
|---|---|---|
| Cover sheet (`A000`) | Fonts (when possible), base colours, accents, one hero render | Title block, sheet size |
| Drawings and sheets | Pen 13 (accent 1), surfaces in elevations | Pens 1–12, line types, fills, text sizes, room fills |
| Renders | Mood, surfaces, accent highlights | Sizes, view set, people and trees |
| Boards, diagrams, docs | Everything | — |
| NicGit project page | Accent 1 and a hero render, where NicGit allows it | — |

### Rules

- Text on a colour must pass WCAG AA contrast (4.5:1 for small text).
- Two projects must not share the same accent 1.
- Colour never carries meaning alone (principle 1).
- In NicBim: start from the shared template, set pen 13 to accent 1, add the identity surfaces, and save a
  version named "Project identity".

## Checklist before a release

- [ ] Every sheet uses a `POC A3` or `POC A1` title block, and every title block field is filled.
- [ ] Sheet numbers follow the series.
- [ ] Every scale is in the scale list.
- [ ] No text is smaller than 2.5 mm.
- [ ] Each sheet reads well printed in black and white.
- [ ] Renders use the `render` style and the release size, and the eye-level views show people.
- [ ] The cover sheet and the renders follow the project identity.
- [ ] Output files follow the file names.
