# Decisions

Programme-level decisions for this repository. Each project keeps its own decisions in
`projects/<slug>/docs/decisions.md`.

IDs start with `P` (programme), so they do not mix with NicBim (`D…`) or NicGit (`N…`) decisions.

Status values: **Decided**, **Proposed** (waiting for the owner), **Open** (not decided, see
[open-questions.md](open-questions.md)), **Replaced** (by a later decision).

Add a new row at the end. Do not edit old rows. To change a decision, add a new row and mark the old one
**Replaced**.

| ID | Date | Decision | Reason | Status |
|---|---|---|---|---|
| P1 | 2026-12-16 | **One NicGit repository per project; one GitHub monorepo for all.** Each project lives at `https://nicgit.com/Spiculo/<slug>`. This repository collects all projects. | NicGit features (compare, proposals, checks, releases) work per repository. One GitHub repository is simpler to browse and share. | Decided (owner) |
| P2 | 2026-12-16 | **NicGit is the source of truth; GitHub mirrors it with `git subtree`.** Each project's `main` is pulled into `projects/<slug>/model/` with `git subtree add` / `pull`, with full history (no `--squash`). The pull only goes from NicGit to GitHub. | Full history keeps every NicBim version readable in the monorepo. One direction avoids two sources of truth. Rejected: a pointer file with exports only (history only in NicGit), and the monorepo as the source with `git subtree split` (NicGit hashes would differ from the local NicBim history). | Decided (owner) |
| P3 | 2026-12-16 | **One scope per commit.** A scope is the root (everything outside `projects/`, plus `projects/README.md`) or one `projects/<slug>/` folder. The rule applies to the first-parent history of `main`. | Each project stays separable, as its own repository on NicGit. Subtree pulls bring NicGit commits in as the second parent; those commits have NicBim records at their root, so the rule cannot apply to them. | Decided (owner) |
| P4 | 2026-12-16 | **Docs live next to the model, not inside it.** Project docs go in `projects/<slug>/docs/`; `projects/<slug>/model/` holds only the mirror. | A NicBim project repository is bare, and NicBim rebuilds each version tree from its records on save. Other files in that tree would be lost. | Decided |
| P5 | 2026-12-16 | **Push to `main` directly; no pull requests for now.** The GitHub default branch is `main` (renamed from `prod`). | Small team and docs-first phase. Review of the model happens on NicGit through proposals. | Decided (owner) |
| P6 | 2026-12-16 | **NicGit host and owner:** `https://nicgit.com`, owner `Spiculo`. | Hosted NicGit service. | Decided (owner) |
| P7 | 2026-12-16 | **Simplified technical English** for all docs, commit messages and names. | Readers include non-native English speakers. Short, exact sentences are easier to read and to translate. | Decided (owner) |
| P8 | 2026-12-16 | **One shared graphic standard, with project overrides.** It ships as a NicBim office template (`standards/nicbim-poc.nic`) and an attribute export (`standards/nicbim-poc-attributes.json`). A project that changes a rule writes it in its own graphic standard, with a reason. | Every project looks the same, so the POC compares projects and not styles. The template carries what the attribute export cannot (title block templates, levels, units). | Replaced in part by P16 |
| P9 | 2026-12-16 | **Metric and ISO graphics:** ISO 128 line weights (0.13 to 0.70 mm), ISO 3098 text sizes (2.5 to 7 mm), A3 landscape by default and A1 only when needed, fixed scale list. | Common international practice. A3 is enough for small projects and prints on an office printer. | Proposed |
| P10 | 2026-12-16 | **Slugs** follow NicGit rules, and use `-` as the only separator (no `_` or `.`). | One style for all folder names, URLs and file names. File names use `_` to split the parts, so slugs must not contain it. | Proposed |
| P11 | 2026-12-16 | **Only `main` is mirrored.** Design options, proposals and drafts stay on NicGit. Releases become monorepo tags `<slug>/<release>`. | The monorepo shows decided states. NicGit is the tool for exploring and comparing options. | Proposed |
| P12 | 2026-12-16 | **Release outputs are committed** to `projects/<slug>/outputs/<release>/` (sheet PDFs, IFC, renders), only for releases. | Readers get the results without NicBim. Only releases, to keep the repository small. Git LFS is not used until the size needs it. | Proposed |
| P13 | 2026-12-16 | **Working copies stay outside this checkout** (for example `~/nicbim-projects/<slug>.nic`). | A NicBim project holds its own git repository. Nested repositories inside this checkout would confuse git and the subtree mirror. | Decided |
| P14 | 2026-12-16 | **The projects are chosen later.** This first change documents the framework only. | Owner request: document first, discuss the projects later. | Replaced by P18 |
| P15 | 2026-12-16 | **Record NicBim and NicGit gaps** in [findings.md](findings.md) as the projects find them. | Testing the tools on real work is a main goal of the POC. | Decided |
| P16 | 2026-12-16 | **Each project has its own identity** (style, heading and body fonts, base colours, two accents, render mood) on top of a **shared technical base** (paper, scales, pens 1–12, line types, fills, text sizes, room fills, names, layers, file names). Lines stay black; identity colours go in fills, renders, covers and diagrams. Fonts must be under the SIL Open Font License. No two projects share accent 1. Replaces the "same look" part of P8. | Owner request: each project's look depends on what the project is. The shared base keeps drawings readable and comparable. | Decided (owner) |
| P17 | 2026-12-16 | **Motto: make architecture human.** Every project follows six design principles: people first, open ground floor, shade/water/seats, use what is there, free and for everyone, day and night ([project-proposals.md](project-proposals.md#design-principles)). Eye-level renders always show people and trees from the NicBim library. | Owner motto. Projects must be welcoming, use their surroundings and have a real impact on the city. | Decided (owner) |
| P18 | 2026-12-16 | **Projects are real sites in Montevideo, as independent design studies.** Six candidates (A–F) are proposed; the owner chooses. Each project says clearly that it is not an official project of the city or the site owner. | Real sites make the work concrete and impactful. Saying "independent study" avoids confusion with official plans (several sites have official plans in 2026). | Proposed |
