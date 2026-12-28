# XUNIA / KRAKEN HORIZON

Native Godot 4 project, original offline-capable civilian science and relief robotics game. The player pilots simulated digital twins, never physical devices. Four fictional, independently generated sectors, three vehicle/robot bodies, four inspection stations and base recharge in each sector. 12 playable scenarios. Public science aggregates are separate from fictional scene coordinates.

## Mac / desktop
Install the free Godot 4 editor from https://godotengine.org/download/. Development tested with Godot 4.8; earlier 4.x versions might need adjustments. The terminal launcher recognizes Godot.app, godot and godot4; it does not install anything. From this directory:

    bash launch.sh run

Use WASD to move, left/right arrows to orbit, E to inspect or recharge, Tab to choose destination, N to toggle simulated assisted traversal, 1 to change region, 2 to change twin, C to change view, P to pause. The sidebar provides checkpoint save/load, feed refresh, optional local model review and ontology JSON export. Explore all four stations and return to the home pad for a 1,500-point completed scenario. The minimap tracks only the fictional world. Offline mode works without any feed requests:

    bash launch.sh offline

## Quest 3S native export and terminal deployment
The native project uses OpenXR, ARM64, Godot's compatibility renderer and discrete teleport/snap turns. The GitHub Actions workflow `KRAKEN Quest 3S native APK` builds on Linux, prepares the SDK packages and JDK 17, downloads the official Godot 4.8 binaries/templates release assets, checks their official pinned SHA-512 digests and uses Godot’s built-in Khronos OpenXR loader with a minimal Quest-specific Gradle manifest export plugin, runs the scenario tests and exports a signed debug APK. No paid API or local Android SDK is needed for the Mac installer. GitHub Actions usage is subject to repository quota.

Download the successful run's `kraken-quest3s-apk` artifact from Actions, extract it and run:

    bash launch.sh quest-install /path/to/extracted/artifact

This verifies the APK hash, installs platform-tools via Homebrew on macOS only if absent, checks that one USB-connected device identifies as a Quest, installs the APK with ADB without uninstalling any existing application, and requests app launch. First enable Developer Mode yourself using Meta's official instructions, connect the headset over USB, and approve its USB debugging prompt. No automatic security-setting changes. The APK is for development sideloading, not store distribution. Each CI run uses an ephemeral debug signing key; an existing installation signed by another key may refuse updates. No automatic uninstall or data loss. For repeatable local signing on Linux, provide your own persistent Android debug keystore via KRAKEN_DEBUG_KEYSTORE (standard debug alias/password). Keep the key private.

Linux build with a preinstalled command-line Android SDK and JDK 17 (accept applicable SDK licenses yourself if required):

    bash launch.sh quest-build

The build aborts on missing checksums, dependencies, failed tests, signature errors or missing immersive XR manifest category. A successful build does not constitute headset testing or performance certification. See https://docs.godotengine.org/en/4.8/tutorials/xr/deploying_to_android.html.

XR mapped controls: left thumbstick vertical chooses a destination and teleports; right thumbstick horizontal snap-turns; right trigger inspects/recharges; left trigger teleports; right A changes twin, left X changes region; B/Y returns home; left grip pauses, right grip chooses destination. The OpenXR action map and code have been inspected and loaded by Godot; controller actions have not been exercised on physical hardware. Use a safe seated/stationary play area; do not use while driving.

The existing private WebXR companion remains available for browser access at https://xunia-kraken-cosmos-xr.almightysonoxo.chatgpt.site (separate client, no synchronized progress).

## Telemetry and NQ
- NASA EONET: current returned count of open natural events (up to 100 records). NOAA SWPC: latest returned Kp value and source timestamp. HTTPS, two fixed allowlisted public endpoints, bounded response size, no redirects, timeout, periodic refresh, unavailable/stale labels; no invented live data. Feeds do not determine simulated asset movement. Network access in this environment could not be verified.
- NQ evaluates four speed/energy candidates. RSI is a bounded scenario evaluation and adaptive graphics detail loop, not self-modifying AI or quantum computing. No autonomous changes to deployed code.
- Optional desktop-only Ollama advisory requests two installed local models: qwen2.5:1.5b and gpt-xunia-brain:latest, when manually requested. Advisory text is read-only, never interpreted as game actions, tools, code or commands; unavailable if the models/server are absent. No remote LLM usage, cloud keys or automatic model downloads. Actual model inference was not verified here.
- Ontology includes simulated entities, region, evaluation relationship, source records and bounded audit trace. Local JSON checkpoint and export remain on the device. No identity/location collection, surveillance, weapons, targeting or physical control.

