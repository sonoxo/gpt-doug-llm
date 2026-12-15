"""AEGIS self-test runner, no keys printed or persisted."""
import argparse
import json
import sys


def main(argv=None):
    p = argparse.ArgumentParser(description="EDEN AEGIS defensive cryptographic self-test")
    p.add_argument("action", choices=["selftest"])
    p.parse_args(argv)
    try:
        from cryptography.exceptions import UnsupportedAlgorithm

        from eden_aegis import Rejected, selftest
    except ImportError:
        print("AEGIS unavailable: install the documented crypto dependency.", file=sys.stderr)
        return 2
    try:
        print(json.dumps(selftest(), indent=2))
        return 0
    except (Rejected, UnsupportedAlgorithm, ValueError):
        print("AEGIS self-test failed; no fallback.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
