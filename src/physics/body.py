"""
Axis-aligned bounding-box (AABB) body that moves through a TileGrid.

Algorithm: move and resolve ONE AXIS AT A TIME.
  1. x += vx * dt, then push the box out of any SOLID tile it overlaps,
     along x only.
  2. y += vy * dt, then push it out along y only.
Resolving each axis separately removes the ambiguity of corners: a body
sliding along the floor never "catches" on the seam between two floor tiles,
and running into a wall while falling still lets it fall.

Pushing out uses the tile edge, not the movement amount:
    moving right -> left = tile_left - width
    moving left  -> left = tile_right
    moving down  -> top  = tile_top - height   (landing: on_ground = True)
    moving up    -> top  = tile_bottom         (head bump: vy = 0)

Tunneling: at 120 steps/s and 900 px/s max speed, a body moves at most
7.5 px per step, well under one tile (24 px), so it can't skip through a
tile.

One-way platforms only block a body that is falling AND whose feet were at
or above the platform's top before this step. That lets a body jump up
through them from below and land on them from above.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from src.core.config import TILE
from src.physics.tiles import ONEWAY, SOLID

ONEWAY_TOLERANCE = 0.5  # px; float rounding must not make feet "start below"


class Body:
    """A movable rectangle with velocity, colliding against tiles."""

    def __init__(self, x, y, width, height):
        """(x, y) is the top-left corner in room pixels (floats)."""
        self.x, self.y = float(x), float(y)
        self.prev_x, self.prev_y = self.x, self.y
        self.width, self.height = width, height
        self.vx = self.vy = 0.0
        self.on_ground = False
        self.hit_ceiling = False
        self.hit_wall = 0          # -1 left, +1 right, 0 none (this step)

    @property
    def bottom(self):
        """y coordinate of the feet."""
        return self.y + self.height

    @property
    def center(self):
        """Center point (x, y) in room pixels."""
        return self.x + self.width / 2, self.y + self.height / 2

    def teleport(self, x, y):
        """Place the body without interpolating from the old position."""
        self.x = self.prev_x = float(x)
        self.y = self.prev_y = float(y)
        self.vx = self.vy = 0.0

    def move(self, grid, dt, drop_through=False):
        """Advance one step and resolve collisions on x, then on y."""
        self.prev_x, self.prev_y = self.x, self.y
        self.hit_wall = 0
        self.hit_ceiling = False
        self.on_ground = False

        # -- X axis: only SOLID tiles block sideways movement ----------------
        self.x += self.vx * dt
        for tx, _, kind in grid.tiles_in_rect(self.x, self.y, self.width, self.height):
            if kind != SOLID:
                continue
            if self.vx > 0:
                self.x = tx * TILE - self.width
                self.hit_wall = 1
            elif self.vx < 0:
                self.x = (tx + 1) * TILE
                self.hit_wall = -1
            self.vx = 0.0
            break  # after pushing out, this axis is resolved

        # -- Y axis: SOLID always blocks; ONEWAY only from above -------------
        old_bottom = self.bottom
        self.y += self.vy * dt
        for _, ty, kind in grid.tiles_in_rect(self.x, self.y, self.width, self.height):
            tile_top = ty * TILE
            if kind == SOLID:
                if self.vy > 0:
                    self._land(tile_top)
                elif self.vy < 0:
                    self.y = tile_top + TILE
                    self.hit_ceiling = True
                    self.vy = 0.0
                break
            if (kind == ONEWAY and self.vy > 0 and not drop_through
                    and old_bottom <= tile_top + ONEWAY_TOLERANCE):
                self._land(tile_top)
                break

    def _land(self, tile_top):
        """Snap the feet to a tile top and stop falling."""
        self.y = tile_top - self.height
        self.vy = 0.0
        self.on_ground = True

    def standing_on_oneway_only(self, grid):
        """True if the tiles right under the feet are one-way, none solid.

        Used to allow "down + jump" to drop through a platform, but never
        through solid ground.
        """
        kinds = {kind for _, _, kind in
                 grid.tiles_in_rect(self.x, self.bottom, self.width, 1)}
        return ONEWAY in kinds and SOLID not in kinds
