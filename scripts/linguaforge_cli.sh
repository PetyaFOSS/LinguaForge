#!/bin/sh
set -eu
SCRIPT_DIR=$(cd -- "$(dirname -- "$0")" && pwd)
ROOT_DIR=$(cd -- "$SCRIPT_DIR/.." && pwd)
if [ -n "${LF_PYTHON:-}" ]; then
  PY="$LF_PYTHON"
elif [ -x "$ROOT_DIR/.venv/bin/python" ]; then
  PY="$ROOT_DIR/.venv/bin/python"
else
  PY="python3"
fi
if [ -d "$ROOT_DIR/src/linguaforge" ]; then
  PYTHONPATH="$ROOT_DIR/src${PYTHONPATH:+:$PYTHONPATH}"
  export PYTHONPATH
fi
exec "$PY" -m linguaforge "$@"
