#!/usr/bin/env python3
"""Validate GPT-DOUG-LLM CL1 RSI v2 ontology across source, hub, and simulator.

Repository contracts and public static links only. No Palantir tenant, CL1
hardware, biological measurements, or runtime integrations are inferred.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ONTOLOGY = ROOT / "docs/cl1-rsi-lab/ontology.json"
REGISTRY = ROOT / "ecosystem/registry.v4.json"
GLOBAL = ROOT / "config/global-ontology.json"
BIO = ROOT / "docs/biological-data-center/ontology.json"

REQUIRED = {
    "control", "source", "neural", "waveform", "decoder", "denoiser",
    "metrics", "sweep", "evidence", "ci", "holdout", "rsi",
    "agent", "rollback", "operator", "biocenter", "simulator", "export",
}
TRUTHS = {
    "SYNTHETIC", "CALCULATED_SYNTHETIC", "ILLUSTRATIVE",
    "HISTORICAL_PUBLIC_CI", "PUBLIC_WORKFLOW_STATUS",
    "LOCAL_NOT_CONNECTED", "HUMAN_GATED", "DECLARED_ARCHITECTURE",
}
EXPECTED_SOURCE_PATHS = {
    "control": "config/gpt-doug-singularity-governance.json",
    "source": "docs/cl1-rsi-lab/model-core.mjs",
    "neural": "docs/cl1-rsi-lab/studio.mjs",
    "decoder": "agents/cl1_rsi_policy.py",
    "denoiser": "agents/cl1_rsi_policy.py",
    "metrics": "docs/cl1-rsi-lab/model-core.mjs",
    "sweep": "docs/cl1-rsi-lab/model-core.mjs",
    "ci": ".github/workflows/cl1-rsi.yml",
    "holdout": "scripts/prepare_cl1_rsi_evaluator.py",
    "rsi": "rsi_supervisor.py",
    "biocenter": "docs/biological-data-center/ontology.json",
    "simulator": "research_lab/cl1_simulator_bridge.py",
    "evidence": "docs/cl1-rsi-lab/ci-evidence.json",
}
EXPECTED_EDGES = {
    ("control", "rsi", "governs"),
    ("control", "operator", "requires-authorization"),
    ("source", "neural", "drives-illustration"),
    ("source", "decoder", "feeds"),
    ("decoder", "denoiser", "postprocesses"),
    ("decoder", "metrics", "evaluated-by"),
    ("denoiser", "metrics", "evaluated-by"),
    ("metrics", "rsi", "proposes-evidence"),
    ("ci", "rsi", "reports-public-workflow-state"),
    ("holdout", "rsi", "independent-local-evaluation"),
    ("rsi", "operator", "requires-approval"),
    ("biocenter", "neural", "references-illustrative-model"),
}


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def validate(
    cl1: dict, registry: dict, global_ontology: dict, bio: dict,
    root: Path = ROOT,
) -> list[str]:
    failures: list[str] = []

    if cl1.get("schema") != "gpt-doug-llm/cl1-rsi-ontology/v2" or cl1.get("version") != "2.0.0":
        failures.append("CL1 schema/version drift")
    if cl1.get("canonical_root") != "sonoxo/gpt-doug-llm":
        failures.append("CL1 no longer under GPT-DOUG-LLM canonical root")
    if cl1.get("parent_registry") != "ecosystem/registry.v4.json" or cl1.get("parent_global_ontology") != "config/global-ontology.json":
        failures.append("CL1 parent ontology link drift")
    states = cl1.get("device_state", {})
    if not isinstance(states, dict) or set(states) != {
        "physical_cl1_connected", "biological_measurements", "hardware_actuation", "autonomous_improvement",
    } or any(value is not False for value in states.values()):
        failures.append("CL1 hardware or autonomous-improvement claims must remain unverified")
    governance = cl1.get("governance", {})
    if not isinstance(governance, dict) or governance.get("approval_required") is not True or governance.get("side_effects") != "NONE_IN_PUBLIC_BROWSER" or governance.get("policy") != "config/gpt-doug-singularity-governance.json":
        failures.append("CL1 requires explicit human approval and side-effect-free web mode")

    nodes = cl1.get("nodes", [])
    if not isinstance(nodes, list) or len(nodes) != 18 or any(not isinstance(node, dict) for node in nodes):
        failures.append("CL1 must define exactly 18 ontology objects")
        nodes = []
    ids = [node.get("id") for node in nodes]
    if len(ids) != len(set(ids)) or set(ids) != REQUIRED:
        failures.append("CL1 entity identifiers are duplicated or incomplete")
    for node in nodes:
        path = node.get("source_path")
        if node.get("truth") not in TRUTHS or node.get("source_state") != "VERIFIED_IN_REPOSITORY" or node.get("connected_hardware") is not False:
            failures.append(f"CL1 node provenance/truth incorrect: {node.get('id')}")
        if not isinstance(path, str) or not re.fullmatch(r"[a-zA-Z0-9_.\-/]+", path) or path.startswith("/") or ".." in Path(path).parts:
            failures.append(f"unsafe source path: {node.get('id')}")
            continue
        resolved = (root / path).resolve()
        if root not in resolved.parents or not resolved.is_file():
            failures.append(f"missing or escaping source path: {node.get('id')} -> {path}")
        required = EXPECTED_SOURCE_PATHS.get(node.get("id"))
        if required and path != required:
            failures.append(f"canonical source path drift: {node.get('id')}")
        xy = node.get("xy")
        if not isinstance(xy, list) or len(xy) != 2 or any(type(v) is not int for v in xy) or not (40 <= xy[0] <= 740 and 40 <= xy[1] <= 345):
            failures.append(f"invalid spatial coordinate: {node.get('id')}")

    edges = cl1.get("edges", [])
    if not isinstance(edges, list) or len(edges) != 27 or any(not isinstance(edge, dict) for edge in edges):
        failures.append("CL1 relationship count or shape drift")
        edges = []
    rels = {(edge.get("from"), edge.get("to"), edge.get("type")) for edge in edges}
    if len(rels) != len(edges) or not EXPECTED_EDGES <= rels:
        failures.append("CL1 directed ontology relations duplicated or missing")
    if any(edge.get("from") not in REQUIRED or edge.get("to") not in REQUIRED or edge.get("from") == edge.get("to") for edge in edges):
        failures.append("CL1 relationship has a dangling/self-referential edge")

    ref = registry.get("cl1_rsi_subgraph", {})
    if not isinstance(ref, dict) or ref.get("ontology") != "docs/cl1-rsi-lab/ontology.json" or ref.get("repository") != cl1.get("canonical_root") or ref.get("parent_plane") != "black-house" or ref.get("requires_human_approval") is not True or ref.get("autonomous_deployment") is not False or ref.get("external_hardware") != "NOT_CONNECTED":
        failures.append("canonical ecosystem registry is not aligned to CL1")
    if registry.get("canonical_control_root") != cl1.get("canonical_root"):
        failures.append("canonical control root mismatch")

    domain = global_ontology.get("domains", {}).get("cl1_rsi_computational_research", {})
    if not isinstance(domain, dict) or domain.get("subgraph") != "docs/cl1-rsi-lab/ontology.json" or domain.get("type") != "DECLARED_SIMULATION_AND_REPOSITORY_PROVENANCE":
        failures.append("global ontology lacks CL1 synthetic-research domain")

    external = cl1.get("connected_external_ontologies", [])
    biological = bio.get("externalOntologies", [])
    if not isinstance(external, list) or len(external) != 1 or external[0].get("reference") != "docs/biological-data-center/ontology.json" or external[0].get("telemetry_shared") is not False or external[0].get("hardware_connected") is not False:
        failures.append("CL1 cross-ontology link falsely implies data or device integration")
    if not any(isinstance(link, dict) and link.get("id") == "gpt-doug-cl1-rsi-charge-core"
               and link.get("canonical_source") == "docs/cl1-rsi-lab/ontology.json"
               and link.get("telemetry_shared") is False
               and link.get("biological_hardware_connected") is False
               for link in biological):
        failures.append("Biological Data Center lacks reciprocal safe CL1 link")
    if len(bio.get("nodes", [])) != 30 or len(bio.get("edges", [])) != 43:
        failures.append("Existing 30-node/43-edge Biological Data Center must be preserved")
    return failures


def main() -> int:
    try:
        issues = validate(load(ONTOLOGY), load(REGISTRY), load(GLOBAL), load(BIO))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f"GPT-DOUG CL1 ONTOLOGY FAIL: {exc}")
        return 1
    if issues:
        print("GPT-DOUG CL1 ONTOLOGY FAIL")
        for issue in issues:
            print(" -", issue)
        return 1
    print("GPT-DOUG CL1 ONTOLOGY PASS / 18 objects, 27 directed relationships")
    print("Canonical GPT-DOUG-LLM registry, global domain, biological architecture, source paths and approval boundaries linked.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
