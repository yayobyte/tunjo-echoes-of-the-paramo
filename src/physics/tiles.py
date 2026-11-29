"""
Tile grid: the collision map of a room.

The room is a 2D array of tile types. Collision never tests the player
against every tile; it converts the body's rectangle into the small range of
tiles it overlaps:

    tx0 = floor(left / TILE)          tx1 = floor((right - eps) / TILE)
    ty0 = floor(top / TILE)           ty1 = floor((bottom - eps) / TILE)

so each check costs O(tiles covered), not O(tiles in the room).

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from math import floor

from src.core.config import TILE

EMPTY = 0
SOLID = 1
ONEWAY = 2   # can be jumped through from below and stood on from above
SPIKE = 3    # hazard; harmless for now, used from Phase 3

EPS = 1e-6   # keeps a body exactly touching a tile edge from "overlapping" it


class TileGrid:
    """Rectangular grid of tile types, addressed as grid[ty][tx]."""

    def __init__(self, width, height):
        """Create an empty grid of width x height tiles."""
        self.width = width
        self.height = height
        self.cells = [[EMPTY] * width for _ in range(height)]

    @property
    def pixel_size(self):
        """Size of the room in pixels."""
        return self.width * TILE, self.height * TILE

    def get(self, tx, ty):
        """Tile type at (tx, ty).

        Beyond the left/right edges the room counts as SOLID (an invisible
        wall until doors exist). Above and below it is EMPTY, so the player
        can jump above the top or fall out of the bottom.
        """
        if tx < 0 or tx >= self.width:
            return SOLID
        if ty < 0 or ty >= self.height:
            return EMPTY
        return self.cells[ty][tx]

    def set(self, tx, ty, kind):
        """Set one tile; ignores coordinates outside the grid."""
        if 0 <= tx < self.width and 0 <= ty < self.height:
            self.cells[ty][tx] = kind

    def fill(self, tx, ty, w, h, kind):
        """Fill a w x h block of tiles starting at (tx, ty)."""
        for y in range(ty, ty + h):
            for x in range(tx, tx + w):
                self.set(x, y, kind)

    def tiles_in_rect(self, left, top, width, height):
        """Yield (tx, ty, kind) for every tile the pixel rectangle overlaps."""
        tx0 = floor(left / TILE)
        tx1 = floor((left + width - EPS) / TILE)
        ty0 = floor(top / TILE)
        ty1 = floor((top + height - EPS) / TILE)
        for ty in range(ty0, ty1 + 1):
            for tx in range(tx0, tx1 + 1):
                yield tx, ty, self.get(tx, ty)
