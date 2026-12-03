"""
Things in a room that aren't creatures: pickups and props.

    GoldPile        a Tiled `gold` point; +amount gold, collected once per run
    GoldDrop        nuggets an enemy drops: they pop out, fall and settle
    AbilityPickup   Golden Heart (+1 max health) or Condor Feather (double
                    jump). `appears_after` hides it until a boss is beaten
    Altar           rest point (Up beside it): heal, refill gourds, respawn
                    point. `appears_after` keeps it dark until the boss falls
    BreakableWall   solid tiles that crack per slash and open after `hits`.
                    A sealed wall (Tiled `sealed_wall`, `opens_after` = a
                    boss) uses it too: slashes don't break it, and it is
                    simply absent once that boss has been beaten
    TempleGate      touching it ends the slice

Each one reports what happened through return values; the rules
(progress, messages) live in RoomEntities.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import random
from math import sin

from src.core.config import TILE, WORLD_SCALE
from src.physics.body import Body
from src.physics.tiles import EMPTY, SOLID

BOB_SPEED = 2.5          # rad/s of the floating bob of pickups


class GoldPile:
    """A small pile of gold dust sitting on the floor."""

    def __init__(self, key, x, y, amount):
        """(x, y) is the Tiled point: the pile's bottom center."""
        self.key, self.amount = key, amount
        self.x, self.y = x, y
        self.taken = False

    def rect(self):
        """Pickup area (a little larger than the sprite)."""
        return self.x - 12, self.y - 16, 24, 16

    def draw(self, surface, offset, sprites, time):
        """Pile sprite."""
        sprite = sprites["gold"]
        surface.blit(sprite, (round((self.x - offset[0]) * WORLD_SCALE - sprite.get_width() / 2),
                              round((self.y - offset[1]) * WORLD_SCALE - sprite.get_height())))


class GoldDrop:
    """One gold nugget dropped by an enemy (not saved: it's loose change)."""

    DELAY = 0.3          # s before it can be picked up, so the pop is visible
    rng = random.Random(9)

    def __init__(self, x, y):
        """Pop out of (x, y) with a random up-and-sideways speed."""
        self.body = Body(x - 3, y - 3, 7, 7)
        self.body.vx = self.rng.uniform(-90, 90)
        self.body.vy = self.rng.uniform(-330, -220)
        self.age = 0.0
        self.taken = False

    def update(self, dt, grid):
        """Fall with gravity; friction once it lands."""
        b = self.body
        self.age += dt
        b.vy = min(b.vy + 1500 * dt, 700)
        if b.on_ground:
            b.vx *= 0.85
        b.move(grid, dt)

    def rect(self):
        """Pickup area."""
        b = self.body
        return b.x - 4, b.y - 4, b.width + 8, b.height + 8

    def ready(self):
        """True once it can be collected."""
        return self.age >= self.DELAY

    def draw(self, surface, offset, sprites, time):
        """Nugget sprite (painted or drawn), centred on the body, resting on its bottom."""
        b, sprite = self.body, sprites["nugget"]
        surface.blit(sprite, (round((b.x + b.width / 2 - offset[0]) * WORLD_SCALE
                                    - sprite.get_width() / 2),
                              round((b.y + b.height - offset[1]) * WORLD_SCALE
                                    - sprite.get_height())))


class AbilityPickup:
    """Golden Heart or Condor Feather, floating above its point."""

    def __init__(self, key, kind, x, y, appears_after=None):
        """kind is "golden_heart" or "double_jump"."""
        self.key, self.kind = key, kind
        self.x, self.y = x, y
        self.appears_after = appears_after
        self.taken = False

    def rect(self):
        """Pickup area around the floating sprite."""
        return self.x - 14, self.y - 48, 28, 48

    def visible(self, bosses):
        """Hidden until its boss (if any) has been beaten."""
        return not self.taken and (self.appears_after is None or self.appears_after in bosses)

    def center(self, time):
        """Floating center point, bobbing up and down."""
        return self.x, self.y - 28 + sin(time * BOB_SPEED) * 4

    def draw(self, surface, offset, sprites, time):
        """Sprite at the bobbing position."""
        sprite = sprites[self.kind]
        cx, cy = self.center(time)
        surface.blit(sprite, (round((cx - offset[0]) * WORLD_SCALE - sprite.get_width() / 2),
                              round((cy - offset[1]) * WORLD_SCALE - sprite.get_height() / 2)))


