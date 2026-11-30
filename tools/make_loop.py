"""
Turn a generated music track into a seamless game loop, or a short
stinger (OGG Vorbis).

    python3 tools/make_loop.py art_src/music/exploration.mp3 \\
        assets/audio/music/exploration.ogg [--skip 5] [--before-end 5] [--lufs -18]
    python3 tools/make_loop.py art_src/music/stinger_pickup.mp3 \\
        assets/audio/sfx/pickup.ogg --stinger 4 --lufs -16

The game plays each track as one Sound with loops=-1 (src/audio/mixer.py),
so the file's last sample must flow into its first. AI tracks usually have
a soft intro and a fade-out, so the loop is cut from the middle:

1. Onset envelope: the audio is decoded (ffmpeg) to mono at 4 kHz; the
   energy of each 10 ms hop is measured and only its rises are kept
   (e[i] = max(0, E[i] - E[i-1])), which peak on drum hits and plucks.
2. Beat: the envelope's autocorrelation, averaged over its terms,
       R(k) = (1 / (n - k)) * sum_i e[i] * e[i + k]
   peaks at multiples of the beat. The highest local peak between 0.45
   and 1.5 s (40 to 133 BPM) is taken as the beat: faster lags tend to be
   eighth notes. A bar is 4 beats.
3. Loop start S: the strongest onset within one bar after --skip seconds
   (past the intro).
4. Loop end L: S plus a whole number of bars, as late as possible but at
   least --before-end seconds before the end (before the fade-out). It is
   then moved by up to +-60 ms to where the envelope just before L best
   matches the envelope just before S (normalized cross-correlation), so
   the beat lines up at the seam.
5. Seam: the last XFADE seconds of the loop [L - x, L] fade out while the
   audio just before the start [S - x, S] fades in (equal-power curves).
   The loop therefore ends on what precedes S, and the repeat continues
   into S without a jump.
6. Loudness: the loop is measured (EBU R128 integrated loudness) and a
   single gain brings it to --lufs (default -18 LUFS, leaving room for the
   effects). If that gain would push the highest peak above -1.5 dBFS, the
   gain is lowered instead (no limiter: a limiter's look-ahead delays the
   audio and puts a click at the seam).
7. Encoding, chosen by the output's extension, 44.1 kHz stereo (the
   game's mixer format):
   .ogg (the default choice): rendered to WAV by ffmpeg, then encoded by
     oggenc, the reference Vorbis encoder (vorbis-tools), at --quality 7
     (about 220 kbps; the generated sources are about 192 kbps MP3, so
     that is their quality ceiling anyway). oggenc keeps the exact length,
     so the seam stays seamless. ffmpeg's own built-in Vorbis encoder is
     NOT used: it damages the last block, which clicked at the seam
     (measured: a 5,000+ jump at the wrap against 93 in WAV/FLAC).
   .flac: lossless and sample-exact, about 7x bigger; no audible gain
     over the MP3 source.
   (Opus was 0.06 s short in the game, whose decoder ignores Opus
   pre-skip, so it isn't offered.)

Stingers (--stinger SECONDS): for short musical sound effects (an ability
gained, the boss freed, the end). The track's opening is kept up to the
quietest 100 ms within 1 s of SECONDS (a natural breath between phrases),
faded out over the last FADE_OUT seconds, leveled to --lufs (use about
-16 for stingers) and written as OGG. The game plays a file named after a
sound in src/audio/sfx.py instead of its synthesized version.

Prints the beat, S, L and the loudness, so the choice can be checked; the
result should still be listened to across the seam.

Needs ffmpeg and, for .ogg, oggenc (vorbis-tools) on the PATH: development
tools, like Blender (macOS: brew install ffmpeg vorbis-tools); the game
uses neither. Standard library only.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import argparse
import array
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RATE = 4000                # analysis sample rate (Hz)
HOP = 40                   # samples per envelope hop (10 ms)
HOPS_PER_S = RATE // HOP
XFADE = 0.5                # seconds of crossfade at the seam
MATCH = 2.0                # seconds of envelope compared when refining L
NUDGE = 6                  # hops (+-60 ms) L may move while refining
FADE_OUT = 1.2             # seconds of fade at the end of a stinger


def fail(message):
    """Clear error, exit code 1."""
    sys.exit(f"[make_loop] ERROR: {message}")


def decode(path):
    """Mono 16-bit samples at RATE (ffmpeg)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "s16le",
                          "-ac", "1", "-ar", str(RATE), "-"],
                         capture_output=True, check=True).stdout
    samples = array.array("h")
    samples.frombytes(raw)
    return samples


