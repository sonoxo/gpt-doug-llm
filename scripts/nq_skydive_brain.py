#!/usr/bin/env python3
"""SKYDIVE BRAIN: bounded graph evidence -> Neuralese -> CHAOS review.

Read-only, operator-controlled local snapshots. No automatic execution or
live queries here; use the governed Skydive adapter separately.
"""
from __future__ import annotations

import argparse
import collections
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "gpt_chaos"))
import neuralese as nq
from ai_killswitch import require_ai_allowed
from integrations.skydive import skydive_observe as sd

VERSION = "xunia/skydive-brain/v1"
TOP_KEYS = frozenset(("schema","source","retrieved_at","sample_limit","sample_status",
                      "key_id","scope_id","possibly_truncated","nodes","edges","flows",
                      "flows_requested","omitted_edges","unrecognized_fields","summary",
                      "provenance","sha256"))
COUNTERS = ("ABBytes","BABytes","ABPackets","BAPackets")
PROPOSALS = {
    "ONTOLOGY_MAP": "map ontology entities",
    "EVIDENCE_REVIEW": "trace citation provenance",
    "VALIDATION_REVIEW": "verify test outcomes",
}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def id_valid(value, domain):
    return isinstance(value, str) and re.fullmatch(domain + r":[0-9a-f]{32}", value) is not None

def counter_ok(v):
    return v is None or (type(v) is int and 0 <= v <= 2**63-1)

def checked(data):
    require(isinstance(data, dict) and data.keys() == TOP_KEYS, "Unexpected snapshot fields")
    sd.checked_snapshot(data)
    require(data["source"] in ("SYNTHETIC","AUTHORIZED_LOOPBACK_ANALYZER"), "Unknown source")
    require(data["sample_status"] == "BOUNDED_NON_ATOMIC_SAMPLE", "Unknown sample status")
    require(id_valid(data["key_id"], "key") and id_valid(data["scope_id"], "scope"), "Invalid scope")
    require(isinstance(data["retrieved_at"], str), "Invalid timestamp")
    stamp = datetime.datetime.fromisoformat(data["retrieved_at"])
    require(stamp.tzinfo is not None, "Timestamp must include timezone")
    limit = data["sample_limit"]
    require(type(limit) is int and 1 <= limit <= 1000, "Invalid limit")
    require(type(data["flows_requested"]) is bool, "Invalid flow flag")
    kinds = ("nodes","edges","flows") if data["flows_requested"] else ("nodes","edges")
    for kind in ("nodes","edges","flows"):
        require(isinstance(data[kind],list) and len(data[kind]) <= limit,"Invalid collection")
    require(data["flows_requested"] or not data["flows"], "Unexpected flows")
    require(type(data["omitted_edges"]) is int and 0 <= data["omitted_edges"] <= limit and
            data["omitted_edges"] + len(data["edges"]) <= limit, "Invalid omitted edge count")
    for field in ("possibly_truncated","unrecognized_fields"):
        require(isinstance(data[field],dict) and set(data[field]) == set(kinds),"Invalid collection metadata")
    for kind in kinds:
        raw_count = len(data[kind]) + (data["omitted_edges"] if kind == "edges" else 0)
        require(type(data["possibly_truncated"][kind]) is bool and
                data["possibly_truncated"][kind] == (raw_count == limit), "Inconsistent sample bounds")
        meta = data["unrecognized_fields"][kind]
        require(isinstance(meta,dict) and set(meta) == {"count","fingerprints"}, "Invalid unknown-field evidence")
        fp = meta["fingerprints"]
        require(isinstance(fp,list) and len(fp) <= 10000 and type(meta["count"]) is int and
                meta["count"] == len(fp) and all(id_valid(v,"field") for v in fp) and
                len(set(fp)) == len(fp), "Invalid field fingerprints")
    ids = {}
    shapes = {"nodes": {"id","kind"}, "edges":{"id","parent","child","relation"},
              "flows":{"id","protocols","counters"}}
    domains = {"nodes":"node","edges":"edge","flows":"flow"}
    for kind in domains:
        items = data[kind]
        require(all(isinstance(x,dict) and set(x) == shapes[kind] and
                    id_valid(x["id"],domains[kind]) for x in items),"Invalid entity records")
        ids[kind] = {x["id"] for x in items}
        require(len(ids[kind]) == len(items),"Duplicate identity")
    require(all(x["kind"] in sd.NODE_TYPES | {"other"} for x in data["nodes"]), "Invalid node kind")
    require(all(x["relation"] in sd.REL_TYPES | {"other"} and x["parent"] in ids["nodes"] and
                x["child"] in ids["nodes"] for x in data["edges"]), "Invalid edge reference")
    for flow in data["flows"]:
        p, c = flow["protocols"], flow["counters"]
        require(isinstance(p,list) and len(p)<=16 and all(v in sd.PROTOCOLS | {"other"} for v in p),
                "Invalid protocol metadata")
        require(isinstance(c,dict) and set(c)==set(COUNTERS) and all(counter_ok(v) for v in c.values()),
                "Invalid counters")
    summary = {"node_count":len(data["nodes"]),"edge_count":len(data["edges"]),
               "flow_count":len(data["flows"]),
               "node_types":dict(collections.Counter(x["kind"] for x in data["nodes"])),
               "edge_types":dict(collections.Counter(x["relation"] for x in data["edges"]))}
    require(data["summary"] == summary, "Incorrect summary")
    require(data["provenance"] == {"upstream":"https://skydive.network/documentation/api",
            "transformation":"allowlist+hmac","payloads_exported":False,"identity_literals_exported":False},
            "Unexpected provenance")
    return summary

