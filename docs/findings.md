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
| F1 | 2026-12-16 | NicBim | Sheets | Sheet and drawing text uses the generic `sans-serif` font. There is no font choice for sheets or annotations. Confirmed in the source: `font-family="sans-serif"` is written directly in `sheets.py`, `drawgen.py`, `tags.py`, `graphics.py`, `drafting.py` and `sysdraw.py`. This blocks per-project fonts (P16). | Project fonts only on covers, boards and docs made outside NicBim. | — | Confirmed |
| F2 | 2026-12-16 | NicBim | Graphics | It is not clear if cut fills can change with the drawing scale (one solid fill at 1:100, wall layers at 1:50). (Check in phase 1.) | Use the 1:100 rule everywhere. | — | To verify |
| F3 | 2026-12-16 | NicBim | Sheets | It is not clear if the title block can print the NicGit release tag (NicBim doc 04 lists "version/milestone on the title block" as P2). (Check in phase 1.) | Write the tag in the revision description. | — | To verify |
| F4 | 2026-12-16 | NicBim | Export | Sheets export one PDF per sheet. There is no export of a whole sheet set as one PDF. (Check in phase 1.) | Join the PDFs by hand. | — | To verify |
