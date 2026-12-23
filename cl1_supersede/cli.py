import argparse
import json
import sys
from pathlib import Path

from cl1_supersede import MAX_BYTES, demo, parse, summarize


def main(argv=None):
    p = argparse.ArgumentParser(description="Offline experiment evidence review")
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("demo")
    review = sub.add_parser("review")
    review.add_argument("ledger", type=Path)
    args = p.parse_args(argv)
    try:
        if args.action == "demo":
            records = demo()
        else:
            if not args.ledger.is_file():
                raise ValueError("expected a local regular file")
            with args.ledger.open("rb") as f:
                records = parse(f.read(MAX_BYTES+1))
        result = summarize(records)
        result["synthetic"] = args.action == "demo"
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    except (OSError, ValueError, RecursionError) as exc:
        print("Evidence rejected: " + str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
