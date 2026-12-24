# GPT-DOUG × GPT-CHAOS — Neuralese NQ v1

An original experimental **learned numerical intent codec**, not a claim to decode an existing LLM's internal activations or to modify LLM weights. The same trained codec is available to both peers; GPT-CHAOS checks data integrity, shape, ambiguity and authority boundaries. The current dataset covers only six illustrative English task intents and unknown-input abstention.

## Launch

From the repository root, no packages or API keys are required for the core:

```sh
python3 -m gpt_chaos.neuralese demo
```

Existing GPT-Doug and GPT-Chaos terminal entrypoints:

```sh
gpt-doug neuralese benchmark
gpt-chaos neuralese encode "implement software interface"
```

If the entrypoints are not installed, use `python3 -m gpt_brain.cli neuralese ...` and `python3 -m gpt_chaos.cli neuralese ...`.

## Peer exchange

```sh
packet="$(python3 -m gpt_brain.cli neuralese encode 'verify test outcomes')"
python3 -m gpt_chaos.cli neuralese review "$packet"
```

To publish a reviewed, minimized evidence packet to an **existing operator-selected local UAP-MATRIX directory**, explicitly opt in:

```sh
python3 -m gpt_chaos.cli neuralese publish "$packet" --state-dir "$HOME/.gpt-doug/universal-hive/uap-matrix" --authorized
```

Publication records advisory evidence only. It does not vote, execute plans, modify models, perform external operations or grant tools. A checksum proves only consistency with its contents, not identity or truth. Do not place secrets in command-line input. The packet contains learned class probabilities and coverage, not raw input; even minimized classifications may be sensitive. The codec checks the cooperative emergency-stop before training, encoding, evaluating, review, quantum simulation and publication.

## Measured results

A multinomial naive Bayes model learns token statistics from 48 synthetic training examples. A fixed set of candidate smoothing/feature choices is selected only against 14 separate validation examples; selection requires a strict improvement with no baseline regression. A separate 14-example synthetic heldout split is reported, not used to select the candidate. The tiny hand-authored dataset is illustrative, not independent real-world performance validation.

- Baseline validation: 13/14; selected: 14/14.
- Heldout: 14/14 for both; no measured heldout improvement.
- Labels: evidence, engineering, ontology, planning, recovery, verification, or unknown (abstain).
- No continuous self-modification, LLM fine-tuning, cross-model latent alignment, translation, secret memory collection or real quantum computation.
- `quantum` runs a two-qubit ideal H/CX Bell circuit on a classical state vector; it is a distinct demonstration, not a quantum speedup or an LLM inference backend.

Run `python3 -m unittest discover -s tests -p test_neuralese.py -v` for the offline tests.

## Terminal operations display

Run from the updated checkout, including when old installed CLI wrappers still point to main:

```sh
python3 scripts/nq_ops.py --map
```

Left/right arrows or h/l switch sample inputs; E enters local text; B reruns the fixed synthetic benchmark; M switches topology/spatial lattice; P pauses animation; Q exits. Widen the terminal to at least 86 columns and 30 rows for both panels. For a plain, non-interactive ASCII frame use `python3 scripts/nq_ops.py --preview --map`. The graph, contours and link pulses are simulated; probability telemetry, benchmark and local disk usage are computed. No network, physical control, or real military feeds. Stop latch respected. No installed packages or paid APIs required. The terminal display is separate from the legacy shell entrypoints.

To run tests: `python3 -m unittest discover -s tests -p 'test_n*.py' -v` (in this checkout).
