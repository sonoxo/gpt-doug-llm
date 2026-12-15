"""Explicit operator-only EDEN commands; never send plaintext to a model."""
from __future__ import annotations

import argparse
import getpass
import json
import sys
import warnings

from eden import EdenError, SUITE, export_key, generate_key, import_key, rotate, seal, unseal


def _hidden(prompt: str) -> str:
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        return getpass.getpass(prompt)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="EDEN local authenticated encryption")
    parser.add_argument("action", choices=["status", "keygen", "seal", "open", "rotate", "pq-selftest", "montel-selftest"], nargs="?", default="status")
    args = parser.parse_args(argv)
    if args.action == "montel-selftest":
        try:
            from cryptography.exceptions import UnsupportedAlgorithm

            from eden.montel import max_selftest
            print(json.dumps(max_selftest()))
            return 0
        except (ImportError, UnsupportedAlgorithm, EdenError, ValueError):
            print("GPT-MONTEL MAX unavailable or self-test failed; no fallback.", file=sys.stderr)
            return 1
    if args.action == "pq-selftest":
        try:
            from cryptography.exceptions import UnsupportedAlgorithm

            from eden.pq import selftest
            print(json.dumps(selftest()))
            return 0
        except (ImportError, UnsupportedAlgorithm, EdenError, ValueError):
            print("EDEN-PQ unavailable or self-test failed; no fallback.", file=sys.stderr)
            return 1
    if args.action == "status":
        print(json.dumps({"module": "EDEN", "version": 1, "suite": SUITE,
                          "mode": "local-manual", "automatic_encryption": False}))
        return 0
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print("EDEN requires an interactive terminal.", file=sys.stderr)
        return 2
    try:
        if args.action == "keygen":
            print("Keep this key in your password manager; it is displayed once.")
            print(export_key(generate_key()))
            return 0
        key = import_key(_hidden("EDEN master key: "))
        context = _hidden("Context (same value required to open): ")
        if args.action == "seal":
            print(seal(key, _hidden("Plaintext: ").encode("utf-8"), context=context))
        elif args.action == "open":
            print(json.dumps(unseal(key, _hidden("Envelope: "), context=context).decode("utf-8")))
        else:
            envelope = _hidden("Envelope: ")
            new_key = import_key(_hidden("New EDEN master key: "))
            print(rotate(key, new_key, envelope, context=context))
        return 0
    except (EdenError, UnicodeError, EOFError, KeyboardInterrupt, getpass.GetPassWarning):
        print("EDEN operation rejected; no result released.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
