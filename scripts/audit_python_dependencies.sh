#!/usr/bin/env bash
# Preserve PyPI audit; independently require OSV coverage of the source build.
set -euo pipefail
python -m pip_audit
report="$(mktemp)"
trap 'rm -f "$report"' EXIT
python -m pip_audit --strict --vulnerability-service osv --format json --output "$report"
python - "$report" <<'PY'
import json
import sys
from importlib.metadata import version

with open(sys.argv[1], encoding="utf-8") as stream:
    rows = json.load(stream)["dependencies"]
pillow = [row for row in rows if row["name"].lower() == "pillow"]
if len(pillow) != 1 or pillow[0].get("version") != version("Pillow") or pillow[0].get("vulns") != [] or "skip_reason" in pillow[0]:
    raise SystemExit("OSV did not return a clean auditable result for the installed source build")
if any("skip_reason" in row for row in rows):
    raise SystemExit("OSV returned skipped dependency results")
print(f"OSV audited {len(rows)} dependencies; confirmed Pillow coverage, no skips or known vulnerabilities")
PY
