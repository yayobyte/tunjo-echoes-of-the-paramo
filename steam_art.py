"""
Steam library art: copies the game's artwork (art_src/steamgriddb/) into
Steam's custom-art folder for this game's non-Steam shortcut, so the
library shows the capsule, wide capsule, hero banner and logo instead of
blank tiles. tunjo.sh runs it on every launch; when the art is already in
place it only compares a few files and exits.

How it finds the shortcut: Steam lists non-Steam games in
userdata/<user>/config/shortcuts.vdf, a binary key-value file. The entry
whose target is the launcher Steam started (TUNJO_LAUNCHER, exported by
tunjo.sh) or this repository's tunjo.sh gives the shortcut's app id. If
no target matches, the SteamGameId variable Steam sets for the game is
tried. Custom art goes in userdata/<user>/config/grid/, named after the id:
    <id>p.png       library capsule      (grid_600x900.png)
    <id>.png        wide capsule         (grid_horizontal_920x430.png)
    <id>_hero.png   hero banner          (hero_1920x620.png)
    <id>_logo.png   logo over the hero   (logo.png)
shortcuts.vdf is only read, never written, because Steam rewrites it while
it runs. So the shortcut's name and icon are set by hand in Steam (see
docs/STEAM_INSTALL.md).

Art chosen by hand in Steam is never replaced: a file is written only when
it is missing, or when it still holds the copy this script wrote last time
(their hashes are kept in ~/.local/state/tunjo/steam_art.json). That way
updated art in the repository reaches Steam, and a custom choice stays.
Steam usually shows new art only after it restarts.

Standard library only, so it never depends on the game's packages.

Usage (normally only from tunjo.sh):
    python steam_art.py

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import hashlib
import json
import os
import shutil
import struct
import zlib
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent
ART_DIR = GAME_DIR / "art_src" / "steamgriddb"
# Suffix after the app id in grid/  ->  source file in ART_DIR
ART = {
    "p.png": "grid_600x900.png",
    ".png": "grid_horizontal_920x430.png",
    "_hero.png": "hero_1920x620.png",
    "_logo.png": "logo.png",
}
STATE_DIR = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state") / "tunjo"
RECORD = STATE_DIR / "steam_art.json"


def say(message):
    """One line in the launch log."""
    print(f"[tunjo steam-art] {message}", flush=True)


def steam_roots():
    """Steam installs found in the usual places (native, Flatpak, macOS)."""
    home = Path.home()
    candidates = [
        home / ".local/share/Steam",
        home / ".steam/steam",
        home / ".steam/root",
        home / ".var/app/com.valvesoftware.Steam/.local/share/Steam",
        home / "Library/Application Support/Steam",
    ]
    roots = []
    for path in candidates:
        if (path / "userdata").is_dir():
            real = path.resolve()
            if real not in roots:
                roots.append(real)
    return roots


def read_binary_vdf(data):
    """Parse Steam's binary VDF format into nested dicts.

    Each item is a type byte, a NUL-terminated key, then the value:
    0x00 nested map (closed by 0x08), 0x01 NUL-terminated string,
    0x02 int32, 0x03 float32, 0x07 uint64. 0x08 ends the current map.
    """
    pos = 0

    def cstring():
        """Read a NUL-terminated UTF-8 string."""
        nonlocal pos
        end = data.index(b"\0", pos)
        text = data[pos:end].decode("utf-8", "replace")
        pos = end + 1
        return text

    def read_map():
        """Read items until the map's 0x08 end byte."""
        nonlocal pos
        result = {}
        while True:
            kind = data[pos]
            pos += 1
            if kind == 0x08:
                return result
            key = cstring()
            if kind == 0x00:
                result[key] = read_map()
            elif kind == 0x01:
                result[key] = cstring()
            elif kind == 0x02:
                result[key] = struct.unpack_from("<i", data, pos)[0]
                pos += 4
            elif kind == 0x03:
                result[key] = struct.unpack_from("<f", data, pos)[0]
                pos += 4
            elif kind == 0x07:
                result[key] = struct.unpack_from("<Q", data, pos)[0]
                pos += 8
            else:
                raise ValueError(f"unknown value type {kind:#x} at byte {pos - 1}")

    return read_map()


