# Starfall Park

## Living park (default)

    bash experiments/nq_kraken_xr/starfall/kraken.sh

Walk through the illuminated promenade at sunset. Twelve visitors choose quieter destinations, stop to watch attractions and pause to talk. Look north for a lantern flight during the last 19 seconds of each minute. Sunset and night repeat every three minutes. The renderer uses up to 230 columns by 144 half-block pixels. Use a smaller Terminal font for more detail. COLORTERM=truecolor or 24bit enables the extended palette in compatible terminals.

### Civilization

Press V to open or close the town ledger. Use A/D or Tab to browse all 20 residents, C to talk, W to work for five credits once per shift when funded and B to buy the selected service. Escape leaves the conversation. The player starts with 40 fictional credits. Purchases count toward market volume and improve rapport. There are no real payments.

Every 18 seconds of active play, residents produce inventory, earn wages and choose suppliers using price, stock, workplace and trust. The NQ feedback loop adjusts prices between 2 and 9 credits, production up to six units in stock and treasury fees between one and two credits. A resident gains skill from work. Trade and conversation strengthen ties. Visitors alternate between quiet attractions, job sites and visits to their closest contact's workplace.

On odd shifts a pair can exchange two short messages using Ollama over the town radio. The second speaker receives the first line. Only one background exchange runs at once. Busy shifts may be skipped. Set STARFALL_SOCIAL=0 for scripted town dialogue. Model failures show offline lines. No text response can transfer credits or issue commands. Radio broadcasts are public inside the game.

Each resident keeps lifetime totals, relationship scores, eight recent events, three incoming town remarks and up to three private player notes. In chat, type `/remember I like the Sky Wheel`, `/memory` or `/forget`. Notes are plain text in the local save and included in private conversations with that character. Avoid sensitive information. Only public events and remarks enter automated NPC exchanges.

Run `python3 experiments/nq_kraken_xr/starfall/test_park_city.py` for market, conversation, migration and restart tests.

### Local conversations

Press 1–4 to call SKYDIVE, DOUG, CHAOS or HIVE. C calls the current robot during a repair, the closest guest within three metres, or the selected agent. Tab cycles through all 20 contacts and clears the draft. Type a message, press Enter, then Escape to close the radio. Wait for a reply before sending another. The label identifies the model or scripted offline fallback. No model is required to play.

The launcher tries to start an existing /Applications/Ollama.app on an interactive Mac launch. Set STARFALL_START_OLLAMA=0 to skip starting it. It never installs or pulls models. The radio requests local models from 127.0.0.1:11434, skips cloud-tagged or remote entries and prefers gpt-xunia-brain:latest. Override STARFALL_MODEL with an exact installed model name. Prompts include the last few turns for the selected character and a park summary. Replies are display-only. Each contact keeps eight messages in memory.

### Local progress

P saves immediately. Autosave runs every 15 seconds, on repairs, boarding and normal exit. Resume at your last position or boarding gate. The single local slot at ~/.local/share/starfall-park/world.json stores position, heading, destination, puzzle steps, retries, visited rides and park clock. Existing v1 saves upgrade on write. Resident records, positions and market data share that checkpoint. Private chat transcripts and ride motion are session-only. A second running session or invalid file shows NO SAVE and leaves the slot alone. R twice within three seconds resets the slot.

Run `python3 experiments/nq_kraken_xr/starfall/test_park_life.py` to test local API behavior, characters, corrupted saves and locking.

### First-person controls

    bash experiments/nq_kraken_xr/starfall/kraken.sh

Use Python 3.8+ and a UTF-8 terminal with 256 colors. Try 120 columns by 40 lines. The park is a bounded 3D scene drawn as two pixels per character with perspective projection, depth testing and a moving camera. No graphics drivers, package installs or headset required.

