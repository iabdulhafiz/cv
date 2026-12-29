#!/usr/bin/env bash
# Render every CV output from cv.yaml.
# Usage: ./scripts/render.sh [--skip-pdf] [--out DIST]
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv
fi
if ! .venv/bin/python -c "import yaml" >/dev/null 2>&1; then
  .venv/bin/pip install -q -r requirements.txt
fi

exec .venv/bin/python scripts/build.py "$@"
