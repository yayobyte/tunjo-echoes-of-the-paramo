"""
Ambient particles from a fixed-size object pool.

Memory management: all Particle objects are created once, when the pool
is built. Spawning takes a free slot and resetting it; dying returns the
slot. Nothing is allocated while playing, so there's no garbage collector
churn and no unbounded growth. The pool's usage is shown in the F3 overlay.

Kinds (per biome, see biomes.py):
    spore    pale specks rising and wobbling (sine on x)
    mist     big faint motes drifting sideways
    glint    gold sparkles that twinkle, drawn additively
    feather  small pale flakes falling and swaying
    ash      grey flakes falling slowly
    dust     brown-grey puffs kicked up by Tunjo's feet (jump, landing,
             running); they show at once instead of fading in
    gust     pale specks carried fast upward by an updraft (src/world/updraft.py)
Sprites are small midpoint-circle discs, pre-rendered once per kind at
screen resolution (radius in world pixels, times WORLD_SCALE).

The ambient emitter keeps about `target` particles alive inside the
camera view plus a margin, and recycles any that drift out of it.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import random
from math import sin

import pygame

from src.core.config import WORLD_SCALE
from src.raster.circle import disc_spans
from src.raster.paint import fill_disc_spans

MARGIN = 80

# kind: (rgb, radius, alpha, life range, vx range, vy range, wobble, additive)
KINDS = {
    "spore":   ((214, 226, 180), 1, 200, (5, 10), (-6, 10), (-16, -5), 10, False),
    "mist":    ((210, 220, 224), 5, 40, (6, 12), (6, 16), (-3, 3), 4, False),
    "glint":   ((255, 214, 120), 1, 255, (2, 5), (-4, 4), (-8, -2), 3, True),
    "feather": ((226, 226, 220), 1, 220, (6, 11), (-10, 10), (10, 22), 14, False),
    "ash":     ((150, 150, 156), 1, 200, (6, 12), (-5, 5), (6, 14), 6, False),
    "dust":    ((176, 164, 140), 2, 170, (0.25, 0.5), (-55, 55), (-38, -10), 0, False),
    "gust":    ((236, 244, 248), 1, 220, (0.7, 1.3), (-6, 6), (-190, -120), 5, False),
}
INSTANT = {"dust"}          # kinds that skip the fade-in (they're short-lived)


def make_sprite(color, radius, alpha, additive):
    """A soft disc: an inner disc on top of a fainter outer one."""
    radius = max(1, round(radius * WORLD_SCALE * 0.7))   # a little finer than the pixel art
    size = 2 * radius + 3
    c = size // 2
    if additive:
        sprite = pygame.Surface((size, size))
        sprite.fill((0, 0, 0))
        fill_disc_spans(sprite, disc_spans(c, c, radius + 1), tuple(v // 3 for v in color))
        fill_disc_spans(sprite, disc_spans(c, c, radius), color)
        return sprite.convert()
    sprite = pygame.Surface((size, size), pygame.SRCALPHA)
    fill_disc_spans(sprite, disc_spans(c, c, radius + 1), (*color, alpha // 3))
    fill_disc_spans(sprite, disc_spans(c, c, max(0, radius - 1) if radius > 1 else 0),
                    (*color, alpha))
    return sprite.convert_alpha()


class Particle:
    """One pooled particle. __slots__ keeps each instance small."""

    __slots__ = ("kind", "x", "y", "vx", "vy", "age", "life", "phase")

    def __init__(self):
        """Blank slot; reset() fills it when spawned."""
        self.kind = "spore"
        self.x = self.y = self.vx = self.vy = 0.0
        self.age = self.life = self.phase = 0.0


class ParticlePool:
    """Fixed number of reusable particles plus the ambient emitter."""

    def __init__(self, capacity=256):
        """Pre-allocate every particle and the sprite of each kind."""
        self.capacity = capacity
        self.free = [Particle() for _ in range(capacity)]
        self.active = []
        self.sprites = {kind: make_sprite(rgb, r, a, add)
                        for kind, (rgb, r, a, _, _, _, _, add) in KINDS.items()}
        self.kinds = ()
        self.target = 0
        self.rng = random.Random(3)

    def configure(self, kinds, target):
        """Set the ambient kinds and count for a room, and clear the old ones."""
        self.clear()
        self.kinds = kinds
        self.target = min(target, self.capacity)

    def clear(self):
        """Return every active particle to the free list."""
        self.free.extend(self.active)
        self.active = []

    def spawn(self, kind, x, y):
        """Take a free slot (if any) and reset it as a new particle."""
        if not self.free:
            return
        _, _, _, life, vx, vy, _, _ = KINDS[kind]
        p = self.free.pop()
        p.kind, p.x, p.y = kind, x, y
        p.vx = self.rng.uniform(*vx)
        p.vy = self.rng.uniform(*vy)
        p.age, p.life = 0.0, self.rng.uniform(*life)
        p.phase = self.rng.uniform(0, 6.28)
        self.active.append(p)

    def update(self, dt, view_rect):
        """Move particles, recycle dead or far ones, top up the ambient count."""
        left, top, width, height = view_rect
        right, bottom = left + width, top + height
        i = 0
        active = self.active
        while i < len(active):
            p = active[i]
            p.age += dt
            wobble = KINDS[p.kind][6]
            p.x += (p.vx + sin(p.age * 2.2 + p.phase) * wobble) * dt
            p.y += p.vy * dt
            if (p.age >= p.life or p.x < left - MARGIN or p.x > right + MARGIN
                    or p.y < top - MARGIN or p.y > bottom + MARGIN):
                active[i] = active[-1]               # swap-remove: O(1)
                active.pop()
                self.free.append(p)
            else:
                i += 1
        if self.kinds and len(active) < self.target:
            for _ in range(2):
                kind = self.rng.choice(self.kinds)
                self.spawn(kind, self.rng.uniform(left - MARGIN / 2, right + MARGIN / 2),
                           self.rng.uniform(top - MARGIN / 2, bottom + MARGIN / 2))

    def draw(self, surface, offset):
        """Blit every particle; glints additively and twinkling."""
        ox, oy = offset
        for p in self.active:
            sprite = self.sprites[p.kind]
            fade_in = 1.0 if p.kind in INSTANT else p.age * 2
            fade = min(1.0, fade_in, (p.life - p.age) * 4 if p.kind in INSTANT
                       else (p.life - p.age) * 2)                  # fade in and out
            if fade < 0.25:
                continue
            half = sprite.get_width() // 2
            x, y = round((p.x - ox) * WORLD_SCALE) - half, round((p.y - oy) * WORLD_SCALE) - half
            if p.kind == "glint":
                if sin(p.age * 9 + p.phase) > 0.2:             # twinkle
                    surface.blit(sprite, (x, y), special_flags=pygame.BLEND_ADD)
            else:
                surface.blit(sprite, (x, y))

    def usage(self):
        """(active, capacity) for the debug overlay."""
        return len(self.active), self.capacity
