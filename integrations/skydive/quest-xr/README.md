# XUNIA SKYDIVE XR / Quest 3S

A standalone WebXR training client for the governed Skydive integration. Runs on a secure origin in a compatible headset browser; no external libraries, subscriptions, or APIs. This is a **synthetic** graph, not live Skydive telemetry. It grants no network or mutation privileges.

Hosted owner-only experience: https://xunia-skydive-xr.almightysonoxo.chatgpt.site

1. Open the HTTPS URL in Meta Quest Browser, sign in if prompted, and choose **Enter immersive VR**.
2. Point a controller at an answer panel and press the trigger. Read feedback, then use Next Scenario. Stay seated or stationary within the boundary.
3. On desktop, drag the scene and use the HTML answer buttons.

The four lessons cover provenance, sample comparison, unknown-schema governance and absent nodes. Scores persist only in browser local storage; cycle ordering rotates and wrong answers provide feedback. No model weights are trained, no headset sensor data is retained, and no external service is accessed by the training code. Headset-specific frame rate and controller behavior require device testing. HTTPS is necessary for production WebXR; ordinary LAN HTTP does not suffice.

Local static preview: from this directory, run `python3 -m http.server 8000 --directory dist` and open http://localhost:8000 on that computer. Use a secure host for the headset. Run `node test_training.cjs` to validate scoring and transitions.
