#!/bin/sh
set -eu
SCRIPT_DIR=$(cd -- "$(dirname -- "$0")" && pwd)
exec "$SCRIPT_DIR/scripts/linguaforge_gui.sh" "$@"