def onset_envelope(samples):
    """Energy rises per hop (step 1)."""
    energy = [sum(x * x for x in samples[i:i + HOP]) / HOP
              for i in range(0, len(samples) - HOP, HOP)]
    return [0.0] + [max(0.0, b - a) for a, b in zip(energy, energy[1:])]


def beat_period(env):
    """Hops per beat: the highest local autocorrelation peak, 0.45-1.5 s (step 2)."""
    lo, hi = int(0.45 * HOPS_PER_S), int(1.5 * HOPS_PER_S)
    n = len(env)
    r = {k: sum(env[i] * env[i + k] for i in range(0, n - k)) / (n - k)
         for k in range(lo - 1, hi + 2)}
    peaks = [k for k in range(lo, hi + 1) if r[k] >= r[k - 1] and r[k] >= r[k + 1]]
    return max(peaks or range(lo, hi + 1), key=lambda k: r[k])


def similarity(env, a, b, length):
    """Normalized cross-correlation of env[a-length:a] and env[b-length:b]."""
    x, y = env[a - length:a], env[b - length:b]
    dot = sum(p * q for p, q in zip(x, y))
    norm = math.sqrt(sum(p * p for p in x) * sum(q * q for q in y)) or 1.0
    return dot / norm


def peak_db(source, graph):
    """Highest sample of the graph's [loop] output, in dBFS (volumedetect)."""
    out = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(source),
                          "-filter_complex", f"{graph};[loop]volumedetect[m]", "-map", "[m]",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    found = re.findall(r"max_volume:\s+(-?[\d.]+) dB", out)
    if not found:
        fail("could not measure the peak")
    return float(found[-1])


def loudness(source, graph=None):
    """Integrated loudness (LUFS) of a file, or of a filter graph's [loop]
    output, from ffmpeg's ebur128 filter."""
    if graph:
        args = ["-i", str(source), "-filter_complex", f"{graph};[loop]ebur128[m]", "-map", "[m]"]
    else:
        args = ["-i", str(source), "-af", "ebur128"]
    out = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args, "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    found = re.findall(r"I:\s+(-?[\d.]+) LUFS", out)
    if not found:
        fail("could not measure loudness")
    return float(found[-1])


def seam_filter(start, end):
    """ffmpeg filter graph: the loop [start, end] with the crossfaded seam (step 5)."""
    x = XFADE
    return (f"[0:a]asplit=3[a][b][c];"
            f"[a]atrim={start:.4f}:{end - x:.4f},asetpts=PTS-STARTPTS[body];"
            f"[b]atrim={end - x:.4f}:{end:.4f},asetpts=PTS-STARTPTS,"
            f"afade=t=out:d={x}:curve=qsin[tail];"
            f"[c]atrim={start - x:.4f}:{start:.4f},asetpts=PTS-STARTPTS,"
            f"afade=t=in:d={x}:curve=qsin[head];"
            f"[tail][head]amix=inputs=2:normalize=0[seam];"
            f"[body][seam]concat=n=2:v=0:a=1[loop]")


def encode(source, graph, out, lufs, quality):
    """Level the graph's [loop] output to `lufs` (peak kept under -1.5 dBFS)
    and write it as FLAC or OGG Vorbis (step 7)."""
    gain = min(lufs - loudness(source, graph), -1.5 - peak_db(source, graph))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    render = ["ffmpeg", "-v", "error", "-y", "-i", str(source), "-filter_complex",
              f"{graph};[loop]volume={gain:.2f}dB[out]", "-map", "[out]",
              "-map_metadata", "-1", "-fflags", "+bitexact", "-ar", "44100", "-ac", "2"]
    if out.suffix.lower() == ".flac":
        subprocess.run([*render, "-c:a", "flac", "-compression_level", "8", str(out)], check=True)
        return gain
    if not shutil.which("oggenc"):
        fail("oggenc (vorbis-tools) is needed for .ogg: ffmpeg's built-in Vorbis encoder "
             "clicks at the loop seam. Install vorbis-tools, or write .flac")
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "loop.wav"
        subprocess.run([*render, "-c:a", "pcm_s16le", str(wav)], check=True)
        subprocess.run(["oggenc", "--quiet", "-q", str(quality), "-o", str(out), str(wav)],
                       check=True)
    return gain


