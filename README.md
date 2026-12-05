# Walks — Odesa

A browser-based first-person spring walk around Kitobiina Street, Odesa, Ukraine.

## Run

Serve the repository as a static site (Vercel, GitHub Pages from main/root, or `python -m http.server 8000` and open `http://localhost:8000`). No API key or build step is required for the prototype. Internet access is required for Three.js and the initial map download. On desktop, click Start, use WASD / arrows, mouse, Shift to run, Escape to release the mouse. On touch screens use the direction pad and drag the scene to look around.

## Data and fidelity

- [OpenStreetMap](https://www.openstreetmap.org/copyright): ODbL map data, queried from public Overpass API instances, cached locally for seven days where browser storage permits. Public servers may rate-limit or be unavailable. Buildings and roads are reconstructed from mapped ways; multipolygon relations and terrain elevations are not implemented.
- [Poly Haven](https://polyhaven.com/license): optional CC0 surface maps (worn_asphalt, plaster_brick_01, brick_wall_04), with generated textures as fallback. External asset availability is not guaranteed.
- Building heights are taken from tags where present, otherwise estimated. Facades, windows, roof details, unmapped vegetation and road widths without tags are procedural approximations. Only mapped barriers are rendered. This is not a surveyed digital twin, live street imagery or a historical record.
- The starting area is a public street near Kitobiina, not a specific private residence. There is no user geolocation or tracking.

## Next steps

1. Validate street-level photo coverage in Mapillary or KartaView and obtain appropriate licenses for any facade imagery; do not extract Google Street View images as game textures.
2. Add offline OSM snapshot, relation geometry, terrain, pitched roofs, street-level architecture and additional PBR material maps.
3. Merge static meshes and stream spatial chunks; benchmark mobile devices.
4. Add spring ambient audio, trees, blossoms and a separate licensed panorama mode where coverage exists.

The initial prototype has not been browser-tested in the development environment.
