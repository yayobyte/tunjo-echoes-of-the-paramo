"""
Rising wind: the updrafts of a room.

An updraft is a Tiled rectangle of type "updraft":
    rise    px/s: the upward speed Tunjo rides at while he holds Jump
            (default 200);
    drift   px/s: the slowest fall while he doesn't (default 90), a slow,
            steerable glide.
The physics is in Player.step (src/entities/player.py): the play scene
gives Tunjo the wind of the updraft his body centre is in, every step.

Gusts: each updraft breathes over time with the hand-written value noise,
    k = 0.85 + 0.30 * value_noise_1d(GUST_RATE * t + 7.3 * seed, seed)
and both rise and drift are multiplied by k (+-15 %), so the wind is never
perfectly steady. Every updraft has its own seed, so they don't pulse together.

Drawing:
- a faint pale haze with wind wisps, built ONCE per room (each wisp an S
  cubic Bezier drawn as Bresenham segments that brighten toward its head,
  at screen resolution, src/raster/hires.py; peak alpha from value noise),
  tiled over each updraft on screen and scrolled
  upward with time, so the air visibly flows up. Clipped to the updraft.
  A few blits per frame, no Surface built while playing;
- `gust` particles from the shared pool (src/fx/particles.py), spawned
  inside the updrafts on screen at a fixed rate per area, capped per second.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import random

import pygame

from src.core.config import WORLD_SCALE
from src.raster.bezier import sample
from src.raster.hires import canvas, line
from src.raster.noise import value_noise_1d

TILE_W, TILE_H = 64, 128          # world px of the streak pattern (tiles both ways)
WISPS = 9                         # wind wisps in one pattern tile
STREAK_COLOR = (236, 244, 248)
HAZE_ALPHA = 30                   # the faint pale tint that shows the updraft's extent
WISP_SEGMENTS = 8                 # a wisp is drawn as this many segments, fading to its tail
FLOW = 70.0                       # px/s the pattern scrolls upward
GUST_RATE = 0.6                   # noise frequency of the gusts (1/s)
PARTICLES_PER_AREA = 1 / 2400.0   # gust particles per second per on-screen world px^2
MAX_PARTICLES_PER_S = 40.0


class Updraft:
    """One rectangle of rising wind."""

    def __init__(self, obj, seed):
        """Read the Tiled object."""
        self.rect = pygame.Rect(round(obj.x), round(obj.y), round(obj.width), round(obj.height))
        self.rise = float(obj.props.get("rise", 200.0))
        self.drift = float(obj.props.get("drift", 90.0))
        self.seed = seed

    def strength(self, time):
        """The gust factor k (see the module docstring)."""
        return 0.85 + 0.30 * value_noise_1d(GUST_RATE * time + 7.3 * self.seed, self.seed)


def make_streaks(seed):
    """The wind pattern: a faint pale haze (so the updraft's extent shows)
    and wind wisps rising through it.

    A wisp is a cubic Bezier from its tail (bottom) to its head (top) with
    its control points pushed to opposite sides, an S that sways. It is
    drawn as WISP_SEGMENTS Bresenham segments whose alpha grows from the
    tail to the head, so even a still frame shows which way the air moves
    (straight even streaks would read as rain). Points that leave the tile
    at the top are drawn again at the bottom, so the pattern tiles."""
    rng = random.Random(seed)
    s = canvas(TILE_W, TILE_H)
    s.fill((*STREAK_COLOR, HAZE_ALPHA))
    for i in range(WISPS):
        x = rng.uniform(6, TILE_W - 6)
        head = rng.uniform(0, TILE_H)
        length = rng.uniform(22, 40)
        sway = rng.uniform(3, 6) * rng.choice((-1, 1))
        peak = 90 + 110 * value_noise_1d(i * 1.7, seed)
        pts = sample((x, head + length), (x + sway, head + length * 0.66),
                     (x - sway, head + length * 0.33), (x + sway * 0.3, head), WISP_SEGMENTS)
        for k, (a, b) in enumerate(zip(pts, pts[1:])):
            color = (*STREAK_COLOR, round(peak * (k + 1) / WISP_SEGMENTS))
            for dy in (0, TILE_H, -TILE_H):                 # wrap: the pattern tiles
                line(s, (a[0], a[1] + dy), (b[0], b[1] + dy), color, 1.0)
    return s.convert_alpha()


class UpdraftLayer:
    """Every updraft of a room: the wind query, the streaks, the gust particles."""

    def __init__(self, room, particles):
        """Collect the room's "updraft" objects."""
        self.updrafts = [Updraft(o, i + 1) for i, o in enumerate(room.objects_of("updraft"))]
        self.particles = particles
        self.streaks = make_streaks(11) if self.updrafts else None
        self.time = 0.0
        self.spawn_debt = 0.0
        self.rng = random.Random(5)
        self.inside = False                 # was Tunjo in the wind last step (for the cue)

    def wind_at(self, body):
        """(rise, drift) of the updraft holding the body's centre, or None."""
        cx, cy = body.center
        for u in self.updrafts:
            if u.rect.collidepoint(cx, cy):
                k = u.strength(self.time)
                return u.rise * k, u.drift * k
        return None

    def entered(self, wind):
        """True on the step Tunjo enters the wind (for the gust cue)."""
        was, self.inside = self.inside, wind is not None
        return self.inside and not was

    def update(self, dt, view_rect):
        """Advance the gusts; spawn gust particles inside the updrafts on screen."""
        self.time += dt
        if not self.updrafts:
            return
        view = pygame.Rect(view_rect)
        visible = [u.rect.clip(view) for u in self.updrafts if u.rect.colliderect(view)]
        area = sum(r.width * r.height for r in visible)
        self.spawn_debt += min(area * PARTICLES_PER_AREA, MAX_PARTICLES_PER_S) * dt
        while self.spawn_debt >= 1.0 and visible:
            self.spawn_debt -= 1.0
            r = self.rng.choice(visible)
            self.particles.spawn("gust", self.rng.uniform(r.left, r.right),
                                 self.rng.uniform(r.top, r.bottom))

    def draw(self, surface, offset):
        """The flowing streaks, clipped to each updraft (world layer)."""
        if not self.updrafts:
            return
        k = WORLD_SCALE
        tw, th = self.streaks.get_size()
        scroll = round(self.time * FLOW * k) % th
        screen = surface.get_rect()
        old_clip = surface.get_clip()
        for u in self.updrafts:
            area = pygame.Rect(round((u.rect.x - offset[0]) * k), round((u.rect.y - offset[1]) * k),
                               u.rect.width * k, u.rect.height * k).clip(screen)
            if not area.width or not area.height:
                continue
            surface.set_clip(area)
            # Tiles aligned to the room (not the screen), scrolled upward.
            ox = round(-offset[0] * k) % tw
            oy = (round(-offset[1] * k) - scroll) % th
            y = area.top - (area.top - oy) % th
            while y < area.bottom:
                x = area.left - (area.left - ox) % tw
                while x < area.right:
                    surface.blit(self.streaks, (x, y))
                    x += tw
                y += th
        surface.set_clip(old_clip)
