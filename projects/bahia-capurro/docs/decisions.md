# Decisions: Bahía Capurro

Project decisions. Repository-wide decisions are in `docs/decisions.md` at the root.

| ID | Date | Decision | Why | Status |
|---|---|---|---|---|
| B1 | 2026-12-20 | **Start again.** The placeholder model from before the history reset (root P30) is not used; the old NicBim folder moved to `~/nicbim-projects-old-2026-12-17/bahia-capurro-copy-agent-2026-12-17`. | The owner asked for real designs; the old model was a placeholder. | Decided |
| B2 | 2026-12-20 | **The real shore and a grid along it.** The model uses the OpenStreetMap shore, Rambla and port fill. The grid runs along the shore, 35.7° south of east, with its origin on the water's edge. | The beach must sit on its real site. | Decided |
| B3 | 2026-12-20 | **A beach graded from the water's edge**, level pads for the lawn and the bath house, and the motorway corridor graded level at 3.0 m above sea. | The surface model is too coarse; the motorway was cut in below the park's bank (root P31, P33). | Decided |
| B4 | 2026-12-20 | **Clean the water first**: a reed bed with a gabion edge in the west corner, where the waste lands, a 195 m floating boom that steers floating waste into it, and a sorting hut for the cooperatives. | The waste comes from the streams; the cooperatives already clean the beach. | Decided |
| B5 | 2026-12-20 | **A floating harbour bath** (design A): filtered pools on a pontoon 60 m out in the bay. A walled sea pool at the shore stays as the NicBim design option `Option B - a sea pool at the shore`. | See [options.md](options.md). | Decided |
| B6 | 2026-12-20 | **The pier points at the Cerro**: 150 m long, from the boardwalk, with a shaded head. | The proposal's view, and the old Capurro pier where the bay steamers called. | Decided |
| B7 | 2026-12-20 | **A footbridge over the motorway** at 7.0 m, from the park's bank at its own level to a stair and lift tower on the beach. | Safe and step-free crossing; it gives Parque Capurro its shore back. | Decided |
| B8 | 2026-12-20 | **The bath house and the lawn at the wide east end**, the reeds and the bridge at the narrow west end. | The beach is 20 m deep in the west and 100 m in the east. | Decided |
| B9 | 2026-12-20 | **Context as OpenStreetMap has it.** Few buildings in Capurro are mapped; the model does not invent the missing ones, and the renders look at the beach and the bay. | Real geography only. | Decided |
| B10 | 2026-12-20 | **Drawings**: the beach plan at 1:1000, the harbour bath at 1:250, the bath house at 1:200, sections through the footbridge, the bath and the pier at 1:250 (without the terrain: it is one mesh and fills the view), the pool edge at 1:50, the site plan at 1:2000. The bath and the bath house are on two sheets because plans cannot turn to the grid (root finding F33). | Readable A1 sheets at standard scales. | Decided |
| B11 | 2026-12-20 | **Renders at 17:40 on a January day**, an evening sun from the west over the bay. | The identity's sunset mood; a lower sun gives dark renders on this renderer. | Decided |
