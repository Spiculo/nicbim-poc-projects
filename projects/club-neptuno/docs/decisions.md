# Decisions

Design and documentation decisions for this project. Programme-level decisions are in the
[root decisions record](../../../docs/decisions.md).

IDs: `club-neptuno-1`, `club-neptuno-2`, ... Status values: **Decided**, **Proposed**, **Open**, **Replaced**.

| ID | Date | Decision | Reason | Options considered | Status |
|---|---|---|---|---|---|
| club-neptuno-1 | 2026-12-17 | Model the block as 64 m × 50 m, five floors (Ground 6.0 m for the double-height pool hall, then 4.0, 4.0, 3.5, 3.5 m), 400 mm masonry walls. | Public sources give "a full block, five floors, more than 5,000 m², a 50 m pool". The sizes fit a 50 m × 21 m pool with decks. To be surveyed. | — | Decided |
| club-neptuno-2 | 2026-12-17 | Model the existing building first, as its own version with status *existing*, then the new work with status *new* and the walls that go with status *demolish*. | A remodel is judged against what is there. NicBim's renovation filters then draw the demolition plan and the new plan from one model, and the version history shows the change. | Model only the final state (no record of what changes) | Decided |
| club-neptuno-3 | 2026-12-17 | The pool hall stays where it is, over two floors, with the sports hall on Level 2 above it. | Keep the 1945 structure and the pool basin: the cheapest and most sustainable choice. | Move the pool up to the roof (rejected: structure and cost) | Decided |
| club-neptuno-4 | 2026-12-17 | A glass wall (not a curtain wall) between the lobby and the pool. | The lobby sees the swimmers. It is a wall, so NicBim rooms stop at it (finding F9: curtain walls do not bound rooms). | Curtain wall (tried: the lobby and the pool became one room) | Decided |
| club-neptuno-5 | 2026-12-17 | Homes only on Level 4, along the port side, with balconies. | They keep the block alive at night and get the best view; the sports floors below stay open plan. | Homes on two floors (rejected: the sports hall needs Level 2 and 3) | Decided |
| club-neptuno-6 | 2026-12-17 | Chosen facade: **B, fins and a glass base** (25/30) over C tile screen (22/30) and A glass skin (16/30). | See [options](options.md). | A glass skin; C tile screen (fallback if heritage asks for a closed front) | Decided |
