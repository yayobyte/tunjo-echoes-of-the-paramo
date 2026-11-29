"""
Phase 1 test room: a movement playground built in code.

It's 3 screens wide and 2 tall, with one obstacle per mechanic, each labeled
on the wall:
- ledges 2, 3 and 4 tiles high (4 is the max single jump) and one of 6
  tiles (needs the double jump);
- a stack of one-way platforms (jump up through them, down + jump to drop);
- a low ceiling to test head bumps and the jump cut;
- a pit to fall into (respawn);
- a tall shaft, as in room 2 of the GDD.

It will be replaced by Tiled rooms in Phase 2. Tiles are drawn as plain
rectangles into ONE cached Surface when the room is built; nothing about
the room is redrawn per frame.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import pygame

from src.core.config import PLANK, ROCK, ROCK_EDGE, TEXT_DIM, TILE
from src.physics.tiles import EMPTY, ONEWAY, SOLID, TileGrid

WIDTH, HEIGHT = 120, 45      # tiles: 3 x 2 screens of 40 x 22.5
FLOOR_Y = 40                 # top row of the main floor


class Room:
    """Collision grid + cached art + spawn point."""

    def __init__(self, grid, spawn, labels):
        """labels: list of (text, tx, ty) drawn on the cached surface."""
        self.grid = grid
        self.spawn = spawn
        self.surface = render_tiles(grid, labels)


def build_test_room():
    """Create the playground room."""
    g = TileGrid(WIDTH, HEIGHT)
    labels = []

    g.fill(0, FLOOR_Y, WIDTH, HEIGHT - FLOOR_Y, SOLID)        # main floor
    g.fill(0, 0, WIDTH, 1, SOLID)                             # ceiling

    # Ledges of increasing height (measured in tiles above the floor).
    for i, height in enumerate((2, 3, 4, 6)):
        tx = 12 + i * 7
        g.fill(tx, FLOOR_Y - height, 4, height, SOLID)
        note = "needs double jump" if height > 4 else f"{height} tiles"
        labels.append((note, tx - 1, FLOOR_Y - height - 2))

    # Pit: a 4-tile gap in the floor (falling through respawns).
    g.fill(42, FLOOR_Y, 4, HEIGHT - FLOOR_Y, EMPTY)
    labels.append(("pit", 42, FLOOR_Y - 2))

    # Stack of one-way platforms.
    for i in range(4):
        g.fill(50, FLOOR_Y - 4 - i * 4, 6, 1, ONEWAY)
    labels.append(("one-way: down + jump to drop", 47, FLOOR_Y - 20))

    # Low-ceiling corridor: head bumps.
    g.fill(62, FLOOR_Y - 4, 14, 1, SOLID)
    g.fill(62, FLOOR_Y - 5, 14, 1, SOLID)
    labels.append(("low ceiling", 64, FLOOR_Y - 7))

    # Tall shaft (like room 2): walk in through the gap at the bottom of the
    # left wall, climb ledges spaced 4 tiles apart; the last step is 6 tiles
    # and needs the double jump. The top leads onto the upper floor.
    g.fill(84, 10, 2, FLOOR_Y - 15, SOLID)                    # left wall, 5-tile door below
    g.fill(96, 14, 2, FLOOR_Y - 14, SOLID)                    # right wall
    for i, ty in enumerate((36, 32, 28, 24, 20)):
        tx = 86 if i % 2 == 0 else 91
        g.fill(tx, ty, 5, 1, ONEWAY)
    g.fill(86, 14, 10, 1, ONEWAY)                             # top: 6 tiles above the last ledge
    labels.append(("shaft: last step needs double jump", 84, 7))

    # Upper floor on the right, reached from the top of the shaft.
    g.fill(98, 14, 22, 2, SOLID)
    labels.append(("upper floor", 104, 12))

    spawn = (4 * TILE, FLOOR_Y * TILE)       # feet position, room pixels
    return Room(g, spawn, labels)


def render_tiles(grid, labels):
    """Draw tiles as plain rectangles into a transparent cached Surface.

    Solid tiles whose top neighbor is empty get a mossy lip, so ledges read
    clearly even with placeholder art.
    """
    width, height = grid.pixel_size
    surface = pygame.Surface((width, height), pygame.SRCALPHA)
    for ty in range(grid.height):
        for tx in range(grid.width):
            kind = grid.cells[ty][tx]
            x, y = tx * TILE, ty * TILE
            if kind == SOLID:
                surface.fill(ROCK, (x, y, TILE, TILE))
                if grid.get(tx, ty - 1) != SOLID:
                    surface.fill(ROCK_EDGE, (x, y, TILE, 4))
            elif kind == ONEWAY:
                surface.fill(PLANK, (x, y, TILE, 6))
    font = pygame.font.Font(None, 22)
    for text, tx, ty in labels:
        surface.blit(font.render(text, True, TEXT_DIM), (tx * TILE, ty * TILE))
    return surface.convert_alpha()
