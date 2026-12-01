"""
Procedural terrain: turns a room's collision grid into painted rock.

Nothing here is a hand-painted tile. Starting from the grid, built ONCE
when the room loads, into a single Surface at screen resolution (the room
in world pixels times WORLD_SCALE; shapes rasterized by src/raster/hires.py):

1. Rock body: horizontal runs of solid tiles become filled rectangles.
2. Texture: a tileable value-noise texture is tiled over the room and
   multiplied in (BLEND_RGB_MULT), so the rock gets grain without any
   per-frame cost.
3. Depth shading: a breadth-first search gives every solid tile its
   distance to open air. A tiny one-pixel-per-tile map of that distance is
   smooth-scaled to room size and multiplied in, so rock gets darker toward
   the inside of a mass.
4. Edges: exposed sides get a darker rim. Exposed TOPS get a moss lip whose
   lower edge is a chain of cubic Bézier curves, filled with the scanline
   algorithm, plus grass blades (small Bézier strokes joined by Bresenham).
5. One-way platforms become planks with wood grain (Bresenham lines).
6. Spikes become stone thorns (triangles filled by scanline), pointing away
   from the solid tile they sit on.
7. Cave ceilings get small stalactites (scanline triangles).

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import random
from collections import deque

import pygame

from src.core.config import TILE, WORLD_SCALE
from src.physics.tiles import ONEWAY, SOLID, SPIKE
from src.raster.bezier import sample
from src.raster.hires import curve, line, polygon, polyline, rect
from src.raster.noise import tileable_noise_2d

TEXTURE_SIZE = 96 * WORLD_SCALE     # screen px (96 world px), tiled over the rock
MAX_DEPTH = 5
RIM = 1.34                          # dark rim on exposed sides, world px


def scale(color, factor):
    """Darken or lighten an RGB color by a factor."""
    return tuple(max(0, min(255, round(c * factor))) for c in color)


def make_rock_texture():
    """Grey tileable noise texture (values 170-255) to multiply rock by.
    Five octaves: the two extra ones add grain finer than a world pixel."""
    values = tileable_noise_2d(TEXTURE_SIZE, TEXTURE_SIZE, cells=6, octaves=5, seed=7)
    texture = pygame.Surface((TEXTURE_SIZE, TEXTURE_SIZE))
    for y, row in enumerate(values):
        for x, v in enumerate(row):
            g = 170 + round(85 * v)
            texture.set_at((x, y), (g, g, g))
    return texture.convert()


def runs(grid, predicate):
    """Horizontal runs (ty, tx_start, tx_end_inclusive) of tiles matching predicate."""
    result = []
    for ty in range(grid.height):
        start = None
        for tx in range(grid.width + 1):
            match = tx < grid.width and predicate(tx, ty)
            if match and start is None:
                start = tx
            elif not match and start is not None:
                result.append((ty, start, tx - 1))
                start = None
    return result


def depth_map(grid):
    """BFS distance (in tiles, capped) from each solid tile to the nearest non-solid one."""
    depth = [[0] * grid.width for _ in range(grid.height)]
    queue = deque()
    for ty in range(grid.height):
        for tx in range(grid.width):
            if grid.cells[ty][tx] != SOLID:
                queue.append((tx, ty))
            else:
                depth[ty][tx] = MAX_DEPTH
    while queue:
        tx, ty = queue.popleft()
        for nx, ny in ((tx + 1, ty), (tx - 1, ty), (tx, ty + 1), (tx, ty - 1)):
            if 0 <= nx < grid.width and 0 <= ny < grid.height:
                candidate = depth[ty][tx] + 1 if grid.cells[ty][tx] == SOLID else 1
                if grid.cells[ny][nx] == SOLID and candidate < depth[ny][nx]:
                    depth[ny][nx] = candidate
                    queue.append((nx, ny))
    return depth


def is_solid(grid, tx, ty):
    """Solid inside the room; outside it, solid on the sides only (see TileGrid.get)."""
    return grid.get(tx, ty) == SOLID


def render_terrain(grid, biome, seed, rock_texture):
    """Build the cached terrain Surface of one room."""
    rng = random.Random(seed)
    width, height = (v * WORLD_SCALE for v in grid.pixel_size)
    surface = pygame.Surface((width, height), pygame.SRCALPHA)

    # 1. Rock body from horizontal runs of solid tiles.
    for ty, tx0, tx1 in runs(grid, lambda x, y: grid.cells[y][x] == SOLID):
        rect(surface, biome.rock, tx0 * TILE, ty * TILE, (tx1 - tx0 + 1) * TILE, TILE)

    # 2. Grain: multiply the tiled noise texture (only rock pixels are opaque).
    for y in range(0, height, TEXTURE_SIZE):
        for x in range(0, width, TEXTURE_SIZE):
            surface.blit(rock_texture, (x, y), special_flags=pygame.BLEND_RGB_MULT)

    # 3. Depth shading, one pixel per tile, smooth-scaled to room size.
    depth = depth_map(grid)
    shade = pygame.Surface((grid.width, grid.height))
    for ty in range(grid.height):
        for tx in range(grid.width):
            g = 255 - depth[ty][tx] * 26 if grid.cells[ty][tx] == SOLID else 255
            shade.set_at((tx, ty), (g, g, g))
    shade = pygame.transform.smoothscale(shade, (width, height))
    surface.blit(shade, (0, 0), special_flags=pygame.BLEND_RGB_MULT)

    # 4a. Dark rim on exposed side and bottom edges.
    rim = scale(biome.rock, 0.55)
    for ty in range(grid.height):
        for tx in range(grid.width):
            if grid.cells[ty][tx] != SOLID:
                continue
            x, y = tx * TILE, ty * TILE
            if not is_solid(grid, tx - 1, ty):
                rect(surface, rim, x, y, RIM, TILE)
            if not is_solid(grid, tx + 1, ty):
                rect(surface, rim, x + TILE - RIM, y, RIM, TILE)
            if ty + 1 < grid.height and not is_solid(grid, tx, ty + 1):
                rect(surface, rim, x, y + TILE - RIM, TILE, RIM)

    # 4b. Moss lips and grass on exposed tops.
    top_runs = runs(grid, lambda x, y: grid.cells[y][x] == SOLID
                    and grid.get(x, y - 1) not in (SOLID,))
    for ty, tx0, tx1 in top_runs:
        draw_moss_lip(surface, tx0 * TILE, (tx1 + 1) * TILE, ty * TILE, biome, rng)

    # 5. One-way planks.
    for ty, tx0, tx1 in runs(grid, lambda x, y: grid.cells[y][x] == ONEWAY):
        draw_plank(surface, tx0 * TILE, (tx1 + 1) * TILE, ty * TILE, biome, rng)

    # 6. Spikes.
    for ty in range(grid.height):
        for tx in range(grid.width):
            if grid.cells[ty][tx] == SPIKE:
                # Thorns point down only when hanging from a ceiling.
                hanging = is_solid(grid, tx, ty - 1) and not is_solid(grid, tx, ty + 1)
                pointing_up = not hanging
                draw_spikes(surface, tx * TILE, ty * TILE, pointing_up, biome, rng)

    # 7. Stalactites under cave ceilings.
    if biome.layer_style == "cave":
        ceiling = runs(grid, lambda x, y: grid.cells[y][x] == SOLID and y + 1 < grid.height
                       and grid.cells[y + 1][x] not in (SOLID,))
        for ty, tx0, tx1 in ceiling:
            draw_stalactites(surface, tx0 * TILE, (tx1 + 1) * TILE, (ty + 1) * TILE, biome, rng)

    return surface.convert_alpha()


def draw_moss_lip(surface, x0, x1, top, biome, rng):
    """Moss band on a ground surface, with a wavy Bézier lower edge and grass."""
    # Lower edge: consecutive cubic segments with random depth.
    edge = []
    x, y = x0, top + rng.randint(3, 6)
    while x < x1:
        nx = min(x1, x + rng.randint(28, 56))
        ny = top + rng.randint(4, 11)
        p1 = (x + (nx - x) / 3, y + rng.randint(-3, 5))
        p2 = (x + 2 * (nx - x) / 3, ny + rng.randint(-3, 5))
        segment = sample((x, y), p1, p2, (nx, ny))
        edge.extend(segment if not edge else segment[1:])
        x, y = nx, ny
    polygon(surface, [(x0, top - 1), (x1, top - 1)] + list(reversed(edge)), biome.moss)
    polyline(surface, edge, biome.moss_dark, 0.67)
    line(surface, (x0, top - 1), (x1 - 1, top - 1), scale(biome.moss, 1.15), 0.67)

    # Grass blades: short, thin Bézier strokes leaning at random (denser
    # than the pixel art could hold: at screen resolution a blade is 2 px).
    if biome.name == "temple":
        return
    x = x0 + rng.uniform(0.5, 3)
    while x < x1 - 2:
        blade_h = rng.uniform(4, 12)
        lean = rng.uniform(-4, 4)
        tip = (x + lean, top - blade_h)
        color = scale(biome.grass, rng.uniform(0.8, 1.15))
        curve(surface, (x, top), (x, top - blade_h * 0.5),
              (x + lean * 0.5, top - blade_h * 0.9), tip, color, 0.67)
        x += rng.uniform(1.2, 4)


def draw_plank(surface, x0, x1, top, biome, rng):
    """Wooden plank 7 px tall with highlight, shadow and grain lines."""
    rect(surface, biome.plank, x0, top, x1 - x0, 7)
    rect(surface, scale(biome.plank, 1.25), x0, top, x1 - x0, 0.67)
    rect(surface, scale(biome.plank, 0.55), x0, top + 6.33, x1 - x0, 0.67)
    grain = scale(biome.plank, 0.75)
    for _ in range((x1 - x0) // 5):
        gx = rng.uniform(x0 + 2, x1 - 8)
        gy = top + rng.uniform(1.5, 5)
        line(surface, (gx, gy), (gx + rng.uniform(3, 10), gy + rng.uniform(-0.4, 0.4)), grain, 0.34)
    for post in (x0, x1 - 3):                                  # end caps
        rect(surface, scale(biome.plank, 0.6), post, top, 3, 7)


def draw_spikes(surface, x, y, pointing_up, biome, rng):
    """Three stone thorns in a tile, filled with the scanline algorithm."""
    shadow = scale(biome.spike, 0.6)
    for i in range(3):
        left = x + i * 8
        tip_x = left + 4 + rng.uniform(-1, 1)
        if pointing_up:
            base_y, tip_y = y + TILE, y + rng.randint(3, 8)
        else:
            base_y, tip_y = y, y + TILE - rng.randint(3, 8)
        polygon(surface, [(left, base_y), (left + 8, base_y), (tip_x, tip_y)], biome.spike)
        line(surface, (tip_x, tip_y), (left + 7, base_y), shadow, 0.67)


def draw_stalactites(surface, x0, x1, ceiling_y, biome, rng):
    """Small hanging rock teeth along a cave ceiling."""
    color = scale(biome.rock, 0.8)
    x = x0 + rng.randint(0, 10)
    while x < x1 - 6:
        width = rng.randint(4, 9)
        length = rng.randint(4, 16)
        polygon(surface, [(x, ceiling_y - 1), (x + width, ceiling_y - 1),
                          (x + width / 2 + rng.uniform(-1, 1), ceiling_y + length)], color)
        x += width + rng.randint(6, 26)
