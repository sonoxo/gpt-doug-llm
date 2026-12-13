# GPT-DOUG-LLM / Neuralese research

Date: 2026-12-13. Status: research intake only; no runtime or model weights changed.

## Evidence and vocabulary
Neuralese is a research term for learned numerical agent messages, not a universal language. Distinguish ordinary semantic embeddings, intra-model continuous reasoning, and inter-model latent communication. Raw hidden states and KV caches are model- and version-dependent; do not assume interoperability or interpretability.

- Andreas, Dragan, Klein (2017), Translating Neuralese: https://aclanthology.org/P17-1022/ — investigates translating learned agent messages by behavioral equivalence.
- Coconut, COLM 2025: https://arxiv.org/abs/2412.06769 ; https://github.com/facebookresearch/coconut — continuous latent reasoning within a model.
- LatentMAS, ICML 2026: https://proceedings.mlr.press/v306/zou26k.html ; https://github.com/Gen-Verse/LatentMAS — experimental latent-space multi-agent collaboration. Published performance claims are benchmark-specific and not verified for this repository.
- Microsoft, 2026-12-08: https://blogs.microsoft.com/blog/2026/12/08/ai-safety-cant-wait/ — policy warning about opaque agent communication; not proof of universal secret communication.

## Proposed XUNIA ontology (not an existing implementation)
Entities: ResearchSource, ModelVersion, EvaluationRun, SemanticMessage, AuditEvent, HumanApproval. Relations: cites, generatedBy, evaluatedIn, reviewedBy. Preserve provenance, task scope, model versions and results.

## Evaluation plan
Start with a free, local, read-only benchmark using synthetic tasks and a conventional human-readable baseline. Measure correctness, latency, memory and compute cost, reproducibility, and audit coverage. Treat numerical messages as untrusted data, never as authority to execute tools. Any experimental opaque latent activity stays in THEGREENHOUSE, offline, with fixed task and resource limits, no credentials, network, external actions, self-modification or uncontrolled agent spawning. Require human-readable task descriptions and independently verifiable outputs; summaries are not proof of internal intent. No autonomous deployment. Stop on missing audit records, scope violations, or failed tests. Any runtime integration requires separate review. Local compute and memory still impose costs and limits.

## Acceptance
Research references recorded. No benchmark has been run; no neuralese ability, training, performance improvement, or compliance certification is asserted.
