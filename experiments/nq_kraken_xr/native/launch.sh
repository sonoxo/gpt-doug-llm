#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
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
  quest-build)
    # Do not download, install, sign or alter system settings automatically.
    if [[ ! -d "$ROOT/addons/godotopenxrvendors" && ! -d "$ROOT/addons/godot_openxr_vendors" ]]; then
      echo "Install the compatible official Godot OpenXR Vendors plugin and enable Meta/Khronos loader in the Quest export preset."
      echo "https://docs.godotengine.org/en/stable/tutorials/xr/deploying_to_android.html"
      exit 3
    fi
    mkdir -p "$ROOT/build"
    "$ENGINE" --headless --xr-mode off --path "$ROOT" --editor --import --quit
    "$ENGINE" --headless --xr-mode off --path "$ROOT" --export-debug "Meta Quest" "$ROOT/build/KrakenHorizon-debug.apk"
    test -s "$ROOT/build/KrakenHorizon-debug.apk"
    echo "APK built: $ROOT/build/KrakenHorizon-debug.apk"
    ;;
  *)
    echo "Usage: bash launch.sh [run|xr|offline|test|editor|quest-build]"
    exit 2
    ;;
esac