def stinger(source, out, seconds, lufs, quality):
    """The opening of a track, ending at a quiet moment near `seconds`."""
    samples = decode(source)
    window = HOP * 10                                                   # 100 ms
    energy = [sum(x * x for x in samples[i:i + window])
              for i in range(0, len(samples) - window, window)]
    lo, hi = int((seconds - 1) * 10), int((seconds + 1) * 10)
    if hi >= len(energy):
        fail(f"the track is shorter than {seconds + 1:.0f} s")
    cut = (min(range(lo, hi + 1), key=lambda i: energy[i]) + 1) / 10
    graph = (f"[0:a]atrim=0:{cut:.2f},asetpts=PTS-STARTPTS,"
             f"afade=t=out:st={cut - FADE_OUT:.2f}:d={FADE_OUT}[loop]")
    gain = encode(source, graph, out, lufs, quality)
    print(f"[make_loop] stinger {out}: {cut:.1f} s (cut at the quietest point near "
          f"{seconds:g} s), gain {gain:+.1f} dB, {loudness(out):.1f} LUFS")


def main():
    """Analyze, cut, crossfade, level and encode."""
    parser = argparse.ArgumentParser(description="Make a seamless game music loop.")
    parser.add_argument("source", help="generated track (mp3, wav, ...)")
    parser.add_argument("out", help="output .ogg (or .flac), "
                                    "e.g. assets/audio/music/exploration.ogg")
    parser.add_argument("--skip", type=float, default=5.0, help="seconds of intro to skip")
    parser.add_argument("--before-end", type=float, default=5.0,
                        help="seconds before the end the loop must stop (the fade-out)")
    parser.add_argument("--lufs", type=float, default=-18.0, help="target loudness")
    parser.add_argument("--quality", type=float, default=7.0, help="Vorbis quality (0-10)")
    parser.add_argument("--stinger", type=float, default=0.0,
                        help="make a short stinger of about this many seconds instead of a loop")
    args = parser.parse_args()
    if not shutil.which("ffmpeg"):
        fail("ffmpeg is not on the PATH")
    source = Path(args.source)
    if not source.is_file():
        fail(f"{source} not found")
    if args.stinger:
        stinger(source, args.out, args.stinger, args.lufs, args.quality)
        return

    env = onset_envelope(decode(source))
    duration = len(env) / HOPS_PER_S
    beat = beat_period(env)
    bar = 4 * beat
    skip = int(max(args.skip, XFADE + MATCH) * HOPS_PER_S)
    start = max(range(skip, skip + bar), key=lambda i: env[i])
    last = int((duration - args.before_end) * HOPS_PER_S)
    bars = (last - start) // bar
    if bars < 4:
        fail(f"only {bars} bars between the intro and the fade-out; lower --skip/--before-end")
    length = int(MATCH * HOPS_PER_S)
    end = start + bars * bar
    end = max(range(end - NUDGE, min(end + NUDGE, last) + 1),
              key=lambda e: similarity(env, start, e, length))
    s, e = start / HOPS_PER_S, end / HOPS_PER_S
    print(f"[make_loop] {source.name}: {duration:.1f} s, beat {beat / HOPS_PER_S:.3f} s "
          f"({60 * HOPS_PER_S / beat:.1f} BPM), loop {s:.2f}-{e:.2f} s "
          f"({bars} bars, {e - s:.1f} s), seam match {similarity(env, start, end, length):.2f}")

    graph = seam_filter(s, e)
    measured = loudness(source, graph)
    gain = encode(source, graph, args.out, args.lufs, args.quality)
    final = loudness(args.out)
    size = Path(args.out).stat().st_size / 1e6
    print(f"[make_loop] wrote {args.out}: {e - s:.1f} s, {size:.1f} MB, "
          f"{measured:.1f} -> {final:.1f} LUFS (gain {gain:+.1f} dB)")


if __name__ == "__main__":
    main()