## Test
    bash launch.sh test

Verifies 12 region/twin instantiations, 48 successful station interactions and duplicate rejection, scenario scoring, ontology node integrity, source fixture normalization, and adaptive detail. Parent experiment also has browser and Python bridge tests. Native graphics are procedural and low-poly with instanced decorative geometry; no claimed game-studio-level realism, real GIS streaming, headset frame rate, or verified app-store deployment.

## SKYDIVE + XUNIA Civilization (1.1)

The native application now includes a local searchable registry of 86 public data portals,
with six fixed, unauthenticated aggregate adapters (NASA EONET, NOAA Kp, USGS weekly M4.5+
count, NASA confirmed exoplanet count, 2023 World Bank population, Crossref metadata count).
The registry is not a universal index or a bulk dataset mirror. Catalog-only entries are
not fetched; availability, license and account requirements can vary. No payment-required
endpoint is enabled. Requests use fixed HTTPS endpoints, time and size caps, no redirects,
per-source cooldown and bounded retry backoff. Only normalized aggregates are retained.
Offline/self-test mode sends no feed requests. Historical population is explicitly labeled.
Live upstream connectivity and headset performance require separate verification.

The four original synthetic regions now have a fictional city with up to twelve buildings.
The 180-day local simulation models water, energy, food, housing, education, population,
wellbeing and reserve. Six policy alternatives are scored deterministically, and only explicit
player actions apply one day. No real-world decisions, military systems or hardware are controlled.
No cloud compute or LLM calls are needed for the simulation.

Desktop: use J to cycle policy, K to advance one day, L to select the suggested policy.
Use the SKYDIVE directory button to search provider names/topics/domains, and Next feed page
to see all six adapter states. Quest: click the left thumbstick to show the civilian
civilization overlay, then left/right grip to choose policy/advance a simulated day.
Click left thumbstick again to browse the catalog; right thumbstick returns to feed pages.
The headset control mapping has not been physically tested.

### Portable ontology handoff

Desktop Export ontology JSON writes `user://horizon-ontology.json` including the existing
scenario snapshot, source snapshots, public directory, civilization graph, and unified
`ontology` graph. Object IDs are stable within the fictional model. The graph names
Civilization, Settlement, CivilService, SimulationDecision, ReferenceCatalog, DataSource
and PublicAggregateObservation types. Edges are explicit and validated; observations
are linked to their source, not used as simulated decision inputs. Access status and
retrieval time are retained. Any future Foundry import must map objects/links and
validate its own types, permissions and provenance in an authorized workspace.
This is a portable reference schema inspired by
https://www.palantir.com/docs/foundry/ontology/overview; it is not a live Maven,
Foundry or AIP tenant integration and has no production connector, credentials, or
external write actions. The simulator does not need a tenant.

Validation: `bash launch.sh test` exercises all original scenarios and station inspections,
six parser schemas, catalog uniqueness, offline blocking, 180 deterministic simulated days,
resource bounds, and graph referential integrity. GitHub Actions builds and verifies
the signed ARM64 debug APK separately (subject to repository Actions quota). No paid
cloud account is provisioned.

## Super Reality (1.2)
Explore the four fictional regions with all three digital twins. Every first station
inspection contributes a unique research discovery to the persistent world ledger
(48 total). Discoveries unlock rank milestones every 12 records and commission
four visual civic districts per region (water, solar, biosphere, academy), plus its
illuminated research gate. The simulation's explicit daily policy choices alter
settlements and the local light cycle. No simulated action controls physical assets.
The public source directory remains reference-only.

