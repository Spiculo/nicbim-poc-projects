# Structure: Club Neptuno, revision C2

Concept-stage hand calculation. It shows that the scheme can stand and sets the member sizes the model
uses. A structural engineer must check it with a survey of the 1945 structure (concrete strength, rebar,
foundations) before design development.

NicBim's frame solver (`structure.analyse`) does not run on this model: the 1945 masonry walls and the new
trusses are not modelled as a connected analytical frame ("the structure is a mechanism"). The numbers
below are by hand.

## What stays and what is added

| Element | Status | Role |
|---|---|---|
| 400 mm masonry walls on the block, five floors | Existing | Carry the floors on the perimeter |
| Concrete slabs, 300 mm | Existing | Floors; the level 4 slab becomes the garden floor |
| Frame over the pool hall: columns and beams every 7 m, 31 m span | Existing | Carry level 2 |
| Frame over the sports hall: columns and beams every 7.3 m, 36 m span | Existing | Carry level 4 |
| Steel trusses 2.4 m deep, between the 1945 beams over the pool (8) | New | Halve the beam spacing to 3.5 m under the sports hall floor |
| Steel trusses 1.8 m deep, between the 1945 beams over the sports hall (6) | New | Halve the spacing to 3.65 m under the garden |
| Steel columns 300 × 300, Ground to level 4, on 2.2 × 2.2 m pads (9) | New | Carry the splash pool straight to the ground |
| Residents' galleries in the voids, 1.8 m wide | New | Hung from the 1945 frame lines |

## Loads (characteristic, kN/m²)

| Area | Make-up | Total |
|---|---|---|
| Splash pool | water 0.40 m 4.0; pool slab 0.45 m 11.3; tank and tiles 1.5; people (wet) 4.0 | 20.8 |
| Tree planters, 0.6 m | wet soil 10.8; drainage and walls 1.5; trees 1.0; people 5.0 | 18.3 |
| Lawn over the long spans | substrate 0.15 m 2.7; deck and build-up 1.0; people (assembly) 5.0 | 8.7 |
| Shops | floors and finishes 1.5; partitions 1.0; people and goods 5.0 | 7.5 |
| Sports hall floor (level 2) | sports floor 1.0; people 5.0 | 6.0 |

Self-weight of a 300 mm slab: 7.5 kN/m². Factors: 1.35 on permanent loads, 1.5 on imposed loads. Steel S355.

## Checks

**Trusses over the pool (level 2, sports hall).** Span 31 m, spacing 3.5 m.
- Ultimate load w = (8.5 × 1.35 + 5.0 × 1.5) × 3.5 = 66.4 kN/m, so M = wL²/8 = 7,980 kNm.
- Chord force over a 2.4 m depth: 3,330 kN, which needs a chord area of 9,400 mm² (for example HEB 300).
- Service deflection 71 mm, against L/360 = 86 mm. **Works.**

**Trusses over the sports hall (level 4, garden).** Span 36 m, spacing 3.65 m.
- Ultimate load w = (11.2 × 1.35 + 5.0 × 1.5) × 3.65 = 82.6 kN/m, so M = 13,380 kNm.
- Chord force over a 1.8 m depth: 7,430 kN, which needs a chord area of 20,900 mm² (for example HEM 300).
- Dead-load deflection is about 125 mm and is taken out by a 130 mm precamber. Live-load deflection is
  56 mm (L/640). **Works with precamber.**
- The sports hall keeps 5.7 m clear under the trusses. That is enough for futsal, basketball and volleyball
  training; competition volleyball needs 7 m.

**Splash pool.** 95 m² at 20.8 kN/m², factored about 2,800 kN on nine columns, about 350 kN per column (SHS
300 × 300 × 12 is ample). A pad of 2.2 × 2.2 m at 200 kPa carries 970 kN. **Works.**

**Planters on the perimeter.** A 6 m planter adds about 55 kN/m to the top of the 400 mm masonry wall beside
it, well inside the capacity of a 400 mm brick wall (about 600 kN/m). **To verify** with the survey and the
foundations.

**Why the heavy things are where they are.** The splash pool is on the Piedras strip and the trees are
along Monteverde and the north side, because those parts stand on walls and short spans. Over the 31 m and
36 m spans there is only lawn (8.7 kN/m²) and a light steel pergola.
