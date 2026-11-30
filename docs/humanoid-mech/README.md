# GPT-DOUG-LLM / HUMAN + MECH — CL1 Embodiment

**Public page (after successful merge/Pages deploy):**
https://xunia.org/humanoid-mech/

A real browser-operated, procedural 3D-projected human/mechanical **software**
digital twin representing the GPT-DOUG-LLM/XUNIA ecosystem. This is an
original interactive app, **not** a rendered still, pre-recorded fake animation,
image of a real person, calibrated prosthetic, operating robot or live CL1
biological interface.

## Interact

- Orbit and drag the full anatomy-inspired 19-link model; scroll to zoom.
- Click a joint, pick it from the component select, or choose one of the
  **eight canonical ecosystem divisions** mapped to skeletal body regions.
- See a skull, face/jaw, spinal column, clavicles, eight paired ribs,
  ribcage, pelvis, arms, hands, femurs, shins, and feet with separately
  toggleable bone structure, simulated myofiber tendons, mech armor plates,
  pulsing circuit pathways, paired lungs and a central luminous core.
- Change between idle breathing, walk, power stance and scan pose, with
  paused / frame-step controls, orbital or fixed front/side camera, visual
  energy, motion speed and exploded armor visualization.
- Inspect each modeled joint's source-derived parent, joint type,
  DOFs, virtual range, nominal length and bone mass proxy, plus the
  source-linked CL1 ontology node and mapped XUNIA organizational division.
- Watch **actual mathematical synthetic** joint-angle curves and generated
  256-bin CL1 signal rates. The source is
  \`../cl1-rsi-lab/model-core.mjs\`, not invented live biosignals.
- Check public GitHub Actions status separately from synthetic mechanical
  and neural simulation; unavailable data never appears as healthy.
- Export the current simulated body state, bounded angles, provenance,
  eight declared division mappings and public CI state as JSON; save the
  rendered Canvas as a PNG.

## Canonical provenance

- \`scripts/cl1_body_terminal.py\` is the authority for the original
  **19 typed rigid links and 18 parent-child relations**, along with
  illustrative joint axes, degrees of freedom, nominal lengths and
  fractionally assigned proxy bone masses.
- \`docs/humanoid-mech/body-ontology.json\` is the checked-in static JSON
  projection of the same mechanical source; a mandatory Python gate
  compares every segment against the actual Python
  \`mech_ontology(body_mass_kg=70)\` result.
- \`docs/cl1-rsi-lab/ontology.json\` is the source of the 18 governed
  synthetic-neural software objects, and
  \`ecosystem/registry.v4.json\` supplies all **eight canonical XUNIA planes**.
  These are **named architectural relationships**, not verified active
  service-to-service connections.
- \`config/global-ontology.json\` and
  \`docs/biological-data-center/ontology.json\` contain reciprocal
  registered references. No new ninth plane is invented.

## Zero-misrepresentation boundaries

- The model's movement is synthetic and only visual. No live human image,
  identifiable person, physical skeleton scan or personal biometric data
  is processed.
- No real motor, exoskeleton, electrical actuator or tissue is contacted.
  Model pose movement, mechanical proxy masses, bone length and stiffness
  values are not medical measurements or certified robotics specifications.
- No device permissions, motion commands, bank interactions, paid cloud
  endpoints, unbounded agent replicas, live telemetry tunneling or
  privileged side effects.
- Public GitHub Actions is the **only remote source**, used as **read-only
  workflow status**. Its result cannot be interpreted as organ, tissue,
  CL1 hardware, joint, or XUNIA peer-repository health.

## Reproducible verification

From the canonical repository root:

\`\`\`bash
python3 scripts/validate_humanoid_mech.py
python3 -m unittest tests.test_humanoid_mech tests.test_cl1_mech_ontology -v
node --check docs/humanoid-mech/mechanics.mjs
node --check docs/humanoid-mech/app.mjs
node --test tests/humanoid_mech.test.mjs
\`\`\`

Chromium validation is in
\`tests/glass-onion-browser/humanoid-mech.spec.mjs\` and verifies
screen pixels, controls, kinematic data export, eight-plane navigation,
mobile responsiveness, reduced motion, official public CI attribution
and failure when ontology source files are missing.

No external 3D engine, AI inference token, premium asset library,
video download or paid API is needed. Hosting remains the existing free
GitHub Pages deployment; local testing works through a normal HTTP
server rather than a special proprietary runtime.

The X reference originally supplied by the operator could not be
retrieved by the automated web browser. This is a **new original
interpretation** of the requested human/mechanical visual direction,
not a claim to have copied or matched exact video frames.