- Walk with WASD, turn with J/L and tilt with I/K. Tap M for the north-up map. Your position or boarding gate is @.
- Cycle seven destinations with Tab or T. N follows a walkable route to the selected destination. N again or manual movement cancels guidance. A gold marker identifies your goal.
- Press F within 3.3 metres to talk or board. F again leaves the conversation or returns you to the gate. The Sky Wheel, Carousel and Comet Express run independently of repair progress.
- Pip, Vega, Sol and Echo each have a Q/E signal puzzle. A wrong pulse resets only that robot. Repair all four to release the Kraken. R twice resets the session. X exits.
- Radio the fixed local agents at any time. 1 asks SKYDIVE for the nearest attraction. 2 asks DOUG to face the goal while walking. 3 requests a CHAOS pulse review. 4 requests the HIVE completion report.
- The NQ feedback loop samples 16 render times, lowers decorative detail above 52 ms and restores it below 22 ms. The level stays between 0 and 2 and has no effect on game rules. Agent navigation and graphics run locally. Player and town radio use local loopback.

For a single frame use `bash experiments/nq_kraken_xr/starfall/kraken.sh world --snapshot`. Test the guided tour with `python3 experiments/nq_kraken_xr/starfall/test_park_world.py`.

## Classic terminal edition

    bash experiments/nq_kraken_xr/starfall/kraken.sh terminal

Python 3 on macOS or Linux, offline. Use a UTF-8 terminal at least 56 columns by 19 lines. Try 120 by 40 for a larger view. This edition draws animated ANSI pixel art directly in your shell. It never starts a browser, build tool or headset connection.

Play the Q/E pattern shown for each robot. Pip starts with Q E E. A and D move between stations and clear unfinished sequences. A mistake resets the current sequence. Repaired robots stay online until reset or exit. Watch the signal flash across the four fixed agents and press 1 through 4 to inspect the last input, routing, check or relay. Finish all four for the fireworks finale. R resets and X exits.

Use `bash experiments/nq_kraken_xr/starfall/kraken.sh terminal --snapshot` for one frame. Redirected output uses plain text. Set NO_COLOR=1 to disable colors. Run `python3 experiments/nq_kraken_xr/starfall/test_terminal_park.py` to check game rules, screen sizes and a full pseudo-terminal session.

## Optional headset edition

Use the KRAKEN Quest APK produced by the GitHub Actions PR build. Extract the artifact, connect an authorized development headset and run from the repository root:

    bash experiments/nq_kraken_xr/native/quest-release.sh install "/path/to/extracted/artifact"

In Horizon's default view hold left grip and tap A. Left grip can also change the selection in other panels. A/X cycle between four fixed viewpoints. Match L/R with the left/right triggers, then move to the next robot. A wrong pulse restarts that robot. Finish all four to light the fireworks. B exits. Progress lasts for this session.

Desktop Godot 4.8 from the repository root:

    godot --path experiments/nq_kraken_xr/native -- --offline --starfall

Q/E send left/right pulses. Tab advances. F6 toggles park mode. The park uses the existing NQ quality feedback loop and a separate simulated relief swarm. No physical device commands or training. Moving attractions are scenery in this stationary VR mode. For walking, ride cameras and companion mode open starfall/web/index.html locally.

## Manual Unreal desktop lighting study
In a fresh Unreal Engine 5 project with Python Editor Script Plugin and Editor Scripting Utilities enabled, use an empty saved level. Enable Lumen GI and reflections on supported desktop hardware. Execute starfall/scene.py through the editor Python script menu. It creates project materials under /Game/StarfallPark/Materials and stages mesh actors, atmospheric lighting and a 21 mm camera in the current level. Save the level after inspecting it. The script refuses a repeat run if that material directory exists. Use a clean test project for retries. This is a static editor scene with procedural materials, not the interactive APK. Requires Unreal validation and final art production.

## Signal deck
From experiments/nq_kraken_xr/starfall on macOS, run `bash kraken.sh agents`. Select a node, play Q/E, and switch stations with Next. In the native park use Y or G to show the signal panel. SKYDIVE senses the input, DOUG routes to the selected station, CHAOS checks the sequence and HIVE shows the result. These are fixed stages of a local simulation. The animation illustrates data flow. No agent training, evolution, external services or live LLM inference. Run `node test-agents.cjs` for the logic test.

