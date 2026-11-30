"""
Scanline polygon fill (even-odd rule).

Used in: mountain and ridge silhouettes of the parallax layers
(background.py), moss lips on terrain edges, spike thorns, frailejón
trunks (decor.py) and temple silhouettes.

Algorithm: for every pixel row y (sampled at the pixel center y + 0.5),
intersect the horizontal line with each polygon edge that spans it:
    x = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
Sort the crossings and fill between pairs: (c0, c1), (c2, c3), ...
Horizontal edges never cross a scanline and are skipped. Testing
y0 <= y < y1 counts each shared vertex once, so there are no gaps or
double spans.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from math import ceil, floor


def polygon_spans(vertices):
    """Spans (y, x_start, x_end_exclusive) covering a simple polygon."""
    if len(vertices) < 3:
        return []
    ys = [v[1] for v in vertices]
    edges = list(zip(vertices, vertices[1:] + vertices[:1]))
    spans = []
    for y in range(floor(min(ys)), ceil(max(ys)) + 1):
        sample_y = y + 0.5
        crossings = []
        for (x0, y0), (x1, y1) in edges:
            if y0 == y1:
                continue
            if y0 > y1:
                x0, y0, x1, y1 = x1, y1, x0, y0
            if y0 <= sample_y < y1:
                crossings.append(x0 + (sample_y - y0) * (x1 - x0) / (y1 - y0))
        crossings.sort()
        for left, right in zip(crossings[::2], crossings[1::2]):
            start, end = round(left), round(right)
            if end > start:
                spans.append((y, start, end))
    return spans
