"""
Midpoint circle algorithm: outlines and filled discs.

Used in: radial glow gradients (fx/glow.py: concentric filled discs),
particle sprites (fx/particles.py) and the frailejón silhouettes in the
far parallax layers. Later also health masks and map markers.

Algorithm: walk one octant from (0, r) while x <= y, with the decision
variable d = 1 - r, which says whether the midpoint between the two
candidate pixels lies inside the circle:
    d < 0   -> keep y;         d += 2x + 3
    d >= 0  -> y -= 1;         d += 2(x - y) + 5
Each computed (x, y) gives 8 pixels by symmetry. For a filled disc, the
symmetric points give horizontal spans: row cy +/- y spans [cx - x, cx + x]
and row cy +/- x spans [cx - y, cx + y].

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""


def octant_points(r):
    """(x, y) pairs of the first octant for radius r (x from 0 up to y)."""
    x, y, d = 0, r, 1 - r
    points = []
    while x <= y:
        points.append((x, y))
        if d < 0:
            d += 2 * x + 3
        else:
            d += 2 * (x - y) + 5
            y -= 1
        x += 1
    return points


def circle_points(cx, cy, r):
    """Outline pixels of a circle (8-way symmetry)."""
    pixels = set()
    for x, y in octant_points(r):
        for px, py in ((x, y), (y, x), (-x, y), (-y, x),
                       (x, -y), (y, -x), (-x, -y), (-y, -x)):
            pixels.add((cx + px, cy + py))
    return pixels


def disc_spans(cx, cy, r):
    """Filled disc as {row: (x_start, x_end)} spans, x_end inclusive."""
    spans = {}
    for x, y in octant_points(r):
        for row, half in ((cy + y, x), (cy - y, x), (cy + x, y), (cy - x, y)):
            start, end = cx - half, cx + half
            if row in spans:
                old_start, old_end = spans[row]
                start, end = min(start, old_start), max(end, old_end)
            spans[row] = (start, end)
    return spans
