# XUNIA / SKYDIVE — governed network observability

An original integration with the open-source [Skydive](https://github.com/skydive-project/skydive), under the Black House. This is a consumer of an operator-authorized analyzer, not an installed analyzer, network scanner, capture agent or deployment to another service.

## Run (free, Python standard library)

From the repository root:

```bash
cd integrations/skydive && python3 -m unittest -v test_skydive && python3 skydive_observe.py demo
```

The demo is labeled SYNTHETIC. To compare representative local samples:

```bash
python3 skydive_observe.py demo > /tmp/xunia-skydive-a.json
python3 skydive_observe.py demo --variant changed > /tmp/xunia-skydive-b.json
python3 skydive_observe.py compare /tmp/xunia-skydive-a.json /tmp/xunia-skydive-b.json
python3 skydive_observe.py catalog
```

## Connect an existing analyzer

The upstream analyzer exposes its topology query API at `POST /api/topology`. Configure an existing approved analyzer or operator-controlled local tunnel independently. The bridge will not discover or contact network targets, install agents, start capture, set up a tunnel, alter authentication, or make administrative API calls. Use a loopback-only authenticated access boundary configured by the operator; the adapter itself does not implement upstream login or inject credentials. Do not disable authentication to expose an analyzer.

Set a strong local pseudonymization key **once**, keep it private and outside source control (32 bytes represented as hex, e.g. generate using `openssl rand -hex 32`), export it as `XUNIA_SKYDIVE_KEY`. Set a distinct stable scope label per analyzer; use the same key and scope for meaningful comparisons.

```bash
python3 skydive_observe.py observe --authorized --analyzer http://127.0.0.1:8082 --scope owned-lab --limit 250
```

Use `--cycles 3 --interval 10` for a finite periodic watch (JSON Lines, no background service). Add `--flows` only when already-collected flow metadata is authorized for export. No capture is created. Output strips raw IP, MAC, device name, host, paths, labels, addresses, payloads and other unapproved fields; it contains pseudonymous identifiers and allowlisted relationship and protocol categories/counters. Treat even minimized data as sensitive, not anonymous. Store samples locally with access controls; do not commit telemetry to a public repository. The SHA-256 snapshot checksum detects accidental changes; it is not a signature or authenticity proof.

The three bounded queries run separately, so samples are not atomic or complete; an omitted entity does not establish an outage or a delete. Missing counters remain null. Source is operator-asserted, the analyzer itself is not currently connected or tested. Failed, malformed, denied, redirected and oversized requests stop rather than guessing.

## Ecosystem routing contract (not deployment)

- Black House / GPT-DOUG / Kraken: evidence-based orchestration, never authorization by model output.
- ZYRA: approve any consequential external action separately.
- XuniaDAO: typed network entity, link, flow observation, provenance, snapshot, change proposal.
- XUNIA HQ / HOLO: consume the minimized snapshot for local visualizations.
- Red House: defensive investigation on owned/authorized infrastructure.
- Green House: isolated fixture and protocol testing before any real agent rollout.
- Orange House: evidence-derived, labeled capacity/planning analysis.
- Glass Onion: access-controlled topology visualization; never expose private telemetry publicly.
- NQ / RSI: compare snapshots, discover schema-fingerprint changes, recommend reviews; never self-deploy or silently upgrade privileges.

`capabilities.json` enumerates selected published capabilities, differentiating bridge implementations, upstream-only functions and approval-gated features. Network probes, WebSockets, native history, Grafana, and upstream deployment are documented integration work, not enabled runtime. Unknown fields are pseudonymized fingerprints only; a change proposes a sandbox review, not new execution authority.

## Evidence and limits

Reference: [official overview](https://skydive.network/), [architecture](https://skydive.network/documentation/), [API](https://skydive.network/documentation/api), [Gremlin](https://skydive.network/documentation/api-gremlin), [CLI](https://skydive.network/documentation/cli). Review upstream license, release/maintenance and vulnerability status before deployment. No upstream server package is bundled or installed here. Synthetic and mock-HTTP tests are not a live-network certification or a complete implementation of every Skydive feature.

## Meta Quest 3S training

See [Quest XR](quest-xr/README.md) for the original, synthetic WebXR spatial training client. It is not connected to live analyzers and does not train model weights or alter the network.
