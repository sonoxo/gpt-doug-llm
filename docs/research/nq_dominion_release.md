# NQ DOMINION 0.3.0

Research release, 2026-12-13. Production main remains unchanged.

## Prior evidence
Operator terminal output for v0.2 at commit 7d56f96f reports PASS for 16 in-sample intent/circuit checks, unknown-input rejection and shot totals, and PASS for 192 multilingual normalization, circuit and rejection checks. This is operator-provided evidence, not an independent audit, held-out accuracy evaluation, or proof of v0.3 runtime execution.

## Launch
`python3 experiments/nq_dominion.py` runs existing tests before the interactive console. `python3 experiments/nq_dominion.py --verify` prints a local JSON report with UTC timestamp and SHA-256 hashes of the three runtime files. A failed verification blocks launch. The hashes identify files; the report is unsigned and not a security attestation. Do not run Python with assertions disabled.

Commands: `/languages`, `/lang CODE`, `/shots N` (1..100000), `/status`, `/help`, `/quit`. Choose one of four displayed localized terms. The console displays the classifier scores, gate sequence, exact probabilities, seeded measurement counts and elapsed milliseconds. Sampling uses the existing fixed seed for reproducibility; repeated equal requests produce equal counts. The dashboard has no background telemetry, external tool calls, arbitrary shell execution or raw-query logging by the application. Terminal history and redirected output remain outside that guarantee.

## Scope and release gates
The N layer is a small trained classifier plus a fixed localized terminology mapping. Q is a classical two-qubit simulation, not real quantum hardware. No full LLM, general translation, new model training, external deployment, international certification, or production integration is claimed. Compliance gaps remain in nq_global_compliance.md. New launcher must be verified locally; its execution has not yet been independently demonstrated. A passing startup report does not certify the dashboard UI itself or legal compliance.
