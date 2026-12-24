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
