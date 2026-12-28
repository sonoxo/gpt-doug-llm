# ZSwarm Mind Hive

A bounded local research pipeline for NQ, SKYDIVE Brain, and the existing UAP-MATRIX Universal Hive shared space. This is not a new persistent orchestration server. Roles are deterministic components in a single process, not separately running LLMs.

| Stage | Existing module / role | Evidence |
| --- | --- | --- |
| GPT_DOUG | gpt_chaos/neuralese.py | learned intent packet |
| RED_PANDA | NQ RSI | baseline plus five fixed candidates; strict validation improvement/no regression; heldout reporting only |
| SKYDIVE | scripts/nq_skydive_brain.py | verified bounded snapshot comparison, flags and counts |
| GPT_CHAOS | Neuralese peer review | validated packet structure, abstention |
| ZYRA | local advisory policy | review required on unknown intent or sample warnings; no authorization |
| HIVE | uap_matrix.UAPMatrixSharedSpace | optional minimized, explicitly authorized EVIDENCE publish; no votes, PLAN or ACTION |

```sh
python3 scripts/nq_zswarm.py --demo
python3 scripts/nq_zswarm.py "map ontology entities" --snapshot current.json --previous previous.json
python3 scripts/nq_zswarm.py --json "verify test outcomes"
```

Default is read-only with in-memory evidence. For an existing operator-owned UAP-MATRIX directory only, pass `--state-dir "$HOME/.gpt-doug/universal-hive/uap-matrix" --authorized`. This appends one minimized advisory evidence event; repeated invocations append separate events. Do not supply secrets in prompts. No raw input text is stored by this implementation. The SHA-256 chain detects changes relative to its head; it does not authenticate identity or truth and is not an immutable external ledger. Model quality on the synthetic dataset says nothing about universal cognition. No model weights, remote systems, permissions, credentials or source code are changed by the runtime. No external action, autonomous delegation, process fan-out or background service. Cooperative stop latch applies.

Validate: `python3 -m unittest discover -s tests -p test_zswarm.py -v`.
