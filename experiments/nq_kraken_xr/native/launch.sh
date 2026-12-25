#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
case "${1:-}" in
  quest-build) exec bash "$ROOT/quest-release.sh" build ;;
  quest-install) shift; exec bash "$ROOT/quest-release.sh" install "$@" ;;
esac
if [[ -n "${GODOT_BIN:-}" ]]; then
  ENGINE="$GODOT_BIN"
elif command -v godot >/dev/null 2>&1; then
  ENGINE="$(command -v godot)"
elif command -v godot4 >/dev/null 2>&1; then
  ENGINE="$(command -v godot4)"
elif [[ -x /Applications/Godot.app/Contents/MacOS/Godot ]]; then
  ENGINE=/Applications/Godot.app/Contents/MacOS/Godot
else
  echo "Godot 4 engine not found. Install from https://godotengine.org/download/ and retry."
  exit 2
fi
case "${1:-run}" in
  run)
    exec "$ENGINE" --path "$ROOT" --xr-mode off
    ;;
  xr)
    exec "$ENGINE" --path "$ROOT" --xr-mode on
    ;;
  offline)
    exec "$ENGINE" --path "$ROOT" --xr-mode off -- --offline
    ;;
  test)
    "$ENGINE" --headless --xr-mode off --path "$ROOT" --editor --import --quit
    OUTPUT="$(mktemp)"
    trap 'rm -f "$OUTPUT"' EXIT
    "$ENGINE" --headless --xr-mode off --path "$ROOT" --quit-after 250 -- --offline --self-test | tee "$OUTPUT"
    grep -q '^PASS: all 12' "$OUTPUT"
    ;;
  editor)
    exec "$ENGINE" --path "$ROOT" --editor
    ;;
  *)
    echo "Usage: bash launch.sh [run|xr|offline|test|editor|quest-build|quest-install [artifact-directory]]"
    exit 2
    ;;
esac
