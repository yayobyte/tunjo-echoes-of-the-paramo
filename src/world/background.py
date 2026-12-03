"""
Background: a sky gradient plus the biome's painted parallax layers.

Each biome's background is a stack of high-resolution painted layers in
assets/backgrounds/<biome>/ (layers.json; src/world/painted.py): the back
ones are drawn here, before the terrain, and the front one after the
characters (draw_front).

The sky gradient is built in code, one fill per row, and is always drawn
first: it shows wherever the paintings leave the screen uncovered, and it
is the whole background if a biome's layers.json is missing or damaged
(load_painted prints a notice; the game never crashes over it).

History: before the paintings, the background was 3-4 silhouette ridges
drawn by code (fractal value noise filled with the scanline algorithm),
with wax palms, frailejones, streams and colonial ruins rasterized into
them. All five biomes now have paintings, so that code was removed; the
noise and scanline algorithms are still used by the terrain, the fog, the
water and the splash screen.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import pygame

from src.core.config import VIEW_H, VIEW_W, WORLD_SCALE
from src.world.painted import load_painted

K = WORLD_SCALE


def build_sky(top, bottom):
    """Screen-size vertical gradient, one fill per row."""
    w, h = VIEW_W * K, VIEW_H * K
    sky = pygame.Surface((w, h))
    for y in range(h):
        t = y / (h - 1)
        sky.fill(tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)), (0, y, w, 1))
    return sky.convert()


class ParallaxBackground:
    """Sky + painted layers for one room, built once at room load."""

    def __init__(self, biome, room_h, seed=0, props_override=None):
        """Build the sky and load the biome's painted layers (seed: the
        room's, so its foreground objects are placed differently;
        props_override: the room's fore_spacing / fore_chance / fore_at, if any)."""
        self.sky = build_sky(biome.sky_top, biome.sky_bottom)
        self.painted = load_painted(biome.name, room_h, seed, props_override)

    def draw(self, surface, camera_offset):
        """Sky, then the painted layers behind the play."""
        surface.blit(self.sky, (0, 0))
        if self.painted is not None:
            self.painted.draw_back(surface, camera_offset)

    def draw_front(self, surface, camera_offset):
        """Painted layers in front of the characters."""
        if self.painted is not None:
            self.painted.draw_front(surface, camera_offset)
