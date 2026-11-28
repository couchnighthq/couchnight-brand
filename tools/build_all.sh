#!/bin/sh
# Rebuild everything in dist/ (and docs/tokens.md) from tokens/, art/ and fonts/.
# Python: $PYTHON, else ~/couchnight/.venv/bin/python if present, else python3.
# Needs Pillow and fontTools (pip install -r requirements.txt).
set -eu
cd "$(dirname "$0")/.."
if [ -z "${PYTHON:-}" ]; then
  if [ -x "$HOME/couchnight/.venv/bin/python" ]; then PYTHON=$HOME/couchnight/.venv/bin/python; else PYTHON=python3; fi
fi
"$PYTHON" tools/build_tokens.py
"$PYTHON" tools/generate_assets.py
