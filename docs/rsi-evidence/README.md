# GPT-DOUG-LLM / RSI EVIDENCE ATLAS — 2026-12-01

**Public route (once merged and deployed):** \`https://xunia.org/rsi-evidence/\`

This is a **bounded research intake**, not an indiscriminate internet crawler or
a claim that the singularity has been scientifically established. It captures
**13 selected public research artifacts** as short original summaries and
source links, with explicit limitations and no third-party code execution.
The live service, if published, is a free static source explorer.

## What motivated this update

A November 30, 2026 Fox Business video features Columbia engineering
professor Hod Lipson discussing accelerating AI and a singularity
interpretation. The viral headline is **media commentary**, not a benchmark or
experimental demonstration of AGI. The observed scientific evidence differs:

- **METR, Nov 5, 2026**: estimates Anthropic capability-progress acceleration
  of 1.9× (95% CI 1.5–2.8×), relative to the earlier model-development
  period, on well-specified tasks. METR explicitly identifies uncertainty
  about causal attribution, limits, and redacted details.
- **METR, Nov 20 and Nov 30**: capability measurements and a small pilot
  studying improvement on a fixed engineering task; neither verifies an
  unrestricted recursively improving agent.
- **AIDE²**: authors report research-agent software rewrites that pass held-out
  AI R&D tests. This does not directly change foundation model weights.
- **AI4AI-Bench**: compares proposed training-algorithm improvements under
  a frozen evaluator. Upstream is GPU/resource intensive and NOT running here.
- **RecurSciBench**: finds positive overall RSI transfer can coexist with
  per-task or cross-domain regressions.
- **RSIBench-Data** and the historically deprecated **METR RE-Bench** offer
  reference task designs but are not pulled into local software, and
  no cost-free full benchmark runtime is claimed.

The actual primary URLs and limitations are in
\`intel/sources/rsi-singularity-2026-12-01.json\`. The research graph lives at
\`ontology/rsi-external-evidence-2026-12.json\`.

## What is connected

The 19-object, 19-relationship subgraph links 13 public evidence nodes to
**existing** GPT-DOUG-LLM control and research systems:

- \`config/gpt-doug-singularity-governance.json\`: project-defined governance;
  not an established scientific universal law.
- \`rsi_supervisor.py\`: fixed-scope local software proposals, isolated tests,
  rollback and review. No automatic push, merge, model training or deployment.
- \`scripts/cl1_rsi_heldout.py\`: synthetic independent CL1 benchmark.
- \`docs/cl1-rsi-lab/ontology.json\`: existing 18-object CL1 source ontology.
- \`universal_hive/ontology.json\`: previously declared ecosystem hierarchy,
  not proof of running agents.
- \`ecosystem/registry.v4.json\` and \`config/global-ontology.json\`: register
  the research subgraph with the eight-plane ecosystem without changing its
  peer-plane count or granting new powers.

Only trusted **metadata and our own brief paraphrases** are committed. No
papers, copyrighted articles, proprietary datasets, model weights, packages,
browser-extension instructions or executable upstream projects have been
bulk-imported. External repository URLs are references pending any separate
license/security review.

The research graph's edges do not confer authority, and its source nodes
are marked REFERENCE_ONLY with local verification unperformed. "Confidence"
grades identify **source/method classification**, not probabilities that AGI
or the singularity exists.

## Inspect the Atlas

The static \`docs/rsi-evidence/\` page loads only its checked-in catalog and
graph snapshots from the same GitHub Pages deployment. A Python validator
confirms that these published snapshots exactly match canonical sources.
Users can select any ontology object, read the provenance boundary, filter by
research type, inspect the source URL or local file, and see the
source-specific METR confidence interval. None of these actions run code
outside the browser or launch an agent.

## Verify for free

From a trusted checkout of \`sonoxo/gpt-doug-llm\`:

\`\`\`bash
python3 scripts/validate_rsi_evidence.py
python3 -m unittest tests.test_rsi_evidence -v
node --check docs/rsi-evidence/app.mjs
node --test tests/rsi_evidence_web.test.mjs
\`\`\`

The dedicated read-only \`.github/workflows/rsi-evidence.yml\` gate runs
these checks on Python 3.11 and 3.12 and verifies parent governance.
The Pages deployment refuses a missing site/projection; the existing
Glass Onion Chromium suite verifies interactions and source outage behavior.

**Not performed:** wholesale internet crawl; automatic library cloning;
paid API calls; local GPU training; independent replication of the cited
third-party experiments; deployment to outside infrastructure; any change to
CL1 hardware, physical biosignals, or ChatGPT model weights.

**Ongoing update policy:** New sources require verified dates (or explicit
unknown publication dates), original accessible URLs, specific claims and
limitations, declared scope, and a reviewed versioned catalog update.
No automatic source-to-runtime pipeline.