## Mac launcher
- `bash kraken.sh quest` downloads the tested Godot debug build from Actions run 52571784565 during its seven-day retention period. Requires GitHub access, macOS Homebrew for missing tools, developer mode and USB authorization. For later builds use the install command above with a new extracted artifact. Each CI build has a fresh signing key. Android may reject updates. The script never uninstalls an existing app.
- `bash kraken.sh unreal` is an experimental separate Unreal build. It opens or installs Epic Games Launcher when UE is absent. Complete Epic sign-in and install UE5 with Android and the Blueprint VR template, Xcode and Metal. Rerun with UE_ROOT set for custom installs. Turnkey installs the SDK and may need license acceptance. Check disk space for the SDK and cooked assets beyond the script's 20 GiB working space check. Each build uses a fresh Starfall directory in your home folder. No automatic cleanup.
- Unreal uses Epic's local VR template, a new map, procedural architecture and atmosphere. The scene is static. The Godot repair game and signal panel are exclusive to the native Godot build. Unreal template layout, cooking, headset interaction, performance and visual fidelity need hardware validation.

### XUNIA Earth • terminal expedition

Launch the living park and press **G**. Your park position stays intact while the town clock and economy continue. Press G again to return. The first job starts over Richmond. Press **N**, wait for arrival over New York, then **F** to land. **C** calls the current dispatcher. The four crew members rotate through deliveries. Each completed job adds rapport, records a town memory and transfers up to eight fictional credits from the treasury. You must change ports between deliveries.

- WASD moves relative to heading. J/L turn. I/K climb or descend between ground, low flight and orbit. F toggles landing and takeoff. Ocean travel uses sailing mode.
- Tab and Y cycle 17 ports forward and back. N toggles guided approach. Manual steering cancels it. The pink arc points toward the destination. The globe stays north up.
- Land anywhere and press B to establish a habitat for ten credits. Up to 64 sites, at least 100 metres apart. H returns to the last habitat and cycles through homes when already there. Each produces a crate every two town shifts, capped at six. U sells available crates to HIVE for two credits each when funded. V opens the same resident ledger as the park.
- P saves, X exits. Existing park saves start on foot. Flight coordinates, deliveries and homes share world.json. Autopilot stops on reload. Return to the park before using the double-R reset, which clears both modes.
- Weather is simulated unless you press O. That sends the game coordinates rounded to two decimals to https://api.open-meteo.com for a single current weather lookup. Open-Meteo (https://open-meteo.com/, CC BY 4.0) supplies weather codes, temperature and daylight. LIVE expires after 15 minutes or 25 km. Network errors leave simulation available. No API key, satellite tiles or paid services required.

Globe geography uses Natural Earth 1:110m physical land, public domain (https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_110m_land.geojson). coast.json stores exterior rings rounded to hundredths of a degree. Small islands and inland waterways may be missing. Streets, water, buildings and terrain are procedural scenery. The park is a separate playable district. The 20 residents share one economy across the map. This is a game, unsuitable for real navigation.

Run tests from the starfall directory with `python3 -m unittest discover`.

### XUNIA Earth Atlas

    bash experiments/nq_kraken_xr/starfall/kraken.sh atlas

This optional Mac/POSIX mode installs Pillow and geonamescache in an isolated user cache on first launch. Use a current Python 3 with available binary wheels. iTerm2 outside tmux receives inline JPEG frames. Apple Terminal uses 256-color half-blocks. Other color terminals receive truecolor blocks. The existing world command still runs with the Python standard library.

The atlas opens above the current Earth position or Richmond and requests the surrounding map once. Set STARFALL_MAPS=0 to skip the initial request. In a color terminal press /, type a city prefix, Tab through matches and press Enter to travel. Press M to request local data there. The public map service is limited to one manual lookup per 30 seconds plus six in-memory districts. This is a personal interactive preview. For multi-user deployment, provide your own data service.

