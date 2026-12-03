"""
Terrain: turns a room's collision grid into the ground Tunjo walks on.

Built ONCE when the room loads, into a single Surface at screen resolution
(the room in world pixels times WORLD_SCALE; shapes rasterized by
src/raster/hires.py). Nothing is a hand-placed tile: every shape comes from
the grid. Two looks share those shapes:

Painted ground (a biome with assets/terrain/<biome>/terrain.json, made by
tools/prep_terrain.py from painted images in the backgrounds' style):
    {"fill": "fill.png",                   the inside of the ground, tileable
     "top": "top.png", "top_line": 18,     the grass edge; its row 18 lies on
                                           the tile top
     "plank": "plank.png", "plank_line": 2,
     "plank_cap": "plank_cap.png", "plank_cap_solid": 40,
                                           the beam's end, drawn at both ends of
                                           a run; its first 40 px replace the beam
     "spikes": "spikes.png",               a row of thorns, base along its bottom
     "side": "side.png", "side_edge": 52}  a RIGHT side face, tileable vertically;
                                           its column 52 lies on the face's edge
1. Body: horizontal runs of solid tiles are filled white (rectangles), and
   the fill texture is tiled over them, multiplied in (BLEND_RGB_MULT).
2. Shading: the breadth-first depth (code-drawn step 3, below) times a low-frequency
   value-noise map (one value per tile, fractal_2d, 0.80-1.0), smooth-scaled
   to room size and multiplied in: darker toward the inside of a mass, and
   the texture's repeat broken up by soft patches.
3. Erosion: exposed sides and bottoms are cut 0.5-2.5 world px inward
   along a chain of cubic Bézier segments, and exposed top corners are
   rounded (a Bézier quarter), both as scanline-filled polygons written
   with transparent pixels, so the blocks stop reading as rectangles.
   Tops are never cut, so what looks walkable is walkable.
3b. Sides: the side strip down every exposed left and right face (mirrored
   for a left face), its edge column on the face, so the vertical faces
   get moss, roots and worn stone instead of a cut edge.
4. Top edge: along each exposed top, the top strip is tiled (aligned to
   the room, so neighbouring runs continue each other) with its line on
   the tile top. At an open corner its end is cut along the same Bézier
   curve as the rounded corner.
5. Planks: the plank strip tiled along each one-way run, its line on the
   tile top, with the end cap at both ends (the right one mirrored).
6. Spikes: the spike strip tiled along each run of spike tiles, its base on
   the tile's bottom (or, hanging from a ceiling, flipped, its base on the
   tile's top). Without spike art: the drawn thorns below.
7. Stalactites as below.
A missing or damaged terrain.json gives a notice and the code-drawn look.

Code-drawn ground (no terrain art):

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

import json
import random
from collections import deque
from dataclasses import dataclass

import pygame

from src.core.config import GAME_ROOT, TILE, WORLD_SCALE
from src.physics.tiles import ONEWAY, SOLID, SPIKE
from src.raster.bezier import sample
from src.raster.hires import curve, line, polygon, polyline, rect
from src.raster.noise import fractal_2d, tileable_noise_2d

TERRAIN_DIR = GAME_ROOT / "assets" / "terrain"
K = WORLD_SCALE
ERODE = (0.5, 2.5)                  # world px cut into exposed sides and bottoms
CORNER = 3.0                        # world px: radius of a rounded top corner
CLEAR = (0, 0, 0, 0)

TEXTURE_SIZE = 96 * WORLD_SCALE     # screen px (96 world px), tiled over the rock
MAX_DEPTH = 5
RIM = 1.34                          # dark rim on exposed sides, world px


def scale(color, factor):
    """Darken or lighten an RGB color by a factor."""
    return tuple(max(0, min(255, round(c * factor))) for c in color)


@dataclass
class TerrainArt:
    """A biome's painted ground pieces (converted Surfaces) and where their
    walkable line is (rows of the strip, screen px)."""

    fill: pygame.Surface
    top: pygame.Surface = None
    top_line: int = 0
    plank: pygame.Surface = None
    plank_line: int = 0
    plank_cap: pygame.Surface = None
    plank_cap_solid: int = 0          # screen px of the cap that fully replaces the beam
    spikes: pygame.Surface = None
    side: pygame.Surface = None       # a RIGHT side face, tileable vertically
    side_edge: int = 0                # its column that lies on the face's edge


def load_terrain_art(biome_name):
    """The biome's TerrainArt, or None if it has none (or a damaged one: a
    message, never a crash; the code-drawn ground is used)."""
    path = TERRAIN_DIR / biome_name / "terrain.json"
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))

        def image(key, alpha=True):
            name = data.get(key)
            if not name:
                return None
            surface = pygame.image.load(str(path.parent / name))
            return surface.convert_alpha() if alpha else surface.convert()

        return TerrainArt(fill=image("fill", alpha=False) or _missing("fill"),
                          top=image("top"), top_line=int(data.get("top_line", 0)),
                          plank=image("plank"), plank_line=int(data.get("plank_line", 0)),
                          plank_cap=image("plank_cap"),
                          plank_cap_solid=int(data.get("plank_cap_solid", 0)),
                          spikes=image("spikes"), side=image("side"),
                          side_edge=int(data.get("side_edge", 0)))
    except (OSError, ValueError, KeyError, TypeError, pygame.error) as error:
        print(f"[terrain] assets/terrain/{biome_name}/terrain.json: {error}. "
              f"Drawing the ground in code.", flush=True)
        return None


def _missing(key):
    """A required piece is missing from terrain.json."""
    raise KeyError(f"'{key}' is required")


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


def render_terrain(grid, biome, seed, rock_texture, art=None):
    """Build the cached terrain Surface of one room (art: the biome's
    TerrainArt, or None for the code-drawn ground)."""
    rng = random.Random(seed)
    width, height = (v * WORLD_SCALE for v in grid.pixel_size)
    surface = pygame.Surface((width, height), pygame.SRCALPHA)

    # 1. Body from horizontal runs of solid tiles; 2. its texture, multiplied.
    body = (255, 255, 255) if art else biome.rock
    for ty, tx0, tx1 in runs(grid, lambda x, y: grid.cells[y][x] == SOLID):
        rect(surface, body, tx0 * TILE, ty * TILE, (tx1 - tx0 + 1) * TILE, TILE)
    texture = art.fill if art else rock_texture
    tw, th = texture.get_size()
    for y in range(0, height, th):
        for x in range(0, width, tw):
            surface.blit(texture, (x, y), special_flags=pygame.BLEND_RGB_MULT)

    # 3. Depth shading, one pixel per tile, smooth-scaled to room size
    # (painted ground: times soft value-noise patches that hide the repeat).
    depth = depth_map(grid)
    shade = pygame.Surface((grid.width, grid.height))
    for ty in range(grid.height):
        for tx in range(grid.width):
            g = 255 - depth[ty][tx] * 26 if grid.cells[ty][tx] == SOLID else 255
            if art:
                g = round(g * (0.80 + 0.20 * fractal_2d(tx / 5, ty / 5, 3, seed)))
            shade.set_at((tx, ty), (g, g, g))
    shade = pygame.transform.smoothscale(shade, (width, height))
    surface.blit(shade, (0, 0), special_flags=pygame.BLEND_RGB_MULT)

    if art:
        erode_edges(surface, grid, rng)
        draw_art_sides(surface, grid, art)
        draw_art_tops(surface, grid, art, biome, rng)
        draw_art_planks(surface, grid, art, biome, rng)
        draw_hazards(surface, grid, biome, rng, art.spikes)
        return surface.convert_alpha()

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

    draw_hazards(surface, grid, biome, rng)
    return surface.convert_alpha()


def draw_hazards(surface, grid, biome, rng, spike_art=None):
    """Steps 6-7: spikes (painted strip or drawn thorns), and stalactites
    under cave ceilings."""
    # 6. Spikes. Thorns point down only when hanging from a ceiling.
    hanging = lambda x, y: is_solid(grid, x, y - 1) and not is_solid(grid, x, y + 1)  # noqa: E731
    if spike_art is not None:
        flipped = pygame.transform.flip(spike_art, False, True)
        for down in (False, True):
            spikes = lambda x, y, d=down: grid.cells[y][x] == SPIKE and hanging(x, y) == d  # noqa: E731
            for ty, tx0, tx1 in runs(grid, spikes):
                strip = tile_strip(flipped if down else spike_art, tx0 * TILE, (tx1 + 1) * TILE)
                y = ty * TILE * K if down else (ty + 1) * TILE * K - strip.get_height()
                surface.blit(strip, (round(tx0 * TILE * K), round(y)))
    for ty in range(grid.height if spike_art is None else 0):
        for tx in range(grid.width):
            if grid.cells[ty][tx] == SPIKE:
                pointing_up = not hanging(tx, ty)
                draw_spikes(surface, tx * TILE, ty * TILE, pointing_up, biome, rng)

    # 7. Stalactites under cave ceilings.
    if biome.layer_style == "cave":
        ceiling = runs(grid, lambda x, y: grid.cells[y][x] == SOLID and y + 1 < grid.height
                       and grid.cells[y + 1][x] not in (SOLID,))
        for ty, tx0, tx1 in ceiling:
            draw_stalactites(surface, tx0 * TILE, (tx1 + 1) * TILE, (ty + 1) * TILE, biome, rng)


# -- painted ground -----------------------------------------------------------

def bezier_chain(start, end, rng, depth):
    """Points along a wavy edge from start to end (world px): consecutive
    cubic Bézier segments whose offset across the edge, depth(rng), varies.
    Returns (along, across) pairs; the caller maps them onto the edge."""
    points = []
    a, off = start, depth(rng)
    while a < end:
        b = min(end, a + rng.uniform(8, 20))
        off2 = depth(rng)
        p1 = (a + (b - a) / 3, off + rng.uniform(-0.6, 0.6))
        p2 = (a + 2 * (b - a) / 3, off2 + rng.uniform(-0.6, 0.6))
        seg = sample((a, off), p1, p2, (b, off2), 8)
        points.extend(seg if not points else seg[1:])
        a, off = b, off2
    return points


def vertical_runs(grid, predicate):
    """Vertical runs (tx, ty_start, ty_end_inclusive) of tiles matching predicate."""
    result = []
    for tx in range(grid.width):
        start = None
        for ty in range(grid.height + 1):
            match = ty < grid.height and predicate(tx, ty)
            if match and start is None:
                start = ty
            elif not match and start is not None:
                result.append((tx, start, ty - 1))
                start = None
    return result


def open_top(grid, tx, ty):
    """A solid tile whose top is exposed (Tunjo can stand on it)."""
    return grid.cells[ty][tx] == SOLID and grid.get(tx, ty - 1) != SOLID


def erode_edges(surface, grid, rng):
    """Step 3: cut exposed sides and bottoms along wavy Bézier edges, and
    round exposed top corners (transparent scanline polygons)."""
    depth = lambda r: r.uniform(*ERODE)                        # noqa: E731
    for side in (-1, 1):                                       # left, right faces
        exposed = lambda x, y, s=side: (grid.cells[y][x] == SOLID      # noqa: E731
                                        and not is_solid(grid, x + s, y))
        for tx, ty0, ty1 in vertical_runs(grid, exposed):
            edge = tx * TILE + (TILE if side > 0 else 0)
            top = ty0 * TILE + (CORNER if open_top(grid, tx, ty0) else 0)
            chain = bezier_chain(top, (ty1 + 1) * TILE, rng, depth)
            inward = -side
            pts = [(edge + side, top)] + [(edge + inward * d, y) for y, d in chain]
            polygon(surface, pts + [(edge + side, (ty1 + 1) * TILE)], CLEAR)
    bottoms = lambda x, y: (grid.cells[y][x] == SOLID and y + 1 < grid.height  # noqa: E731
                            and not is_solid(grid, x, y + 1))
    for ty, tx0, tx1 in runs(grid, bottoms):
        edge = (ty + 1) * TILE
        chain = bezier_chain(tx0 * TILE, (tx1 + 1) * TILE, rng, depth)
        pts = [(tx0 * TILE, edge + 1)] + [(x, edge - d) for x, d in chain]
        polygon(surface, pts + [((tx1 + 1) * TILE, edge + 1)], CLEAR)
    for ty, tx0, tx1 in runs(grid, lambda x, y: open_top(grid, x, y)):
        top = ty * TILE
        for tx, side in ((tx0, -1), (tx1, 1)):
            if is_solid(grid, tx + side, ty):
                continue                                       # a wall, not a corner
            edge = tx * TILE + (TILE if side > 0 else 0)
            polygon(surface, corner_cut(edge, top, side), CLEAR)


def corner_cut(edge, top, side, radius=CORNER):
    """The region outside a rounded top corner: a cubic Bézier quarter from
    the side (radius below the top) to the top (radius inside the edge)."""
    inward = -side
    arc = sample((edge, top + radius), (edge, top + radius * 0.45),
                 (edge + inward * radius * 0.45, top), (edge + inward * radius, top), 8)
    return [(edge + side, top - 1)] + arc + [(edge + side, top + radius)]


def draw_art_sides(surface, grid, art):
    """Step 3b: the side strip down every exposed vertical face, its edge
    column on the face (a right face as painted, a left face mirrored), tiled
    from the room's top so faces continue each other. The tops are drawn
    after, so the grass edge covers the strip's upper end."""
    if art.side is None:
        return
    sides = {1: art.side, -1: pygame.transform.flip(art.side, True, False)}
    sw, sh = art.side.get_size()
    for side, strip in sides.items():
        exposed = lambda x, y, s=side: (grid.cells[y][x] == SOLID      # noqa: E731
                                        and not is_solid(grid, x + s, y))
        for tx, ty0, ty1 in vertical_runs(grid, exposed):
            edge = round((tx * TILE + (TILE if side > 0 else 0)) * K)
            x = edge - art.side_edge if side > 0 else edge - (sw - art.side_edge)
            top, bottom = round(ty0 * TILE * K), round((ty1 + 1) * TILE * K)
            y = top - top % sh
            clip = surface.get_clip()
            surface.set_clip(pygame.Rect(x, top, sw, bottom - top).clip(surface.get_rect()))
            while y < bottom:
                surface.blit(strip, (x, y))
                y += sh
            surface.set_clip(clip)


