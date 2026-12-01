"""
Water: still pools with a reflection, and waterfalls. Placed by Tiled
rectangles of class `water` and `waterfall`; purely visual (no physics).

Still water (`water`, a thin strip resting on the ground):
- the body is a scanline-filled rectangle in a dark teal, translucent,
  with a pale surface line, built once;
- the reflection: each frame, every row of the strip copies the row of
  the screen the same distance ABOVE the surface (a vertical flip,
  y' = 2 * surface - y - 1), shifted sideways by value noise in time, so
  the image wobbles. The rows are copied into one preallocated buffer and
  blended over the water at a fixed alpha: no Surface is created per
  frame. The reflection shows what is drawn before it (sky, mountains,
  terrain); creatures and Tunjo are drawn later, so they don't reflect;
- ripples: short pale lines (Bresenham), pre-rendered once, that drift
  along the surface, each moved by its own value-noise curve.

Waterfall (`waterfall`, a tall rectangle against a back wall):
- the body is a scanline polygon whose left and right edges are cubic
  Bézier curves (it narrows and sways a little), built once;
- the streaks: a tileable value-noise texture with as many cells across
  the narrow sheet as down a tall strip, so its features are long
  streaks; quantized to 4 alpha steps (pixel look), scrolled down with time and drawn twice to wrap around,
  clipped to the falling sheet;
- at its foot, mist puffs (midpoint-circle discs) swell and fade, and the
  play scene spawns `mist` particles there from the existing pool
  (mist_sources).
Drawn behind the terrain, so platforms pass in front of it.

Resolution: rectangles come from Tiled in world pixels; every Surface here
is built at screen resolution (times WORLD_SCALE, shapes by
src/raster/hires.py), and the reflection copies screen rows.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from math import sin

import pygame

from src.core.config import WORLD_SCALE
from src.raster.bezier import sample
from src.raster.hires import canvas, disc, line, polygon
from src.raster.noise import tileable_noise_2d, value_noise_1d

K = WORLD_SCALE

WATER = (40, 76, 84)
SURFACE = (170, 196, 196)
FALL = (176, 198, 206)
STREAK = (226, 236, 238)
STREAK_H = 128                     # height of the scrolling streak texture, world px


class StillWater:
    """A thin pool: translucent body, wobbling reflection, drifting ripples."""

    def __init__(self, rect, seed):
        """rect: pygame.Rect in room pixels."""
        self.rect = rect
        w, h = rect.size
        self.body = canvas(w, h)
        polygon(self.body, [(0, 0), (w, 0), (w, h), (0, h)], (*WATER, 150))
        line(self.body, (0, 0), (w - 1, 0), (*SURFACE, 170), 0.67)
        self.body = self.body.convert_alpha()
        self.buffer = pygame.Surface(((w + 8) * K, h * K)).convert()   # reflection rows, reused
        self.buffer.set_alpha(90)
        self.ripple = canvas(14, 1)
        line(self.ripple, (0, 0), (4, 0), (*SURFACE, 150), 0.34)
        line(self.ripple, (7, 0), (13, 0), (*SURFACE, 150), 0.34)
        self.ripple = self.ripple.convert_alpha()
        self.ripples = [(seed + k, 2 + (k * 5) % max(1, h - 3)) for k in range(max(2, w // 40))]

    def draw(self, surface, offset, time):
        """Reflection, body and ripples, if on screen."""
        ox, oy = offset
        x, y = round((self.rect.x - ox) * K), round((self.rect.y - oy) * K)
        w, h = self.rect.width * K, self.rect.height * K
        view_w, view_h = surface.get_size()
        if x > view_w or y > view_h or x + w < 0 or y + h < 0:
            return
        for row in range(h):                     # screen rows, mirrored about the surface
            src_y = y - 1 - row
            if 0 <= src_y < view_h:
                shift = round((value_noise_1d(time * 1.7 + row * 0.2, 7) - 0.5) * 6 * K)
                self.buffer.blit(surface, (4 * K + shift, row), (x, src_y, w, 1))
        surface.blit(self.buffer, (x, y), (4 * K, 0, w, h))
        surface.blit(self.body, (x, y))
        for seed, row in self.ripples:
            rx = value_noise_1d(time * 0.25 + seed * 3.1, seed) * (self.rect.width - 14)
            surface.blit(self.ripple, (x + round(rx * K), y + row * K))


class Waterfall:
    """A falling sheet with scrolling streaks and mist at its foot."""

    def __init__(self, rect, seed, speed):
        """rect: pygame.Rect in room pixels; speed: streak scroll in px/s."""
        self.rect = rect
        self.speed = speed
        w, h = rect.size
        self.body = canvas(w, h)
        sway = max(2, w // 6)
        left = sample((sway, 0), (0, h * 0.3), (sway * 1.5, h * 0.7), (sway * 0.5, h), steps=24)
        right = sample((w - sway, 0), (w - 1, h * 0.35), (w - sway * 1.6, h * 0.65), (w - 1, h),
                       steps=24)
        polygon(self.body, left + right[::-1], (*FALL, 120))
        self.body = self.body.convert_alpha()
        self.inset = sway + 1                                # streaks stay inside the sheet
        # Same number of noise cells across the narrow width and the tall
        # texture: the features come out about 3x taller than wide (streaks).
        # Three octaves: the third adds fine threads at screen resolution.
        values = tileable_noise_2d(w * K, STREAK_H * K, cells=4, octaves=3, seed=seed)
        self.streaks = pygame.Surface((w * K, STREAK_H * K), pygame.SRCALPHA)
        for yy, row in enumerate(values):
            for xx, v in enumerate(row):
                level = min(3, int(max(0.0, v - 0.42) * 12))      # 4 alpha steps: pixel look
                if level:
                    self.streaks.set_at((xx, yy), (*STREAK, 45 * level))
        self.streaks = self.streaks.convert_alpha()
        self.puffs = []
        for k in range(4):
            r = max(6, w // 3) + k * 3
            puff = canvas(2 * r + 1, 2 * r + 1)
            disc(puff, r, r, r, (*STREAK, 40))
            disc(puff, r, r, r * 2 / 3, (*STREAK, 34))
            self.puffs.append(puff.convert_alpha())

    @property
    def foot(self):
        """Room point where the water lands (where mist rises)."""
        return self.rect.centerx, self.rect.bottom - 6

    def draw(self, surface, offset, time):
        """Sheet, scrolling streaks (clipped) and the mist at the foot."""
        ox, oy = offset
        x, y = round((self.rect.x - ox) * K), round((self.rect.y - oy) * K)
        w, h = self.rect.width * K, self.rect.height * K
        view_w, view_h = surface.get_size()
        if x > view_w + 40 * K or y > view_h or x + w < -40 * K or y + h + 30 * K < 0:
            return
        surface.blit(self.body, (x, y))
        clip = surface.get_clip()
        inset = self.inset * K
        surface.set_clip(pygame.Rect(x + inset, y, w - 2 * inset, h).clip(clip))
        tex_h = STREAK_H * K
        scroll = int(time * self.speed * K) % tex_h
        start = y - tex_h + scroll
        if start < -tex_h:                                   # skip the tiles above the screen
            start += (-tex_h - start) // tex_h * tex_h
        for ty in range(start, min(y + h, view_h), tex_h):
            surface.blit(self.streaks, (x, ty))
        surface.set_clip(clip)
        fx, fy = x + w // 2, y + h
        for k, puff in enumerate(self.puffs):
            phase = time * 1.3 + k * 1.7
            px = fx + round(sin(phase) * w * 0.4) - puff.get_width() // 2
            py = fy - puff.get_height() // 2 - round((4 + 3 * sin(phase * 0.7)) * K)
            surface.blit(puff, (px, py))


class WaterLayer:
    """Every water body and waterfall of a room, from its Tiled objects."""

    def __init__(self, objects, seed):
        """objects: the room's MapObjects (types water and waterfall)."""
        self.pools, self.falls = [], []
        for n, obj in enumerate(objects):
            rect = pygame.Rect(round(obj.x), round(obj.y), round(obj.width), round(obj.height))
            if obj.type == "water" and rect.width > 0 and rect.height > 0:
                self.pools.append(StillWater(rect, seed + n))
            elif obj.type == "waterfall" and rect.width > 0 and rect.height > 0:
                self.falls.append(Waterfall(rect, seed + n, float(obj.props.get("speed", 90))))

    @property
    def mist_sources(self):
        """Room points where mist particles rise (waterfall feet)."""
        return [fall.foot for fall in self.falls]

    def draw_falls(self, surface, offset, time):
        """Waterfalls (behind the terrain)."""
        for fall in self.falls:
            fall.draw(surface, offset, time)

    def draw_pools(self, surface, offset, time):
        """Still water (over the terrain, before the creatures)."""
        for pool in self.pools:
            pool.draw(surface, offset, time)
