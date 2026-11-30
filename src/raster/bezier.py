"""
Cubic Bézier curves, evaluated with Bernstein polynomials and De Casteljau.

Used in: the wavy lower edge of the moss lips and the grass blades
(terrain.py), hanging vines and frailejón leaves, both swaying
(decor.py). Later also the Stone Condor's swoop path and UI ornaments.

A cubic Bézier with control points P0..P3:
    B(t) = (1-t)^3 P0 + 3(1-t)^2 t P1 + 3(1-t) t^2 P2 + t^3 P3,   t in [0, 1]
It starts at P0 heading toward P1 and ends at P3 coming from P2.
De Casteljau evaluates the same point with three rounds of linear
interpolation; it is numerically stable and easy to explain.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from math import hypot

from src.raster.lines import polyline


def bernstein(p0, p1, p2, p3, t):
    """Point of the cubic at t using the Bernstein form."""
    u = 1.0 - t
    w0, w1, w2, w3 = u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t
    return (w0 * p0[0] + w1 * p1[0] + w2 * p2[0] + w3 * p3[0],
            w0 * p0[1] + w1 * p1[1] + w2 * p2[1] + w3 * p3[1])


def de_casteljau(p0, p1, p2, p3, t):
    """Point of the cubic at t by repeated linear interpolation."""
    def lerp(a, b):
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    a, b, c = lerp(p0, p1), lerp(p1, p2), lerp(p2, p3)
    d, e = lerp(a, b), lerp(b, c)
    return lerp(d, e)


def sample(p0, p1, p2, p3, steps=None):
    """steps + 1 points along the curve.

    By default the number of steps grows with the control polygon's
    length (~1 step every 4 px), so small and large curves look smooth.
    """
    if steps is None:
        length = hypot(p1[0] - p0[0], p1[1] - p0[1]) \
            + hypot(p2[0] - p1[0], p2[1] - p1[1]) \
            + hypot(p3[0] - p2[0], p3[1] - p2[1])
        steps = max(4, int(length / 4))
    return [de_casteljau(p0, p1, p2, p3, k / steps) for k in range(steps + 1)]


def rasterize(p0, p1, p2, p3, steps=None):
    """Connected pixels of the curve: samples joined with Bresenham."""
    return polyline(sample(p0, p1, p2, p3, steps))
