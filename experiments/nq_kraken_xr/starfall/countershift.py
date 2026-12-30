"""Read-only local evidence gate. Never invokes a service or changes access."""
import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

POLICY = Path(__file__).resolve().parents[3]/"safety-shield/policies/infrastructure-resilience.json"
ACTIONS = (
    ("telemetry", "Refresh the heartbeat and review alert response time."),
    ("identity", "Verify workload ownership, scope and credential expiration."),
    ("software", "Check the local release against an independently trusted digest and provenance."),
    ("automation", "Require human approval and isolate automation from external dispatch."),
    ("access", "Review privileges and enforce MFA for administrators."),
    ("continuity", "Test a backup restore, validate the result and measure recovery time."),
)


def unique(pairs):
    result = {}
    for k,v in pairs:
        if k in result:
            raise ValueError("duplicate field")
        result[k] = v
    return result


def read(path):
    with path.open("rb") as stream:
        raw = stream.read(1048577)
    if len(raw)>1048576:
        raise ValueError("inventory too large")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)


def age(value, now):
    stamp = datetime.fromisoformat(value.replace("Z","+00:00"))
    if stamp.tzinfo is None:
        raise ValueError("timezone required")
    return (now-stamp).total_seconds()


def verified(root, row):
    name = row["file"]
    if not isinstance(name,str) or Path(name).is_absolute() or ".." in Path(name).parts:
        return False
    path = root
    for part in Path(name).parts:
        path = path/part
        if path.is_symlink():
            return False
    if not path.is_file() or path.stat().st_size > 256*1024*1024:
        return False
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda:stream.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()==row["sha256"] and row["provenance_reviewed"] is True


def evaluate(data, root, now, policy):
    contract = policy["decision_contract"]
    if (policy["schema"]!="black-house.infrastructure-resilience.v1" or
            contract["dispatch_external_action"]!="disabled by default" or
            "human approval" not in contract["mutate"]):
        raise ValueError("incompatible policy")
    services = data["services"]
    if not isinstance(services,list) or not 1<=len(services)<=256:
        raise ValueError("expected 1 to 256 services")
    results = {}
    for service in services:
        name = service["id"]
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}",name) or name in results:
            raise ValueError("invalid or duplicate service")
        checks = (
            lambda r: 0<=age(r["observed"],now)<=300 and type(r["alert_seconds"]) is int and 0<=r["alert_seconds"]<=60,
            lambda r: isinstance(r["owner"],str) and bool(r["owner"].strip()) and r["scoped"] is True and age(r["expires"],now)<0,
            lambda r: verified(root,r),
            lambda r: r["human_approval"] is True and r["external_dispatch"] is False,
            lambda r: r["admin_mfa"] is True and r["least_privilege"] is True and 0<=age(r["reviewed"],now)<=90*86400,
            lambda r: r["restore_validated"] is True and 0<=age(r["tested"],now)<=90*86400 and
                      type(r["recovery_minutes"]) is int and type(r["target_minutes"]) is int and
                      0<=r["recovery_minutes"]<=r["target_minutes"] and r["target_minutes"]>0,
        )
        results[name] = {}
        for (key, action), check in zip(ACTIONS,checks):
            try:
                passed = check(service[key])
            except (KeyError,TypeError,ValueError,AttributeError,OSError,OverflowError):
                passed = False
            results[name][key] = "PASS" if passed else "HOLD — "+action
    ok = all(v=="PASS" for s in results.values() for v in s.values())
    return {"decision":"PASS" if ok else "HOLD", "checked_at":now.isoformat(),
            "scope":"Local evidence only. No operational authorization.", "services":results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory",type=Path)
    args = parser.parse_args()
    try:
        path = args.inventory.resolve(strict=True)
        result = evaluate(read(path),path.parent,datetime.now(timezone.utc),read(POLICY))
    except (KeyError,ValueError,TypeError,AttributeError,OSError,RecursionError,OverflowError):
        print('{"decision":"HOLD","error":"Invalid inventory or policy"}')
        return 2
    print(json.dumps(result,indent=2,ensure_ascii=False))
    return 0 if result["decision"]=="PASS" else 1


if __name__=="__main__":
    sys.exit(main())
