#!/usr/bin/env bash
# Launcher for Tunjo: Echoes of the Páramo, meant to be added to Steam
# as a "Non-Steam Game". It runs main.py with the repository's .venv,
# so it works from any working directory (Steam starts it elsewhere).
# Extra arguments are passed through, e.g. ./tunjo.sh --windowed

GAME_DIR="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
PYTHON="$GAME_DIR/../../.venv/bin/python"

cd "$GAME_DIR" || exit 1
exec "$PYTHON" main.py "$@"
