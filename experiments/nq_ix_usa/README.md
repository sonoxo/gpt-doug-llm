# XUNIA IX / KRAKEN open world

An original unarmed rover digital twin integrated with COSMOS, CL1 Android, Matrix City and the SKYDIVE public-data dock. All driving, autonomy, missions and telemetry are simulated. No physical vehicle interfaces, real-road navigation, surveillance or weapons.

## Launch

From the repository root:

```sh
python3 experiments/nq_ix_usa/serve.py
```

Python 3.9+ standard library; localhost port 8766 (use `--port 8767` if occupied). No API keys or paid services. Enter **Matrix City**, then **Release KRAKEN · open world**. Six linked, fictional USA-inspired regions (WA, CO, VA, CA, TX, FL) span a compressed 1.44 × 0.96 km world; geography and roads are illustrative, not a real-world map.

- **WASD** drive, **Shift** accelerate, **C/V** cycle cameras, **U** toggle simulated autonomy, **X** emergency stop, **P** pause. Use the HUD to select a destination, scenario time or simulated weather. Manual steering overrides autonomy.
- Chase, cockpit and aerial views; original procedural terrain, roads, landmarks, daylight, rain and vehicle geometry. Return to Matrix City using the world toggle.
- Six autonomous relief-delivery missions with candidate comparison, collision validation, bounded replan and fail-closed behavior. NQ is classical simulation and structured telemetry, not quantum hardware or an LLM swarm. RSI is bounded route reevaluation, not model self-modification.
- Live-in-simulation speed, charge, odometer, cargo, route and event telemetry; export JSON.
- Regional NWS alerts (Matrix City IX panel), NOAA Kp, NASA EONET, NASA images, Exoplanet Archive and third-party ISS data (SKYDIVE dock) are independent, read-only public feeds; they never control the vehicle. Weather in the driving world is simulated. Internet required for public feeds; no fabricated fallback data.
- The local loopback server accepts only six fixed read-only routes and allowlisted states for weather. Do not expose publicly.

## Test

```sh
node experiments/nq_ix_usa/test.cjs
```

Mocked WebGL/DOM and fixture tests cover city/android/rover missions, six connected world routes, emergency stop, camera changes, collisions, fail-closed planning, astronomy and public-feed parsing. Software-rendered frames were checked; actual GPU/browser performance and current external endpoint availability were not verified.

NWS API documentation: https://www.weather.gov/documentation/services-web-api

## Global operations / VR ontology

Launch the same server and open **Global Ops / VR** in the header (opens a second tab), or visit http://127.0.0.1:8766/global.html directly. A rotatable schematic Earth shows seven civilian research/training region anchors. NASA EONET natural-event points and NOAA planetary Kp are read-only public observations. The inspector links conceptual GPT-DOUG, NQ, RSI, ZYRA, GLASS ONION, CL1, SKYDIVE, NXYZ and KRAKEN modules to simulated regions, observations and the IX vehicle twin. Select any node and export the full typed graph plus source timestamps and feed status as JSON.

Keep the KRAKEN World tab open and enter the open-world mode to receive simulated IX samples (approximately twice per simulation second) over a same-origin BroadcastChannel. The channel cannot issue driving commands. Pausing or closing the source leaves the last sample visibly stale. Sources remain separately labeled; no invented public feed fallback.

**Meta Quest 3S / WebXR:** On a secure HTTPS static host, serve `global.html`, `global.js` and `ontology.js` together. Include `index.html` if you also want the original simulator on that same origin. Open the page in a WebXR-compatible browser, select Enter immersive VR, and use controller rays/triggers to select visible regions or the in-world rotation/next-region buttons. Remain seated or stationary. On HTTPS static hosts, the observatory attempts direct documented public endpoints (subject to upstream CORS and availability). The local Mac bridge remains loopback-only; ordinary LAN HTTP is not sufficient for immersive VR on Quest. No public hosting or headset deployment is performed here. Actual headset behavior, GPU performance, and external feeds require on-device verification.

```sh
node experiments/nq_ix_usa/test-global.cjs
```

This validates typed ontology, malformed input rejection, sample staleness, public feed provenance and mocked rendering/VR lifecycle; existing driving tests remain separate. Geographic coastlines and simulated hub points are schematic, not GIS or actual operations centers.
