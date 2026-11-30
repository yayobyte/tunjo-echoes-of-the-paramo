"""
Where and how the game writes its files: the per-user data folder, atomic
JSON writes and safe JSON reads.

Folder (never the game folder, which may be read-only once packaged):
    macOS   ~/Library/Application Support/Tunjo
    Linux   $XDG_DATA_HOME/tunjo, or ~/.local/share/tunjo   (Bazzite)
    Windows %APPDATA%/Tunjo
TUNJO_DATA_DIR overrides it (used to test with a throwaway folder).

Atomic write: the JSON goes to a temporary file in the same folder, is
flushed to disk (fsync), and then os.replace() swaps it in. os.replace is
atomic on one file system, so after a crash or power cut the file is
either the old version or the new one, never half-written.

Safe read: a missing file, broken JSON or the wrong shape never crashes the
game. read_json returns (data or None, error message or None); each caller
validates the content and falls back to defaults.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import json
import os
import sys
import tempfile
from pathlib import Path


def data_dir():
    """The folder for settings, the save slot and high scores (created if needed)."""
    override = os.environ.get("TUNJO_DATA_DIR")
    if override:
        folder = Path(override)
    elif sys.platform == "darwin":
        folder = Path.home() / "Library" / "Application Support" / "Tunjo"
    elif sys.platform.startswith("win"):
        folder = Path(os.environ.get("APPDATA", Path.home())) / "Tunjo"
    else:
        base = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share"
        folder = Path(base) / "tunjo"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def write_json_atomic(path, data):
    """Write data as JSON without ever leaving a half-written file.

    Returns None on success or an error message.
    """
    path = Path(path)
    temp_name = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                         prefix=path.name + ".", suffix=".tmp",
                                         delete=False) as temp:
            temp_name = temp.name
            json.dump(data, temp, indent=2, ensure_ascii=False)
            temp.flush()
            os.fsync(temp.fileno())
        os.replace(temp_name, path)
        return None
    except OSError as error:
        if temp_name and os.path.exists(temp_name):
            os.remove(temp_name)
        return f"could not write {path.name}: {error.strerror or error}"


def read_json(path):
    """(data, None) if the file holds valid JSON; (None, message) otherwise.

    A missing file is not an error: it returns (None, None).
    """
    path = Path(path)
    if not path.exists():
        return None, None
    try:
        with open(path, encoding="utf-8") as file:
            return json.load(file), None
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        return None, f"{path.name} is damaged ({type(error).__name__}); using defaults"


def delete_file(path):
    """Remove a file if it exists; returns an error message or None."""
    try:
        Path(path).unlink(missing_ok=True)
        return None
    except OSError as error:
        return f"could not delete {Path(path).name}: {error.strerror or error}"
