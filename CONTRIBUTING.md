# Contributing

## One scope per commit

A **scope** is one of these:

| Scope | Paths |
|---|---|
| `root` | everything outside `projects/` (`README.md`, `docs/`, `standards/`, `templates/`, ...) and `projects/README.md` |
| `<project-slug>` | everything inside `projects/<project-slug>/` |

Every commit on `main` changes files in **one scope only**. Reason: each project is its own repository on
NicGit. Keeping commits inside one scope means that each project's history stays separate, and any project
can leave the monorepo cleanly.

If one change needs two scopes, make two commits. Example: you add a project. Commit 1 (`<slug>`) adds the
project folder. Commit 2 (`root`) adds the project to the table in `README.md` and `projects/README.md`.

The rule applies to the **first-parent history** of `main` (`git log --first-parent`). A subtree pull
brings in the NicGit commits as a second parent. Those commits have the NicBim records at their root, and
the rule does not check them. See [docs/workflow.md](docs/workflow.md).

Check a commit before you push:

```sh
git show --stat --format= HEAD
```

All paths must start with `projects/<one-slug>/`, or none of them may start with `projects/` (except
`projects/README.md`).

## Do not edit the model folder

`projects/<slug>/model/` belongs to NicBim. It changes only through `git subtree add` or
`git subtree pull`. Never edit, move or delete files in it by hand. Change the model in NicBim, push it to
NicGit, then pull it here.

## Commit messages

Format: `<scope>: <summary>`

- `<scope>` is `root` or the project slug.
- `<summary>` is short, in the imperative mood, in simplified English.

Examples:

```text
root: add graphic standard
casa-ejemplo: add brief and roadmap
casa-ejemplo: pull model from NicGit (release concept-v1)
```

Do not add `Co-Authored-By` or `Generated with` lines.

## Branches

Push to `main` directly. There are no pull requests for now (decision P5). Design options do not become
GitHub branches. They stay on NicGit (decision P11).

## Language

Write docs in simplified technical English. Use short sentences, one idea per sentence and active voice.
Use exact technical terms.

## Docs are part of the change

When you change how something works, update the doc that describes it in the same commit, if it is in the
same scope. Record each new choice in [docs/decisions.md](docs/decisions.md) (root) or in the project's
`docs/decisions.md` (project).
