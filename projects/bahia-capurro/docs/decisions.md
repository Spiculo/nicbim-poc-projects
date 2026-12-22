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
| B12 | 2026-12-21 | **The site ends at the depot** (revision C2). Nothing is designed on the private land in the east. Replaces part of B3 and B8. | The 2017 photograph shows a truck depot where the first design had its bath house and lawn. | Decided |
| B13 | 2026-12-21 | **The real beach**: about 170 m of sand; west of it, the shore is rock armour. | The first design had 530 m of sand. | Decided |
| B14 | 2026-12-21 | **The boardwalk stands on piles over the rocks**, 0.95 m above the zero in the west and 0.65 m in the east, joined by a ramp. | A walk without steps; the shore keeps its shape. | Decided |
| B15 | 2026-12-21 | **A shorter bath house**, 64 × 14 m, behind the beach. Changing rooms open from the boardwalk and from the beach. | The free land is smaller, and wet and dry routes stay apart. | Decided |
| B16 | 2026-12-21 | **The footbridge lands on the park's own footpath.** Its lift and stair stand beside the boardwalk. | The first one ended on a slope and blocked the walk. | Decided |
| B17 | 2026-12-21 | **A beach path and a ramp of 1 in 17** to the floating walkway. | A step-free way to the bath. | Decided |
| B18 | 2026-12-21 | **No ships, boats or buoys** in the model. | They were decoration and hid the view. | Decided |
| B19 | 2026-12-22 | **The site plan at 1:1500** fills sheet A-100. Replaces the scale 1:2000 of B10. | The map took less than half of the sheet, and at 1:2000 the wider map passes the edge of the map data. | Decided |
| B20 | 2026-12-22 | **The sand stops at the decks.** | The sand lay 2 cm above the bath house terrace and covered half of it. | Decided |