Local progress is automatically saved after successful interactions and daily
advances, and resumed on start. New checkpoints use a separate filename, keeping
the old scenario checkpoint available for initial migration. The civil state is
reconstructed by replaying up to 180 policy choices, and the exploration ledger
rejects malformed and duplicate records. Invalid new journals are rejected without
replacing current world progress. The unified ontology adds world, research region,
exploration scenario and discovery types. This is an original finite simulation,
not a full Earth model, a continuously live metaverse, or a commercial game clone.
Headless validation exercises the 48-discovery ledger, its round-trip and malformed
input rejection, replay of all 180 days, and graph integrity. Native headset testing
is still required.

## XUNIA IoT fabric (1.3)
Four fictional gateways connect sixteen digital-twin sensors to the water,
energy, food and education services across the four regions. Their 0–100 service
indices are derived from the current simulated day, not real electronic readings.
The 3D settlements have colored beacons, visible readings and nominal/watch/low
status; the desktop sidebar and Quest's left-stick click cycle expose the IoT
page (CIV → IoT → catalog). Policy evaluation remains explicit and simulated.

### Optional user-owned local telemetry (desktop only)
Press I to open the IoT panel. Enable file polling and copy the full path shown
there. The app reads only that named local snapshot every five seconds. It does
not scan a network, discover devices, publish to a broker, modify smart-home
settings, or control equipment. The desktop import works even in offline mode. Self-test/Android modes do not
enable the import. No cloud fees, tokens, credentials, exact locations or person data
are needed. Devices must already have a user-authorized data export.

From this directory, test the file handoff with the standard-library publisher:

    python3 iot_publish.py --self-test
    python3 iot_publish.py --demo --output '/exact/path/from/IoT/dialog/iot-observations.json'

DEMO values are always visibly labeled; the demo refuses to overwrite an existing
non-demo snapshot. For actual measurements, convert your own gateway export to
this JSON schema and pipe it to the publisher:

    python3 iot_publish.py --output '/exact/path/from/IoT/dialog/iot-observations.json' < readings.json

Expected fields:
    {"schema":"xunia.iot.readings.v1","mode":"LOCAL_UNVERIFIED","readings":[{"alias":"room_sensor","metric":"temperature_c","value":21.5,"sampled_at":0}]}

Replace the example timestamp with the actual Unix epoch seconds at measurement
time. Allowed numeric measurements: temperature_c (-80–100), humidity_pct
(0–100), power_w (0–10000). Use short non-identifying aliases, at most 24 records
per snapshot and only one reading per alias/metric. Invalid, duplicated, oversized,
out-of-range and future-dated readings are rejected. Samples older than 120 seconds
are labeled stale. Missing or invalid files clear displayed readings; disabling
import clears them immediately. The optional publisher atomically replaces the
snapshot. No hardware authentication or calibration is claimed. Imported
readings are neither persisted in game checkpoints nor fed into the CIV or NQ
decisions; they appear as detached, clearly marked local observations only in
the explicit ontology export while import is enabled.

The ontology adds the simulated fabric, gateway, sensor and service relationships;
the new local import and observation types do not link to simulated decisions.
Tests cover all 16 virtual readings, local import boundaries, file freshness,
missing and malformed files, mode separation and VR page routing. The sensor
hand-off is not a direct MQTT, Matter, Zigbee or real device connection.

## NQ resilience lab and IoT historian (1.4)
The 16 simulated IoT service indices now have a deterministic daily history
reconstructed from the existing civilian policy journal, including day zero.
Up to 181 daily samples per sensor (2,896 total) are available over the original
180-day game horizon. No new save format, external service, or telemetry recorder
is required. The lab verifies replay consistency and rejects divergent state.
The chart displays the last 31 historical points on a fixed 0–100 index scale.

Open the desktop resilience lab with H or its sidebar button. Select a region,
service, preview horizon (1/7/14/30 days), and a single policy. Green indicates
historical game values; amber indicates the hypothetical trajectory. The
comparison table evaluates all six policies by repeating each candidate for the
selected horizon, with a score of 70% mean service index and 30% worst service
index across the 16 virtual sensors. Ties resolve in the original policy order.
The forecast clips to the remaining simulated days and is disabled at day 180.
Trend flags are rules for the game (low below 35, declining by 10 or more
index points versus up to seven days ago, watch below 60). They are not
real-world risk assessments, hardware measurements, or trained predictions.

