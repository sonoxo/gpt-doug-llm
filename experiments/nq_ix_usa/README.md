# XUNIA IX / USA Autonomy

Original, unarmed fictional rover digital twin integrated with COSMOS's 19 initial astronomy destinations, CL1 android, Matrix City and SKYDIVE live-data panel. Local simulation only. No physical vehicle interfaces, real road navigation, weapons, surveillance, or autonomous access to infrastructure.

## Launch

From the repository root:

```sh
python3 experiments/nq_ix_usa/serve.py
```

The server uses only Python 3.9+ standard library, opens localhost at port 8766, and requires no API keys or paid services. To use a different port, pass `--port 8767`. Open Matrix City, deploy IX or select **Start autonomous rescue**. Choose one, three, or five relief deliveries; the deterministic planner compares a direct and wider-clearance grid route, independently checks segments, and stops after bounded retries if no route validates. Each training region reuses the fictional city; the USA outline is schematic, not a street map. NQ refers here to classical simulation and structured telemetry, not actual quantum computing or an LLM swarm. RSI is bounded route reevaluation, not model self-modification.

- **R** deploy/exit rover, **C** cockpit, **V** orbit, **WASD** drive, **F** transfer cargo, **U** start/stop autonomy, **X** emergency stop, **P** pause.
- Vehicle telemetry is generated from simulation state, including speed, heading, battery, odometer, cargo and planning history. Export the rolling 240-sample JSON plus last 100 events.
- The regional NWS alerts, NOAA Kp, NASA EONET, NASA images, Exoplanet Archive and third-party ISS data are independent read-only public feeds. These external reports never control the vehicle. No fabricated fallback data. Internet required; upstream availability and actual browser/GPU performance are not verified.
- The loopback server accepts only six fixed read-only routes and allowlisted states for weather. Do not expose it publicly.

## Test

```sh
node experiments/nq_ix_usa/test.cjs
```

Mocked WebGL/DOM and fixture tests cover city movement, collision avoidance, android missions, rover cargo, speed and wheel roll, 3 autonomous deliveries, candidate validation, battery guard, emergency stop, fail-closed route rejection, cockpit, space travel, atlas, exoplanet import, public feed parsing and stale status. NWS API documentation: https://www.weather.gov/documentation/services-web-api .
