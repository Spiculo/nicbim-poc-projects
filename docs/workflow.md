# Workflow

This doc explains how a project moves from NicBim to NicGit to this GitHub monorepo.

## Overview

```text
 NicBim (desktop)            NicGit                          GitHub monorepo
 ----------------            ------                          ---------------
 <slug>.nic                  Spiculo/<slug>                  projects/<slug>/model/   (subtree of main)
   Save version  --push-->     main                          projects/<slug>/docs/    (written here)
   design options --push-->    options, proposals,           projects/<slug>/outputs/ (release files)
                               checks, renders, releases
                                    |
                                    +--- git subtree pull (main only) ---> one commit in scope <slug>
```

- **NicBim** is where you change the model.
- **NicGit** is the source of truth for the model, its design options, proposals, checks, renders and
  releases.
- **GitHub** collects every project in one place, with its docs and its release outputs. It never sends
  model data back to NicGit.

## Where the files live

| What | Where | Why |
|---|---|---|
| Working copy of a project | `<slug>.nic` (or a project folder) **outside** this checkout, for example `~/nicbim-projects/` | A NicBim project holds its own git repository. A git repository inside another checkout is hard to manage. |
| Model history and options | NicGit: `https://nicgit.com/Spiculo/<slug>` | NicGit shows, compares and combines versions. |
| Mirror of `main` | `projects/<slug>/model/` | One place to browse all projects. |
| Project docs | `projects/<slug>/docs/` | NicBim rebuilds the version tree on each save, so files that are not NicBim records cannot live in the NicGit repository. |
| Release outputs (PDF, IFC, images) | `projects/<slug>/outputs/<release>/` | Readers can get the results without NicBim. (Proposed, see decision P12.) |

## What is in `model/`

A NicBim project repository is bare: the records are never checked out as files in NicBim. Each version
tree holds:

```text
kimbim.json              project manifest
loose/<aa>/<hash>.json   model records, sharded by hash prefix
files/<hash>.png         attached files (for example, underlays)
settings.json            project settings: pen sets, title blocks, ... (when set)
checks.json              results of warning checks (when present)
```

`git subtree` checks these out as plain files in `projects/<slug>/model/`. They are readable JSON, but you
must not edit them. To open a mirrored version in NicBim, clone it from NicGit instead.

## 1. Start a project

1. Choose a slug. Rules (NicGit): lowercase ASCII letters, digits, `-`, `_` or `.`, start with a letter or
   digit, at most 63 characters, not ending in `.git`. Our extra rule: use `-` only (decision P10).
2. In NicBim, set the office templates folder to `standards/` in this checkout. Then use
   *File › New project…* and pick the `nicbim-poc` template. Until that template exists, pick
   *NicBim default* and import the attributes later.
3. Save it outside this checkout, for example `~/nicbim-projects/<slug>.nic`.
4. Fill *File › Project info…* (name, number, client, address). The title block reads these fields.
5. Save the first version.

## 2. Create the project on NicGit

Run the `pixi run kimbim` commands in the NicBim checkout. Once per machine, sign in with a personal access
token:

```sh
pixi run kimbim nicgit login --url https://nicgit.com
```

Create the repository and push every option:

```sh
pixi run kimbim --project ~/nicbim-projects/<slug>.nic nicgit create Spiculo/<slug>
```

Or, in the app: *Versions › Git…*.

On NicGit, protect `main` (no force push). A subtree mirror breaks if `main` is rewritten.

### Before NicGit is online (decision P19)

The project folder in `~/nicbim-projects/<slug>` is the source. Replace
`https://nicgit.com/Spiculo/<slug>.git` with `~/nicbim-projects/<slug>/.git` in the `git subtree` commands
below. NicBim milestones are git tags in that repository, so `git subtree add` and `pull` can take a
milestone name as the ref. When NicGit is online, `kimbim nicgit create Spiculo/<slug>` pushes the same
history, and later pulls use the NicGit URL.

## 3. Add the project to the monorepo

Run these steps in this checkout, on `main`, with a clean working tree.

Commit 1, scope `<slug>`: add the model and the docs.

```sh
git subtree add --prefix=projects/<slug>/model \
  https://nicgit.com/Spiculo/<slug>.git main \
  -m "<slug>: add model from NicGit"
cp -R templates/project/docs projects/<slug>/docs
cp templates/project/README.md projects/<slug>/README.md
# fill in the docs, then:
git add projects/<slug>
git commit -m "<slug>: add brief, decisions, roadmap and graphic standard"
```

Commit 2, scope `root`: list the project.

```sh
# add a row to the table in README.md and in projects/README.md
git add README.md projects/README.md
git commit -m "root: list <slug>"
git push origin main
```

`git subtree add` uses the full history (no `--squash`, decision P2). The NicGit commits join `main` as the
second parent of the subtree merge commit.

## 4. Daily work

1. Model in NicBim. *Save version* often, with clear messages.
2. Try alternatives as design options (NicBim branches). Push them to NicGit.
3. Combine an option into `main` through a NicGit proposal. NicGit runs the checks and the engine's record
   merge.
4. Push `main` to NicGit.

Do not pull into the monorepo after every version. Pull at each milestone and at each release.

## 5. Pull the model into the monorepo

```sh
git subtree pull --prefix=projects/<slug>/model \
  https://nicgit.com/Spiculo/<slug>.git main \
  -m "<slug>: pull model from NicGit (<milestone or release>)"
git push origin main
```

This makes one merge commit in scope `<slug>`. If the docs need an update for the same milestone, make a
second commit in the same scope.

## 6. Releases

1. Make the release on NicGit, for example `concept-v1`. NicGit adds the sign-off and the source archive.
2. Pull the model into the monorepo (step 5).
3. Run the audits in `tools/audit/` ([README](../tools/audit/README.md)): `run.sh` (every room has a way in), `facing.py`
   (furniture looks the right way) and `openings.py` (no overlaps, no element without a shape).
   Export the release outputs (sheets as PDF, IFC, renders, booklet) into
   `projects/<slug>/outputs/<release>/`. Steps: [rendering.md](rendering.md).
   Name files as in the [graphic standard](graphic-standard.md#file-names). Commit in scope `<slug>`.
4. Tag the monorepo commit: `git tag <slug>/<release>` and `git push origin <slug>/<release>`.

## 7. Read the history

```sh
git log --first-parent --oneline                       # monorepo history: one scope per commit
git log --first-parent --oneline -- projects/<slug>    # one project
```

Without `--first-parent`, `git log` also lists every NicBim version that came in through subtree pulls.

## 8. When something goes wrong

| Problem | Fix |
|---|---|
| `git subtree pull` fails with "refusing to merge unrelated histories" | NicGit `main` was rewritten. Do not force anything. Record a decision, then remove `projects/<slug>/model/` in one commit and run `git subtree add` again in the next one. |
| A commit touches two scopes | If it is not pushed: `git reset --soft HEAD~1` and make two commits. If it is pushed: leave it and add a line to [findings.md](findings.md). Do not rewrite `main`. |
| Someone edited `model/` by hand | Revert that commit. Change the model in NicBim instead. |
| Authentication fails | Use the NicGit personal access token as the git password. Do not write the token into this repository. |
