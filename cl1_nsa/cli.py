"""Read only explicit inventory files. No network, discovery or mutation."""
import argparse
import json
import sys
from pathlib import Path

from cl1_nsa import MAX_BYTES, InventoryError, assess, demo, parse


def main(argv=None):
    parser = argparse.ArgumentParser(description="CL1-NSA offline assurance engine")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("demo")
    scan = sub.add_parser("assess")
    scan.add_argument("inventory", type=Path)
    scan.add_argument("--strict", action="store_true",
                      help="exit 1 for unresolved declared algorithm/dependency gaps")
    args = parser.parse_args(argv)
    try:
        if args.action == "demo":
            report = assess(demo())
            report["synthetic"] = True
        else:
            if not args.inventory.is_file():
                raise InventoryError("inventory must be a regular file")
            with args.inventory.open("rb") as handle:
                report = assess(parse(handle.read(MAX_BYTES + 1)))
            report["synthetic"] = False
        print(json.dumps(report, indent=2, sort_keys=True))
        if getattr(args, "strict", False) and any(
            row["state"] != "target_match" or row["dependency_blockers"]
            for row in report["assets"]
        ):
            return 1
        return 0
    except (OSError, InventoryError) as exc:
        print("CL1-NSA: inventory rejected: " + str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
