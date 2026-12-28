#!/usr/bin/env python3
"""XUNIA SKYDIVE bridge: bounded, read-only, pseudonymized topology evidence."""
from __future__ import annotations
import argparse, collections, datetime, hashlib, hmac, ipaddress, json, os, re, sys, time
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler
from urllib.error import HTTPError, URLError

SCHEMA = "gpt-doug-llm/skydive-snapshot/v1"
MAX_RESPONSE = 4 * 1024 * 1024
NODE_TYPES = frozenset("host device netns interface bridge ovsbridge ovsport container pod k8s_pod k8s_node k8s_namespace veth bond vlan vxlan gre geneve tun tap dummy port switch router".split())
REL_TYPES = frozenset(("ownership", "layer2", "layer3", "network", "membership", "connected"))
PROTOCOLS = frozenset("Ethernet IPv4 IPv6 TCP UDP ICMPv4 ICMPv6 ARP GRE VXLAN Geneve GENEVE MPLS SCTP DNS".split())
QUERIES = {"nodes": "G.V()", "edges": "G.E()", "flows": "G.Flows()"}
FIELDS = {
    "nodes": {"ID", "Host", "Metadata", "CreatedAt", "UpdatedAt", "DeletedAt", "Revision", "Origin"},
    "edges": {"ID", "Parent", "Child", "Metadata", "Host", "CreatedAt", "UpdatedAt", "DeletedAt", "Revision", "Origin"},
    "flows": {"UUID", "TrackingID", "L3TrackingID", "ANodeTID", "BNodeTID", "NodeTID", "LayersPath", "Metric", "LastUpdateMetric", "Start", "Last", "Link", "Network", "Transport", "Application", "ParentUUID", "CaptureID"},
}

class Refused(ValueError): pass
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise Refused("Analyzer redirects are not permitted")

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def loopback_base(value):
    u = urlsplit(value)
    try:
        host = ipaddress.ip_address(u.hostname or "")
        port = u.port
    except ValueError:
        raise Refused("Use an explicit loopback IP and port (e.g. http://127.0.0.1:8082)")
    if not host.is_loopback or u.scheme not in ("http", "https") or not port or u.username or u.password or u.path not in ("", "/") or u.query or u.fragment:
        raise Refused("Only an explicit loopback analyzer URL is allowed; no credentials, path or redirect")
    return f"{u.scheme}://{u.netloc}"

def id_for(key, domain, value):
    if not isinstance(value, str) or not 0 < len(value) <= 512:
        raise Refused("Invalid source identifier")
    return domain + ":" + hmac.new(key, (domain + "\0" + value).encode(), hashlib.sha256).hexdigest()[:32]

def typed(value, allowed):
    return value if isinstance(value, str) and value in allowed else "other"

def query(base, kind, limit):
    # The remote adapter never executes caller-provided Gremlin or writes configuration.
    base = loopback_base(base)
    if kind not in QUERIES or type(limit) is not int or not 1 <= limit <= 1000:
        raise Refused("Unsupported bounded query")
    request = Request(base + "/api/topology", data=json.dumps({"GremlinQuery": QUERIES[kind] + f".Limit({limit})"}).encode(),
                      headers={"Content-Type": "application/json", "Accept": "application/json"}, method="POST")
    opener = build_opener(ProxyHandler({}), NoRedirect())
    with opener.open(request, timeout=10) as response:
        if response.status != 200:
            raise Refused("Analyzer did not return success")
        raw = response.read(MAX_RESPONSE + 1)
    if len(raw) > MAX_RESPONSE:
        raise Refused("Analyzer response exceeds safety limit")
    items = json.loads(raw)
    if not isinstance(items, list) or len(items) > limit or not all(isinstance(i, dict) for i in items):
        raise Refused("Unexpected analyzer response shape")
    return items

def number(value):
    # Counters missing or invalid stay null; no fabricated zeros.
    return value if type(value) is int and 0 <= value <= 2**63-1 else None

