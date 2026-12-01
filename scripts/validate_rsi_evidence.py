#!/usr/bin/env python3
"""Fail-closed source provenance and ontology gate for bounded RSI research.

This is a metadata validator, not a crawler, downloader, AI-research agent,
benchmark executor, network verifier, evidence of AGI, or authorization engine.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "intel/sources/rsi-singularity-2026-12-01.json"
GRAPH = ROOT / "ontology/rsi-external-evidence-2026-12.json"
REGISTRY = ROOT / "ecosystem/registry.v4.json"
GLOBAL = ROOT / "config/global-ontology.json"
POLICY = ROOT / "config/gpt-doug-singularity-governance.json"
CL1 = ROOT / "docs/cl1-rsi-lab/ontology.json"
PUBLIC_CATALOG = ROOT / "docs/rsi-evidence/catalog.json"
PUBLIC_GRAPH = ROOT / "docs/rsi-evidence/graph.json"

EXPECTED_HOSTS = {"metr.org", "arxiv.org", "github.com", "forecastingresearch.org", "money.whatfinger.com"}
EXPECTED_SOURCE_IDS = {
    "fox-lipson-20261130", "metr-acceleration-20261105",
    "metr-fixed-task-20261130", "metr-capability-20261120",
    "forecasting-rsi-202611", "aide2-20260922",
    "ai4ai-paper-20260820", "ai4ai-repo-2026",
    "recursci-20261124", "rsibench-data-20260728",
    "rsibench-data-repo-2026", "rebenc-deprecated-2026",
    "rsi-evidence-audit-202610",
}
EXPECTED_TARGET_PATHS = {
    "singularity-governance": "config/gpt-doug-singularity-governance.json",
    "rsi-supervisor": "rsi_supervisor.py",
    "heldout-evaluation": "scripts/cl1_rsi_heldout.py",
    "cl1-rsi-ontology": "docs/cl1-rsi-lab/ontology.json",
    "universal-hive": "universal_hive/ontology.json",
    "source-catalog": "intel/sources/rsi-singularity-2026-12-01.json",
}
EXPECTED_ROUTES = {
    "governance": "singularity-governance",
    "rsi_supervisor": "rsi-supervisor",
    "benchmark": "heldout-evaluation",
}
SOURCE_KINDS = {"media_commentary", "independent_evaluation", "evidence_review", "research_preprint", "open_source_repository"}


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def validate(catalog: dict, graph: dict, registry: dict, global_ontology: dict,
             policy: dict, cl1: dict, root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    if catalog.get("schema") != "gpt-doug-llm/rsi-evidence-catalog/v1":
        errors.append("catalog schema mismatch")
    if graph.get("schema") != "gpt-doug-llm/rsi-external-evidence-ontology/v1":
        errors.append("ontology schema mismatch")
    if catalog.get("as_of") != "2026-12-01" or graph.get("as_of") != catalog.get("as_of"):
        errors.append("catalog capture date drift")
    if catalog.get("coverage") != "SELECTED_PRIMARY_AND_OPEN_ARTIFACTS_NOT_ALL_INTERNET":
        errors.append("cannot claim the entire internet was crawled")
    if catalog.get("classification_rule") != "MEDIA_CLAIM_DOES_NOT_ESTABLISH_AGI_OR_UNBOUNDED_RSI":
        errors.append("singularity headline must not be treated as proven AGI")
    for name in ("active_learning", "auto_install", "auto_run", "auto_merge", "hardware_connected"):
        if catalog.get(name) is not False:
            errors.append("external sources must not trigger actions: " + name)
    if any(catalog.get("canonical_control_root") != name for name in ("sonoxo/gpt-doug-llm",)):
        errors.append("catalog canonical control root mismatch")
    rows = catalog.get("source_records")
    if not isinstance(rows, list) or len(rows) != len(EXPECTED_SOURCE_IDS):
        errors.append("expected exactly 13 selected source records")
        rows = []
    indexed = {}
    for record in rows:
        if not isinstance(record, dict):
            errors.append("source record is not an object")
            continue
        rid = record.get("id")
        if rid in indexed:
            errors.append("duplicate source ID: " + str(rid))
        indexed[rid] = record
        if rid not in EXPECTED_SOURCE_IDS or record.get("kind") not in SOURCE_KINDS:
            errors.append("unknown ID or type")
        if record.get("governance_status") != "REFERENCE_ONLY" or record.get("local_verification") != "UNPERFORMED":
            errors.append("source is not eligible for execution or local performance claims")
        if record.get("ingested_as") != "PROVENANCE_RECORD_NOT_TRAINING_DATA" or record.get("artifact_handling") != "LINK_AND_METADATA_ONLY_NO_THIRD_PARTY_EXECUTION":
            errors.append("third-party source rights/execution boundary was modified")
        for key in ("title", "claim", "limitation", "evidence_grade"):
            value = record.get(key)
            if not isinstance(value, str) or not value.strip() or len(value) > 700:
                errors.append("malformed source summary field " + str(rid) + "/" + key)
        raw_date = record.get("published_at")
        if raw_date is not None:
            try:
                parsed = date.fromisoformat(raw_date)
                if parsed > date(2026, 12, 1):
                    errors.append("source publication timestamp is in the future")
            except (TypeError, ValueError):
                errors.append("source publication date invalid")
        try:
            u = urlsplit(record.get("url", ""))
            if u.scheme != "https" or u.hostname not in EXPECTED_HOSTS or u.username or u.password or u.port or not u.path or u.fragment:
                errors.append("non-attributed or unsafe source URL: " + str(rid))
        except (ValueError, TypeError):
            errors.append("malformed source URL")
        if record.get("route") not in EXPECTED_ROUTES:
            errors.append("unknown repository evaluation target")
    if set(indexed) != EXPECTED_SOURCE_IDS:
        errors.append("catalog provenance IDs missing or substituted")
    headline = indexed.get("fox-lipson-20261130", {})
    if headline.get("kind") != "media_commentary" or headline.get("evidence_grade") != "claim_under_review":
        errors.append("media prediction cannot be promoted to experimental proof")
    obsolete = indexed.get("rebenc-deprecated-2026", {})
    if obsolete.get("evidence_grade") != "historical_deprecated_reference":
        errors.append("deprecated historical benchmark marked current")
    metr = indexed.get("metr-acceleration-20261105", {})
    if metr.get("evidence_grade") != "independent_analysis_with_limits":
        errors.append("independent benchmark cannot lose limitations")
    if graph.get("canonical_control_root") != catalog.get("canonical_control_root"):
        errors.append("graph root mismatch")
    if graph.get("source_catalog") != "intel/sources/rsi-singularity-2026-12-01.json" or graph.get("parent_global_ontology") != "config/global-ontology.json" or graph.get("cl1_parent") != "docs/cl1-rsi-lab/ontology.json":
        errors.append("parent ontology or catalog path drift")
    if graph.get("scope") != "RESEARCH_ONLY_PUBLIC_METADATA_NOT_RUNTIME_TELEMETRY":
        errors.append("ontology scope escalation")
    invariants = graph.get("invariants", {})
    if not isinstance(invariants, dict) or any(invariants.get(k) is not expected for k, expected in {
        "auto_execute": False, "auto_install": False, "auto_merge": False,
        "claim_singularity_proven": False, "physical_cl1_connected": False,
        "requires_human_review": True, "benchmark_isolation": True,
    }.items()):
        errors.append("research ontology violates trust/safety invariants")
    nodes = graph.get("nodes")
    edges = graph.get("edges")
    if not isinstance(nodes, list) or len(nodes) != len(EXPECTED_TARGET_PATHS) + len(EXPECTED_SOURCE_IDS):
        errors.append("ontology has missing, duplicate or extra objects")
        nodes = []
    if not isinstance(edges, list) or len(edges) != len(EXPECTED_SOURCE_IDS) + 6:
        errors.append("ontology has missing or unexpected relations")
        edges = []
    by_id = {}
    for node in nodes:
        if not isinstance(node, dict) or not isinstance(node.get("id"), str):
            errors.append("malformed ontology object")
            continue
        nid = node["id"]
        if nid in by_id:
            errors.append("duplicate ontology node " + nid)
        by_id[nid] = node
        if nid in EXPECTED_TARGET_PATHS:
            rel = EXPECTED_TARGET_PATHS[nid]
            if node.get("path") != rel:
                errors.append("local integration path changed")
            else:
                path = (root / rel).resolve()
                if root not in path.parents or not path.is_file():
                    errors.append("missing local integration source " + rel)
        elif nid.startswith("source:"):
            record = indexed.get(nid.removeprefix("source:"))
            if not record or node.get("source_id") != record["id"] or node.get("url") != record["url"] or node.get("status") != "REFERENCE_ONLY":
                errors.append("source ontology not backed by catalog record " + nid)
        else:
            errors.append("unexpected research ontology object " + nid)
    if set(by_id) != set(EXPECTED_TARGET_PATHS) | {"source:" + rid for rid in EXPECTED_SOURCE_IDS}:
        errors.append("ontology node identity closure mismatch")
    pairs = set()
    for edge in edges:
        if not isinstance(edge, dict):
            errors.append("malformed ontology relation")
            continue
        a, b = edge.get("from"), edge.get("to")
        key = (a, b, edge.get("relationship"))
        if a not in by_id or b not in by_id or key in pairs or edge.get("execution_authority") is not False:
            errors.append("dangling, duplicate or authorized-by-source relation")
        pairs.add(key)
    for rid, row in indexed.items():
        b = EXPECTED_ROUTES.get(row.get("route"))
        if ("source:" + rid, b, "CLAIM_TO_ASSESS" if row.get("kind") == "media_commentary" else "EVIDENCE_INFORMS_REVIEW") not in pairs:
            errors.append("source has no governed evaluation relation")
    sink = ("rsi-supervisor", "singularity-governance", "REQUIRES_HUMAN_REVIEW")
    if sink not in pairs or ("rsi-supervisor", "heldout-evaluation", "REQUIRES_INDEPENDENT_TESTS") not in pairs:
        errors.append("must preserve held-out and human-review checkpoints")
    registry_ref = registry.get("rsi_external_evidence", {})
    if not isinstance(registry_ref, dict) or registry_ref.get("ontology") != "ontology/rsi-external-evidence-2026-12.json" or registry_ref.get("source_catalog") != graph.get("source_catalog") or registry_ref.get("auto_execute") is not False:
        errors.append("canonical registry has no bounded RSI evidence link")
    domain = global_ontology.get("domains", {}).get("rsi_external_evidence_research", {})
    if not isinstance(domain, dict) or domain.get("ontology") != "ontology/rsi-external-evidence-2026-12.json" or domain.get("classification") != "RESEARCH_ONLY_NOT_LIVE_TELEMETRY":
        errors.append("global ontology lacks RSI evidence domain")
    if policy.get("bounds", {}).get("auto_merge") is not False or policy.get("bounds", {}).get("unrestricted_external_actions") is not False:
        errors.append("AI singularity policy overrides human-controlled limits")
    if cl1.get("device_state", {}).get("physical_cl1_connected") is not False or cl1.get("governance", {}).get("approval_required") is not True:
        errors.append("CL1 simulator boundary violated")
    return errors


def main() -> int:
    try:
        catalog, graph = load(CATALOG), load(GRAPH)
        errors = validate(catalog, graph, load(REGISTRY),
                          load(GLOBAL), load(POLICY), load(CL1))
        if load(PUBLIC_CATALOG) != catalog or load(PUBLIC_GRAPH) != graph:
            errors.append("Published GitHub Pages evidence differs from canonical source-of-truth")
    except (ValueError, OSError, TypeError) as exc:
        print("RSI EVIDENCE GATE FAIL:", exc)
        return 1
    if errors:
        print("RSI EVIDENCE GATE FAIL")
        for error in errors:
            print(" -", error)
        return 1
    print("RSI EVIDENCE GATE PASS / 13 sourced records, 19 objects, 19 directed relations")
    print("No execution privilege, training data, AGI assertion, CL1 hardware or auto-promotion")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
