"""
Enemy projectiles from a fixed-size object pool.

Memory management (graded): every Projectile is created once, when the
pool is built. Firing takes a free slot; hitting something or expiring
returns it (swap-remove, O(1)). The pool never grows, and its usage is
shown in the F3 overlay.

Kinds:
    spit       the Lagoon Toad's glob: a parabola under gravity
                   x(t) = x0 + vx t,   y(t) = y0 + vy t + g t^2 / 2
               It bursts on any solid tile.
    feather    the Stone Condor's volley: a straight line, no gravity.
    shockwave  the condor's ground slam: slides along the floor and dies
               when the floor ends or a wall blocks it.

Positions are centers; each kind has a hitbox size.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from src.core.config import TILE, WORLD_SCALE
from src.entities.sprites import feather_index
from src.physics.tiles import ONEWAY, SOLID

# kind: (gravity px/s^2, lifetime s, hitbox w, hitbox h)
KINDS = {
    "spit": (900.0, 4.0, 10, 10),
    "feather": (0.0, 3.0, 14, 8),
    "shockwave": (0.0, 2.4, 24, 18),
}


class Projectile:
    """One pooled projectile."""

    __slots__ = ("kind", "x", "y", "vx", "vy", "age", "prev_x", "prev_y")

    def __init__(self):
        """Blank slot."""
        self.kind = "spit"
        self.x = self.y = self.vx = self.vy = self.age = 0.0
        self.prev_x = self.prev_y = 0.0

    def rect(self):
        """Hitbox (x, y, w, h)."""
        _, _, w, h = KINDS[self.kind]
        return self.x - w / 2, self.y - h / 2, w, h


class ProjectilePool:
    """Fixed number of reusable projectiles."""

    def __init__(self, capacity=48):
        """Pre-allocate every projectile."""
        self.capacity = capacity
        self.free = [Projectile() for _ in range(capacity)]
        self.active = []

    def clear(self):
        """Return every projectile to the pool (room change, respawn)."""
        self.free.extend(self.active)
        self.active = []

    def spawn(self, kind, x, y, vx, vy):
        """Fire one projectile; silently skipped if the pool is exhausted."""
        if not self.free:
            return
        p = self.free.pop()
        p.kind, p.x, p.y, p.vx, p.vy, p.age = kind, x, y, vx, vy, 0.0
        p.prev_x, p.prev_y = x, y
        self.active.append(p)

    def kill(self, p):
        """Remove one projectile (it hit Tunjo or was slashed)."""
        if p in self.active:
            i = self.active.index(p)
            self.active[i] = self.active[-1]
            self.active.pop()
            self.free.append(p)

    def update(self, dt, grid):
        """Move every projectile and recycle the ones that hit or expired."""
        i = 0
        active = self.active
        while i < len(active):
            p = active[i]
            gravity, life, w, h = KINDS[p.kind]
            p.prev_x, p.prev_y = p.x, p.y
            p.vy += gravity * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.age += dt
            if p.age >= life or self._blocked(p, grid, w, h):
                active[i] = active[-1]
                active.pop()
                self.free.append(p)
            else:
                i += 1

    @staticmethod
    def _blocked(p, grid, w, h):
        """True if the projectile hit the level and should disappear."""
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        if p.kind == "shockwave":
            ahead = int((p.x + (w / 2 if p.vx > 0 else -w / 2)) // TILE)
            floor = grid.get(tx, int((p.y + h / 2 + 2) // TILE))
            return grid.get(ahead, ty) == SOLID or floor not in (SOLID, ONEWAY)
        return grid.get(tx, ty) == SOLID

    def draw(self, surface, offset, sprites, alpha):
        """Blit every projectile at its interpolated position."""
        ox, oy = offset
        for p in self.active:
            x = p.prev_x + (p.x - p.prev_x) * alpha - ox
            y = p.prev_y + (p.y - p.prev_y) * alpha - oy
            if p.kind == "feather":
                sprite = sprites["feather"][feather_index(p.vx, p.vy)]
            else:
                sprite = sprites[p.kind]
            surface.blit(sprite, (round(x * WORLD_SCALE - sprite.get_width() / 2),
                                  round(y * WORLD_SCALE - sprite.get_height() / 2)))

    def usage(self):
        """(active, capacity) for the debug overlay."""
        return len(self.active), self.capacity
