# Brief: Bahía Capurro, "Bay baths"

## Site

- Playa Capurro, on the west side of the Bahía de Montevideo, below Parque Capurro (Rambla Baltasar Brum,
  Juan María Gutiérrez). The shore, the streets and the park come from OpenStreetMap.
- The beach runs 530 m from the port fill in the west (the new fishing port, under construction) to the new
  port works in the east. It is 20 m deep at its west end and about 100 m at its east end, where the Rambla
  bends inland.
- The Rambla and the motorway (Ruta 1 access) run between the beach and Parque Capurro. The park stands on a
  bank above them, about 10 m higher.
- Georeference: UTM 21S (EPSG:32721). The project zero is 2.00 m above sea level; the bay is at −2.00.
- Terrain (`site/context.json`, written by `build.py context`): the beach rises from 0.4 m above sea at the
  water's edge by 7 % up to 2.6 m (root P33); the lawn and the bath house stand on level pads; the motorway
  corridor is graded level at 3.0 m, with the park's bank rising behind it. The Copernicus GLO-90 surface
  model is too coarse at this scale (root P31).

## The beach today

- 1870: the horse tram reaches Capurro; families come out from the city to bathe. The beach is sheltered from
  the wind and its water is clean; it is called the best beach of the bay.
- 1900: the first bath house opens, with a large terrace out over the water.
- 1910: the tram company La Transatlántica builds Parque Capurro above the beach (architects Juan Veltroni and
  Jules Knab, landscape by Charles Racine).
- 1930s: industry grows round the bay, and bathers move to the beaches in the south and east.
- 1975: Parque Capurro becomes a Monumento Histórico Nacional.
- 1980: the new motorway access takes the park's esplanade and cuts it off from the shore.
- Today: floating waste from the Pantanoso and Miguelete streams lands on the beach, and local cooperatives
  clean it. In 2026 the Intendencia announced a future "Parque Bahía Capurro" for recreation and large events.

## The model of the beach as it stands

| Part | In the model |
|---|---|
| Sand | The graded terrain, from the water's edge to the sea wall |
| Sea wall | Concrete, 0.6 m, along the Rambla's kerb, its top 1.1 m above the project zero |
| Stairs | Three concrete stairs down from the Rambla to the sand |
| Riprap | Rocks along the edge of the port fill |

## Program

| Level | Height (m) | Use |
|---|---|---|
| Sea | −2.0 | The bay; the reed bed and its gabion edge; the floating boom; the pier's piles |
| Float | −1.3 | The harbour bath: a timber pontoon 78 × 38 m round a main pool (30 × 20 m) and a children's pool (20 × 14 m), a lifeguard cabin, shade sails; the floating walkway to the beach |
| Beach | 0.0 | The boardwalk (5 m wide, the whole length of the beach); the wetland walk; the sorting hut; the pier (150 m, towards the Cerro); the bath house (82 × 14 m: changing rooms, showers, toilets, first aid, lifeguards, a store, three kiosks); the lawn and its stage; seven shade frames on the sand |
| Bridge | 7.0 | The footbridge (107 m) from the park's bank over the motorway to a stair and lift tower on the beach |

- The harbour bath holds filtered water, so people can swim even on days when the bay is not safe.
- Swimming in the bay itself is not part of the proposal: it needs water quality data first.

## Make architecture human

| Principle | How this project meets it |
|---|---|
| People first | A footbridge over the motorway; a boardwalk the whole length of the beach. |
| Open ground floor | The bath house opens to the beach in every bay; kiosks face the sand. |
| Shade, water, a place to sit | Shade frames, shade sails, filtered pools, benches at the pier head. |
| Use what is there | The beach, the sea wall and the stairs stay; new work is timber and can be removed. |
| Free and for everyone | Free beach, lawn and pier; the bath within walking distance of Capurro, La Teja and Bella Vista. |
| Day and night | Concerts on the lawn, lamps along the boardwalk, sunsets from the pier. |

## Sensitivities

Water quality data, needed before any claim about swimming in the bay; port and fishing terminal operations
next to the beach; flood levels and storm surge; the heritage protection of Parque Capurro.

## Identity

"Estuary" (see `identity.json` and `docs/project-proposals.md` at the root): bay grey-blue `#43606C`, sand
`#EDE3D1`, sunset orange `#E07A3F`, reed green `#6B8F4E`. Bricolage Grotesque and Work Sans. Pen set
"Estuary print".
