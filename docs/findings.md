# Findings

Gaps, bugs and friction found in NicBim and NicGit while working on these projects. This log is a main
output of the POC (decision P15).

## How to add a finding

- Add one row per finding. Keep the newest row at the end.
- Say what you tried, what happened, and what you expected.
- Give a workaround if you used one.
- When the finding becomes an issue in the NicBim or NicGit repository, add the link.

| ID | Date | Tool | Area | Finding | Workaround | Issue | Status |
|---|---|---|---|---|---|---|---|
| F1 | 2026-12-16 | NicBim | Sheets | Sheet and drawing text uses the generic `sans-serif` font. There is no font choice for sheets or annotations. Confirmed in the source: `font-family="sans-serif"` is written directly in `sheets.py`, `drawgen.py`, `tags.py`, `graphics.py`, `drafting.py` and `sysdraw.py`. This blocks per-project fonts (P16). | — | Fixed by NicBim D389 (`feat/project-fonts-dev`) | Fixed |
| F2 | 2026-12-16 | NicBim | Graphics | It is not clear if cut fills can change with the drawing scale (one solid fill at 1:100, wall layers at 1:50). (Check in phase 1.) | Use the 1:100 rule everywhere. | — | To verify |
| F3 | 2026-12-16 | NicBim | Sheets | It is not clear if the title block can print the NicGit release tag (NicBim doc 04 lists "version/milestone on the title block" as P2). (Check in phase 1.) | Write the tag in the revision description. | — | To verify |
| F4 | 2026-12-16 | NicBim | Export | Sheets export one PDF per sheet. There is no export of a whole sheet set as one PDF. (Check in phase 1.) | Join the PDFs by hand. | — | To verify |
| F5 | 2026-12-17 | NicBim | Fonts | Qt's SVG renderer reads `font-family` as one family name: a CSS fallback list (`'Barlow', sans-serif`) is taken as one unknown name and falls back to the system font. | NicBim D389 writes one family per text. | NicBim D389 | Designed around |
| F6 | 2026-12-17 | NicBim | Agent tools | `sheets.export` to PDF sent the app a bare IFC copy, so agent PDFs lost the project's settings: pens, purposes, title block templates (and fonts). | — | Fixed in NicBim D389 (`--settings`) | Fixed |
| F7 | 2026-12-17 | NicBim | Agent tools | `create.stair` with `storeys` > 1 failed with `'guid'`: the tool read one GlobalId, the bridge returns a list. | One stair per level. | Fixed on `feat/project-fonts-dev` (commit 8c1f958), with a test | Fixed |
| F8 | 2026-12-17 | NicBim | Graphics | A project's stored graphics tables replace the built-in ones instead of adding to them. Adding one pen set with `project.set_settings` removed Permit and Presentation, and purposes that used them became invalid. | Read `graphics.tables` and write the whole table back. | — | Open (doc or merge behaviour) |
| F9 | 2026-12-17 | NicBim | Rooms | Curtain walls do not bound rooms: a room on one side of a glass curtain wall fills the space on the other side too. | Use a wall with a glass composite where a room boundary is needed. | — | Open |
| F10 | 2026-12-17 | NicBim | Library | Library trees and people have no material parameter: they render grey until a surface override is set on each one. The trees are stacked octagons. | `elements.set_surface` on each object. | — | Open |
| F11 | 2026-12-17 | NicBim | Agent tools | Create tools return `guids` (a list) while the bridge functions return `guid`; scripts must know which layer they call. | Use the tools' `guids`. | — | Noted |
| F12 | 2026-12-17 | NicBim | Agent tools | `objects.place` refuses office IFC types (`ifc:` keys): it only takes `.nicobj` definitions, although the bridge's `place_object` places them. | Call `place_object` through the bridge (nbkit). | — | Open |
| F13 | 2026-12-17 | NicBim | Library | An office IFC library must use the project's length unit: a library in metres placed into a millimetre project appears 1000 times too small (no unit conversion on append). | Write the library in millimetres. | — | Open |
| F14 | 2026-12-17 | NicBim | Drawings | `drawings.set_view crop` changed only the app's mesh-drawing path: generated drawings, exports and sheets ignored the hand crop, and a sheet did not clip a placed drawing to it. | — | Fixed on `feat/project-fonts-dev` (commit 6e5ca0d) | Fixed |
| F15 | 2026-12-17 | NicBim | Drawings | An annotation crop wrote its clipPath outside `<defs>`, so Qt drew it as a black box on sheets, and every drawing used the same id. | — | Fixed on `feat/project-fonts-dev` (commit 63a4ce5) | Fixed |