Quest's left stick click now cycles CIV → IoT → LAB → public catalog; while
in LAB, left grip cycles the metric and right grip cycles the horizon. The
head-relative display includes recent history, change, current status and
the highest-scoring candidate. No preview applies a policy, changes the
civilization, writes a checkpoint, or controls hardware.

The unified ontology schema v3 includes SimulationResilienceLab,
SimulatedSensorHistory, and six SimulatedPolicyPreview nodes for a
standard seven-day preview, separate from verified gameplay decisions.
All local user-owned telemetry remains outside the history/forecast logic.
Tests cover replay through the full 180-day horizon, bounded forecasting,
cache isolation, score bounds, unchanged game state, chart data, and
comparison to independent civilization replays. Headset controls and
visual performance require a physical test.

## KRAKEN Adventure (1.5) — exploration RPG
The original game now has a persistent adventure economy shared across four fictional
sectors and three playable robotic bodies. Explore freely, gather 16 in-world caches,
deliver eight guild contracts (two per sector), earn XP and credits, craft two gear
upgrades and commission visible community relief depots. Research discoveries and
quest XP contribute to the adventurer level. Crafted gear cuts movement energy use
by 25% and increases travel speed by 20%. Completing the science scenario no longer
ends movement. Resource caches cannot be collected twice, and each contract spends
its required materials. Progress is shared across region and body changes.

Desktop: WASD moves, left/right arrows steer, E interacts with the nearby object,
Tab cycles 11 destinations, G selects the next quest destination, B selects the
workshop, N toggles assisted travel, C cycles four cameras including first-person,
F1 toggles the desktop HUD, 1 changes region and 2 changes body. Return to base to
recharge. J/K/L continue the civilization simulation; I/H open the IoT/lab views.
In Quest mode, click the left stick to cycle CIV → IoT → LAB → RPG → catalog.
While the RPG panel is open, left/right grip select and teleport to the next quest
objective/workshop; use the right trigger to interact. The ordinary station-selection
teleport controls also support the new destinations. Headset controls are untested.

The game saves to user://super-reality-adventure-progress.json. Earlier Super Reality
checkpoints can be imported without replacing their original files. A deterministic
bounded journal validates resource balances, quest order and crafted gear before
restoring. Ontology v4 adds player progression, caches, guild quests and gear nodes.
The headless suite exercises all regions, duplicate rejection, both upgrades,
first-person camera, exploration after science completion and journal migration.
This is an original finite single-player prototype with procedural low-poly visuals,
not an AAA open-world recreation, multiplayer MMO, or combat game. Online public
science feeds remain optional and disconnected from the fictional simulation.

## Glass Onion / historical reference training (1.6)
This optional offline training lab indexes the 23 release names and publication
dates from the user-supplied 2017 Vault 7 project index. These labels are metadata
only, not independently verified claims or operational documentation. The original
pasted text is not committed. Its SHA-256 is recorded in the lab's ontology for
provenance.

Desktop: press T or choose Glass Onion / Defense training from the sidebar.
Review a fictional incident, select one of three defensive decisions, and read
the feedback. Previous/Next navigates all 23 cases across eight general control
topics (integrity, platform integrity, privacy, evidence, software provenance,
identity, network assurance and removable-media hygiene). Each completed case
awards 100 separate training points, at most 2,300. Incorrect or repeated
responses never increase the score. Progress persists in the existing checkpoint;
old saves default to no completed training cases.

Quest: left stick click cycles CIV → IoT → LAB → RPG → DEF → catalog. In DEF,
left grip advances the case, right grip cycles the selected response, and right
trigger submits the selected response. Headset interaction is not physically
verified. The desktop dialog provides equivalent choices.

Ontology v5 adds 32 nodes (one lab, eight control topics, 23 reference cases)
with valid links. This module does not contact servers, examine or control actual
devices, collect credentials, run commands, fetch original leaked documents,
or distribute malware, surveillance tools or exploit procedures. The scenarios
are synthetic civic cybersecurity awareness drills, not a security certification
or a claim of actual system protection. Scores are separate from civilization,
vehicle control, RPG economy, public feeds and local IoT readings.

