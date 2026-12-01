"""
Swaying decor: hanging vines and frailejones that move with the wind.

Redrawing Bézier curves every frame would be too slow in Python, so each
plant is rasterized ONCE, at load time and at screen resolution (designed
in world pixels, drawn by src/raster/hires.py), in FRAMES poses: from bent fully
left (sway = -1) through straight (0) to fully right (+1). At runtime a
wind function picks the pose:

    wind(t, x) = 0.65 sin(1.1 t + 0.004 x) + 0.35 sin(2.7 t + 0.011 x)

Two sines with unrelated frequencies never visibly repeat. The x term
delays the gust across the room, so plants further along sway a moment
later, like a wave of wind passing through.

Vines: a cubic Bézier hanging from a ceiling. Sway moves the lower
control points sideways, more at the tip than near the anchor. Leaves sit
at fixed parameters t along the curve, so they ride with it.

Frailejones (the páramo's tall rosette plants): a trunk polygon (scanline
fill) under a skirt of dry leaves, topped by a rosette of silvery leaves.
Each leaf is a Bézier curve; sway shears the trunk top and turns the
rosette.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import random
from math import cos, radians, sin

from src.core.config import TILE, WORLD_SCALE
from src.physics.tiles import SOLID
from src.raster.bezier import de_casteljau
from src.raster.hires import canvas, curve, polygon

FRAMES = 9                          # odd, so the middle frame is "no wind"
SWAYS = [i / (FRAMES - 1) * 2 - 1 for i in range(FRAMES)]

TRUNK = (92, 80, 66)
TRUNK_DARK = (64, 54, 44)
SKIRT = (120, 98, 70)
LEAF = (156, 172, 140)
LEAF_LIGHT = (196, 206, 178)


def wind(t, x):
    """Wind strength in [-1, 1] at time t for a plant at room x."""
    return 0.65 * sin(1.1 * t + 0.004 * x) + 0.35 * sin(2.7 * t + 0.011 * x)


class SwayingPlant:
    """Pre-rendered sway frames plus where to draw them."""

    __slots__ = ("frames", "x", "y", "width", "height", "stiffness", "anchor_x")

    def __init__(self, frames, x, y, anchor_x, stiffness):
        """(x, y) is the top-left of the frames in room pixels; the frames
        themselves are at screen resolution."""
        self.frames = frames
        self.x, self.y = x, y
        self.width, self.height = frames[0].get_size()
        self.anchor_x = anchor_x
        self.stiffness = stiffness


class DecorLayer:
    """All swaying plants of a room; draws only those on screen."""

    def __init__(self, plants):
        """plants: list of SwayingPlant."""
        self.plants = plants

    def draw(self, surface, offset, time):
        """Pick each visible plant's frame from the wind and blit it."""
        ox, oy = offset
        view_w, view_h = surface.get_size()
        for plant in self.plants:
            sx, sy = round((plant.x - ox) * WORLD_SCALE), round((plant.y - oy) * WORLD_SCALE)
            if sx > view_w or sy > view_h or sx + plant.width < 0 or sy + plant.height < 0:
                continue                                   # culled: off screen
            strength = wind(time, plant.anchor_x) * plant.stiffness
            index = round((strength + 1) / 2 * (FRAMES - 1))
            surface.blit(plant.frames[max(0, min(FRAMES - 1, index))], (sx, sy))


# -- vines -------------------------------------------------------------------

def make_vine_frames(length, rng, biome):
    """FRAMES poses of a vine hanging `length` px; anchor at top center."""
    amplitude = 4 + length * 0.12
    width = int(2 * amplitude) + 16
    cx = width / 2
    kink = rng.uniform(-4, 4)
    leaf_ts = [t / 10 for t in range(2, 10, 1) if rng.random() < 0.7]
    frames = []
    for sway in SWAYS:
        frame = canvas(width, int(length) + 6)
        p0 = (cx, 0)
        p1 = (cx + sway * amplitude * 0.15, length * 0.35)
        p2 = (cx + sway * amplitude * 0.6 + kink, length * 0.7)
        p3 = (cx + sway * amplitude, length)
        curve(frame, p0, p1, p2, p3, biome.moss_dark, 1.0)
        for i, t in enumerate(leaf_ts):
            lx, ly = de_casteljau(p0, p1, p2, p3, t)
            side = 1 if i % 2 else -1                 # a small leaf on alternating sides
            tip = lx + side * 4
            polygon(frame, [(lx, ly + 0.5), (lx + side * 2, ly - 0.8), (tip, ly + 0.3),
                            (lx + side * 2, ly + 1.8)], biome.moss)
        frames.append(frame.convert_alpha())
    return frames, cx


