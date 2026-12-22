# render

Path-traced pictures of a project, from its NicBim IFC export. Steps, sources and times:
[docs/rendering.md](../../docs/rendering.md).

| Variable | Default | Meaning |
|---|---|---|
| `BLENDER` | the copy in `~/poc-downloads/blender` | Blender 5.3 |
| `SCALE` | 1 | Picture size; 1 is a full page at 150 dpi, .4 is a draft |
| `SAMPLES` | see `render.json` | Light samples for each pixel |
| `POC_DOWNLOADS` | `~/poc-downloads` | Where the CC0 textures, plants and skies are kept |

Options for one view, given to `cam`, `wide`, `axon`, `plan` or `section` in `book.py`:

| Option | Meaning |
|---|---|
| `haze`, `clear_to` | See [far views and haze](../../docs/rendering.md#far-views-and-haze) |
| `without` | Parts of the surroundings to leave out: `far`, `cars` and others |
| `only` | Show these storeys and nothing else |
| `explode` | Metres to lift each storey, or each element with a given name. `axon` sets it |
| `within` | A polygon in world metres: only what stands in it |

`render.json` is written by `book.py views`. Options for a whole project, given to `V.save(...)` in `book.py`:

| Option | Meaning |
|---|---|
| `sun` | Azimuth and height of the sun in degrees |
| `clear` | Areas (lists of corners) with no trees of the surroundings |
| `street_lift` | Raises the streets by this many metres, where a coarse terrain cuts through them |
| `ground` | A texture for the terrain under the streets, for example `asphalt_02` in a paved square. The default is dry grass |
| `no_streets` | Kinds of street surface to leave out: `roads`, `sidewalks`, `squares`, `green`, `beach`, `rails` |
