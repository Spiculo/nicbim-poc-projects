# Club Neptuno: Open water

A new facade that opens the only 50 m Olympic pool in Montevideo to the street, in a 1945 sports club in
Ciudad Vieja that has been empty since 2019.

| Item | Value |
|---|---|
| Slug | `club-neptuno` |
| NicGit | https://nicgit.com/Spiculo/club-neptuno (not online yet; the model comes from the local NicBim repository, decision P19) |
| Status | M3 Program inside |
| Latest release | none |

## Docs

- [Brief](docs/brief.md)
- [Decisions](docs/decisions.md)
- [Graphic identity and changes](docs/graphic-standard.md)
- [Roadmap](docs/roadmap.md)

## Folders

- `model/`: the mirror of the NicBim project's `main`. NicBim owns it. Do not edit it.
- `scripts/build.py`: builds the model, one NicBim version per milestone.
- `identity.json`: the project identity the build script applies (fonts, pens, surfaces, types).
- `outputs/<release>/`: sheet PDFs, the booklet, IFC and renders for each release.