def normalize(raw, key, source, limit, scope='synthetic-fixture'):
    if not isinstance(key, bytes) or len(key) < 32:
        raise Refused("At least 32 bytes of local pseudonymization secret are required")
    if source not in ("SYNTHETIC", "AUTHORIZED_LOOPBACK_ANALYZER") or type(limit) is not int or not 1 <= limit <= 1000:
        raise Refused("Invalid source or sample bounds")
    entities, links, flows = [], [], []
    unknown = {}
    # Only structural fingerprints and counts are exported for unfamiliar fields.
    for kind, items in raw.items():
        if kind not in QUERIES or not isinstance(items, list) or len(items) > limit or not all(isinstance(i, dict) for i in items):
            raise Refused("Malformed or oversized sample")
        keys = {field for item in items for field in item if field not in FIELDS[kind]}
        unknown[kind] = {"count": len(keys), "fingerprints": sorted(id_for(key, "field", field) for field in keys)}
    if not {"nodes", "edges"} <= raw.keys():
        raise Refused("Topology samples must include nodes and edges")
    for node in raw["nodes"]:
        meta = node.get("Metadata")
        if not isinstance(meta, dict): raise Refused("Node metadata must be an object")
        entities.append({"id": id_for(key, "node", node.get("ID")), "kind": typed(meta.get("Type"), NODE_TYPES)})
    ids = {n["id"] for n in entities}
    if len(ids) != len(entities): raise Refused("Duplicate node identities")
    edge_ids = set()
    omitted_edges = 0
    for edge in raw["edges"]:
        meta = edge.get("Metadata")
        if not isinstance(meta, dict): raise Refused("Edge metadata must be an object")
        eid = id_for(key, "edge", edge.get("ID"))
        if eid in edge_ids: raise Refused("Duplicate edge identities")
        edge_ids.add(eid)
        a, b = id_for(key, "node", edge.get("Parent")), id_for(key, "node", edge.get("Child"))
        if a not in ids or b not in ids:
            omitted_edges += 1
            continue
        links.append({"id": eid, "parent": a, "child": b, "relation": typed(meta.get("RelationType"), REL_TYPES)})
    flow_ids = set()
    for flow in raw.get("flows", []):
        fid = id_for(key, "flow", flow.get("UUID"))
        if fid in flow_ids: raise Refused("Duplicate flow identities")
        flow_ids.add(fid)
        metric = flow.get("Metric")
        metric = metric if isinstance(metric, dict) else {}
        layers = flow.get("LayersPath")
        path = [typed(v, PROTOCOLS) for v in layers.split("/")[:16]] if isinstance(layers, str) else []
        flows.append({"id": fid, "protocols": path,
                      "counters": {c: number(metric.get(c)) for c in ("ABBytes", "BABytes", "ABPackets", "BAPackets")}})
    nodes = sorted(entities, key=lambda x: x["id"])
    links.sort(key=lambda x: x["id"])
    flows.sort(key=lambda x: x["id"])
    snapshot = {"schema": SCHEMA, "source": source, "retrieved_at": now(), "sample_limit": limit,
                "sample_status": "BOUNDED_NON_ATOMIC_SAMPLE", "key_id": id_for(key, "key", "snapshot-v1"),
                "scope_id": id_for(key, "scope", scope),
                "possibly_truncated": {kind: len(items) == limit for kind, items in raw.items()},
                "nodes": nodes, "edges": links, "flows": flows, "flows_requested": "flows" in raw,
                "omitted_edges": omitted_edges, "unrecognized_fields": unknown,
                "summary": {"node_types": dict(collections.Counter(n["kind"] for n in nodes)),
                            "edge_types": dict(collections.Counter(e["relation"] for e in links)),
                            "node_count": len(nodes), "edge_count": len(links), "flow_count": len(flows)},
                "provenance": {"upstream": "https://skydive.network/documentation/api", "transformation": "allowlist+hmac",
                               "payloads_exported": False, "identity_literals_exported": False}}
    snapshot["sha256"] = digest(snapshot)
    return snapshot

def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()

def checked_snapshot(data):
    if not isinstance(data, dict) or data.get("schema") != SCHEMA or not isinstance(data.get("sha256"), str):
        raise Refused("Unsupported snapshot")
    fields = {k:v for k,v in data.items() if k != "sha256"}
    if not hmac.compare_digest(data["sha256"], digest(fields)):
        raise Refused("Snapshot checksum mismatch")
    return data

def compare(previous, current):
    for data in (previous, current): checked_snapshot(data)
    if previous["key_id"] != current["key_id"] or previous["source"] != current["source"] or previous["scope_id"] != current["scope_id"]:
        raise Refused("Snapshot identities or provenance are not comparable")
    result = {}
    for kind in ("nodes", "edges", "flows"):
        if kind == "flows" and not (previous["flows_requested"] and current["flows_requested"]):
            result[kind] = {"state": "NOT_COMPARABLE"}; continue
        a, b = ({i["id"]: i for i in s[kind]} for s in (previous, current))
        result[kind] = {"newly_observed": len(b.keys()-a.keys()), "not_observed_again": len(a.keys()-b.keys()),
                        "changed_observations": sum(a[k] != b[k] for k in a.keys() & b.keys())}
    drift = previous["unrecognized_fields"] != current["unrecognized_fields"]
    return {"schema": "gpt-doug-llm/skydive-diff/v1", "source": current["source"], "previous": previous["sha256"],
            "current": current["sha256"], "comparison": result, "schema_drift": drift,
            "recommendation": "REVIEW_SCHEMA_IN_SANDBOX" if drift else "REVIEW_OBSERVATION_CHANGES",
            "authority": "NO_AUTOMATIC_ACTION", "warning": "Absence from samples is not deletion, outage, or an attack."}

