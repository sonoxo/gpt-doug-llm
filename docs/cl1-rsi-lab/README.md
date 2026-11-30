# GPT-DOUG-LLM / CL1 CHARGE CORE

**Public route:** https://xunia.org/cl1-rsi-lab/ (only after main merge and successful GitHub Pages deployment).

Actual static-browser interactive research software. No CGI mockup, paid API,
Vercel dependency, third-party JavaScript CDN, physical CL1 device connection,
live organoid telemetry or claimed biological self-improvement.

## What really executes

- **Neural visual field:** 104 3-D mesh points projected to Canvas2D,
  interconnected by nearest-neighbor edges. Drag to rotate, scroll to zoom,
  pause, single-step, reset the camera, or allow camera orbit. Animated
  firing colors are driven by the decoded synthetic signal only.
- **Deterministic signal experiment:** 256 planted two-state synthetic rate
  bins generated from a bounded PRNG. Adjustable seed, Gaussian noise,
  baseline and decision threshold. Both decoders receive exactly the same
  input; the temporal median filter suppresses isolated one-bin flips.
- **Oscilloscope:** Plots actual generated numeric samples, planted two-state
  synthetic ground truth, threshold, candidate decode and error positions.
- **Noise-sweep chart:** Re-evaluates six synthetic seeds at six levels of
  Gaussian noise, recomputing balanced accuracy; no decorative random chart.
- **RSI quality:** Shows calculated true/false positives/negatives, sensitivity,
  specificity, balanced accuracy and local candidate-minus-baseline delta.
  A negative delta is displayed as a regression, never suppressed.
- **Provenance panel:** Displays two historical public GitHub CI measurements,
  sourced from exact Actions runs. These numbers **do not change** when
  simulation sliders change. A separate opt-in/automatic public GitHub API
  status query reports the latest CL1 workflow run or displays a clear
  unavailable state when the API fails/rate-limits.
- **Clickable ontology:** A seven-entity directed graph connecting
  generated input, synthetic visual twin, raw decoder, denoiser, metrics,
  held-out review gate and publicly reported CI. Each node is inspectable.
- **Exports:** A JSON snapshot of generated parameters/results, provenance
  boundaries and the current CI state; a PNG of the actual Canvas2D scene.
- **Accessibility:** Real HTML controls, keyboard navigation, explanatory
  image alternatives, mobile layout and reduced-motion pause by default.

## Source separation

| Surface | Status | Measurement semantics |
| --- | --- | --- |
| Neural mesh | **Illustrative** | A mathematical point cloud, not photographed tissue |
| Oscilloscope | **Simulated** | Generated seeded rate samples |
| Quality/sweep charts | **Calculated** | Derived from the current generated trace/scenarios |
| Historical CI ledger | **Verified snapshots** | Static scores copied from attributed GitHub Actions |
| Public CI status | **Fetched on request and at page load** | GitHub workflow status; not CL1 hardware |
| Physical CL1 device | **Not connected** | No biological neural activity or direct hardware control |

The historical public test values are **0.808512** (original threshold,
[GitHub run 46091264036](https://github.com/sonoxo/gpt-doug-llm/actions/runs/46091264036))
and **0.877051** (three-bin filter,
[GitHub run 46091342726](https://github.com/sonoxo/gpt-doug-llm/actions/runs/46091342726)).
Both are synthetic balanced-accuracy measurements from the same public
development evaluation; private independently randomized holdouts are a
separate challenge, not merged with these figures.

## Verification

\`\`\`bash
node --check docs/cl1-rsi-lab/model-core.mjs
node --check docs/cl1-rsi-lab/studio.mjs
node --test tests/cl1_rsi_lab.test.mjs
cd tests/glass-onion-browser
npm ci
npx playwright install chromium
npx playwright test cl1-rsi-lab.spec.mjs
\`\`\`

The Pages workflow validates the static bundle and numerical tests. The
Glass Onion browser workflow exercises canvas pixels, parameter changes,
historical vs live CI provenance, pause/step, SVG ontology selection,
exported JSON, mobile, reduced-motion and simulated GitHub API outage.

## Data and runtime boundaries

- Built with open standard JavaScript, CSS, SVG, Canvas2D and the local
  browser; no account or paid token needed.
- Optional public REST source:
  \`https://api.github.com/repos/sonoxo/gpt-doug-llm/actions/workflows/cl1-rsi.yml/runs?per_page=1\`.
  Requests can fail or be rate-limited; failure is never treated as green.
- No external sensor APIs, privileged device permissions, personal data,
  model-weight changes, automatic code merges, remote scans or outbound
  mutation requests.
- This visualization does not establish AGI, genuine recursive neural
  self-improvement, real CL1 learning, medical information or hardware
  operation. The numeric experiments are useful only within the explicitly
  generated synthetic-signal model.

## CL1 RSI ontology v2: GPT-DOUG-LLM cross-linked subgraph

The source-of-truth for the interactive Charge Core ontology is now
[`ontology.json`](./ontology.json): **18 source-verified objects and 27 directed
relationships** spanning control, synthetic input, visual neural twin, rate
decoder, temporal filter, oscilloscope, numeric metrics, noise sweep,
historical GitHub CI, public workflow status, private local holdout, ZYRA
proposals, review, rollback, human authorization, export, and Biological Data
Center architecture.

This is a **machine-readable ontology**, not a static image: the Charge Core
loads its versioned JSON and displays the actual entities and relationship
edges in the clickable SVG graph. Selecting a node shows its exact repository
source file and evidence classification. If the ontology file is unavailable,
the UI states this plainly and falls back to the original seven-object
in-code graph, never disguising it as fresh source data.

The canonical links are recorded in `ecosystem/registry.v4.json` and
`config/global-ontology.json`. The reciprocal Biological Data Center
reference is `docs/biological-data-center/ontology.json`; it is **architecture
only**, sharing neither local CL1 recordings nor runtime telemetry. Existing
Biological Data Center node and edge counts are unchanged.

Verify offline:

```bash
python3 scripts/validate_cl1_rsi_ontology.py
python3 -m unittest tests.test_cl1_rsi_ontology -v
node --test tests/cl1_rsi_lab.test.mjs
```

The dedicated read-only GitHub Actions workflow
`.github/workflows/cl1-ontology.yml` enforces source existence, link closure,
human approval, zero physical-device connection, the 18/27 graph contract,
and preservation of the existing Biological Data Center.
