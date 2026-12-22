# Decisions: Torre Aguada

Project decisions. Repository-wide decisions are in `docs/decisions.md` at the root.

| ID | Date | Decision | Why | Status |
|---|---|---|---|---|
| T1 | 2026-12-21 | **Start again.** The placeholder model from before the history reset (root P30) is not used; the old NicBim folder moved to `~/nicbim-projects-old-2026-12-17/torre-aguada-copy-agent-2026-12-17`. | The owner asked for real designs. | Decided |
| T2 | 2026-12-21 | **The lot: the yard between the lines of Nueva York and Asunción**, from the Rambla to Paraguay, with both streets carried across the yard. | It continues the city's blocks across the yard, faces the station plaza (project C) and leaves the yard to the north for later phases. | Decided |
| T3 | 2026-12-21 | **A grid along Paraguay** (4.95° west of north), origin at the axes of Paraguay and Nueva York. | The streets of La Aguada and the yard run on this grid. | Decided |
| T4 | 2026-12-21 | **The tower over the passage**, on two cores at its ends that land in the two bars; a transfer slab over the passage. | The street goes on under the tower: the tower is a gate, not a wall across the yard. | Decided |
| T5 | 2026-12-21 | **A slim slab, 60 × 24.8 m, its long faces north and south.** | Sun from the north into half the homes, even light into the other half, views of the bay to the west from the ends and the balconies. | Decided |
| T6 | 2026-12-21 | **Eight homes to a floor, three and two bedrooms, on a central corridor;** deep balconies between concrete fins. | Family homes; the fins shelter the balconies from the wind and carry the tower's vertical lines. | Decided |
| T7 | 2026-12-21 | **Tenure in bands of floors**: cooperatives (levels 3 to 18), social rent (19 to 34), market homes (35 to 48). | Each cooperative builds and runs its own floors; everyone shares the gardens and the viewpoint. | Decided |
| T8 | 2026-12-21 | **A sky garden after every eight floors**, double height, with glass wind screens. | The brief's square in the air for every group of about 64 homes. | Decided |
| T9 | 2026-12-21 | **One room per home.** The rooms are made while only the party walls and the corridor wall stand; the walls inside a home have one material (no layers), so they do not cut its room (rooms follow layered walls). A glass sill wall under each curtain wall bounds the rooms at the glass (root F36). | The area schedule lists homes per floor, not their rooms. | Decided |
| T10 | 2026-12-21 | **Build one floor, copy it.** The shell, the walls inside the homes, the stairs and the sky garden are made once and copied to the other levels (`copy_to_storey`); the rooms are made on every level. | 46 floors of homes: the NicBim test of a large model and of copying to levels. | Decided |
| T11 | 2026-12-21 | **Drawings**: the base, the viewpoint and the roof at 1:200, a floor of homes and a sky garden at 1:100 (one to a sheet), two sections and the four elevations at 1:500, the balcony at 1:20 and a sky garden section at 1:100; a schedule of the homes per floor and one of the shared rooms. The elevations leave out what is seen through the glass of the tower (inner walls, doors, stairs, furniture). | The whole tower on one A1 sheet; the homes readable; a clean face at 1:500. | Decided |
| T12 | 2026-12-21 | **Renders in the evening light** (a February day at 18:40), not at the blue hour of the identity. | NicBim renders have no lit windows; a low sun from the west shows the fins and the balconies. | Decided |
| T13 | 2026-12-21 | **Every home has a glass door to its balcony** (revision C2). | No home had one. Root P35. | Decided |
| T14 | 2026-12-21 | **Residents and pupils have separate routes.** The west core opens on the cooperatives' roof garden. The school has its own stair to its playground on the roof, and gates on Paraguay. | They shared one way up. | Decided |
| T15 | 2026-12-21 | **Floors stop at the cores.** The ledges beside the cores go; level 3 keeps its corners. | 50 floors had four ledges of 19 m² with no door. | Decided |
| T16 | 2026-12-21 | **Real rooms in the base**: classrooms, consulting rooms, workshops, shops, halls and toilets. | The rooms had names but no use. | Decided |
| T17 | 2026-12-21 | **The north roofs of the base are green roofs without a public door**, for maintenance only. | Nobody needs to use them. | Decided |
| T18 | 2026-12-21 | **Rooms of a real size in the base.** Each 85 m² bay of the health centre is now a small clinic: two consulting rooms, a treatment room and a nurses' room round a passage. The ground floor gets blood tests, emergency care and an administration office. The two lobbies are half as large, with post and parcels, a lounge and a pram store beside them. | A consulting room of 85 m² and an empty lobby of 347 m² made no sense. | Decided |
| T19 | 2026-12-22 | **Two bedrooms and a study, or one bedroom and a study.** Replaces the "three and two bedrooms" of T6. The room beside the corridor has no window, so nobody sleeps in it. | The furniture review found beds in rooms without daylight. | Decided |
| T20 | 2026-12-22 | **The residents' lobbies have a lounge and no post lockers.** | The lockers stood in front of the glass. | Decided |
| T21 | 2026-12-22 | **One garden door of the base is 0.9 m wide**, the others 1.2 m. | The pier between its two windows is 1.0 m. | Decided |
