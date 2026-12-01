"""
Value noise in 1D and 2D, with fractal octaves.

Used in: the rock texture and moss irregularity (terrain.py), fog and
cloud bands (fx/fog.py), the screen shake (fx/shake.py), water ripples and
waterfall streaks (fx/water.py), and the splash screen's ridge line
(ui/splash.py, 1D).

Algorithm: assign a pseudo-random value in [0, 1] to every integer lattice
point (a deterministic hash of the coordinates and a seed, so the same
seed always gives the same world). Between lattice points, interpolate
with the smoothstep curve s(t) = t^2 (3 - 2t), which has zero slope at
the lattice points, so there are no visible creases. In 2D, interpolate
along x on the two rows, then along y.
Fractal noise sums octaves: each octave doubles the frequency and halves
the amplitude, adding finer detail on top of the large shapes.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from math import floor

MASK = 0xFFFFFFFF


def lattice(ix, iy, seed):
    """Deterministic pseudo-random value in [0, 1] for an integer point.

    An integer hash (multiply, xor-shift) of the coordinates and the seed.
    Python's hash() is avoided because it is randomized between runs.
    """
    h = (ix * 374761393 + iy * 668265263 + seed * 2246822519) & MASK
    h = ((h ^ (h >> 13)) * 1274126177) & MASK
    h ^= h >> 16
    return (h & 0xFFFF) / 0xFFFF


def smoothstep(t):
    """s(t) = t^2 (3 - 2t)."""
    return t * t * (3 - 2 * t)


def value_noise_1d(x, seed=0):
    """Smooth noise in [0, 1] along one axis."""
    ix = floor(x)
    t = smoothstep(x - ix)
    a, b = lattice(ix, 0, seed), lattice(ix + 1, 0, seed)
    return a + (b - a) * t


def value_noise_2d(x, y, seed=0):
    """Smooth noise in [0, 1] over the plane."""
    ix, iy = floor(x), floor(y)
    tx, ty = smoothstep(x - ix), smoothstep(y - iy)
    a = lattice(ix, iy, seed)
    b = lattice(ix + 1, iy, seed)
    c = lattice(ix, iy + 1, seed)
    d = lattice(ix + 1, iy + 1, seed)
    top = a + (b - a) * tx
    bottom = c + (d - c) * tx
    return top + (bottom - top) * ty


def fractal_1d(x, octaves=4, seed=0):
    """Sum of octaves of 1D noise, normalized to [0, 1]."""
    total, amplitude, frequency, norm = 0.0, 1.0, 1.0, 0.0
    for octave in range(octaves):
        total += value_noise_1d(x * frequency, seed + octave) * amplitude
        norm += amplitude
        amplitude *= 0.5
        frequency *= 2.0
    return total / norm


def fractal_2d(x, y, octaves=3, seed=0):
    """Sum of octaves of 2D noise, normalized to [0, 1]."""
    total, amplitude, frequency, norm = 0.0, 1.0, 1.0, 0.0
    for octave in range(octaves):
        total += value_noise_2d(x * frequency, y * frequency, seed + octave) * amplitude
        norm += amplitude
        amplitude *= 0.5
        frequency *= 2.0
    return total / norm


def tileable_noise_2d(width, height, cells, octaves=3, seed=0):
    """Grid of fractal noise that wraps at the edges (for repeating tiles).

    Lattice coordinates are taken modulo the period of each octave, so the
    right edge continues the left one and the bottom continues the top.
    Returns a list of rows of floats in [0, 1].
    """
    rows = []
    for py in range(height):
        row = []
        for px in range(width):
            total, amplitude, norm = 0.0, 1.0, 0.0
            period = cells
            for octave in range(octaves):
                x = px / width * period
                y = py / height * period
                ix, iy = floor(x), floor(y)
                tx, ty = smoothstep(x - ix), smoothstep(y - iy)
                s = seed + octave
                a = lattice(ix % period, iy % period, s)
                b = lattice((ix + 1) % period, iy % period, s)
                c = lattice(ix % period, (iy + 1) % period, s)
                d = lattice((ix + 1) % period, (iy + 1) % period, s)
                top = a + (b - a) * tx
                bottom = c + (d - c) * tx
                total += (top + (bottom - top) * ty) * amplitude
                norm += amplitude
                amplitude *= 0.5
                period *= 2
            row.append(total / norm)
        rows.append(row)
    return rows
