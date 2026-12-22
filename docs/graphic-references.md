# Graphic references for booklets and diagrams

These references shaped the booklets of `concept-v1`. Since decision P37 the booklets follow the page types in
[graphic-standard.md](graphic-standard.md#booklets), without exploded floors and without people.

Internal note. Patterns taken from public architecture presentation boards (Pinterest searches "program
axonometric diagram", "exploded axonometric", "architecture presentation board"). No images are copied into
this repository. Each pattern says how the kit makes it from NicBim outputs.

| Pattern | What it shows | How we make it |
|---|---|---|
| White city, coloured project | The project in its block: context buildings in white or light grey, only the project in the identity colours. | 3D snapshot, `shaded` or `render`, context surface "Context" near white, the project's own surfaces. |
| Exploded program axonometric | Each floor lifted apart, rooms tinted by use, dashed lines up the stair cores, level name and height on the left. | One isometric snapshot per level (same orthographic camera, `isolate`, cut above the level), stacked with a vertical offset; the lines and labels are SVG in the booklet. |
| Small multiples by use | The same small isometric repeated, one use highlighted in each: circulation, sport, homes, public space. | Snapshots with `highlight` on one group and the rest white; a row of four or five. |
| Form sequence | How the design is made, in steps: the existing block, what opens, what is added, the result. | One snapshot per NicBim milestone (or option), same camera; a short caption under each. |
| Section with climate | Sun angles, shade, cross ventilation, views, drawn over a section. | The NicBim section (SVG) with an SVG overlay: sun arc, arrows, short labels. |
| Coloured people | People and life in the accent colour over a calm, light image. | Entourage people with an accent surface override in the diagram snapshots. |
| Unit cutaway | One home or room, cut open, furnished, with leader-line labels. | 3D snapshot framed on one room, `cut` above the floor; labels as SVG leaders. |
| Tinted plans | Plans on a paper tone, rooms tinted by use, furniture, trees from above. | The NicBim plan drawing with the room colour scheme, inlined as SVG on the page colour. |

## Rules we keep from them

- One idea per diagram. A short title, one line of text at most.
- Few colours: the page tone, one dark, one or two accents. Context always quieter than the project.
- The same camera through a sequence, so the eye sees only what changes.
- Thin lines and generous white space. Labels outside the drawing, with leader lines.

## Page layouts

From A3 landscape portfolio spreads (Pinterest searches "architecture portfolio A3 landscape", "architecture
portfolio horizontal layout"):

| Pattern | How we use it |
|---|---|
| Large chapter number | A big, light chapter number ("01") behind the title, in the heading font. |
| Facts block | A small table at the start: place, client, area, levels, year. |
| Full-bleed image with a narrow text column | One render across most of the page, a 70–90 mm column of text on one side. |
| Facade next to its wall section | The elevation and the 1:20 wall section side by side, numbered callouts between them. |
| History strip | Dates on a line with small images or facts (for example 1945, 2019, the proposal). |
| Thumbnail grid | Small images in an even grid for a sequence or a set of spaces. |
| Exploded floors with a text column | The exploded axonometric fills one side, the program text the other. |
