# Standards

Shared NicBim files that carry the [graphic standard](../docs/graphic-standard.md) (decision P8).

| File | Format | Made with | Status |
|---|---|---|---|
| `nicbim-poc.nic` | NicBim office template (`.nic`, kind `template`) | NicBim: *File › Save as template…* (into this folder) | Planned (roadmap phase 1) |
| `nicbim-poc-attributes.json` | `kimbim-attributes/1` | NicBim: *Graphics › Attribute manager… › Export* | Planned (roadmap phase 1) |

## What the template holds

- Units, IFC4 schema, and the levels `Site`, `Level 1`, `Level 2` and `Roof`.
- Pen set **POC Print**, line types, fills and element styles.
- Purposes: Working, Presentation, Permit.
- Layers, materials and surfaces.
- Title block templates `POC A3` and `POC A1`.

## How to change a standard file

1. Open the template in NicBim and make the change.
2. Save the template again, and export the attributes again, so the two files match.
3. Update [graphic-standard.md](../docs/graphic-standard.md) in the same commit (scope `root`).
4. Existing projects do not update by themselves. To update a project, import the attributes file into it
   (*Attribute manager › Import*, merge by name) and save a version.
