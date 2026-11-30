"""
Putting rasterized results onto Surfaces.

The algorithms in this package only compute pixels and spans. These
helpers write them into a Surface:
- Surface.set_at for single pixels;
- Surface.fill of a 1-pixel-tall rectangle for a horizontal span.
pygame.draw is never used. Everything here runs at load time, while
building cached art, not per frame.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""


def plot(surface, pixels, color, thickness=1):
    """Write pixels; thickness 2 also paints the pixel to the right and below."""
    width, height = surface.get_size()
    set_at = surface.set_at
    for x, y in pixels:
        if 0 <= x < width and 0 <= y < height:
            set_at((x, y), color)
        if thickness > 1:
            if x + 1 < width and 0 <= y < height:
                set_at((x + 1, y), color)
            if 0 <= x < width and y + 1 < height:
                set_at((x, y + 1), color)


def fill_spans(surface, spans, color):
    """Fill (y, x_start, x_end_exclusive) spans, as from polygon_spans."""
    fill = surface.fill
    for y, start, end in spans:
        fill(color, (start, y, end - start, 1))


def fill_disc_spans(surface, spans, color):
    """Fill {row: (x_start, x_end_inclusive)} spans, as from disc_spans."""
    fill = surface.fill
    for y, (start, end) in spans.items():
        fill(color, (start, y, end - start + 1, 1))