def shortcuts(vdf_path):
    """Yield (app id, target path) for every non-Steam shortcut of a user."""
    root = read_binary_vdf(vdf_path.read_bytes())
    entries = next((v for k, v in root.items() if k.lower() == "shortcuts"), {})
    for entry in entries.values():
        if not isinstance(entry, dict):
            continue
        fields = {k.lower(): v for k, v in entry.items()}
        exe = str(fields.get("exe", ""))
        appid = fields.get("appid")
        if isinstance(appid, int) and appid:
            appid &= 0xFFFFFFFF
        else:
            # Older Steam versions don't store the id; this is how they derive it.
            appid = zlib.crc32((exe + str(fields.get("appname", ""))).encode()) | 0x80000000
        target = exe.strip().strip('"')
        try:
            target = Path(target).expanduser().resolve() if target else None
        except (OSError, RuntimeError):
            target = None
        yield appid, target


def our_launchers():
    """Resolved paths a shortcut of this game may point at."""
    paths = {(GAME_DIR / "tunjo.sh").resolve()}
    if os.environ.get("TUNJO_LAUNCHER"):
        paths.add(Path(os.environ["TUNJO_LAUNCHER"]).resolve())
    return paths


def env_appid():
    """The app id from SteamGameId (set by Steam for the running game), if any."""
    try:
        return (int(os.environ.get("SteamGameId", "")) >> 32) & 0xFFFFFFFF or None
    except ValueError:
        return None


def sha256(path):
    """Hex SHA-256 of a file's bytes."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_record():
    """{grid file: hash this script wrote}, or {} if missing or damaged."""
    try:
        record = json.loads(RECORD.read_text())
        return record if isinstance(record, dict) else {}
    except (OSError, ValueError):
        return {}


def save_record(record):
    """Write the record atomically (temporary file, then a rename)."""
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    tmp = RECORD.with_name(RECORD.name + ".tmp")
    tmp.write_text(json.dumps(record, indent=2))
    os.replace(tmp, RECORD)


def install_art(grid, appid, sources, record):
    """Copy the art for one shortcut. Returns (files written, custom files kept)."""
    written = kept = 0
    for suffix, name in ART.items():
        if name not in sources:
            continue
        dst = grid / f"{appid}{suffix}"
        if dst.exists():
            current = sha256(dst)
            if current == sources[name]:
                continue
            if record.get(str(dst)) != current:
                kept += 1  # someone picked other art in Steam: leave it
                continue
        grid.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_name(dst.name + ".tmp")
        shutil.copyfile(ART_DIR / name, tmp)
        os.replace(tmp, dst)
        record[str(dst)] = sources[name]
        written += 1
    return written, kept


def main():
    """Copy the art for every Steam user whose shortcuts point at this game."""
    roots = steam_roots()
    if not roots:
        return  # no Steam on this machine (e.g. the development Mac)
    sources = {name: sha256(ART_DIR / name) for name in ART.values()
               if (ART_DIR / name).is_file()}
    if not sources:
        say(f"No art found in {ART_DIR}; nothing to copy.")
        return

    launchers = our_launchers()
    fallback = env_appid()
    record = load_record()
    found = written = kept = 0
    for root in roots:
        for user in sorted((root / "userdata").iterdir()):
            vdf = user / "config" / "shortcuts.vdf"
            if not vdf.is_file():
                continue
            try:
                entries = list(shortcuts(vdf))
            except (OSError, ValueError, IndexError, struct.error) as error:
                say(f"Could not read {vdf}: {error}")
                continue
            ids = {appid for appid, target in entries if target in launchers}
            if not ids and fallback in {appid for appid, _ in entries}:
                ids = {fallback}
            for appid in sorted(ids):
                found += 1
                w, k = install_art(user / "config" / "grid", appid, sources, record)
                written += w
                kept += k
    if written:
        save_record(record)
        say(f"Copied {written} Steam art file(s). Restart Steam to see them.")
    if kept:
        say(f"Kept {kept} art file(s) chosen in Steam.")
    if not found:
        say("No Steam shortcut points at this launcher yet; art not copied.")


if __name__ == "__main__":
    main()
