# SKYDIVE Brain / GPT-DOUG × GPT-CHAOS

Connects the governed Skydive adapter from PR #565 to NQ Neuralese in PR #568. The adapter and capability catalog are carried over from `research/skydive-governed-observability`; this is not a merge of all of that branch's ontology or XR changes.

```sh
python3 scripts/nq_skydive_brain.py demo
python3 scripts/nq_skydive_brain.py --json demo
python3 scripts/nq_skydive_brain.py analyze current.json --previous previous.json
```

The demo uses the original adapter's synthetic base and changed topology fixtures. The brain validates an allowlisted, pseudonymized snapshot (including its checksum, bounds, references and summary); checks scope/source compatibility and timestamp order; detects unfamiliar schema fingerprints and bounded observation changes; generates fixed, data-only review proposals through the Neuralese codec and CHAOS format review; and reports the fixed synthetic RSI benchmark and classical quantum demo. No raw identity or payload is passed into the codec. A checksum is not authentication; an absent observation is not an outage. The brain does not initiate traffic capture, network queries, automated remediation, training of LLM weights, or deployment. Live evidence requires an independently authorized analyzer and the existing governed adapter. Keep snapshots local and access-controlled.

```sh
python3 -m unittest discover -s tests -p test_skydive_brain.py -v
```

No dependencies, subscriptions, or paid APIs required. Both PRs are research work, not deployed infrastructure.
