#!/usr/bin/env bash
# Launcher for Tunjo: Echoes of the Páramo, meant to be added to Steam
# as a "Non-Steam Game". It runs main.py with the repository's .venv
# (created on the first launch if it doesn't exist yet), so it works from
# any working directory (Steam starts it elsewhere).
# Extra arguments are passed through, e.g. ./tunjo.sh --windowed
#
# Before launching it:
#   1. Pulls the latest changes from GitHub (fast-forward only, so local
#      edits are never overwritten). If there is no network, it just
#      launches the version already on disk.
#   2. Installs the game's Python dependencies, but only when
#      requirements.txt changed since the last install (keeps startup fast).
# While it works, update_screen.py shows an "Updating..." window with a
# spinner and the current step (in Game Mode the terminal is invisible).
# The script writes each step to a status file the window reads.
# Set TUNJO_NO_UPDATE=1 to skip both steps.
#
# Everything (these steps, the update screen and the game's own output) is
# also written, with timestamps, to a launch log, because in Game Mode the
# terminal is invisible:
#   ~/.local/state/tunjo/launch.log   (kept small: reset past 200 KB)

GAME_DIR="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
VENV="$GAME_DIR/.venv"
PYTHON="$VENV/bin/python"
REQS="$GAME_DIR/requirements.txt"
STAMP="$VENV/.tunjo-requirements.sha256"

cd "$GAME_DIR" || exit 1

# Launch log: copy all output there (tee keeps it in the terminal too).
LOG_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/tunjo"
LOG="$LOG_DIR/launch.log"
if [ -z "$TUNJO_LOGGING" ]; then        # once: the re-run below inherits it
    export TUNJO_LOGGING=1
    mkdir -p "$LOG_DIR"
    [ "$(wc -c < "$LOG" 2>/dev/null || echo 0)" -gt 200000 ] && : > "$LOG"
    echo "===== launch $(date '+%Y-%m-%d %H:%M:%S') args: $* =====" >> "$LOG"
    # Steam's overlay prints harmless warnings for every program it starts
    # (a 32-bit library that can't load into 64-bit bash/git/python, and
    # "fork without exec" notes). They are filtered out of the log.
    exec > >(grep --line-buffered -v -e 'gameoverlayrenderer.so' \
                  -e 'skipping destruction (fork without exec' | tee -a "$LOG") 2>&1
fi

# First launch of a fresh clone: create the Python environment. The
# dependency step below then installs requirements.txt into it.
if [ ! -x "$PYTHON" ]; then
    echo "[tunjo $(date +%T)] Creating the Python environment (.venv)..."
    python3 -m venv "$VENV" || { echo "[tunjo] python3 -m venv failed"; exit 1; }
fi

if [ -z "$TUNJO_NO_UPDATE" ]; then
    # The update screen. If it can't start, the update still runs. On the
    # very first launch pygame isn't installed yet, so it is skipped.
    STATUS="$(mktemp "${TMPDIR:-/tmp}/tunjo-update.XXXXXX")"
    SCREEN_PID=""
    if "$PYTHON" -c "import pygame" > /dev/null 2>&1; then
        "$PYTHON" "$GAME_DIR/update_screen.py" "$STATUS" "$@" &
        SCREEN_PID=$!
    fi
    # say <status|done> <message>: to the terminal and to the screen
    say() { echo "[tunjo $(date +%T)] $2"; echo "$1|$2" >> "$STATUS"; }

    # 1. Latest code from GitHub
    say status "Checking GitHub for the latest version..."
    BEFORE="$(git -C "$GAME_DIR" rev-parse --short HEAD 2>/dev/null)"
    if timeout 30 git -C "$GAME_DIR" pull --ff-only --quiet; then
        AFTER="$(git -C "$GAME_DIR" rev-parse --short HEAD 2>/dev/null)"
        if [ "$BEFORE" != "$AFTER" ]; then
            RESULT="Updated to the latest version ($AFTER)."
        else
            RESULT="Already up to date."
        fi
    else
        RESULT="Could not reach GitHub. Playing the version on this device."
    fi

    # 2. New dependencies (only when requirements.txt changed)
    if [ -f "$REQS" ]; then
        CURRENT="$(sha256sum "$REQS" | cut -d' ' -f1)"
        if [ "$CURRENT" != "$(cat "$STAMP" 2>/dev/null)" ]; then
            say status "Installing Python dependencies..."
            if "$PYTHON" -m pip install --quiet --disable-pip-version-check -r "$REQS"; then
                echo "$CURRENT" > "$STAMP"
            else
                RESULT="$RESULT Dependency install failed; will retry next launch."
            fi
        fi
    fi

    # Final message; wait for the screen to close before the game opens.
    say done "$RESULT"
    [ -n "$SCREEN_PID" ] && wait "$SCREEN_PID" 2>/dev/null
    rm -f "$STATUS"

    # Re-run the (possibly updated) launcher once, without updating again
    export TUNJO_NO_UPDATE=1
    exec "$GAME_DIR/tunjo.sh" "$@"
fi

echo "[tunjo $(date +%T)] Starting the game: main.py $*"
exec "$PYTHON" main.py "$@"
