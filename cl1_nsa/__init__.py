"""CL1-NSA: offline, declarative cryptographic migration triage, not certification."""
from __future__ import annotations

import hashlib
import json
import re

POLICY = "cl1-cnsa2-general-purpose-v1"
MAX_BYTES = 1024 * 1024
MAX_ASSETS = 500
BASELINE = {
    "encryption": {"AES-256", "AES-256-GCM"},
    "key_establishment": {"ML-KEM-1024"},
    "signature": {"ML-DSA-87"},
    "hash": {"SHA-384", "SHA-512"},
    "firmware_signature": {"ML-DSA-87"},
}
LEGACY = {"RSA-2048", "RSA-3072", "RSA-4096", "ECDH-P384", "X25519", "ED25519",
          "ED448", "ECDSA-P384", "DH-3072", "ML-KEM-768", "ML-DSA-65",
          "AES-128", "SHA-256", "SHA-1", "MD5", "3DES", "DES"}
SPECIAL = {"LMS", "XMSS"}
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,95}\Z")
_FIELDS = {"id", "purpose", "algorithm", "criticality", "retention_years",
           "hardware_bound", "evidence", "depends_on"}


class InventoryError(ValueError):
    pass


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def _unique(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise InventoryError("duplicate JSON key")
        obj[k] = v
    return obj


def parse(raw):
    if not isinstance(raw, bytes) or len(raw) > MAX_BYTES:
        raise InventoryError("inventory exceeds 1 MiB or is not bytes")
    try:
        return json.loads(raw, object_pairs_hook=_unique)
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise InventoryError("invalid inventory JSON") from exc


def _identifier(value):
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise InventoryError("invalid identifier")
    return value


def _validate(inventory):
    if not isinstance(inventory, dict) or set(inventory) != {"version", "assets"}:
        raise InventoryError("expected version and assets")
    if type(inventory["version"]) is not int or inventory["version"] != 1:
        raise InventoryError("unsupported inventory version")
    assets = inventory["assets"]
    if not isinstance(assets, list) or not 1 <= len(assets) <= MAX_ASSETS:
        raise InventoryError("expected 1..500 assets")
    by_id = {}
    for a in assets:
        if not isinstance(a, dict) or set(a) != _FIELDS:
            raise InventoryError("invalid asset fields")
        ident = _identifier(a["id"])
        if ident in by_id:
            raise InventoryError("duplicate asset id")
        if not isinstance(a["purpose"], str) or a["purpose"] not in BASELINE:
            raise InventoryError("invalid purpose")
        _identifier(a["algorithm"])
        if not isinstance(a["criticality"], str) or a["criticality"] not in ("low", "medium", "high"):
            raise InventoryError("invalid criticality")
        if type(a["retention_years"]) is not int or not 0 <= a["retention_years"] <= 100:
            raise InventoryError("invalid retention")
        if type(a["hardware_bound"]) is not bool:
            raise InventoryError("invalid hardware flag")
        if not isinstance(a["evidence"], str) or a["evidence"] not in ("declared", "unknown"):
            raise InventoryError("evidence is declared or unknown, never independently verified")
        if not isinstance(a["depends_on"], list) or len(a["depends_on"]) > MAX_ASSETS:
            raise InventoryError("invalid dependencies")
        deps = [_identifier(d) for d in a["depends_on"]]
        if ident in deps or len(set(deps)) != len(deps):
            raise InventoryError("invalid self or duplicate dependency")
        by_id[ident] = a
    for a in assets:
        if any(d not in by_id for d in a["depends_on"]):
            raise InventoryError("missing dependency")
    pending = set(by_id)
    done = set()
    while pending:
        ready = {i for i in pending if set(by_id[i]["depends_on"]) <= done}
        if not ready:
            raise InventoryError("dependency cycle")
        pending -= ready
        done |= ready
    return by_id


def assess(inventory):
    by_id = _validate(inventory)
    results = {}
    for ident, a in sorted(by_id.items()):
        purpose, alg = a["purpose"], a["algorithm"].upper()
        if a["evidence"] == "unknown":
            state, action = "unknown", "Obtain algorithm and implementation evidence"
        elif alg in BASELINE[purpose]:
            state, action = "target_match", "Verify deployed protocol, key custody and validation"
        elif purpose == "firmware_signature" and alg in SPECIAL:
            state, action = "review", "Review stateful signature parameters and deployment constraints"
        elif alg in LEGACY:
            state, action = "migration", "Plan migration to purpose-specific target"
        else:
            state, action = "review", "Review unsupported or hybrid suite with a security engineer"
        score = {"target_match": 0, "unknown": 40, "review": 30, "migration": 50}[state]
        if state != "target_match":
            score += {"low": 0, "medium": 10, "high": 20}[a["criticality"]]
            score += 20 if a["hardware_bound"] else 0
            score += min(a["retention_years"], 10)
        results[ident] = {"id": ident, "purpose": purpose, "algorithm": alg,
                          "state": state, "priority_score": score, "action": action,
                          "target_algorithms": sorted(BASELINE[purpose]),
                          "depends_on": sorted(a["depends_on"])}
    # Propagate dependency readiness in topological order, without declaring compliance.
    pending = set(results)
    done = set()
    while pending:
        for ident in sorted(pending):
            row = results[ident]
            if not set(row["depends_on"]) <= done:
                continue
            blockers = [d for d in row["depends_on"]
                        if results[d]["state"] != "target_match" or results[d]["dependency_blockers"]]
            row["dependency_blockers"] = blockers
            if blockers:
                row["priority_score"] = max(row["priority_score"], 35)
            done.add(ident)
            pending.remove(ident)
    rows = sorted(results.values(), key=lambda r: (-r["priority_score"], r["id"]))
    counts = {s: sum(r["state"] == s for r in rows)
              for s in ("target_match", "migration", "review", "unknown")}
    return {"engine": "CL1-NSA", "policy": POLICY, "assessment_type": "declaration_only",
            "certified": False, "input_sha512": hashlib.sha512(canonical(inventory)).hexdigest(),
            "counts": counts, "assets": rows,
            "dependency_edges": [{"from": r["id"], "to": d, "type": "depends_on"}
                                 for r in rows for d in r["depends_on"]]}


def demo():
    def asset(ident, purpose, alg, criticality="high", retention=10, hardware=False,
              evidence="declared", deps=()):
        return dict(id=ident, purpose=purpose, algorithm=alg, criticality=criticality,
                    retention_years=retention, hardware_bound=hardware, evidence=evidence,
                    depends_on=list(deps))
    return {"version": 1, "assets": [
        asset("demo-legacy-kem", "key_establishment", "X25519"),
        asset("demo-firmware", "firmware_signature", "RSA-3072", hardware=True),
        asset("demo-storage", "encryption", "AES-256-GCM", deps=("demo-legacy-kem",)),
        asset("demo-signature", "signature", "ML-DSA-87"),
        asset("demo-unknown", "hash", "unknown", evidence="unknown"),
        asset("demo-hybrid", "key_establishment", "ML-KEM-1024+P-384".replace("+", "-")),
    ]}
