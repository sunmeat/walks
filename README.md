# Walks — Одесса
Browser-based first-person spring walk. Real OSM geometry when available; a separately labelled fictional demonstration district is immediately playable otherwise.

## Run / Android
Deploy the repository as a static website (Vercel or GitHub Pages). No API key or build step needed. Chrome on Android: open the HTTPS website, choose Install on Android or Chrome menu → Add to Home screen / Install app. Manifest and service worker are included. Offline use needs a successful online first visit to cache the Three.js modules. Storage eviction and browser install support vary.

## Map
The app checks the previous validated local cache, then data/odesa.json, then two public Overpass endpoints. Only data containing buildings and a named Kitobiina road is accepted. The demo is never labelled real. To bundle real data, run GitHub Actions → Refresh Odesa map snapshot → Run workflow, or run python scripts/fetch-map.py and commit the output. The workflow also runs when its definition is pushed, subject to GitHub event/permission rules. No actual OSM snapshot is included until the download succeeds. Public endpoint access and data coverage are not guaranteed. No tracking or private address is used.

## Features
WASD / arrows, mouse pointer lock, touch direction pad and drag, menu, map, sun/cloud, Eco/HD, optional synthesized step sound, distance. Roofs, fences, windows, trees and streetlights are reconstructed; unmapped architecture, textures, vegetation and heights are not exact. Meshes are grouped by material to reduce draw calls. Real photo facades and terrain remain future work.