class Altar:
    """A stone altar with a gold flame: Tunjo rests here."""

    REACH = 44           # px from the altar's center where Up rests

    def __init__(self, name, room_id, x, y, appears_after=None):
        """(x, y) is the altar's base center."""
        self.name, self.room_id = name, room_id
        self.x, self.y = x, y
        self.appears_after = appears_after

    def active(self, bosses):
        """Lit and usable (a boss altar lights up only after the fight)."""
        return self.appears_after is None or self.appears_after in bosses

    def in_reach(self, body):
        """True if Tunjo stands close enough to rest."""
        cx, _ = body.center
        return abs(cx - self.x) < self.REACH and abs(body.bottom - self.y) < TILE

    def draw(self, surface, offset, sprites, lit):
        """Lit or dark sprite standing on its point."""
        sprite = sprites["lit" if lit else "dark"]
        surface.blit(sprite, (round((self.x - offset[0]) * WORLD_SCALE - sprite.get_width() / 2),
                              round((self.y - offset[1]) * WORLD_SCALE - sprite.get_height())))


class BreakableWall:
    """A cracked section of rock: solid until slashed `hits` times."""

    SHAKE_TIME = 0.15

    def __init__(self, key, x, y, width, height, hits, sealed_by=None, crumbles=False):
        """The rectangle covers whole tiles of the collision layer.

        sealed_by: a boss kind; the wall then can't be broken by slashes.
        crumbles: a seal whose boss is beaten: it breaks by itself when
        Tunjo comes near (RoomEntities plays the moment)."""
        self.key = key
        self.is_seal = sealed_by is not None or crumbles     # a seal, not a cracked wall
        self.crumbles = crumbles
        self.crumble_time = 0.0
        self.x, self.y, self.width, self.height = x, y, width, height
        self.hits = hits
        self.sealed_by = sealed_by
        self.damage = 0
        self.shake = 0.0
        self.broken = False

    def rect(self):
        """The wall's rectangle."""
        return self.x, self.y, self.width, self.height

    def tiles(self):
        """(tx, ty) of every tile the wall covers."""
        tx0, ty0 = int(self.x // TILE), int(self.y // TILE)
        for ty in range(ty0, ty0 + int(self.height // TILE)):
            for tx in range(tx0, tx0 + int(self.width // TILE)):
                yield tx, ty

    def set_solid(self, grid, solid):
        """Write the wall into the collision grid (or remove it)."""
        for tx, ty in self.tiles():
            grid.set(tx, ty, SOLID if solid else EMPTY)

    def hit(self, grid):
        """One slash: crack it more. Returns True when it breaks.
        A sealed wall only shakes."""
        self.shake = self.SHAKE_TIME
        if self.sealed_by:
            return False
        self.damage += 1
        if self.damage >= self.hits:
            self.broken = True
            self.set_solid(grid, False)
            return True
        return False

    def update(self, dt):
        """Count down the hit shake."""
        self.shake = max(0.0, self.shake - dt)

    def draw(self, surface, offset, stages, time):
        """Current damage stage, shaking briefly after a hit."""
        dx = sin(time * 90) * 2 if self.shake > 0 else 0
        surface.blit(stages[min(self.damage, len(stages) - 1)],
                     (round((self.x - offset[0] + dx) * WORLD_SCALE),
                      round((self.y - offset[1]) * WORLD_SCALE)))


class TempleGate:
    """The end of the slice."""

    def __init__(self, x, y, width, height):
        """Rectangle from Tiled."""
        self.x, self.y, self.width, self.height = x, y, width, height

    def rect(self):
        """Touching this ends the run."""
        return self.x, self.y, self.width, self.height

    def draw(self, surface, offset, sprite):
        """The carved door."""
        surface.blit(sprite, (round((self.x - offset[0]) * WORLD_SCALE),
                              round((self.y - offset[1]) * WORLD_SCALE)))
