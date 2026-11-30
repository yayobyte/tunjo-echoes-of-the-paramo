"""
Build the game's recorded sound effects from source files (e.g. Kenney's
CC0 packs) using a mapping file, so the whole set can be rebuilt with one
command and every choice is written down.

    python3 tools/prep_sfx.py                    # build every entry
    python3 tools/prep_sfx.py --only jump,land   # some of them
    python3 tools/prep_sfx.py --list             # show the mapping

Mapping: art_src/sfx/sfx_map.json, one entry per sound name of
src/audio/sfx.py:
    "hit": {
      "files": ["kenney/impact-sounds/Audio/impactPunch_heavy_000.ogg"],
      "start": 0.0,        optional: seconds cut from the start
      "length": 0.4,       optional: seconds kept (from start)
      "pitch": 1.0,        optional: playback rate (1.2 = higher and shorter)
      "gain": -3.0,        optional: dB relative to the others (the mix)
      "filters": "...",    optional: an ffmpeg audio filter chain applied
                           after the mix (e.g. "aecho=0.6:0.4:60:0.25")
    }
Paths are relative to art_src/sfx/. Several files are layered (mixed). A
file can also be {"file": "...", "pitch": 0.6, "filters": "..."}: its own
playback rate and filters, applied before the mix (then "pitch" and
"filters" above apply to the whole mix).

Processing (ffmpeg, then oggenc), per entry:
1. each file is cut (start/length) and the leading silence removed
   (below -50 dBFS), so the sound starts on the frame it is triggered;
2. the layers are mixed; pitch changes the sample rate (asetrate), which
   raises the pitch and shortens the sound together, like a tape;
3. a 15 ms fade at the end avoids a click if the cut lands mid-sound;
4. the peak is normalized to -3 dBFS and then the entry's gain applied, so
   "gain" is the only number that sets how loud a sound is in the mix;
5. 44.1 kHz stereo (the game's mixer format), encoded by oggenc -q 6.
Output: assets/audio/sfx/<name>.ogg. The game loads a file of that name
instead of the synthesized sound; removing the file brings the synthesized
one back. Entries whose files are missing are skipped with a message.

Needs ffmpeg and oggenc (vorbis-tools) on the PATH, like make_loop.py.
Standard library only.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "art_src" / "sfx"
MAP = SRC / "sfx_map.json"
OUT = ROOT / "assets" / "audio" / "sfx"
PEAK = -3.0                # dBFS before the entry's gain
FADE = 0.015               # seconds of fade at the end


def fail(message):
    """Clear error, exit code 1."""
    sys.exit(f"[prep_sfx] ERROR: {message}")


def peak_db(path):
    """Highest sample of a file, in dBFS (volumedetect)."""
    out = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path),
                          "-af", "volumedetect", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    found = re.findall(r"max_volume:\s+(-?[\d.]+) dB", out)
    return float(found[-1]) if found else 0.0


def build(name, entry, tmp):
    """Render one entry to assets/audio/sfx/<name>.ogg. Returns a summary."""
    layers = [f if isinstance(f, dict) else {"file": f} for f in entry["files"]]
    files = [SRC / layer["file"] for layer in layers]
    missing = [str(f.relative_to(SRC)) for f in files if not f.is_file()]
    if missing:
        return f"skipped (missing {', '.join(missing)})"
    start = float(entry.get("start", 0.0))
    length = entry.get("length")
    pitch = float(entry.get("pitch", 1.0))
    gain = float(entry.get("gain", 0.0))

    inputs, chains = [], []
    for i, (f, layer) in enumerate(zip(files, layers)):
        inputs += ["-i", str(f)]
        trim = f"atrim=start={start}" + (f":duration={float(length)}" if length else "")
        own = float(layer.get("pitch", 1.0))
        rate = f",asetrate={round(44100 * own)},aresample=44100" if own != 1.0 else ""
        if layer.get("filters"):
            rate += f",{layer['filters']}"
        chains.append(f"[{i}:a]aformat=sample_rates=44100:channel_layouts=stereo,{trim},"
                      f"asetpts=PTS-STARTPTS,"
                      f"silenceremove=start_periods=1:start_threshold=-50dB{rate}[l{i}]")
    mix = ("".join(f"[l{i}]" for i in range(len(files)))
           + f"amix=inputs={len(files)}:normalize=0[m]") if len(files) > 1 else "[l0]anull[m]"
    extra = entry.get("filters")
    tone = ((f"[m]asetrate={round(44100 * pitch)},aresample=44100" if pitch != 1.0 else "[m]anull")
            + (f",{extra}" if extra else "") + "[p]")
    raw = Path(tmp) / f"{name}_raw.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex",
                    ";".join(chains + [mix, tone]), "-map", "[p]", "-map_metadata", "-1",
                    "-fflags", "+bitexact", "-c:a", "pcm_s16le", str(raw)], check=True)
    duration = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                                     "format=duration", "-of", "csv=p=0", str(raw)],
                                    capture_output=True, text=True).stdout.strip() or 0)
    level = PEAK - peak_db(raw) + gain
    final = Path(tmp) / f"{name}.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af",
                    f"volume={level:.2f}dB,afade=t=out:st={max(0.0, duration - FADE):.3f}:d={FADE}",
                    "-map_metadata", "-1", "-fflags", "+bitexact", "-c:a", "pcm_s16le",
                    str(final)], check=True)
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"{name}.ogg"
    subprocess.run(["oggenc", "--quiet", "-q", "6", "-o", str(out), str(final)], check=True)
    return f"{duration:.2f} s, peak {PEAK + gain:+.1f} dBFS, {out.stat().st_size / 1000:.0f} KB"


def main():
    """Build the selected entries of the mapping."""
    parser = argparse.ArgumentParser(description="Build recorded sound effects.")
    parser.add_argument("--only", default="", help="comma-separated sound names")
    parser.add_argument("--list", action="store_true", help="print the mapping and exit")
    args = parser.parse_args()
    for tool in ("ffmpeg", "ffprobe", "oggenc"):
        if not shutil.which(tool):
            fail(f"{tool} is not on the PATH (macOS: brew install ffmpeg vorbis-tools)")
    if not MAP.is_file():
        fail(f"{MAP.relative_to(ROOT)} not found")
    mapping = {k: v for k, v in json.loads(MAP.read_text(encoding="utf-8")).items()
               if not k.startswith("_")}
    if args.list:
        for name, entry in mapping.items():
            names = [f if isinstance(f, str) else f["file"] for f in entry["files"]]
            print(f"{name:14s} {', '.join(names)}  gain {entry.get('gain', 0):+}")
        return
    only = {n.strip() for n in args.only.split(",") if n.strip()}
    with tempfile.TemporaryDirectory() as tmp:
        for name, entry in mapping.items():
            if only and name not in only:
                continue
            print(f"[prep_sfx] {name:14s} {build(name, entry, tmp)}")


if __name__ == "__main__":
    main()
