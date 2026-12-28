#!/usr/bin/env bash
# Ubuntu CI only. Install source prerequisites and verify the upstream patch.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
sudo apt-get update
sudo apt-get install -y --no-install-recommends libjpeg-dev zlib1g-dev libtiff-dev libfreetype6-dev liblcms2-dev libwebp-dev libopenjp2-7-dev libharfbuzz-dev libfribidi-dev libxcb1-dev
python -m pip install -r "$root/requirements-pillow-security.txt"
python "$root/scripts/verify_pillow_source.py"
python -m pip check