The regression suite verifies every case, incorrect and repeated answers,
checkpoint validation and backward compatibility, graph integrity, and unchanged
non-training game state. No new dependencies or paid service.

## KRAKEN 1.7 — immersive field VR and NQ relief fleet

The original native OpenXR game adds first-person field exploration as well as
the existing station view. Y (left controller) switches between these views.
In field view, aim the left controller at a clear virtual landing point: a
visible green beam and ring indicate an eligible location. Left trigger
teleports up to 12 virtual metres, respecting a 48-metre radial gameplay area,
movement energy and approximate clearance from static world props. Right
stick makes 30-degree turns centred on the tracked head, preserving head height.
B returns to base; X changes region; A changes body. Right trigger interacts
with nearby game objects outside the SWARM and DEF panels. Station view
retains the guided travel controls. In field view the player's external robot
mesh is hidden, while the other world objects remain visible. These are
virtual travel constraints, not physical-world obstacle detection.

The NQ SWARM is a playable civilian relief fleet with three fictional service
agents (Aster, Nova, Mica). Across four regions, coordinate twelve water sample,
habitat-part and medical-supply deliveries. At the operations hub, choose
Conserve, Balanced or Swift: a bounded RSI-style optimizer compares six unique
agent assignments at three speed settings (18 candidates) and minimizes an
energy/duration score subject to an energy cap. Agents visibly fly out, deliver
and return; verify only after all three have returned. Each verified region
awards 300 separate swarm points (1,200 maximum). Cancelling, changing regions
or bodies, or loading a checkpoint discards an in-flight run without credit.
Verified trips persist and cannot be credited twice. This is deterministic
optimization, not autonomous code rewriting or model training; it has no
connection to real vehicles, drones, or IoT actuators.

Desktop: U changes the fleet plan, M dispatches or verifies at the hub, Z
cancels; the sidebar provides the same actions. Quest: left stick click cycles
CIV → IoT → LAB → RPG → DEF → SWARM → catalog. On SWARM, left grip changes
plan, right grip cancels, right trigger dispatches or verifies. B returns to the
hub. Exit SWARM to interact normally. The ontology v6 adds the relief fleet,
three fictional agents and twelve delivery objects with explicit simulation
provenance. No new dependencies or paid services. Existing science feeds
and read-only local telemetry remain separate from the simulated world.

The headless suite covers eligible and rejected virtual landings, head-centred
turns, all 18 candidate combinations per region/profile, energy caps,
cancellation, completion, duplicate rejection, checkpoint migration and
ontology link integrity. Physical Quest motion, comfort, graphics performance
and Android runtime compatibility require testing on a headset. The game is
a finite procedural single-player prototype, not an AAA clone.

### 1.8: DAISY civic simulation and virtual locomotion
- Desktop travel uses bounded acceleration/braking, horizontal prop collision and sliding with per-twin clearance; assisted travel stops if obstructed. VR retains comfort teleport and snap turns, not simulated physical device control.
- Four procedural terrain material variants, linear mip filtering, road edge detail, civic service androids, adaptive detail, and deterministic day lighting. These original assets target standalone mobile rendering; no proprietary game assets.
- Eight policies (including maintenance and conservation-based resource sharing), derived employment, output, service and surplus indices. All values are simulated; old policy IDs and replay journals remain valid.
- DAISY is a small local declarative evaluator: `COMPARE\nVERIFY\nREPORT`. It checks eight candidates and re-evaluates the winner once, never mutates the world until explicit player input. Unknown instructions are rejected. It is not a general-purpose language, autonomous learner or self-modifying agent.
- `bash launch.sh test` exercises physics, policy replay and prior regressions. Physical Quest performance, comfort and package installation require on-device verification.
- Developer access uses normal platform authentication. For a ZUKEY/FIDO key, connect it to the actual Mac and use `ykman list` (if supported) to detect it; register the key through the authorized account's security settings. Never reset a hardware key to troubleshoot detection. No credentials, PINs, secret keys, security bypass or hidden access is included.
