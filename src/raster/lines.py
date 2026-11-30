"""
Bresenham line rasterization (integer-only).

Used in: grass blades and vine strokes (terrain.py, decor.py, which join
the sampled points of Bézier curves), plank wood grain and moss outlines.
Later also the map screen, slash trails and UI frames.

Algorithm: step one pixel at a time along the major axis. An integer error
term accumulates the minor-axis drift and decides when to step on the minor
axis too. Every octant is handled with sign variables sx, sy.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""


def bresenham(x0, y0, x1, y1):
    """Integer pixels of the segment (x0, y0)-(x1, y1), both ends included."""
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    error = dx + dy                      # error of the pixel being plotted
    points = []
    while True:
        points.append((x0, y0))
        if x0 == x1 and y0 == y1:
            return points
        doubled = 2 * error
        if doubled >= dy:                # step on x
            error += dy
            x0 += sx
        if doubled <= dx:                # step on y
            error += dx
            y0 += sy


def polyline(points):
    """Pixels of a connected polyline (consecutive Bresenham segments)."""
    pixels = []
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        segment = bresenham(round(x0), round(y0), round(x1), round(y1))
        pixels.extend(segment if not pixels else segment[1:])
    return pixels
