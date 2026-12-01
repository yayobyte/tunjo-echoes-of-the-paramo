"""
Drawing in world pixels at screen resolution.

The world is laid out in world pixels (a tile is 24, Tunjo is 44 tall, the
view is 640x360), but it is drawn on the 1920x1080 screen, S = 3 screen
pixels per world pixel. These helpers take the SAME world-pixel geometry
the art was designed in and rasterize it at S times the resolution with
the hand-written algorithms, so a curve or a circle gets smooth, fine
edges instead of 3x3 blocks:

    polygon   scanline fill of the scaled vertices (v * S)
    disc      midpoint-circle spans, center and radius scaled
    ring      midpoint-circle outline, drawn with a round-ish brush
    line      Bresenham between the scaled endpoints, with a brush
    curve     cubic Bezier sampled and joined with Bresenham, with a brush
    rect      a filled rectangle (Surface.fill)

Coordinates: a world pixel x covers screen pixels [x*S, x*S + S). Polygon
vertices are continuous coordinates, so they scale exactly (v * S). Pixel
coordinates (a line's endpoints, a disc's center) name a whole world
pixel, so they map to its center pixel on the screen: x*S + S//2.

Line width is given in world pixels and may be fractional: width 1 is a
3-px stroke (the old weight), 0.67 a 2-px one (finer than the pixel art
could draw).

Everything here runs at load time, while building cached art.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from math import ceil

import pygame

from src.core.config import WORLD_SCALE
from src.raster.bezier import rasterize
from src.raster.circle import circle_points, disc_spans
from src.raster.lines import bresenham, polyline as join
from src.raster.paint import fill_disc_spans, fill_spans
from src.raster.scanline import polygon_spans

S = WORLD_SCALE
HALF = S // 2


def canvas(w, h):
    """Transparent Surface for art w x h world pixels."""
    return pygame.Surface((max(1, ceil(w * S)), max(1, ceil(h * S))), pygame.SRCALPHA)


def at(v):
    """A world-pixel coordinate -> the screen pixel at its center."""
    return round(v * S) + HALF


def brush(surface, pixels, color, width=1.0):
    """Stamp a square brush `width` world px wide on every pixel."""
    size = max(1, round(width * S))
    lo = size // 2
    fill = surface.fill
    if size == 1:
        set_at = surface.set_at
        w, h = surface.get_size()
        for x, y in pixels:
            if 0 <= x < w and 0 <= y < h:
                set_at((x, y), color)
        return
    for x, y in pixels:
        fill(color, (x - lo, y - lo, size, size))


def polygon(surface, points, color):
    """Scanline-filled polygon; points in world pixels (continuous)."""
    fill_spans(surface, polygon_spans([(x * S, y * S) for x, y in points]), color)


def disc(surface, cx, cy, r, color):
    """Midpoint-circle disc centered on world pixel (cx, cy), radius r."""
    fill_disc_spans(surface, disc_spans(at(cx), at(cy), round(r * S + HALF)), color)


def ring(surface, cx, cy, r, color, width=1.0):
    """Midpoint-circle outline, `width` world px thick."""
    brush(surface, circle_points(at(cx), at(cy), round(r * S)), color, width)


def line(surface, p0, p1, color, width=1.0):
    """Bresenham segment between world pixels p0 and p1."""
    brush(surface, bresenham(at(p0[0]), at(p0[1]), at(p1[0]), at(p1[1])), color, width)


def polyline(surface, points, color, width=1.0):
    """Connected Bresenham segments through world pixels."""
    brush(surface, join([(at(x), at(y)) for x, y in points]), color, width)


def curve(surface, p0, p1, p2, p3, color, width=1.0):
    """Cubic Bezier through world-pixel control points."""
    scaled = [(x * S + HALF, y * S + HALF) for x, y in (p0, p1, p2, p3)]
    brush(surface, rasterize(*scaled), color, width)


def rect(surface, color, x, y, w, h):
    """Filled rectangle in world pixels."""
    surface.fill(color, (round(x * S), round(y * S), max(1, round(w * S)), max(1, round(h * S))))


def pixel(surface, x, y, color, size=1.0):
    """One world pixel (a dot `size` world px wide), e.g. an eye."""
    rect(surface, color, x, y, size, size)


def size(surface):
    """A screen-resolution Surface's size in world pixels (ints when exact,
    as for every Surface made at a whole world-pixel size)."""
    w, h = surface.get_size()
    return (w // S if w % S == 0 else w / S), (h // S if h % S == 0 else h / S)
