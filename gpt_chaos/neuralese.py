"""Offline, bounded learned semantic intent codec shared by GPT-Doug and GPT-Chaos.

This is a small statistical model, not a hidden LLM language or a weight update.
No tools, network, persistent memory, execution authority, or model calls.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from ai_killswitch import require_ai_allowed

LABELS = ("evidence", "engineering", "ontology", "planning", "recovery", "verification")
SCHEMA = "xunia/neuralese-intent/v1"
STOP = frozenset("a an the of to for in on and is it this that please with me my can you our should be".split())
TRAIN = {
    "evidence": ("research source citation", "verify evidence provenance source", "find reliable references research", "trace citation origin evidence", "compare documented sources", "evaluate source claims", "collect research references", "identify evidence attribution"),
    "engineering": ("build implement software", "write code feature", "develop application module", "implement code interface", "design software component", "create program function", "build application backend", "refactor code implementation"),
    "ontology": ("map ontology entities", "define semantic graph", "link entity relationships", "register ontology schema", "model knowledge graph", "relate objects semantic", "define ontology relationship", "classify entities graph"),
    "planning": ("plan project roadmap", "prioritize milestones tasks", "organize schedule timeline", "plan delivery sequence", "allocate project milestones", "estimate schedule resources", "outline task roadmap", "prioritize project goals"),
    "recovery": ("recover failed service", "restore backup rollback", "repair broken runtime", "recover failure restore", "restore previous checkpoint", "rollback failed deployment", "repair crash recovery", "recover backup service"),
    "verification": ("test validation assertions", "benchmark performance regression", "run unit test", "validate expected results", "measure regression checks", "test correctness accuracy", "verify test outcomes", "benchmark validation suite"),
}
# Separately authored synthetic examples; fixed seed, no external datasets.
VALID = (
    ("research evidence sources", "evidence"), ("trace reference citation", "evidence"),
    ("implement software function", "engineering"), ("build code module", "engineering"),
    ("model entity graph", "ontology"), ("ontology objects relationships", "ontology"),
    ("organize project tasks", "planning"), ("prioritize roadmap milestones", "planning"),
    ("restore backup checkpoint", "recovery"), ("repair failed runtime", "recovery"),
    ("run regression test", "verification"), ("measure benchmark accuracy", "verification"),
    ("banana bicycle garden", "unknown"), ("hello friend", "unknown"),
)
HELDOUT = (
    ("compare citation provenance", "evidence"), ("identify reliable sources", "evidence"),
    ("develop backend code", "engineering"), ("create software interface", "engineering"),
    ("register semantic relationships", "ontology"), ("link graph objects", "ontology"),
    ("estimate project timeline", "planning"), ("outline schedule sequence", "planning"),
    ("rollback broken service", "recovery"), ("repair crash restore", "recovery"),
    ("evaluate test assertions", "verification"), ("validate regression results", "verification"),
    ("winter moon picnic", "unknown"), ("violet piano ocean", "unknown"),
)


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def tokens(text):
    if not isinstance(text, str) or not 1 <= len(text) <= 1000:
        raise ValueError("Input must be 1-1000 characters")
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP][:128]


def features(words, bigrams):
    return words + [a + ":" + b for a, b in zip(words, words[1:])] if bigrams else words


@dataclass(frozen=True)
class Codec:
    alpha: float
    bigrams: bool
    counts: dict
    vocab: frozenset
    totals: dict
    model_id: str

    def encode(self, text):
        require_ai_allowed("Neuralese encoding")
        words = tokens(text)
        terms = features(words, self.bigrams)
        known = [w for w in terms if w in self.vocab]
        coverage = sum(w in self.vocab for w in words) / max(1, len(words))
        logs = []
        for label in LABELS:
            denom = self.totals[label] + self.alpha * len(self.vocab)
            logs.append(sum(math.log((self.counts[label].get(w, 0) + self.alpha) / denom) for w in known))
        peak = max(logs)
        weights = [math.exp(v - peak) for v in logs]
        total = sum(weights)
        vector = [v / total for v in weights]
        ranks = sorted(range(len(LABELS)), key=lambda i: (-vector[i], i))
        top, nxt = ranks[:2]
        reasons = []
        if coverage < 0.60 or len(set(w for w in words if w in self.vocab)) < 2:
            reasons.append("insufficient_vocabulary")
        if vector[top] < 0.55 or vector[top] - vector[nxt] < 0.18:
            reasons.append("ambiguous_intent")
        packet = {
            "schema": SCHEMA, "model_id": self.model_id,
            "labels": list(LABELS), "vector": [round(v, 10) for v in vector],
            "coverage": round(coverage, 10), "route": LABELS[top] if not reasons else "unknown",
            "warnings": reasons, "source_kind": "LEARNED_SYNTHETIC_INTENT_CODEC",
            "execution_authority": False,
        }
        packet["sha256"] = digest(packet)
        return packet


def train(alpha=1.0, bigrams=False):
    require_ai_allowed("Neuralese training")
    if alpha not in (0.25, 1.0, 2.0) or type(bigrams) is not bool:
        raise ValueError("Unsupported fixed candidate")
    counts = {label: Counter(w for line in TRAIN[label] for w in features(tokens(line), bigrams)) for label in LABELS}
    vocab = frozenset(w for c in counts.values() for w in c)
    totals = {k: sum(c.values()) for k, c in counts.items()}
    ident = digest({"train": TRAIN, "alpha": alpha, "bigrams": bigrams, "labels": LABELS, "schema": SCHEMA})
    return Codec(alpha, bigrams, counts, vocab, totals, ident)


def review(packet, known_model_ids):
    """Deterministic CHAOS critique of a data-only peer packet; never authorizes actions."""
    require_ai_allowed("Neuralese peer review")
    if not isinstance(packet, dict):
        raise ValueError("Packet must be an object")
    keys = {"schema", "model_id", "labels", "vector", "coverage", "route", "warnings", "source_kind", "execution_authority", "sha256"}
    if set(packet) != keys:
        raise ValueError("Unknown or missing fields")
    body = {k: v for k, v in packet.items() if k != "sha256"}
    if not isinstance(packet["sha256"], str) or digest(body) != packet["sha256"]:
        raise ValueError("Packet checksum mismatch")
    if packet["schema"] != SCHEMA or packet["labels"] != list(LABELS) or packet["model_id"] not in known_model_ids:
        raise ValueError("Unrecognized codec")
    if packet["source_kind"] != "LEARNED_SYNTHETIC_INTENT_CODEC" or packet["execution_authority"] is not False:
        raise ValueError("Invalid provenance or authority")
    vec = packet["vector"]
    numeric = lambda v: type(v) in (int, float) and math.isfinite(v) and 0 <= v <= 1
    if not isinstance(vec, list) or len(vec) != len(LABELS) or not all(map(numeric, vec)) or abs(sum(vec) - 1) > 1e-8:
        raise ValueError("Invalid probability vector")
    if not numeric(packet["coverage"]):
        raise ValueError("Invalid coverage")
    warning = packet["warnings"]
    if not isinstance(warning, list) or any(w not in ("ambiguous_intent", "insufficient_vocabulary") for w in warning):
        raise ValueError("Invalid warnings")
    ordered = sorted(range(len(vec)), key=lambda i: (-vec[i], i))
    a, b = ordered[:2]
    uncertain = packet["coverage"] < .60 or vec[a] < .55 or vec[a] - vec[b] < .18
    expected = "unknown" if uncertain or warning else LABELS[a]
    if packet["route"] != expected:
        raise ValueError("Inconsistent route")
    return {
        "peer": "GPT_CHAOS", "packet_sha256": packet["sha256"],
        "verdict": "DISSENT_OR_ABSTAIN" if expected == "unknown" else "FORMAT_CHECK_PASSED",
        "route": expected, "execution_authority": False,
        "note": "Checksum and structure only; neither proves origin, classification correctness, or authorization.",
    }


def evaluate(model, examples):
    require_ai_allowed("Neuralese evaluation")
    records = [(truth, model.encode(text)["route"]) for text, truth in examples]
    exact = [a == b for a, b in records]
    return {"correct": sum(exact), "count": len(records), "accuracy": sum(exact) / len(records),
            "abstentions": sum(b == "unknown" for _, b in records)}, exact


def rsi():
    """One bounded selection round. Heldout is reporting-only, not selection."""
    baseline = train(1.0, False)
    base_metrics, base_exact = evaluate(baseline, VALID)
    champion = baseline
    score = base_metrics["correct"]
    trials = []
    for alpha, bigrams in ((.25, False), (2.0, False), (.25, True), (1.0, True), (2.0, True)):
        candidate = train(alpha, bigrams)
        metrics, exact = evaluate(candidate, VALID)
        no_regression = all(not old or new for old, new in zip(base_exact, exact))
        promoted = no_regression and metrics["correct"] > score
        if promoted:
            champion, score = candidate, metrics["correct"]
        trials.append({"alpha": alpha, "bigrams": bigrams, "validation": metrics,
                       "no_baseline_regression": no_regression, "selected_at_step": promoted})
    return champion, {
        "training_examples": sum(map(len, TRAIN.values())),
        "baseline": {"validation": base_metrics, "heldout": evaluate(baseline, HELDOUT)[0]},
        "candidate_trials": trials,
        "selected": {"alpha": champion.alpha, "bigrams": champion.bigrams,
                     "model_id": champion.model_id, "validation": evaluate(champion, VALID)[0],
                     "heldout": evaluate(champion, HELDOUT)[0]},
        "selection": "VALIDATION_ONLY_NO_BASELINE_REGRESSION",
        "evaluation_scope": "small synthetic English intent benchmark; not LLM intelligence",
        "deployment": "NONE",
    }


def quantum_demo():
    """Two-qubit ideal Bell state: actual classical state-vector operations, no hardware."""
    require_ai_allowed("NQ simulated circuit")
    state = [1.0, 0.0, 0.0, 0.0]
    s = math.sqrt(.5)
    for a, b in ((0, 2), (1, 3)):
        x, y = state[a], state[b]
        state[a], state[b] = (x + y) * s, (x - y) * s
    state[2], state[3] = state[3], state[2]
    return {"mode": "CLASSICAL_STATEVECTOR_SIMULATION", "circuit": ["H(q0)", "CX(q0,q1)"],
            "probabilities": dict(zip(("00","01","10","11"), [round(x*x, 10) for x in state])),
            "quantum_hardware": False, "inference_acceleration_claim": False}


def publish_packet(packet, model, peer, state_dir, authorized=False):
    """Publish only operator-authorized, validated, minimized evidence to existing local UAP."""
    require_ai_allowed("Neuralese evidence publication")
    if authorized is not True or peer not in ("GPT_DOUG", "GPT_CHAOS"):
        raise ValueError("Explicit operator authorization required")
    path = Path(state_dir).expanduser()
    if not path.is_absolute() or not (path / "state.json").is_file():
        raise ValueError("Select an existing absolute UAP-MATRIX state directory")
    verdict = review(packet, {model.model_id})
    from uap_matrix import UAPMatrixSharedSpace

    matrix = UAPMatrixSharedSpace(state_dir=path)
    if matrix.status()["execution_authority"] != "NO_EXTERNAL_AUTHORITY_GRANTED":
        raise ValueError("Unexpected matrix authority")
    require_ai_allowed("Neuralese evidence publication")
    return matrix.publish(peer, "EVIDENCE", {"neuralese": packet, "review": verdict},
                          evidence={"source_kind": packet["source_kind"]},
                          policy_status="ADVISORY_ONLY")


def main(argv=None, peer="GPT_DOUG"):
    p = argparse.ArgumentParser(prog=peer.lower().replace("_", "-") + " neuralese")
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("benchmark", "quantum", "demo"):
        sub.add_parser(name)
    e = sub.add_parser("encode")
    e.add_argument("text", nargs="+")
    v = sub.add_parser("review")
    v.add_argument("packet", help="JSON packet as one argument; no file reads")
    u = sub.add_parser("publish")
    u.add_argument("packet", help="JSON packet as one argument")
    u.add_argument("--state-dir", required=True)
    u.add_argument("--authorized", action="store_true")
    args = p.parse_args(argv)
    try:
        require_ai_allowed("Neuralese command")
        if args.command == "quantum":
            result = quantum_demo()
        else:
            model, report = rsi()
            if args.command == "benchmark":
                result = report
            elif args.command == "encode":
                result = model.encode(" ".join(args.text))
            elif args.command in ("review", "publish"):
                if len(args.packet) > 8192:
                    raise ValueError("Packet too large")
                packet = json.loads(args.packet)
                if args.command == "review":
                    result = review(packet, {model.model_id})
                else:
                    result = publish_packet(packet, model, peer, args.state_dir, args.authorized)
            else:
                samples = ["implement software interface", "validate regression results", "violet piano ocean"]
                result = {"benchmark": report, "examples": [
                    {"packet": pkt, "chaos_review": review(pkt, {model.model_id})}
                    for pkt in (model.encode(s) for s in samples)], "quantum": quantum_demo()}
        print(json.dumps(result, indent=2))
        return 0
    except (ValueError, TypeError, KeyError, OSError) as exc:
        print(json.dumps({"error": str(exc), "execution_authority": False}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
