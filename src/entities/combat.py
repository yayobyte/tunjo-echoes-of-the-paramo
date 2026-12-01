"""
Combat basics shared by Tunjo, enemies and the boss.

Hitboxes are plain rectangles (x, y, w, h) in room pixels. Two of them
overlap when they overlap on both axes:
    a.x < b.x + b.w  and  b.x < a.x + a.w  and  (same on y)

The slash:
- Attack starts a swing in one of three directions: "side" (default), "up"
  (Up held) or "down" (Down held while airborne: the pogo).
- The hitbox is active for ACTIVE seconds; the arc stays visible a little
  longer; a new swing needs COOLDOWN seconds.
- Each swing hits each target at most once (the `hit` set), even though
  the hitbox overlaps it on several physics steps.

Slash arcs are drawn with the midpoint circle algorithm (src/raster/circle):
concentric outlines from R_IN to R_OUT, keeping only the pixels whose angle
falls inside the swing's sector. Brightness grows toward the outer edge and
fades at both ends of the sector. Three frames per direction show the
sweep growing and then fading. All of them are pre-rendered once.

Spikes hurt on a slightly smaller box than their tile (SPIKE_INSET), so
grazing the edge of a spike tile is forgiven.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from math import atan2, degrees

import pygame

from src.core.config import TILE, WORLD_SCALE
from src.physics.tiles import SPIKE
from src.raster.circle import circle_points

ACTIVE = 0.12          # seconds the hitbox can hit
VISIBLE = 0.16         # seconds the arc is drawn
COOLDOWN = 0.35        # seconds between swings (GDD 4.2)
SLASH_DAMAGE = 1
R_IN, R_OUT = 28, 44   # arc radii, around Tunjo's center
SPIKE_INSET = 5        # px of forgiveness on every side of a spike tile

# Sector of each direction, in screen degrees (0 = right, 90 = down).
SECTORS = {("side", 1): (-80, 80), ("side", -1): (100, 260),
           ("up", 1): (-170, -10), ("up", -1): (-170, -10),
           ("down", 1): (10, 170), ("down", -1): (10, 170)}


def overlaps(a, b):
    """True if rectangles a and b, as (x, y, w, h), overlap."""
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def body_rect(body):
    """A Body's rectangle as (x, y, w, h)."""
    return body.x, body.y, body.width, body.height


def touches_spikes(grid, rect, inset=SPIKE_INSET):
    """True if rect overlaps a spike tile shrunk by inset px on each side."""
    x, y, w, h = rect
    for tx, ty, kind in grid.tiles_in_rect(x, y, w, h):
        if kind == SPIKE and overlaps(rect, (tx * TILE + inset, ty * TILE + inset,
                                             TILE - 2 * inset, TILE - 2 * inset)):
            return True
    return False


class Slash:
    """Tunjo's sword arc: timing, direction and hitbox."""

    def __init__(self):
        """No swing in progress, ready to attack."""
        self.direction = None
        self.facing = 1
        self.timer = 0.0
        self.cooldown = 0.0
        self.hit = set()          # targets hit by the current swing

    @property
    def active(self):
        """True while the hitbox can hit."""
        return self.direction is not None and self.timer < ACTIVE

    @property
    def visible(self):
        """True while the arc is drawn."""
        return self.direction is not None and self.timer < VISIBLE

    @property
    def ready(self):
        """True when a new swing may start."""
        return self.cooldown <= 0

    def start(self, direction, facing):
        """Begin a swing; direction is "side", "up" or "down"."""
        self.direction, self.facing = direction, facing
        self.timer = 0.0
        self.cooldown = COOLDOWN
        self.hit = set()

    def cancel(self):
        """Stop the current swing (e.g. when Tunjo is hurt)."""
        self.direction = None

    def update(self, dt):
        """Advance the swing and the cooldown."""
        self.cooldown -= dt
        if self.direction is not None:
            self.timer += dt
            if self.timer >= VISIBLE:
                self.direction = None

    def hitbox(self, body):
        """The swing's rectangle, placed around the body's center."""
        cx, cy = body.center
        if self.direction == "up":
            return cx - 28, cy - 62, 56, 44
        if self.direction == "down":
            return cx - 24, cy + 12, 48, 50
        if self.facing > 0:
            return cx, cy - 30, R_OUT + 4, 56
        return cx - R_OUT - 4, cy - 30, R_OUT + 4, 56

    def frame(self):
        """Index of the arc frame to draw (0, 1 or 2)."""
        return min(2, int(self.timer / VISIBLE * 3))


def make_slash_sprites():
    """{(direction, facing): [3 Surfaces]}, each centered on Tunjo's center,
    at screen resolution (radii R_IN..R_OUT world px, times WORLD_SCALE)."""
    r_in, r_out = R_IN * WORLD_SCALE, R_OUT * WORLD_SCALE
    size = 2 * r_out + 3
    c = size // 2
    sprites = {}
    for (direction, facing), (a0, a1) in SECTORS.items():
        frames = []
        for frame, (sweep, alpha) in enumerate(((0.55, 255), (1.0, 235), (1.0, 120))):
            surface = pygame.Surface((size, size), pygame.SRCALPHA)
            end = a0 + (a1 - a0) * sweep
            for r in range(r_in, r_out + 1):
                k = (r - r_in) / (r_out - r_in)          # 0 inner .. 1 outer
                color = (round(232 + 23 * k), round(186 + 60 * k), round(74 + 150 * k))
                for x, y in circle_points(c, c, r):
                    angle = degrees(atan2(y - c, x - c))
                    if angle < a0 - 5:
                        angle += 360                      # sectors that cross 180 deg
                    if not a0 <= angle <= end:
                        continue
                    # Fade at both ends of the sector and toward the inner edge.
                    edge = min(angle - a0, end - angle) / 25
                    a = round(alpha * min(1.0, edge) * (0.35 + 0.65 * k))
                    if a > 8:                        # 2x2: consecutive rings leave no gaps
                        surface.fill((*color, a), (x, y, 2, 2))
            frames.append(surface.convert_alpha())
        sprites[(direction, facing)] = frames
    return sprites
