# Open questions

Questions that block or shape later work. Each one has a recommended answer. When the owner answers, add a
decision row in [decisions.md](decisions.md) and remove the question here.

| ID | Question | Recommended answer | Blocks |
|---|---|---|---|
| Q1 | Which of the [proposed projects](project-proposals.md) go ahead? | Plan 1, "One of each": F, A, B, C, D, in that order (facade, plaza, beach, station, skyscraper). | Phase 2 |
| Q2 | Does the owner accept the proposed graphic standard (P8, P9)? | Yes, then adjust it after the phase 1 test sheet. | Phase 1 |
| Q3 | Which license applies to the building designs and models? The repository is GPL-3.0, which is written for software. | CC BY 4.0 for the models, drawings and renders; keep GPL-3.0 for any scripts. Add a note to the README. | Publishing outputs |
| Q4 | How do we treat real sites? | Real public sites, shown as independent design studies (P18). Use public data only. Project D uses a hypothetical lot until the land status is known. | Phase 2 |
| Q5 | Are release outputs committed to git (P12), or attached to GitHub releases? | Commit them while they stay small (under 50 MB per release). Move to GitHub releases or Git LFS above that. | Phase 4 |
| Q6 | Are the NicGit repositories public or private? | Public, so the monorepo and NicGit tell the same story. NicGit allows public projects for examples and demos. | Phase 4 |
| Q7 | Which renovation colours apply if a project needs a permit set? | Decide per project, from the local authority rules. NicBim keeps these as editable presets. | Permit sets only |
| Q8 | How do project fonts reach NicBim sheets (finding F1)? | Add a project font setting to NicBim (heading and body font in project settings, used by drawing, sheet, SVG and PDF export, with the fonts embedded in the PDF). Until then, sheets keep `sans-serif`. | Project identity on sheets |
| Q9 | Do we contact the site owners and the city (Intendencia, MTOP, owners of the Hotel Nacional) before we publish? | Not during design. Share the studies when the first release is ready. | Publishing outputs |
