#!/usr/bin/env python3
"""Public-only simulation manifest preflight. Not a runtime sandbox or certification."""
import argparse
import hashlib
import json
from pathlib import Path

def validate(manifest, root):
    errors = []
    if not isinstance(manifest, dict):
        return ["manifest must be an object"]
    if manifest.get("data_classification") not in ("public", "synthetic"):
        errors.append("data must be public or synthetic")
    for key in ("network_access", "physical_control", "production_access", "autonomous_deployment"):
        if manifest.get(key) is not False:
            errors.append(key + " must explicitly be false")
    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, list) or not artifacts:
        return errors + ["at least one artifact with provenance is required"]
    root = root.resolve()
    for artifact in artifacts:
        if not isinstance(artifact, dict):
            errors.append("invalid artifact")
            continue
        if any(not isinstance(artifact.get(k), str) or not artifact[k].strip()
               for k in ("path", "source", "license", "sha256")):
            errors.append("artifact missing provenance or digest")
            continue
        try:
            path = (root / artifact["path"]).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                raise ValueError("not a regular file within root")
            with path.open("rb") as stream:
                digest = hashlib.sha256()
                for chunk in iter(lambda: stream.read(1048576), b""):
                    digest.update(chunk)
            if digest.hexdigest() != artifact["sha256"]:
                errors.append("artifact integrity mismatch")
        except (OSError, ValueError, RuntimeError):
            errors.append("artifact inaccessible or outside root")
    return errors

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        errors = validate(manifest, args.manifest.parent)
    except (OSError, ValueError, RecursionError):
        errors = ["manifest unreadable or malformed"]
    print(json.dumps({"decision": "deny" if errors else "manifest_preflight_pass", "errors": errors}))
    return 1 if errors else 0

if __name__ == "__main__":
    raise SystemExit(main())
