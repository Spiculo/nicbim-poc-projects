# Projects

One folder per project. Each folder is its own scope: a commit changes one project folder only (see
[CONTRIBUTING.md](../CONTRIBUTING.md)).

## Index

| Project | Slug | NicGit | Latest release | Status |
|---|---|---|---|---|
| [F. Club Neptuno, "Open water"](club-neptuno/README.md) | `club-neptuno` | local (P19, Q10) | `club-neptuno/concept-v3` | Revision C3 released |
| [C. Estación Central, "The station returns"](estacion-central/README.md) | `estacion-central` | local (P19, Q10) | `estacion-central/concept-v1` | Concept design released |
| [A. Plaza Independencia, "A plaza of shade"](plaza-independencia/README.md) | `plaza-independencia` | local (P19, Q10) | `plaza-independencia/concept-v1` | Concept design released |
| [B. Bahía Capurro, "Bay baths"](bahia-capurro/README.md) | `bahia-capurro` | local (P19, Q10) | `bahia-capurro/concept-v1` | Concept design released |
| [E. Hotel Nacional, "Open house"](hotel-nacional/README.md) | `hotel-nacional` | local (P19, Q10) | `hotel-nacional/concept-v1` | Concept design released |
| [D. Torre Aguada, "Vertical neighbourhood"](torre-aguada/README.md) | `torre-aguada` | local (P19, Q10) | `torre-aguada/concept-v1` | Concept design released |

## Folder layout

```text
projects/<slug>/
  README.md              summary, links, status
  model/                 subtree mirror of NicGit main (do not edit)
  docs/
    brief.md             client, site, programme, area targets
    decisions.md         project decisions (<slug>-1, <slug>-2, ...)
    graphic-standard.md  project identity, and changes to the shared base
    roadmap.md           milestones M0 to M10 and their status
  outputs/<release>/     sheet PDFs, IFC and renders for each release
```

## Add a project

Follow [workflow step 3](../docs/workflow.md#3-add-the-project-to-the-monorepo). Start the docs from
[templates/project](../templates/project/).
