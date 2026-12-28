#!/usr/bin/env python3
"""Publish read-only, non-location telemetry snapshots from a user-owned local gateway."""
import argparse
import json
import math
import os
import re
import sys
import tempfile
import time
from pathlib import Path

MAX_BYTES = 16384
SCHEMA = "xunia.iot.readings.v1"
BOUNDS = {"temperature_c": (-80, 100), "humidity_pct": (0, 100), "power_w": (0, 10000)}


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON key")
        obj[key] = value
    return obj


def valid_number(value, low, high):
    return type(value) in (int, float) and low <= value <= high and math.isfinite(value)


def checked(payload, now):
    if not isinstance(payload, dict) or set(payload) != {"schema", "mode", "readings"}:
        raise ValueError("invalid snapshot fields")
    if payload["schema"] != SCHEMA or payload["mode"] not in ("LOCAL_UNVERIFIED", "DEMO"):
        raise ValueError("invalid schema or mode")
    readings = payload["readings"]
    if not isinstance(readings, list) or len(readings) > 24:
        raise ValueError("maximum 24 readings")
    keys = set()
    for row in readings:
        if not isinstance(row, dict) or set(row) != {"alias", "metric", "value", "sampled_at"}:
            raise ValueError("invalid reading fields")
        alias, metric, value, stamp = (row[k] for k in ("alias", "metric", "value", "sampled_at"))
        if not isinstance(alias, str) or not re.fullmatch(r"[a-z0-9_-]{1,24}", alias):
            raise ValueError("invalid sensor alias")
        if not isinstance(metric, str) or metric not in BOUNDS or not valid_number(value, *BOUNDS[metric]):
            raise ValueError("invalid metric or reading")
        if not valid_number(stamp, 0, now + 5) or int(stamp) != stamp:
            raise ValueError("invalid sample timestamp")
        if (alias, metric) in keys:
            raise ValueError("duplicate sensor reading")
        keys.add((alias, metric))
    return payload


def publish(payload, path, now):
    checked(payload, now)
    if path.name != "iot-observations.json" or not path.parent.is_dir():
        raise ValueError("use the exact IoT file path displayed in XUNIA; parent must exist")
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError("refusing non-regular or linked destination")
    # Do not replace a user's actual telemetry with the demonstration.
    if payload["mode"] == "DEMO" and path.exists():
        with path.open("rb") as stream:
            previous = stream.read(MAX_BYTES + 1)
        if len(previous) > MAX_BYTES or checked(json.loads(previous, object_pairs_hook=unique_object), now)["mode"] != "DEMO":
            raise ValueError("demonstration will not overwrite an existing non-demo snapshot")
    raw = json.dumps(payload, allow_nan=False, separators=(",", ":")).encode("utf-8")
    if len(raw) > MAX_BYTES:
        raise ValueError("snapshot too large")
    fd, name = tempfile.mkstemp(prefix=".iot-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def demo(now):
    return {"schema": SCHEMA, "mode": "DEMO", "readings": [
        {"alias": "demo_room", "metric": "temperature_c", "value": 21.5, "sampled_at": now},
        {"alias": "demo_room", "metric": "humidity_pct", "value": 45, "sampled_at": now},
        {"alias": "demo_meter", "metric": "power_w", "value": 75, "sampled_at": now},
    ]}


def self_test():
    now = 2000000000
    with tempfile.TemporaryDirectory() as directory:
        target = Path(directory) / "iot-observations.json"
        publish(demo(now), target, now)
        assert json.loads(target.read_text()) == demo(now)
        original = demo(now)
        original["mode"] = "LOCAL_UNVERIFIED"
        publish(original, target, now)
        for invalid in (demo(now), {**original, "readings": [{"alias": "room", "metric": "location", "value": 5, "sampled_at": now}]}):
            try:
                publish(invalid, target, now)
            except ValueError:
                pass
            else:
                raise AssertionError("rejected payload was accepted")
        assert json.loads(target.read_text()) == original
    print("PASS: IoT publisher validates schema, atomically writes, preserves existing non-demo data")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="exact file path shown in the XUNIA IoT dialog")
    parser.add_argument("--demo", action="store_true", help="write clearly labeled fictional samples")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.output:
        parser.error("--output is required")
    now = int(time.time())
    if args.demo:
        payload = demo(now)
    else:
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("snapshot too large")
        payload = json.loads(raw, object_pairs_hook=unique_object)
        checked(payload, now)
    publish(payload, args.output.expanduser(), now)
    print(f"Snapshot published: {args.output} ({payload['mode']}, {len(payload['readings'])} readings)")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, TypeError, OverflowError) as exc:
        raise SystemExit(f"STOP: {exc}") from None
