"""
Drifting fog bands and the fog tint that grows as the story advances.

Fog texture: a small grid of tileable 2D value noise, built once. Its
values become alpha (above a threshold, so the fog has gaps), and the
small Surface is smooth-scaled up, which gives soft edges for free. A
band is drawn twice side by side and scrolled with time plus a parallax
fraction of the camera, wrapping around: the fog drifts endlessly.

Fog level (Tiled room property fog_level, 0..1):
- scales the opacity of the bands;
- adds a flat tint of the fog color over the background, which washes out
  its colors ("the Hollow Fog drains color"). It's drawn before the
  terrain and Tunjo, so those keep their color.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import pygame

from src.core.config import VIEW_H, VIEW_W
from src.raster.noise import tileable_noise_2d

TEXTURE_W, TEXTURE_H = 64, 16           # noise resolution before scaling
BAND_W = 1024                           # scaled band width (wider than the view)
BAND_H = round(VIEW_H * 0.41)           # band height, a fraction of the view


def make_fog_texture(color, seed):
    """Wide soft fog band with per-pixel alpha from noise."""
    values = tileable_noise_2d(TEXTURE_W, TEXTURE_H, cells=4, octaves=3, seed=seed)
    small = pygame.Surface((TEXTURE_W, TEXTURE_H), pygame.SRCALPHA)
    for y, row in enumerate(values):
        fade = 1 - abs(y / (TEXTURE_H - 1) * 2 - 1)        # thicker in the middle
        for x, v in enumerate(row):
            alpha = max(0.0, (v - 0.38) * 2.4) * fade
            small.set_at((x, y), (*color, min(255, round(alpha * 255))))
    return pygame.transform.smoothscale(small, (BAND_W, BAND_H)).convert_alpha()


class Fog:
    """Fog bands behind and in front of the terrain, plus the color wash."""

    # (screen y as a fraction of the view height, parallax factor,
    #  drift speed px/s, opacity, in front?)
    BANDS = ((0.28, 0.15, 4.0, 0.55, False),
             (0.56, 0.35, 6.5, 0.70, False),
             (0.72, 1.10, 12.0, 0.35, True))

    def __init__(self, texture, color, level):
        """texture comes from make_fog_texture (cached globally)."""
        self.level = level
        self.bands = []
        for y_frac, factor, speed, opacity, front in self.BANDS:
            y = round(VIEW_H * y_frac)
            band = texture.copy()
            band.set_alpha(round(255 * min(1.0, opacity * (0.35 + level))))
            self.bands.append((band, y, factor, speed, front))
        self.wash = pygame.Surface((VIEW_W, VIEW_H))
        self.wash.fill(color)
        self.wash.set_alpha(round(110 * level))

    def draw(self, surface, camera_offset, time, front):
        """Draw the back (front=False) or front (front=True) bands."""
        if not front and self.level > 0:
            surface.blit(self.wash, (0, 0))
        cx, cy = camera_offset
        for band, y, factor, speed, is_front in self.bands:
            if is_front != front:
                continue
            # Round once: two separately truncated floats would overlap by
            # 1 px and show a bright seam where the copies meet.
            shift = int(time * speed + cx * factor) % BAND_W
            screen_y = round(y - cy * factor * 0.3)
            surface.blit(band, (-shift, screen_y))
            surface.blit(band, (BAND_W - shift, screen_y))
