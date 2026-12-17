# Club Neptuno: Open water

A new facade that opens the only 50 m Olympic pool in Montevideo to the street, in a 1945 sports club in
Ciudad Vieja that has been empty since 2019.

| Item | Value |
|---|---|
| Slug | `club-neptuno` |
| NicGit | https://nicgit.com/Spiculo/club-neptuno (not online yet; the model comes from the local NicBim repository, decision P19) |
| Status | M7 Release concept-v1 |
| Latest release | `concept-v1` (tag `club-neptuno/concept-v1`) |

## Docs

- [Brief](docs/brief.md)
- [Decisions](docs/decisions.md)
- [Options tried](docs/options.md)
- [Graphic identity and changes](docs/graphic-standard.md)
- [Roadmap](docs/roadmap.md)

## Folders

- `model/`: the mirror of the NicBim project's `main`. NicBim owns it. Do not edit it.
- `scripts/build.py`: builds the model, one NicBim version per milestone.
- `scripts/outputs.py`: renders, sheets, IFC and the booklet.
- `identity.json`: the project identity the build script applies (fonts, pens, surfaces, types).
- `outputs/<release>/`: sheet PDFs, the booklet, IFC and renders for each release.