OSM data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL; optional materials [Poly Haven](https://polyhaven.com/license), CC0. No Google Street View imagery is extracted.

## Version 0.3
Default walking speed 3 m/s, adjustable 1.8 / 3 / 5 / 8 m/s, Shift sprint, persistent selection. The verified OSM snapshot is now bundled and preferred over a fictional demo. Height and level tags take precedence; missing values are estimated by building type. Added roof, facade, door, balcony, paving, curb and tree details, procedural textures and optional Poly Haven maps. No exact facade survey.

## Version 0.4
Minecraft-inspired 64 m spatial chunks, nearest-first progressive geometry construction, local collision grids, chunk visibility and distant mesh disposal. Eco/Balance/HD control render radius and resolution; Eco automatically lowers pixel ratio on slow frames. Mobile uses lightweight Lambert shading, low-poly foliage, local procedural textures and no live PBR downloads. FPS is displayed. Actual device performance still needs measurement.

## Version 0.5
Spawn prioritizes OSM way 31515691 (1-й Китобійний провулок). Road spatial index prevents tree trunks and low vegetation from being generated on mapped roads and paths. Added procedural neighborhood infill (up to 250 houses near spawn, subject to clearance checks; marked on minimap and counted separately), Wisteria Lane-inspired white picket and metal fences, trimmed hedges and flowers, with openings for entrances. These are aesthetic reconstructions, not verified property boundaries. Five movement speeds 2.2/4.5/8/14/22 m/s. Retains chunk streaming and lightweight graphics.

## Version 0.6 — Facades
Eight deterministic facade profiles based on OSM building material and height when tagged, five roof materials, shared 256 px window/door/AC textures, painted glass reflections and curtains, entry steps, awnings, premium porch columns, balcony rails, downpipes and weathered walls. Close-range detail instances are separated from basic chunk geometry and hidden at a distance. No external texture requests or per-building texture allocations. Textures and architecture are artistic reconstructions; not photos of real properties. Browser/device testing remains outstanding.

## Version 0.7 — Garden fences
Six styles: white picket, decorative iron, sage picket, hedge, wood privacy and limestone wall. Mapped barrier material/height is used where available. Reconstructed frontages have stone or capped posts, walkable entrance gaps, inward-open decorative gates, driveway openings, garden paths, flowering shrubs and occasional wisteria arches. The slats and ironwork use shared alpha-tested texture panels instead of hundreds of solid pickets; nearby details and shrubs use existing chunk batches. Added structures are illustrative, not surveyed. No external asset requests. Device and visual testing remain outstanding.

## Version 0.8 — Gardens
Deterministic garden layouts adjacent to reconstructed residential frontages: lawns, bordered multicolour flower beds, paved seating terraces, benches, patio tables and chairs, open pergolas with flowering vines. Placement checks against indexed roads, buildings, fences and other reserved garden zones; entrance centre paths remain open. Furniture and pergola posts have local collision records. Existing chunk streaming and detail instancing are retained; no new external asset requests. Garden layouts are artistic reconstructions, not actual property surveys. Device/browser testing remains outstanding.

## Version 0.9 — Living spring
Procedural chestnut, apricot/cherry, lilac and deciduous tree silhouettes with branching trunks and clustered blooms; OSM species/genus used when recognized. Lightweight instanced 3D grass and yellow dandelion-like flowers at verges and lawns, with road/building/fence/garden checks. Shared vertex-shader wind animates crowns and grass, nearby chunks contain grass LOD, and a fixed small camera-local petal pool pauses at low FPS. No new asset downloads. Vegetation is an artistic reconstruction; browser shader and physical Android testing remain outstanding.

## Version 0.10 — Private-sector streets
Surface and sidewalk tags now influence asphalt, dirt, gravel, paving and shoulders; sidewalks are not invented on minor streets with missing or negative tags. Lane markings only appear on explicitly marked wider roads. Reconstructed manhole covers, asphalt repairs, utility poles, occasional lamps and sagging overhead wires, plus Ukrainian street names from OSM on signs. Pole locations and other street furniture are approximations, not real utility surveys; no traffic signals added. All assets generated locally and streamed in chunks. JavaScript syntax checked; device and shader testing outstanding.

## Version 0.11 — Luxury parked cars
Original unbranded executive SUV, sport SUV, sedan and coupe silhouettes with shared low-poly body/cabin/roof geometries, tinted glazing, wheels, lights and trim. Nine paint colors, instanced mesh colors, chunk streaming and distance-hidden small details. No minibuses, vans, trucks or moving vehicles. Parking is procedural: prefer clear driveways and recessed areas, then eligible residential street edges with at least 3.25 m remaining carriageway; check buildings, fences, other streets, gardens, entrances and collisions. Locations and vehicle styles are illustrative, not actual vehicles or property surveys. Syntax checked, visual/Android testing outstanding.

## Version 0.12 — Time & weather
Independent time and weather buttons: day, sunset, night, sunrise, morning and auto (12 real minutes per virtual day); clear, overcast, rain, downpour and fog. Smooth lighting and fog transitions, procedural moving clouds, sun, moon and stars, warm selected windows and lamp glow pools at night, darker wet asphalt and bounded camera-local rain particles. Preferences persist locally; spring vegetation stays unchanged. Weather is simulated rather than live. Shared materials and one sky mesh minimize extra objects; rain density is reduced at low FPS. JavaScript syntax checked; actual WebGL shader and Android testing remain outstanding.

## Version 0.13 — Spatial soundscape
Opt-in Web Audio sound: synthesized bird calls and occasional dog barks at procedural garden/tree positions, nighttime crickets, continuous wind, rustling foliage and weather-responsive rainfall. HRTF spatial positioning follows the camera and listener direction; footsteps adapt to mapped road surfaces and wet weather. Shared generated buffers, capped simultaneous voices, 10 Hz listener updates, quiet menu and background-tab suspension. No microphone, third-party audio downloads or autoplay. These are synthesized sounds, not field recordings; browser/device listening tests remain outstanding. JavaScript syntax checked.

## Version 0.14 — Explore Fontan
Destination menu jumps to mapped streets; expanded 46.398–46.432 N / 30.727–30.775 E snapshot is fetched in four tiles and validated before publishing, keeping the original offline map as fallback. Expanded map adds mapped beaches, paths, a procedural animated Black Sea surface based on sampled OSM coastline, water collision and minimap coastline. Coastal representation is approximate and terrain remains flat; access is virtual, not real-world guidance. Expanded snapshot availability depends on successful GitHub Actions download and deployment. No traffic signals or vans. JavaScript syntax checked; browser and Android tests outstanding.

## Version 0.15 — Performance pass
Spatial chunk lookup rather than scanning the entire world, forward-prioritized streaming, shorter resident chunk lifetime, incremental per-material geometry and instance finalization, distance-based facade/window/grass levels and simplified distant tree crowns. Adaptive resolution and detail radius across all quality modes, recovery when FPS improves, indexed minimap queries, render scale and resident chunk counters. Fontan download now uses nine smaller tiles, bounded mirror retries and checkpoint caching on failed workflow runs. No measured Android FPS yet; shader/browser/device tests remain outstanding.

## Version 0.16 — Terrain
Local elevation mesh, bilinear DEM sampling, procedural hills fallback labeled in HUD, elevation-following roads, surfaces, vegetation, camera, sound and lighting, rigid house platforms with foundations and rigid parked cars. Coast slopes approach sea level when the expanded coastline is available. Separate GitHub Actions workflow fetches AWS/Mapzen Terrarium elevation tiles and publishes a compact 24 m sampling grid; resolution is not survey accuracy. Demo remains flat; real-world terrain source status is displayed. No actual terrain download or physical-device visual testing confirmed at initial commit. JavaScript syntax checked.

## Version 0.17 — Memory Corner
Collision-checked fictional spring lane connected near the original first Kitobiinyi lane spawn, a handcrafted two-storey landmark house with balcony, columns, paved approach and flowering paulownia with clustered lilac blossoms. Narrow reconstructed walkways with paving and curbs where clear of mapped buildings, fences and intersecting roads; protect walking strips from grass, utility poles and parked vehicles. More varied modest private house proportions, mostly one or two storeys when levels are unknown. The special lane and reconstructed sidewalks/facades are illustrative rather than actual surveyed geography. If no clear site is found on a changed map, the original spawn remains. JavaScript syntax checked; actual browser/device visual tests remain outstanding.
