# Open questions

Questions that block or shape later work. Each one has a recommended answer. When the owner answers, add a
decision row in [decisions.md](decisions.md) and remove the question here.

| ID | Question | Recommended answer | Blocks |
|---|---|---|---|
| Q2 | Does the owner accept the proposed graphic standard (P8, P9)? | Yes, then adjust it after the phase 1 test sheet. | Phase 1 |
| Q3 | Which license applies to the building designs and models? The repository is GPL-3.0, which is written for software. | CC BY 4.0 for the models, drawings and renders; keep GPL-3.0 for any scripts. Add a note to the README. | Publishing outputs |
| Q4 | How do we treat real sites? | Real public sites, shown as independent design studies (P18). Use public data only. Project D uses a hypothetical lot until the land status is known. | Phase 2 |
| Q5 | Are release outputs committed to git (P12), or attached to GitHub releases? | Commit them while they stay small (under 50 MB per release). Move to GitHub releases or Git LFS above that. | Phase 4 |
| Q6 | Are the NicGit repositories public or private? | Public, so the monorepo and NicGit tell the same story. NicGit allows public projects for examples and demos. | Phase 4 |
| Q7 | Which renovation colours apply if a project needs a permit set? | Decide per project, from the local authority rules. NicBim keeps these as editable presets. | Permit sets only |
| Q10 | Which NicGit host and token do we push to (P19)? `nicgit.com` does not resolve today. | Give a reachable host and a personal access token; the agent then runs `kimbim nicgit create Spiculo/<slug>` for each project. | Publishing to NicGit |
| Q11 | Do we want walkthrough videos? Still pictures do not need a GPU server (P38); videos do. | Not now. When the owner has seen the booklets, try one minute of one project on a rented server. | A GPU server |
