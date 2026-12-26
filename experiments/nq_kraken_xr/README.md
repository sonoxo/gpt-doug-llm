# KRAKEN XR // Global Operations (CL1)
Original civilian research/relief simulation for desktop and Meta Quest 3S. No paid API key. No physical hardware control or private tracking.

## Launch
From your existing Mac repo:
```sh
cd ~/gpt-doug-nq && git pull --ff-only && python3 experiments/nq_kraken_xr/launch.py
```
Loopback server automatically tries other ports if 8766 is busy. Ctrl+C stops only this instance.

For headset, use `python3 experiments/nq_kraken_xr/launch.py --quest --no-browser` to print the private HTTPS URL, open it in Meta Quest Browser and select Enter immersive VR. The terminal command does not remotely operate or install anything on a headset. The published copy reads public feeds directly and may need source CORS/network access; local bridge reads through server, caches responses and restricts upstream URLs. No live feeds or device tests are asserted without verification.

Optional operator-controlled LAN HTTPS: `--host 0.0.0.0 --public-host YOUR_DNS_NAME --cert /path/fullchain.pem --key /path/key.pem`. Supply a valid trusted certificate matching that name and use only a trusted network; do not accept invalid certificates, expose the local bridge publicly, or disable device security. Local HTTP works on Mac only; remote immersive WebXR requires trusted HTTPS. This application provides no authentication for the optional LAN bridge; use hosted private Site for access control.

## Interactions
- Globe: choose seven schematic regions or natural-event observation markers, switch to 19 curated celestial illustrations (not to scale). NASA EONET/NOAA Kp refresh with explicit unavailable and stale states. Desktop companion world has additional public science feeds.
- VR: local-floor reference space, head tracking, controller ray and trigger, stereoscopic rendering; choose CL1 TRAINING GROUND strip above globe controls. In lab select TWIN, TERRAIN, RUN/PAUSE, REPLAY (again to advance), GLOBE. Stay seated or stationary; no artificial locomotion. 
- Desktop: select CL1 training ground and use buttons to switch twin/terrain, run, pause and scrub replay. Three made-up terrain environments and rover, service mech, android are generated geometry rather than GIS/photogrammetry. No real actuator.
- NQ evaluates four bounded speed/energy candidates; RSI validates invariants, dynamically adjusts simulated terrain detail based on frame interval, and records a bounded audit. This is deterministic simulated evaluation, not live model training, quantum computation, or self-modifying AI.
- ZYRA graph adds simulated assets and scenario relations; export JSON includes source records plus replay current sample and audit. External rover telemetry uses a same-browser same-origin BroadcastChannel, not cross-device telemetry.
- Render FPS is measured from animation frame cadence (not certified on Quest). Adaptive terrain mesh detail is not actual streaming photorealistic terrain or a guaranteed 72–90 FPS.

## Verification
```sh
cd experiments/nq_kraken_xr && python3 test-launch.py && node test-global.cjs
```
Python tests use local fixture proxy, check port collision, static file allowlist, origin and host restrictions, refuse LAN without TLS. Node tests cover data normalization, provenance, ontology, simulated mission/evaluation, replay, adaptive detail and mocked stereo session/select/render/exit. Public APIs and physical Quest need separate verification.

## Native KRAKEN HORIZON
A separate native Godot project is now included under `native/`; it supplies a desktop exploration game, OpenXR input and an ARM64 export starter preset. Run `bash native/launch.sh run` (Godot installed) or `bash native/launch.sh test`. See [native/README.md](native/README.md) for headset prerequisites and limitations. Signed debug Quest APKs are built by GitHub Actions; physical headset testing remains pending.

## Internet Studio (cross-platform website workshop)

Launch the browser-based original-site generator with the existing local bridge:

    python3 experiments/nq_kraken_xr/launch.py --studio

Or open `dist/studio.html` directly with `studio.js` alongside it. Internet Studio
is a lightweight web client, not a replacement for the native Quest XR game.
It offers five original functional archetypes: searchable archive, product catalog,
media library, community bulletin, and simulated civilian dashboard. Edit the title,
introduction, theme and up to 30 entries; then Build & evaluate, inspect a responsive
preview and download a standalone HTML page or reusable JSON recipe.
The exported page has local search, category filtering and session-only saved entries.
No accounts, payments, third-party sites, private scraping, external assets or live
telemetry are added by the generator. Content is escaped rather than executed.
It does not reproduce proprietary page designs, branding or complete internet services.

The NQ-RSI evaluator ranks four grid configurations against six viewport profiles
(320, 390, 768, 1024, 1440, 1920 CSS pixels), computes text contrast and reports
HTML bytes. These are deterministic layout estimates, not measured native device
performance or automatic LLM training. Responsive exported pages target modern
desktop, iOS, Android, tablet and Quest browsers. Only the native HORIZON app
provides immersive OpenXR. Safari, physical phones and physical Quest have not
been tested; the existing private hosted site is not updated by a Git commit.

Node CLI (no npm dependencies; never overwrites an existing output):

    node experiments/nq_kraken_xr/studio-cli.cjs list
    node experiments/nq_kraken_xr/studio-cli.cjs build archive my-original-site.html
    node experiments/nq_kraken_xr/studio-cli.cjs recipe my-recipe.json my-new-site.html

Local tests: `node test-studio.cjs`, `python3 test-launch.py`, `node test-global.cjs`
from this experiment directory. Optional actual browser layout and interaction suite:
`CHROMIUM_BIN=/path/to/chromium node test-studio-browser.cjs` with Playwright
already installed (or omit CHROMIUM_BIN when its bundled browser is installed).
The browser suite checks 30 template/viewport combinations, editor overflow,
search, saved entries, recipe import/export and external request absence.

## Horizon environment explorer

Open the Environment explorer from the global operations header, or visit
`dist/environment.html`. The browser visualization provides four original
fictional research environments based on the native region labels and station
coordinates: Pacific coast, desert basin, alpine observatory and orbital habitat.
Move with WASD or the on-screen controls, drag to look, switch ground/overlook
camera and day/dusk/night illumination, and approach each beacon to inspect.
The local visualization has finite movement bounds, four inspections per region,
a schematic minimap and adaptive render resolution. Progress is session-local
and not synchronized with native Godot. It is procedural WebGL, not the native
APK, full WebXR, actual GPS terrain, photorealistic game assets or real telemetry.
No remote inference, third-party assets, credentials, or paid APIs.

Validation: `node test-environment.cjs` and `python3 test-launch.py`.
