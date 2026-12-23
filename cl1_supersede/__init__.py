"""CL1 SUPERSEDE: offline retrospective evidence review, not an optimizer."""
from __future__ import annotations

import hashlib
import json
import math
import re
import statistics

MAX_BYTES = 1024 * 1024
MAX_REPORTS = 100
_HEX = re.compile(r"[0-9a-f]{64}\Z")
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,95}\Z")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def unique(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError("duplicate JSON field")
        out[k] = v
    return out


def parse(raw):
    if len(raw) > MAX_BYTES:
        raise ValueError("input too large")
    return json.loads(raw, object_pairs_hook=unique)


def _samples(items):
    if not isinstance(items, list) or not 3 <= len(items) <= 5:
        raise ValueError("three to five repeated samples required")
    for m in items:
        if not isinstance(m, dict) or set(m) != {"quality", "regressions", "security_ok"}:
            raise ValueError("invalid metrics")
        q = m["quality"]
        if type(q) not in (int, float) or not 0 <= q <= 1 or not math.isfinite(q):
            raise ValueError("invalid quality")
        if type(m["regressions"]) is not int or m["regressions"] < 0:
            raise ValueError("invalid regression count")
        if type(m["security_ok"]) is not bool:
            raise ValueError("invalid security status")
    return [m["quality"] for m in items]


def review(record):
    """Conservative descriptive comparison of operator-supplied evidence."""
    fields = {"id", "evaluator_sha256", "baseline_sha256", "candidate_sha256",
              "baseline_samples", "candidate_samples"}
    if not isinstance(record, dict) or set(record) != fields:
        raise ValueError("invalid record fields")
    if not isinstance(record["id"], str) or not _ID.fullmatch(record["id"]):
        raise ValueError("invalid record id")
    for k in ("evaluator_sha256", "baseline_sha256", "candidate_sha256"):
        if not isinstance(record[k], str) or not _HEX.fullmatch(record[k]):
            raise ValueError("invalid digest")
    if record["baseline_sha256"] == record["candidate_sha256"]:
        raise ValueError("candidate and baseline must be distinct")
    a, b = _samples(record["baseline_samples"]), _samples(record["candidate_samples"])
    if len(a) != len(b):
        raise ValueError("sample counts must match")
    gain = statistics.median(b) - statistics.median(a)
    separation = min(b) - max(a)
    all_samples = record["baseline_samples"] + record["candidate_samples"]
    if any(not m["security_ok"] or m["regressions"] for m in all_samples):
        decision = "REJECT_SECURITY_OR_REGRESSION"
    elif max(a)-min(a) > 0.015 or max(b)-min(b) > 0.015:
        decision = "REJECT_UNSTABLE"
    elif separation < 0.01 - 1e-12:
        decision = "INSUFFICIENT_SEPARATION"
    else:
        decision = "REVIEW_REQUIRED"
    return {"id": record["id"], "record_sha256": digest(record),
            "evaluator_sha256": record["evaluator_sha256"],
            "baseline_sha256": record["baseline_sha256"],
            "candidate_sha256": record["candidate_sha256"],
            "baseline_median": statistics.median(a), "candidate_median": statistics.median(b),
            "median_gain": round(gain, 8), "worst_case_separation": round(separation, 8),
            "decision": decision, "evidence_verified": False, "promotion": False}


def summarize(records):
    if not isinstance(records, list) or not 1 <= len(records) <= MAX_REPORTS:
        raise ValueError("expected 1..100 records")
    rows = [review(r) for r in records]
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("duplicate experiment id")
    seen = set()
    for r in rows:
        key = (r["evaluator_sha256"], r["baseline_sha256"], r["candidate_sha256"])
        if key in seen:
            raise ValueError("duplicate comparison; do not cherry-pick repeated trials")
        seen.add(key)
    return {"engine": "CL1-SUPERSEDE", "mode": "retrospective-declared-evidence",
            "automatic_promotion": False, "ledger_sha256": digest(records),
            "records": rows, "review_required": sum(r["decision"] == "REVIEW_REQUIRED" for r in rows)}


def demo():
    def samples(q):
        return [{"quality": x, "regressions": 0, "security_ok": True} for x in q]
    a = {"id": "synthetic-1", "evaluator_sha256": "a"*64,
         "baseline_sha256": "b"*64, "candidate_sha256": "c"*64,
         "baseline_samples": samples([.60,.601,.602]),
         "candidate_samples": samples([.64,.641,.642])}
    b = {**a, "id": "synthetic-2", "candidate_sha256": "d"*64,
         "candidate_samples": samples([.60,.601,.602])}
    return [a,b]
