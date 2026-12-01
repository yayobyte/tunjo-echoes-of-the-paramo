"""
Soft radial glows, added to the screen with additive blending.

A glow is pre-rendered once, at screen resolution (radius given in world
pixels, times WORLD_SCALE), as concentric filled discs (midpoint circle
spans), drawn from the largest radius to the smallest. Each disc is a
little brighter, so the result is a smooth radial falloff:
    brightness(r) = intensity * (1 - r / R)^2
The background is black. Drawing with BLEND_ADD adds the glow's RGB to
the screen, so black adds nothing and the bright center lights up
whatever is behind it, the way light does.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import pygame

from src.core.config import WORLD_SCALE
from src.raster.circle import disc_spans
from src.raster.paint import fill_disc_spans


def make_glow(radius, color, intensity=1.0, scale=WORLD_SCALE):
    """Square Surface (2R+1, R = radius * scale) with a radial gradient on
    black. World glows give radius in world pixels (scale WORLD_SCALE); the
    UI passes its own pixels with scale=1."""
    radius = round(radius * scale)
    size = 2 * radius + 1
    glow = pygame.Surface((size, size))
    glow.fill((0, 0, 0))
    for r in range(radius, 0, -1):
        k = intensity * (1 - r / radius) ** 2
        shade = tuple(min(255, round(c * k)) for c in color)
        fill_disc_spans(glow, disc_spans(radius, radius, r), shade)
    return glow.convert()


def draw_glow(surface, glow, center, offset=(0, 0), scale=WORLD_SCALE):
    """Add a glow centered at a room point (minus the camera offset), or at
    a UI pixel with scale=1."""
    radius = glow.get_width() // 2
    x = round((center[0] - offset[0]) * scale - radius)
    y = round((center[1] - offset[1]) * scale - radius)
    surface.blit(glow, (x, y), special_flags=pygame.BLEND_ADD)
