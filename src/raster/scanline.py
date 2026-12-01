"""
Scanline polygon fill (even-odd rule), with an edge table and an active
edge list.

Used in: every filled shape drawn through src/raster/hires.py: terrain
shapes, moss lips and spike thorns (terrain.py), vine leaves (decor.py),
water and waterfall bodies (fx/water.py), the bodies of the code-drawn
creatures and props, the hint rune, and UI shapes (the menu's selection
diamond, message icons, map markers).

Algorithm: for every pixel row y (sampled at the pixel center y + 0.5),
intersect the horizontal line with each polygon edge that spans it:
    x = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
Sort the crossings and fill between pairs: (c0, c1), (c2, c3), ...
Horizontal edges never cross a scanline and are skipped. Testing
y0 <= y < y1 counts each shared vertex once, so there are no gaps or
double spans.

Edge table and active edge list: testing every edge on every row costs
rows x edges, which is too slow for a ridge silhouette of a few hundred
edges drawn at full 1080p resolution. Instead:
1. the EDGE TABLE buckets each edge by the first row it crosses:
       first = ceil(y0 - 0.5),  last = ceil(y1 - 0.5) - 1
   (the rows whose center y + 0.5 lies in [y0, y1));
2. going down the rows, the edges whose first row is reached join the
   ACTIVE EDGE LIST, and edges past their last row leave it;
3. only active edges are intersected, so a row costs about as many
   operations as edges actually cross it (2 for a ridge, a few for a
   creature's body).
The crossing x is computed from the edge's own formula, not accumulated
row by row, so the spans are exactly those of the plain algorithm.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from math import ceil


def polygon_spans(vertices):
    """Spans (y, x_start, x_end_exclusive) covering a simple polygon."""
    if len(vertices) < 3:
        return []
    table = {}                                    # first row -> [(last, x0, y0, dx, dy)]
    for (x0, y0), (x1, y1) in zip(vertices, vertices[1:] + vertices[:1]):
        if y0 == y1:
            continue
        if y0 > y1:
            x0, y0, x1, y1 = x1, y1, x0, y0
        first, last = ceil(y0 - 0.5), ceil(y1 - 0.5) - 1
        if last >= first:
            table.setdefault(first, []).append((last, x0, y0, x1 - x0, y1 - y0))
    if not table:
        return []
    spans = []
    active = []
    rows = sorted(table)
    y, end_row = rows[0], max(edge[0] for edges in table.values() for edge in edges)
    while y <= end_row:
        if y in table:
            active.extend(table[y])
        active = [edge for edge in active if edge[0] >= y]
        sample_y = y + 0.5
        crossings = sorted(x0 + (sample_y - y0) * dx / dy for _, x0, y0, dx, dy in active)
        for left, right in zip(crossings[::2], crossings[1::2]):
            start, end = round(left), round(right)
            if end > start:
                spans.append((y, start, end))
        y += 1
    return spans
