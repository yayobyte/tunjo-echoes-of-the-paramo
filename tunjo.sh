#!/usr/bin/env bash
# Launcher for Tunjo: Echoes of the Páramo, meant to be added to Steam
# as a "Non-Steam Game". It runs main.py with the repository's .venv
# (created on the first launch if it doesn't exist yet), so it works from
# any working directory (Steam starts it elsewhere).
# Extra arguments are passed through, e.g. ./tunjo.sh --windowed
#
# It works in two places:
#   - Inside the repository (main.py next to it): runs the game, as below.
#   - Alone in an otherwise empty folder, downloaded without the repository
#     ("install mode"): the first launch clones the repository into that
#     same folder, so this file is replaced by the repository's tunjo.sh
#     and Steam keeps pointing at the right file. See docs/STEAM_INSTALL.md.
#
# Before launching it:
#   1. Pulls the latest changes from GitHub (fast-forward only, so local
#      edits are never overwritten). If there is no network, it just
#      launches the version already on disk.
#   2. Installs the game's Python dependencies, but only when
#      requirements.txt changed since the last install (keeps startup fast).
#   3. Copies the Steam library art to this game's Steam shortcut
#      (steam_art.py), when it's missing. Set TUNJO_NO_STEAM_ART=1 to skip.
# While steps 1 and 2 run, update_screen.py shows an "Updating..." window
# with a spinner and the current step (in Game Mode the terminal is
# invisible). The script writes each step to a status file the window reads.
# Set TUNJO_NO_UPDATE=1 to skip steps 1 and 2.
#
# Everything (these steps, the update screen and the game's own output) is
# also written, with timestamps, to a launch log, because in Game Mode the
# terminal is invisible:
#   ~/.local/state/tunjo/launch.log   (kept small: reset past 200 KB)

SELF="$(readlink -f "$0")"
SCRIPT_DIR="$(dirname "$SELF")"
REPO_URL="${TUNJO_REPO_URL:-https://github.com/yayobyte/tunjo-echoes-of-the-paramo.git}"
# The file Steam started. It survives the re-runs below, so steam_art.py
# can find this game's shortcut in Steam.
export TUNJO_LAUNCHER="${TUNJO_LAUNCHER:-$SELF}"

# Launch log: copy all output there (tee keeps it in the terminal too).
LOG_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/tunjo"
LOG="$LOG_DIR/launch.log"
if [ -z "$TUNJO_LOGGING" ]; then        # once: the re-runs below inherit it
    export TUNJO_LOGGING=1
    mkdir -p "$LOG_DIR"
    [ "$(wc -c 2>/dev/null < "$LOG" || echo 0)" -gt 200000 ] && : > "$LOG"
    echo "===== launch $(date '+%Y-%m-%d %H:%M:%S') args: $* =====" >> "$LOG"
    # Steam's overlay prints harmless warnings for every program it starts
    # (a 32-bit library that can't load into 64-bit bash/git/python, and
    # "fork without exec" notes). They are filtered out of the log.
    exec > >(grep --line-buffered -v -e 'gameoverlayrenderer.so' \
                  -e 'skipping destruction (fork without exec' | tee -a "$LOG") 2>&1
fi

# Install mode: this file was downloaded on its own. The repository is
# cloned into this same folder, so this file becomes the repository's own
# tunjo.sh and Steam's shortcut keeps working unchanged.
if [ ! -f "$SCRIPT_DIR/main.py" ]; then
    rm -rf "$SCRIPT_DIR"/.tunjo-clone.*          # left by an interrupted install
    # Only tunjo.sh may be here: never turn a shared folder into the game.
    OTHERS="$(ls -A "$SCRIPT_DIR" | grep -vx -e 'tunjo.sh' -e '.DS_Store')"
    if [ -n "$OTHERS" ]; then
        echo "[tunjo] To install, tunjo.sh must be alone in its own folder, but"
        echo "[tunjo] $SCRIPT_DIR also holds: $(echo $OTHERS)"
        echo "[tunjo] Move tunjo.sh into an empty folder (e.g. ~/Games/Tunjo) and point Steam at it there."
        exit 1
    fi
    command -v git > /dev/null || { echo "[tunjo] git is not installed."; exit 1; }
    echo "[tunjo $(date +%T)] Installing: cloning the game into $SCRIPT_DIR..."
    CLONE="$(mktemp -d "$SCRIPT_DIR/.tunjo-clone.XXXXXX")"
    if ! git clone --quiet "$REPO_URL" "$CLONE"; then
        rm -rf "$CLONE"
        echo "[tunjo] Could not clone $REPO_URL. Check the network and launch again."
        exit 1
    fi
    # Move the clone (with .git) up into this folder. Its tunjo.sh replaces
    # this file; mv is a rename, so this running copy is unaffected.
    (shopt -s dotglob && mv -f "$CLONE"/* "$SCRIPT_DIR"/) && rmdir "$CLONE" \
        || { echo "[tunjo] Could not move the clone into $SCRIPT_DIR."; exit 1; }
    exec "$SCRIPT_DIR/tunjo.sh" "$@"
fi

GAME_DIR="$SCRIPT_DIR"
VENV="$GAME_DIR/.venv"
PYTHON="$VENV/bin/python"
REQS="$GAME_DIR/requirements.txt"
STAMP="$VENV/.tunjo-requirements.sha256"

cd "$GAME_DIR" || exit 1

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

# 3. Steam library art for this game's shortcut. Never stops the launch.
if [ -z "$TUNJO_NO_STEAM_ART" ]; then
    "$PYTHON" "$GAME_DIR/steam_art.py" || echo "[tunjo] steam_art.py failed; starting the game anyway."
fi

echo "[tunjo $(date +%T)] Starting the game: main.py $*"
exec "$PYTHON" main.py "$@"