# -- frailejones ---------------------------------------------------------------

def make_frailejon_frames(height, rng):
    """FRAMES poses of a frailejón `height` px tall; base at bottom center."""
    width = 48
    canvas_h = int(height) + 18
    base_x, base_y = width / 2, canvas_h - 1
    leaf_angles = sorted(rng.uniform(-165, -15) for _ in range(rng.randint(8, 11)))
    leaf_lengths = [rng.uniform(9, 14) for _ in leaf_angles]
    frames = []
    for sway in SWAYS:
        frame = canvas(width, canvas_h)
        top_x = base_x + sway * 4                         # trunk top shears with wind
        top_y = base_y - height
        trunk = [(base_x - 3, base_y), (base_x + 3, base_y),
                 (top_x + 3, top_y + 6), (top_x - 3, top_y + 6)]
        polygon(frame, trunk, TRUNK)
        curve(frame, (base_x + 2, base_y), (base_x + 2, base_y - height * 0.4),
              (top_x + 2, top_y + height * 0.3), (top_x + 2, top_y + 8), TRUNK_DARK, 0.67)
        skirt = [(top_x - 6, top_y + 4), (top_x + 6, top_y + 4),
                 (top_x + 4, top_y + 14), (top_x - 4, top_y + 14)]
        polygon(frame, skirt, SKIRT)
        for angle, length in zip(leaf_angles, leaf_lengths):
            a = radians(angle + sway * 10)
            tip = (top_x + cos(a) * length, top_y + sin(a) * length)
            mid = (top_x + cos(a) * length * 0.5, top_y + sin(a) * length * 0.5 - 2)
            droop = (tip[0], tip[1] + 3)                  # leaves curl down at the tip
            curve(frame, (top_x, top_y), mid, tip, droop, LEAF, 1.34)
            curve(frame, (top_x, top_y - 1), mid, tip, tip, LEAF_LIGHT, 0.67)
        frames.append(frame.convert_alpha())
    return frames, base_x, canvas_h


# -- placement -----------------------------------------------------------------

def free_space(grid, tx, ty, direction, limit):
    """How many empty tiles from (tx, ty) going up (-1) or down (+1)."""
    count = 0
    while count < limit and grid.get(tx, ty + direction * (count + 1)) != SOLID \
            and 0 <= ty + direction * (count + 1) < grid.height:
        count += 1
    return count


def place_decor(grid, biome, seed, frailejones=True):
    """Choose plant spots from the grid and build their frames.
    frailejones=False leaves them out (a biome with painted backgrounds,
    whose painted frailejones these would clash with); vines stay."""
    rng = random.Random(seed)
    plants = []
    last_frailejon = -99
    for ty in range(1, grid.height):
        for tx in range(grid.width):
            here = grid.cells[ty][tx]
            # Frailejones grow on open ground with room above.
            if (here == SOLID and grid.get(tx, ty - 1) != SOLID
                    and grid.get(tx - 1, ty) == SOLID and grid.get(tx + 1, ty) == SOLID
                    and frailejones and tx - last_frailejon >= 3 and rng.random() < biome.frailejones
                    and free_space(grid, tx, ty, -1, 4) >= 4):
                height = rng.uniform(34, 66)
                frames, anchor, canvas_h = make_frailejon_frames(height, rng)
                x = tx * TILE + TILE / 2 + rng.uniform(-6, 6)
                plants.append(SwayingPlant(frames, round(x - anchor), ty * TILE - canvas_h + 2,
                                           x, stiffness=rng.uniform(0.5, 0.9)))
                last_frailejon = tx
            # Vines hang from ceilings with open space below.
            elif (here == SOLID and ty + 1 < grid.height and grid.cells[ty + 1][tx] != SOLID
                  and rng.random() < biome.vines):
                space = free_space(grid, tx, ty, 1, 6)
                if space >= 2:
                    length = rng.uniform(1.0, space - 0.5) * TILE
                    frames, anchor = make_vine_frames(length, rng, biome)
                    x = tx * TILE + rng.uniform(4, TILE - 4)
                    plants.append(SwayingPlant(frames, round(x - anchor), (ty + 1) * TILE - 2,
                                               x, stiffness=rng.uniform(0.6, 1.0)))
    return DecorLayer(plants)
