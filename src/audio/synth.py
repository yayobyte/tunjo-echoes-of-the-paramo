"""
A small jsfxr-style sound synthesizer: placeholder sound effects made from
a few numbers each, at start-up, with no audio files.

A sound is one or more Voices mixed together. Each voice is an oscillator
whose pitch moves over time, shaped by a volume envelope:

    pitch    f(t) = freq * 2^(slide * t) * 2^(vib_depth/12 * sin(2 pi vib_rate t))
             (slide in octaves per second; after `arp_time`, f is also
             multiplied by `arp_ratio`: the jump of a pickup jingle)
    phase    p <- p + f(t) / rate          (cycles; the fractional part is used)
    wave     square   +1 while frac(p) < duty, else -1
             saw      2 frac(p) - 1
             triangle 1 - 4 |frac(p) - 0.5|
             sine     sin(2 pi p)
             noise    a new random value every cycle (sample and hold), so
                      the pitch sets how bright the hiss is
    envelope rises over `attack`, holds for `sustain` (with an extra
             `punch` that fades during it), falls to 0 over `decay`
    filter   optional one-pole low-pass  y <- y + k (x - y),  k = `smooth`
             (1 = no filtering; small k = duller, softer)

Samples are summed, clipped to [-1, 1] and written as signed 16-bit
integers into an array, duplicated per output channel to match the mixer.
That buffer becomes a pygame Sound directly (Sound(buffer=...)), so no
files and no numpy are needed. The whole bank takes a fraction of a second
to render (timed in the F3 overlay); a few hundred thousand samples of
pure Python, run once.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import random
from array import array
from dataclasses import dataclass
from math import pi, sin

TAU = 2 * pi


@dataclass(frozen=True)
class Voice:
    """One oscillator with its pitch movement and envelope (see above)."""

    wave: str = "square"
    freq: float = 440.0
    slide: float = 0.0
    attack: float = 0.004
    sustain: float = 0.04
    decay: float = 0.1
    punch: float = 0.0
    duty: float = 0.5
    vib_depth: float = 0.0       # semitones
    vib_rate: float = 0.0        # Hz
    arp_time: float = 0.0        # s (0 = no arpeggio)
    arp_ratio: float = 1.0
    smooth: float = 1.0
    volume: float = 0.5
    delay: float = 0.0           # s of silence before this voice starts

    @property
    def length(self):
        """Seconds from the sound's start to the end of this voice."""
        return self.delay + self.attack + self.sustain + self.decay


def render_voice(voice, rate, out, seed):
    """Add one voice into the float list `out` (already long enough)."""
    rng = random.Random(seed)
    v = voice
    start = int(v.delay * rate)
    n = int((v.attack + v.sustain + v.decay) * rate)
    attack_n = max(1, int(v.attack * rate))
    sustain_end = attack_n + int(v.sustain * rate)
    decay_n = max(1, n - sustain_end)
    phase, noise, y = 0.0, rng.uniform(-1, 1), 0.0
    inv_rate = 1.0 / rate
    for i in range(n):
        t = i * inv_rate
        f = v.freq * 2 ** (v.slide * t)
        if v.vib_depth:
            f *= 2 ** (v.vib_depth / 12 * sin(TAU * v.vib_rate * t))
        if v.arp_time and t >= v.arp_time:
            f *= v.arp_ratio
        phase += f * inv_rate
        if phase >= 1.0:
            phase -= int(phase)
            noise = rng.uniform(-1, 1)
        wave = v.wave
        if wave == "square":
            x = 1.0 if phase < v.duty else -1.0
        elif wave == "saw":
            x = 2 * phase - 1
        elif wave == "triangle":
            x = 1 - 4 * abs(phase - 0.5)
        elif wave == "sine":
            x = sin(TAU * phase)
        else:
            x = noise
        y += v.smooth * (x - y)
        if i < attack_n:
            env = i / attack_n
        elif i < sustain_end:
            env = 1 + v.punch * (1 - (i - attack_n) / max(1, sustain_end - attack_n))
        else:
            env = max(0.0, 1 - (i - sustain_end) / decay_n)
        out[start + i] += y * env * v.volume


def render(voices, rate, channels, seed=1):
    """The voices mixed into a signed 16-bit buffer for Sound(buffer=...)."""
    length = int(max(v.length for v in voices) * rate) + 1
    mix = [0.0] * length
    for k, voice in enumerate(voices):
        render_voice(voice, rate, mix, seed + k)
    mono = array("h", (int(max(-1.0, min(1.0, s)) * 32000) for s in mix))
    if channels == 1:
        return mono
    out = array("h", bytes(2 * length * channels))
    for c in range(channels):
        out[c::channels] = mono          # the same signal in every channel
    return out
