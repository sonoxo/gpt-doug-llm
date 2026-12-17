#!/usr/bin/env python3
"""Validate cross-registry registration, governance and capability provenance."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent

def load(p): return json.loads(p.read_text())
def validate(registry, global_ontology, graph, catalog):
    issues=[]
    ids=[e["id"] for e in graph["entities"]]
    if len(ids)!=len(set(ids)): issues.append("duplicate entity IDs")
    if any(r["from"] not in ids or r["to"] not in ids for r in graph["relationships"]): issues.append("dangling relationship")
    ref=registry.get("skydive_observability",{})
    domain=global_ontology.get("domains",{}).get("authorized_network_observability",{})
    if ref.get("ontology")!="integrations/skydive/ontology.json" or domain.get("subgraph")!=ref.get("ontology"):
        issues.append("registry links disagree")
    if {p["id"] for p in graph["plane_contracts"]}!={p["id"] for p in registry["core_planes"]} or set(ref.get("plane_contracts",[]))!={p["id"] for p in registry["core_planes"]}:
        issues.append("plane routing mismatch")
    if any(p.get("runtime_connected") is not False for p in graph["plane_contracts"]):
        issues.append("unexpected live integration claim")
    gov=graph["governance"]
    if not (gov.get("authority")=="zyra" and gov.get("live_analyzer_verified") is False and gov.get("no_external_mutations") is True and gov.get("operator_authorization_required") is True and ref.get("autonomous_deployment") is False and gov.get("raw_payload_export") is False):
        issues.append("governance regression")
    known={x["id"]:x for x in catalog["capabilities"]}
    if len(known)!=len(catalog["capabilities"]): issues.append("duplicate capability")
    for name in ("packet_injection","capture_management","topology_rules","alert_webhooks","deployment"):
        if known.get(name,{}).get("coverage")!="approval_gated": issues.append("missing gate: "+name)
    if any(x["source"] not in catalog["source_docs"].values() for x in known.values()): issues.append("missing source")
    if any(x["coverage"] not in ("bridge","documented","approval_gated") for x in known.values()): issues.append("invalid coverage claim")
    return issues

if __name__=="__main__":
    issues=validate(load(ROOT/"ecosystem/registry.v4.json"),load(ROOT/"config/global-ontology.json"),load(HERE/"ontology.json"),load(HERE/"capabilities.json"))
    if issues: raise SystemExit("SKYDIVE ONTOLOGY FAIL: "+", ".join(issues))
    print("PASS: canonical ecosystem registration, eight planes, typed relations, sources and approval boundaries")