def demo():
    return {"nodes": [{"ID":"demo-host", "Metadata":{"Type":"host"}}, {"ID":"demo-if", "Metadata":{"Type":"interface"}},
                      {"ID":"demo-pod", "Metadata":{"Type":"pod"}}],
            "edges":[{"ID":"e1","Parent":"demo-host","Child":"demo-if","Metadata":{"RelationType":"ownership"}},
                     {"ID":"e2","Parent":"demo-if","Child":"demo-pod","Metadata":{"RelationType":"layer2"}}],
            "flows":[{"UUID":"demo-flow","LayersPath":"Ethernet/IPv4/TCP","Metric":{"ABBytes":1200,"BABytes":800,"ABPackets":12,"BAPackets":8}}]}

def read_json(path):
    with Path(path).open("rb") as f: raw = f.read(MAX_RESPONSE+1)
    if len(raw) > MAX_RESPONSE: raise Refused("Snapshot exceeds read limit")
    return json.loads(raw)

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    d = sub.add_parser("demo"); d.add_argument("--variant", choices=("base","changed"), default="base")
    r = sub.add_parser("observe"); r.add_argument("--analyzer", required=True); r.add_argument("--authorized", action="store_true")
    r.add_argument("--scope", required=True, help="stable local label for this distinct authorized analyzer"); r.add_argument("--flows", action="store_true"); r.add_argument("--limit", type=int, default=250); r.add_argument("--cycles", type=int, default=1); r.add_argument("--interval", type=int, default=10)
    v = sub.add_parser("compare"); v.add_argument("previous"); v.add_argument("current")
    sub.add_parser("catalog")
    args = p.parse_args(argv)
    if args.action == "catalog":
        out = read_json(Path(__file__).with_name("capabilities.json"))
    elif args.action == "demo":
        raw = demo()
        if args.variant == "changed":
            raw["nodes"].append({"ID":"demo-bridge","Metadata":{"Type":"bridge"},"FutureField":"synthetic"})
        out = normalize(raw, b"DEMO ONLY -- never use as a live secret" * 2, "SYNTHETIC", 250)
    elif args.action == "compare":
        out = compare(read_json(args.previous), read_json(args.current))
    else:
        if not args.authorized: raise Refused("Explicit operator authorization required")
        if not 1 <= args.limit <= 1000: raise Refused("Limit must be 1–1000")
        if not 1 <= args.cycles <= 10 or not 5 <= args.interval <= 60: raise Refused("Cycles 1–10; interval 5–60 seconds")
        base = loopback_base(args.analyzer)
        try: key = bytes.fromhex(os.environ.get("XUNIA_SKYDIVE_KEY", ""))
        except ValueError: raise Refused("XUNIA_SKYDIVE_KEY must be hex")
        if len(key) < 32: raise Refused("Set a persistent local 32-byte hex XUNIA_SKYDIVE_KEY; never commit it")
        kinds = ["nodes", "edges"] + (["flows"] if args.flows else [])
        previous = None
        for index in range(args.cycles):
            out = normalize({k:query(base,k,args.limit) for k in kinds}, key, "AUTHORIZED_LOOPBACK_ANALYZER", args.limit, args.scope)
            if args.cycles > 1:
                print(json.dumps({"cycle":index+1,"snapshot":out,"change":compare(previous,out) if previous else None},sort_keys=True,allow_nan=False),flush=True)
                previous=out
                if index + 1 < args.cycles: time.sleep(args.interval)
        if args.cycles > 1: return 0
    print(json.dumps(out, indent=2, sort_keys=True, allow_nan=False))
    return 0

if __name__ == "__main__":
    try: raise SystemExit(main())
    except (Refused, OSError, ValueError, KeyError, TypeError, URLError) as exc:
        # No raw analyzer response, topology payload, or secret in error output.
        print(f"SKYDIVE STOP: {exc if isinstance(exc, Refused) else type(exc).__name__}", file=sys.stderr)
        raise SystemExit(1)