def analyze(current, previous=None):
    require_ai_allowed("SKYDIVE Brain analysis")
    summary = checked(current)
    change = None
    if previous is not None:
        checked(previous)
        require(datetime.datetime.fromisoformat(previous["retrieved_at"]) <=
                datetime.datetime.fromisoformat(current["retrieved_at"]), "Snapshots out of order")
        change = sd.compare(previous,current)
    capped = any(current["possibly_truncated"].values())
    unknown = sum(v["count"] for v in current["unrecognized_fields"].values())
    flags = []
    if capped: flags.append("POSSIBLY_TRUNCATED")
    if current["omitted_edges"]: flags.append("EDGE_REFERENCES_OMITTED")
    if unknown: flags.append("UNKNOWN_SCHEMA_FIELDS")
    if change and change["schema_drift"]: flags.append("SCHEMA_DRIFT")
    if change and any(x.get("not_observed_again",0) for x in change["comparison"].values()):
        flags.append("OBSERVATIONS_NOT_REPEATED")
    keys = ["ONTOLOGY_MAP","VALIDATION_REVIEW"]
    if flags: keys.insert(0,"EVIDENCE_REVIEW")
    model, benchmark = nq.rsi()
    proposals = []
    for name in keys:
        packet = model.encode(PROPOSALS[name])
        verdict = nq.review(packet,{model.model_id})
        proposals.append({"proposal":name,"neuralese":packet,"chaos_review":verdict})
    return {"schema":VERSION,"source":current["source"],"source_assertion":"NOT_AUTHENTICATED_BY_CHECKSUM",
            "sample_status":current["sample_status"],"snapshot_sha256":current["sha256"],
            "summary":summary,"unknown_field_count":unknown,"flags":flags,"comparison":change,
            "proposals":proposals,"rsi":benchmark,"quantum":nq.quantum_demo(),
            "execution_authority":False,"deployment":"NONE",
            "warning":"Observations are bounded, not proof of an outage, attack, or complete inventory."}

def ascii_report(r):
    s,b=r["summary"],r["rsi"]
    v1,v2=b["baseline"]["validation"],b["selected"]["validation"]
    lines=["+"+"="*76+"+",
           " XUNIA / GPT-DOUG // SKYDIVE BRAIN [NQ]",
           " SOURCE: "+r["source"]+" | ADVISORY ONLY",
           "-"*78,
           "                .------- SKYDIVE GRAPH -------.",
           f"               /  NODES {s['node_count']:4}  EDGES {s['edge_count']:4}      \\",
           "              '---------------+---------------'",
           "                              |",
           "            [N / NEURALESE]--[NQ]--[Q / SIMULATION]",
           "                              |",
           "                      [CHAOS REVIEW]",
           "                              |",
           "                   [ZYRA / REVIEW ONLY]",
           "-"*78,
           " SAMPLE: "+r["sample_status"],
           f" FLOW OBSERVATIONS: {s['flow_count']}   UNKNOWN FIELD COUNT: {r['unknown_field_count']}",
           f" RSI: {v1['correct']}/{v1['count']} -> {v2['correct']}/{v2['count']} (synthetic validation)"]
    lines.extend(" ! "+f for f in r["flags"])
    if r["comparison"]:
        for kind,item in r["comparison"]["comparison"].items():
            if "state" in item: lines.append(f" {kind.upper()}: NOT COMPARABLE")
            else: lines.append(f" {kind.upper()}: +{item['newly_observed']} newly seen / {item['not_observed_again']} not seen again / {item['changed_observations']} changed")
    for p in r["proposals"]:
        lines.append(f" {p['proposal']:<20} -> {p['neuralese']['route'].upper():<12} / {p['chaos_review']['verdict']}")
    lines+=["-"*78," NO AUTOMATIC ACTION / NO NETWORK ACCESS / NO MODEL WEIGHT CHANGES",
           " Q: CLASSICAL STATE-VECTOR SIMULATION","+"+"="*76+"+"]
    return "\n".join(lines)

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json",action="store_true",help="emit machine-readable report")
    actions=parser.add_subparsers(dest="action",required=True)
    actions.add_parser("demo",help="run original adapter synthetic base/changed sample")
    a=actions.add_parser("analyze",help="analyze operator-selected local snapshot")
    a.add_argument("current"); a.add_argument("--previous")
    args=parser.parse_args(argv)
    try:
        require_ai_allowed("SKYDIVE Brain command")
        if args.action=="demo":
            key=b"DEMO ONLY -- never use as a live secret"*2
            base=sd.normalize(sd.demo(),key,"SYNTHETIC",250)
            raw=sd.demo()
            raw["nodes"].append({"ID":"demo-bridge","Metadata":{"Type":"bridge"},"FutureField":"synthetic"})
            current=sd.normalize(raw,key,"SYNTHETIC",250)
            r=analyze(current,base)
        else:
            r=analyze(sd.read_json(args.current),sd.read_json(args.previous) if args.previous else None)
        print(json.dumps(r,sort_keys=True,indent=2) if args.json else ascii_report(r))
    except (OSError,ValueError,TypeError,KeyError,OverflowError) as exc:
        # Never print arbitrary snapshot fields or paths.
        print("SKYDIVE BRAIN STOP: "+ type(exc).__name__,file=sys.stderr)
        return 2
    return 0

if __name__=="__main__":
    raise SystemExit(main())