- WASD moves, JL turns, F lands or lifts off. I returns to orbit from flight. G returns to the park. Use C for crew radio or V for the original town economy. E while landed brings 30 portions to a settlement for three credits from the treasury once per local shift. B builds a home, H returns home, U sells crates. P saves and X exits.
- The city directory uses [GeoNames](https://www.geonames.org/) via geonamescache, CC BY 4.0, minimum population 1,000. Search shows up to 30 prefix matches. Each visited settlement has a simulated council balancing food production, workers, migration and approval. Away time catches up in bounded steps on return using game time. The shared save supports 2,048 local economies. Counts are fictional. The park crew can discuss the current simulation through local Ollama. Local populations are aggregates and moving sprites.
- M sends game coordinates to [Overpass](https://overpass-api.de/) for a 650 m radius of highway ways and building footprints. Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. The renderer limits geometry and estimates missing heights. It omits multipolygon relations. Cars and pedestrians follow simulated routes, with no live tracking. The mapped scene switches out beyond 480 m from the query center. Request another area with M.
- In the contiguous US bounding box the loader also requests two sets of nine zoom-16 and zoom-12 [USGS National Map](https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer) orthoimagery tiles. Coverage and availability vary. Outside loaded districts a SIM grid or the original terrain renders. This is a stylized perspective simulation, with no street-view panoramas or global photogrammetry.

For tests run the atlas environment's Python with `-m unittest discover` here. Pillow tests skip on standard-library-only installs.

### Photo flight for Mac

    bash experiments/nq_kraken_xr/starfall/kraken.sh cinema

On a Mac this opens a fresh iTerm2 session when needed and installs iTerm2 through Homebrew if missing. Allow the first launch if macOS prompts. Use a wide window with color enabled, outside tmux. The PHOTO heading indicates projected imagery. Look for USGS or EOX in the source label. Use Z to switch between photo flight and 3D overlays. F lands in 3D. Traffic remains simulated. The two mosaics blend at the edges and the camera projects them onto flat ground. Buildings in the photos have no depth. These are historical images and may differ from current map data.

Outside the US box or on USGS failure, Atlas attempts [EOxCloudless](https://cloudless.eox.at) by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016 & 2017), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Only the original 2016 layer is requested from [EOX Maps](https://maps.eox.at/) at zoom 13 and 10. Atlas projects, resamples and shades it. This coarser layer cannot show individual street details reliably. No imagery requests at or beyond 85 degrees latitude. A lookup sends the simulated district to the map providers. Unavailable imagery leaves the 3D renderer active. Use STARFALL_MAPS=0 to skip startup networking for the map.

### XUNIA Earth browser flight

    bash experiments/nq_kraken_xr/starfall/kraken.sh browser

This starts an ephemeral loopback server, opens the default browser and prints its private local URL. Keep Terminal open. Ctrl+C stops it. Requires Python 3, WebGL and network access for the pinned Three.js r150 script via jsDelivr. The launcher uses the Atlas Python environment. No API key or iTerm2 required.

Start in the fictional Starfall Bay demo. Select **Fly to** for Richmond or search by city prefix. Confirm the displayed provider, image layer count, building and way counts in the browser and Terminal. A zero count means that layer failed or has no coverage. Wait 30 seconds between queries. A failed lookup leaves the previous view in place. Lookups send selected game coordinates to the Atlas providers listed above. Map imagery is archival. Each request loads a neighborhood, without continuous planet streaming.

Drag to look around, scroll for altitude and use WASD to fly. R or Orbit resets the view. Street gives a low free camera without collisions. Follow car cycles through simulated drivers. Click Sunset to change time. The browser mode has its own session and does not edit terminal saves. The frame rate controller adjusts pixel density.

OpenStreetMap geometry uses the Atlas limits and estimated heights. Roof imagery is projected vertically. Facades, rooftop equipment, street widths, cars, signals, lighting and sky are synthetic. The lane simulation uses connected endpoints, following distances and alternating traffic phases. It does not model all turn or one-way rules. This is a flat-ground visualization, not survey-grade photogrammetry or a live traffic feed.
