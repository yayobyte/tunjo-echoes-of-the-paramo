#!/usr/bin/env bash
# Build a standalone copy of Tunjo with PyInstaller (--onedir): a folder
# with the game, Python and pygame-ce inside, that runs without installing
# anything. Linux (the ROG Ally X build, made inside a distrobox) and macOS.
#
#   tools/build.sh                 # from anywhere; uses python3
#   PYTHON=python3.13 tools/build.sh
#
# Output:
#   Linux   dist/Tunjo/Tunjo        (run it, or add it to Steam)
#   macOS   dist/Tunjo.app          (and dist/Tunjo/Tunjo, the same game)
# build/ holds the build's own venv and PyInstaller's work files; dist/ the
# result. Both are ignored by git; delete them any time.
#
# What goes in: main.py and everything it imports from src/, plus the data
# folders the game reads at run time: assets/, niveles/, data/. They land
# next to the code inside the bundle, so GAME_ROOT (src/core/config.py)
# finds them as in the repository. Saves still go to the user data folder.
# Not included: art_src/, docs/, tools/ and the launcher scripts.
#
# A PyInstaller build only runs on the OS (and CPU type) it was built on,
# and on Linux needs a glibc at least as old as the build machine's: build
# in a container of the same Fedora version as the Bazzite host (see
# docs/BUILD.md for the exact commands).
#
# Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).

set -euo pipefail

ROOT="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
PYTHON="${PYTHON:-python3}"
PYINSTALLER_VERSION="6.22.3"
VENV="$ROOT/build/venv"

say() { echo "[build] $*"; }

cd "$ROOT"
"$PYTHON" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)' \
    || { say "needs Python 3.12 or newer ($PYTHON is $("$PYTHON" --version 2>&1))"; exit 1; }

if [ ! -x "$VENV/bin/python" ]; then
    say "creating the build environment (build/venv)..."
    "$PYTHON" -m venv "$VENV"
fi
say "installing pygame-ce and PyInstaller $PYINSTALLER_VERSION..."
"$VENV/bin/python" -m pip install --quiet --disable-pip-version-check \
    -r requirements.txt "pyinstaller==$PYINSTALLER_VERSION"

EXTRA=()
if [ "$(uname -s)" = "Darwin" ]; then
    EXTRA+=(--windowed)              # also makes dist/Tunjo.app
fi

say "building..."
"$VENV/bin/python" -m PyInstaller --noconfirm --clean --onedir --name Tunjo \
    --distpath "$ROOT/dist" --workpath "$ROOT/build/pyinstaller" --specpath "$ROOT/build" \
    --add-data "$ROOT/assets:assets" \
    --add-data "$ROOT/niveles:niveles" \
    --add-data "$ROOT/data:data" \
    --log-level WARN \
    "${EXTRA[@]+"${EXTRA[@]}"}" \
    "$ROOT/main.py"

say "done: $ROOT/dist/Tunjo/Tunjo ($(du -sh "$ROOT/dist/Tunjo" | cut -f1))"
[ -d "$ROOT/dist/Tunjo.app" ] && say "macOS app: $ROOT/dist/Tunjo.app"
say "try it: $ROOT/dist/Tunjo/Tunjo --windowed"
