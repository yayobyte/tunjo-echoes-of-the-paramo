"""
Drifting fog bands and the fog tint that grows as the story advances.

Fog texture: a small grid of tileable 2D value noise, built once. Its
values become alpha (above a threshold, so the fog has gaps), and the
small Surface is smooth-scaled up (to screen resolution: sizes in world
pixels times WORLD_SCALE), which gives soft edges for free. A
band is drawn twice side by side and scrolled with time plus a parallax
fraction of the camera, wrapping around: the fog drifts endlessly.

Fog level (Tiled room property fog_level, 0..1):
- scales the opacity of the bands. The opacity is multiplied into each
  band's own alpha once (a Surface with both per-pixel and whole-surface
  alpha takes SDL's slowest blit path: 1.7 ms against 0.27 ms for two
  band copies at 1080p);
- tints the background toward the fog color, which washes out its colors
  ("the Hollow Fog drains color"); the terrain and Tunjo keep theirs. The
  tint is BAKED into the sky and the parallax layers when the room loads
  (wash_into), instead of a full-screen blit every frame. It's the same
  image: a tint c' = c (1 - w) + F w is linear, so it distributes over
  alpha compositing:
      tint(a L + (1 - a) B) = a tint(L) + (1 - a) tint(B).

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import pygame

from src.core.config import VIEW_H, WORLD_SCALE
from src.raster.noise import tileable_noise_2d

TEXTURE_W, TEXTURE_H = 64, 16           # noise resolution before scaling
BAND_W = 1024                           # band width, world px (wider than the view)
BAND_H = round(VIEW_H * 0.41)           # band height, a fraction of the view
K = WORLD_SCALE


def make_fog_texture(color, seed):
    """Wide soft fog band with per-pixel alpha from noise."""
    values = tileable_noise_2d(TEXTURE_W, TEXTURE_H, cells=4, octaves=3, seed=seed)
    small = pygame.Surface((TEXTURE_W, TEXTURE_H), pygame.SRCALPHA)
    for y, row in enumerate(values):
        fade = 1 - abs(y / (TEXTURE_H - 1) * 2 - 1)        # thicker in the middle
        for x, v in enumerate(row):
            alpha = max(0.0, (v - 0.38) * 2.4) * fade
            small.set_at((x, y), (*color, min(255, round(alpha * 255))))
    return pygame.transform.smoothscale(small, (BAND_W * K, BAND_H * K)).convert_alpha()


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
        self.color = color
        self.bands = []
        for y_frac, factor, speed, opacity, front in self.BANDS:
            y = round(VIEW_H * y_frac)
            band = texture.copy()
            a = round(255 * min(1.0, opacity * (0.35 + level)))
            band.fill((255, 255, 255, a), special_flags=pygame.BLEND_RGBA_MULT)
            self.bands.append((band, y, factor, speed, front))

    def wash_into(self, surfaces):
        """Tint Surfaces toward the fog color, once (see the module
        docstring): c' = c (1 - w) + F w, with w = 110/255 * level. Only
        RGB changes; per-pixel alpha is kept."""
        w = 110 / 255 * self.level
        if w <= 0:
            return
        keep = round(255 * (1 - w))
        add = tuple(round(c * w) for c in self.color)
        for surface in surfaces:
            surface.fill((keep, keep, keep), special_flags=pygame.BLEND_RGB_MULT)
            surface.fill(add, special_flags=pygame.BLEND_RGB_ADD)

    def washed(self, background):
        """A ParallaxBackground with the wash baked into its sky and its
        painted back layers (and their fillers)."""
        layers = []
        if background.painted is not None:
            for layer in background.painted.back:
                layers += [layer.image] + ([layer.filler] if layer.filler else [])
        self.wash_into([background.sky] + layers)
        return background

    def draw(self, surface, camera_offset, time, front):
        """Draw the back (front=False) or front (front=True) bands."""
        cx, cy = camera_offset
        for band, y, factor, speed, is_front in self.bands:
            if is_front != front:
                continue
            # Round once: two separately truncated floats would overlap by
            # 1 px and show a bright seam where the copies meet.
            shift = int((time * speed + cx * factor) * K) % (BAND_W * K)
            screen_y = round((y - cy * factor * 0.3) * K)
            surface.blit(band, (-shift, screen_y))
            surface.blit(band, (BAND_W * K - shift, screen_y))