def tile_strip(strip, x0, x1):
    """The strip tiled from room x0 to x1 (world px), aligned to the room's
    origin so neighbouring runs continue each other. Screen-px Surface."""
    sw, sh = strip.get_size()
    left, right = round(x0 * K), round(x1 * K)
    out = pygame.Surface((right - left, sh), pygame.SRCALPHA)
    x = -(left % sw)
    while x < right - left:
        out.blit(strip, (x, 0))
        x += sw
    return out


def draw_art_tops(surface, grid, art, biome, rng):
    """Step 4: the grass strip along each exposed top (or the moss lip)."""
    for ty, tx0, tx1 in runs(grid, lambda x, y: open_top(grid, x, y)):
        x0, x1, top = tx0 * TILE, (tx1 + 1) * TILE, ty * TILE
        if art.top is None:
            draw_moss_lip(surface, x0, x1, top, biome, rng)
            continue
        strip = tile_strip(art.top, x0, x1)
        line_y = art.top_line / K                           # world px inside the strip
        for tx, side, edge in ((tx0, -1, 0), (tx1, 1, x1 - x0)):
            if not is_solid(grid, tx + side, ty):           # an open corner: round it
                polygon(strip, [(x, y + line_y) for x, y in corner_cut(edge, 0, side)], CLEAR)
        surface.blit(strip, (round(x0 * K), round(top * K) - art.top_line))


def draw_art_planks(surface, grid, art, biome, rng):
    """Step 5: the plank strip along each one-way run (or the drawn plank)."""
    for ty, tx0, tx1 in runs(grid, lambda x, y: grid.cells[y][x] == ONEWAY):
        x0, x1, top = tx0 * TILE, (tx1 + 1) * TILE, ty * TILE
        if art.plank is None:
            draw_plank(surface, x0, x1, top, biome, rng)
            continue
        strip = tile_strip(art.plank, x0, x1)
        cap = art.plank_cap
        if cap is not None and cap.get_width() * 2 <= strip.get_width():
            # The cap's solid part replaces the beam; its faded inner side
            # blends over it.
            cw, solid = cap.get_width(), art.plank_cap_solid
            strip.fill(CLEAR, (0, 0, solid, strip.get_height()))
            strip.fill(CLEAR, (strip.get_width() - solid, 0, solid, strip.get_height()))
            strip.blit(cap, (0, 0))
            strip.blit(pygame.transform.flip(cap, True, False), (strip.get_width() - cw, 0))
        surface.blit(strip, (round(x0 * K), round(top * K) - art.plank_line))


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
