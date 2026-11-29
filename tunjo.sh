#!/usr/bin/env bash
# Launcher for Tunjo: Echoes of the Páramo, meant to be added to Steam
# as a "Non-Steam Game". It runs main.py with the repository's .venv,
# so it works from any working directory (Steam starts it elsewhere).
# Extra arguments are passed through, e.g. ./tunjo.sh --windowed
#
# Before launching it:
#   1. Pulls the latest changes from GitHub (fast-forward only, so local
#      edits are never overwritten). If there is no network, it just
#      launches the version already on disk.
#   2. Installs the game's Python dependencies, but only when
#      requirements.txt changed since the last install (keeps startup fast).
# Set TUNJO_NO_UPDATE=1 to skip both steps.

GAME_DIR="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
VENV="$GAME_DIR/../../.venv"
PYTHON="$VENV/bin/python"
REQS="$GAME_DIR/requirements.txt"
STAMP="$VENV/.tunjo-requirements.sha256"

cd "$GAME_DIR" || exit 1

if [ -z "$TUNJO_NO_UPDATE" ]; then
    # 1. Latest code from GitHub
    if timeout 30 git -C "$GAME_DIR" pull --ff-only --quiet; then
        echo "[tunjo] Code is up to date."
    else
        echo "[tunjo] Could not update from GitHub; launching the local version."
    fi

    # 2. New dependencies (only when requirements.txt changed)
    if [ -f "$REQS" ]; then
        CURRENT="$(sha256sum "$REQS" | cut -d' ' -f1)"
        if [ "$CURRENT" != "$(cat "$STAMP" 2>/dev/null)" ]; then
            echo "[tunjo] Installing Python dependencies..."
            if "$PYTHON" -m pip install --quiet --disable-pip-version-check -r "$REQS"; then
                echo "$CURRENT" > "$STAMP"
            else
                echo "[tunjo] Dependency install failed; will retry next launch."
            fi
        fi
    fi

    # Re-run the (possibly updated) launcher once, without updating again
    export TUNJO_NO_UPDATE=1
    exec "$GAME_DIR/tunjo.sh" "$@"
fi

exec "$PYTHON" main.py "$@"
