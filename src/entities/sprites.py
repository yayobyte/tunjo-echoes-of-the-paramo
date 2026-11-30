"""
Code-drawn placeholder sprites for enemies, the boss, projectiles, pickups
and props, until the Tripo -> Blender sheets arrive (Phase 5).

Everything is built ONCE and kept in the AssetCache "global" scope. The
shapes use the hand-written raster algorithms:
    scanline polygon fill   bodies, wings, feathers, the altar, the gate
    midpoint circle         eyes, shells, gold, the heart, outlines
    Bresenham lines         legs, cracks, carvings
    cubic Bezier            the feather's spine

Each animated sprite comes as {facing: Surface} for facing = 1 (right) and
-1 (left, mirrored once with transform.flip). A white silhouette of every
frame (`flash`) is drawn for a few frames when the entity is hit, so hits
read clearly.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from math import atan2, cos, pi, sin

import pygame

from src.core.config import GOLD, GOLD_DARK
from src.raster.bezier import rasterize
from src.raster.circle import circle_points, disc_spans
from src.raster.lines import bresenham, polyline
from src.raster.paint import fill_disc_spans, fill_spans, plot
from src.raster.scanline import polygon_spans

OUTLINE = (22, 26, 30)
STONE = (112, 116, 122)
STONE_DARK = (70, 74, 82)
MOSS = (84, 112, 70)
MOSS_DARK = (52, 72, 46)
MOTH = (150, 154, 162)
MOTH_DARK = (96, 100, 110)
TOAD = (104, 120, 108)
TOAD_DARK = (64, 78, 70)
WHITE = (255, 255, 255)


# -- helpers -----------------------------------------------------------------

def canvas(w, h):
    """Transparent Surface."""
    return pygame.Surface((w, h), pygame.SRCALPHA)


def polygon(surface, points, color):
    """Scanline-filled polygon."""
    fill_spans(surface, polygon_spans(points), color)


def disc(surface, cx, cy, r, color):
    """Midpoint-circle filled disc."""
    fill_disc_spans(surface, disc_spans(cx, cy, r), color)


def ring(surface, cx, cy, r, color):
    """Midpoint-circle outline."""
    plot(surface, circle_points(cx, cy, r), color)


def line(surface, p0, p1, color, thickness=1):
    """Bresenham segment."""
    plot(surface, bresenham(*p0, *p1), color, thickness)


def facing_pair(surface):
    """{1: right-facing, -1: mirrored}, both converted for fast blits."""
    surface = surface.convert_alpha()
    return {1: surface, -1: pygame.transform.flip(surface, True, False).convert_alpha()}


def white_silhouette(surface):
    """Same shape, solid white: the hit flash."""
    mask = pygame.mask.from_surface(surface)
    return mask.to_surface(setcolor=(255, 255, 255, 235), unsetcolor=(0, 0, 0, 0)).convert_alpha()


def with_flash(frames):
    """{name: {facing: Surface}} -> adds {name + "_flash": {facing: white}}."""
    result = dict(frames)
    for name, pair in frames.items():
        result[name + "_flash"] = {f: white_silhouette(s) for f, s in pair.items()}
    return result


# -- enemies -------------------------------------------------------------------

def make_beetle():
    """Moss Beetle (crawler), 32x22: a domed stone shell with moss on top."""
    frames = {}
    for name, leg_shift in (("walk0", 0), ("walk1", 2)):
        s = canvas(32, 22)
        for i, x in enumerate((8, 15, 22)):          # three legs, alternating
            dx = leg_shift if i % 2 else -leg_shift
            line(s, (x, 15), (x - 3 + dx, 21), OUTLINE, 2)
        disc(s, 16, 16, 14, OUTLINE)                 # shell: a disc cut at the base
        disc(s, 16, 16, 12, STONE_DARK)
        disc(s, 15, 15, 10, STONE)
        disc(s, 14, 12, 8, MOSS)
        disc(s, 13, 10, 4, MOSS_DARK)
        s.fill((0, 0, 0, 0), (0, 18, 32, 4))         # flat underside (legs show below)
        for i, x in enumerate((8, 15, 22)):
            dx = leg_shift if i % 2 else -leg_shift
            line(s, (x, 17), (x - 3 + dx, 21), OUTLINE, 2)
        disc(s, 27, 14, 4, OUTLINE)                  # head
        disc(s, 27, 14, 3, STONE_DARK)
        s.set_at((28, 13), GOLD)                     # one gold eye
        s.set_at((29, 13), GOLD)
        frames[name] = facing_pair(s)
    return with_flash(frames)


def make_moth():
    """Fog Moth (flyer), 36x28: two pairs of grey wings around a small body."""
    frames = {}
    for name, lift in (("fly0", 0), ("fly1", 6)):
        s = canvas(36, 28)
        polygon(s, [(18, 12), (2, 2 + lift), (6, 16 - lift // 2), (18, 16)], OUTLINE)
        polygon(s, [(18, 12), (4, 4 + lift), (8, 15 - lift // 2), (18, 15)], MOTH)
        polygon(s, [(18, 14), (5, 25 - lift // 2), (16, 22)], MOTH_DARK)
        polygon(s, [(18, 12), (34, 2 + lift), (30, 16 - lift // 2), (18, 16)], OUTLINE)
        polygon(s, [(18, 12), (32, 4 + lift), (28, 15 - lift // 2), (18, 15)], MOTH)
        polygon(s, [(18, 14), (31, 25 - lift // 2), (20, 22)], MOTH_DARK)
        disc(s, 18, 14, 4, OUTLINE)
        disc(s, 18, 14, 3, (70, 72, 80))
        s.set_at((20, 13), (210, 230, 240))          # pale eye
        line(s, (19, 10), (23, 4), OUTLINE)          # antennae
        line(s, (17, 10), (14, 4), OUTLINE)
        frames[name] = facing_pair(s)
    return with_flash(frames)


def make_toad():
    """Lagoon Toad (spitter), 38x28: a squat body; "puff" is the spit pose."""
    frames = {}
    for name, puff in (("sit", 0), ("puff", 3)):
        s = canvas(38, 28)
        polygon(s, [(2, 27), (4, 14 - puff), (12, 6 - puff), (26, 6 - puff), (34, 12 - puff),
                    (37, 27)], OUTLINE)
        polygon(s, [(4, 26), (6, 15 - puff), (13, 8 - puff), (25, 8 - puff), (32, 13 - puff),
                    (35, 26)], TOAD)
        polygon(s, [(6, 26), (8, 20), (30, 20), (33, 26)], TOAD_DARK)   # belly shadow
        if puff:
            disc(s, 30, 19, 5, (150, 170, 150))      # puffed throat
        for cx in (14, 26):                          # bulging eyes
            disc(s, cx, 7 - puff, 4, OUTLINE)
            disc(s, cx, 7 - puff, 3, (190, 200, 150))
            s.set_at((cx + 1, 7 - puff), OUTLINE)
        line(s, (22, 16 - puff), (36, 16 - puff), OUTLINE)            # mouth
        frames[name] = facing_pair(s)
    return with_flash(frames)


def make_condor():
    """The Stone Condor, 96x72: perched (wings folded) and flying (spread).

    Variants: phase 1 (dim cracks), phase 2 (bright cracks), freed (gold)."""
    sprites = {}
    for variant, crack in (("p1", GOLD_DARK), ("p2", (255, 214, 110)), ("free", GOLD)):
        body = STONE if variant != "free" else (226, 190, 120)
        dark = STONE_DARK if variant != "free" else GOLD_DARK
        for pose in ("perch", "fly"):
            s = canvas(96, 72)
            if pose == "fly":
                polygon(s, [(46, 30), (6, 6), (0, 22), (14, 30), (4, 40), (40, 44)], OUTLINE)
                polygon(s, [(46, 31), (8, 9), (3, 22), (17, 30), (8, 38), (41, 42)], dark)
                polygon(s, [(50, 30), (90, 4), (96, 20), (82, 30), (92, 40), (56, 44)], OUTLINE)
                polygon(s, [(50, 31), (88, 7), (93, 20), (79, 30), (88, 38), (55, 42)], dark)
            body_pts = [(26, 40), (34, 26), (52, 20), (66, 24), (70, 36), (62, 54), (40, 58),
                        (22, 50)]
            polygon(s, body_pts, OUTLINE)
            polygon(s, [(x + (1 if x < 46 else -1), y + (1 if y < 40 else -1))
                        for x, y in body_pts], body)
            if pose == "perch":
                polygon(s, [(30, 36), (52, 28), (60, 46), (34, 54)], dark)   # folded wing
                for x in (40, 52):                                           # talons
                    line(s, (x, 56), (x, 66), OUTLINE, 2)
                    line(s, (x - 3, 66), (x + 4, 66), OUTLINE, 2)
            # Neck ruff (white in real condors; pale stone here) and the head.
            disc(s, 68, 22, 7, OUTLINE)
            disc(s, 68, 22, 6, (180, 180, 176) if variant != "free" else (250, 236, 200))
            polygon(s, [(70, 10), (82, 12), (88, 18), (80, 20), (72, 20)], OUTLINE)
            polygon(s, [(71, 12), (81, 13), (85, 17), (79, 18), (72, 18)], dark)
            s.set_at((78, 14), crack)
            s.set_at((79, 14), crack)
            # Glowing cracks: Bresenham polylines across the stone.
            for path in ([(36, 30), (42, 38), (40, 46), (48, 52)],
                         [(54, 24), (58, 32), (64, 34)],
                         [(30, 44), (36, 48)]):
                plot(s, polyline(path), crack, 2 if variant == "p2" else 1)
            sprites[f"{pose}_{variant}"] = facing_pair(s)
    return with_flash(sprites)


def make_shadow(width):
    """Flat dark ellipse on the floor under a flying boss."""
    s = canvas(64, 64)
    disc(s, 32, 32, 30, (0, 0, 0, 120))
    return pygame.transform.smoothscale(s, (width, width // 5)).convert_alpha()


# -- projectiles -----------------------------------------------------------------

def make_projectiles():
    """{'spit': Surface, 'feather': [16 rotations], 'shockwave': Surface}."""
    spit = canvas(14, 14)
    disc(spit, 7, 7, 6, OUTLINE)
    disc(spit, 7, 7, 5, (150, 176, 140))
    disc(spit, 6, 6, 2, (210, 230, 200))

    # Stone feather pointing right; the spine is a Bezier curve.
    feather = canvas(26, 10)
    polygon(feather, [(0, 5), (6, 1), (22, 2), (26, 5), (22, 8), (6, 9)], OUTLINE)
    polygon(feather, [(2, 5), (7, 2), (21, 3), (24, 5), (21, 7), (7, 8)], STONE)
    plot(feather, rasterize((1, 5), (8, 3), (16, 7), (25, 5)), GOLD_DARK)
    feather = feather.convert_alpha()
    rotations = [pygame.transform.rotate(feather, -k * 360 / 16).convert_alpha()
                 for k in range(16)]

    wave = canvas(30, 20)
    polygon(wave, [(0, 20), (6, 8), (12, 2), (18, 2), (24, 8), (30, 20)], OUTLINE)
    polygon(wave, [(3, 20), (8, 9), (13, 4), (17, 4), (22, 9), (27, 20)], (170, 160, 130))
    plot(wave, bresenham(9, 12, 21, 12), GOLD)
    return {"spit": spit.convert_alpha(), "feather": rotations,
            "shockwave": wave.convert_alpha()}


def feather_index(vx, vy):
    """Which of the 16 feather rotations points along (vx, vy)."""
    angle = atan2(vy, vx)                       # screen angle, y down
    return round(angle / (2 * pi) * 16) % 16


# -- pickups and props ---------------------------------------------------------

def make_items():
    """Gold, the Golden Heart and the Condor Feather pickups."""
    gold = canvas(18, 12)
    for cx, cy, r in ((5, 8, 3), (12, 8, 4), (9, 5, 3)):
        disc(gold, cx, cy, r, GOLD_DARK)
        disc(gold, cx - 1, cy - 1, r - 1, GOLD)
    gold.set_at((8, 3), WHITE)

    nugget = canvas(7, 7)
    disc(nugget, 3, 3, 3, GOLD_DARK)
    disc(nugget, 3, 3, 2, GOLD)
    nugget.set_at((2, 2), WHITE)

    heart = canvas(28, 26)
    for color, shrink in ((GOLD_DARK, 0), (GOLD, 2)):
        disc(heart, 8, 9, 7 - shrink, color)
        disc(heart, 19, 9, 7 - shrink, color)
        polygon(heart, [(2 + shrink, 11), (25 - shrink, 11), (14, 25 - shrink)], color)
    disc(heart, 8, 7, 2, (255, 240, 200))

    feather = canvas(18, 40)
    polygon(feather, [(9, 0), (16, 10), (14, 30), (9, 38), (4, 30), (2, 10)], GOLD_DARK)
    polygon(feather, [(9, 3), (14, 11), (12, 29), (9, 34), (6, 29), (4, 11)], GOLD)
    plot(feather, rasterize((9, 2), (8, 14), (10, 26), (9, 39)), (120, 80, 30))
    return {"gold": gold.convert_alpha(), "nugget": nugget.convert_alpha(),
            "golden_heart": heart.convert_alpha(), "double_jump": feather.convert_alpha()}


def make_altar():
    """Stone altar with a bowl: 'dark' (unlit) and 'lit' (gold flame)."""
    sprites = {}
    for state in ("dark", "lit"):
        s = canvas(44, 52)
        polygon(s, [(8, 52), (12, 26), (32, 26), (36, 52)], OUTLINE)
        polygon(s, [(10, 51), (13, 28), (31, 28), (34, 51)], STONE)
        polygon(s, [(2, 26), (6, 18), (38, 18), (42, 26)], OUTLINE)       # the bowl
        polygon(s, [(4, 25), (7, 20), (37, 20), (40, 25)], STONE_DARK)
        for y in (34, 42):                                                # carved bands
            plot(s, bresenham(13, y, 31, y), STONE_DARK)
        ring(s, 22, 38, 3, GOLD_DARK if state == "lit" else STONE_DARK)  # spiral eye
        if state == "lit":
            polygon(s, [(14, 19), (18, 8), (22, 0), (26, 8), (30, 19)], GOLD_DARK)
            polygon(s, [(17, 19), (20, 10), (22, 4), (24, 10), (27, 19)], GOLD)
            disc(s, 22, 15, 3, (255, 240, 190))
        sprites[state] = s.convert_alpha()
    return sprites


def make_wall(width, height, hits, rock_texture):
    """Breakable wall: one Surface per damage stage, cracks growing per hit."""
    base = canvas(width, height)
    base.fill((*STONE_DARK, 255))
    texture = rock_texture.subsurface((0, 0, min(width, rock_texture.get_width()),
                                       min(height, rock_texture.get_height())))
    base.blit(texture, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    for y in range(0, height, 20):                                   # stacked blocks
        plot(base, bresenham(0, y, width - 1, y), OUTLINE)
        x = 0 if (y // 20) % 2 else width // 2
        plot(base, bresenham(x, y, x, min(y + 19, height - 1)), OUTLINE)
    for edge in ((0, 0, width - 1, 0), (0, 0, 0, height - 1),
                 (width - 1, 0, width - 1, height - 1), (0, height - 1, width - 1, height - 1)):
        plot(base, bresenham(*edge), OUTLINE)
    cracks = [[(width // 2, height // 3), (width // 3, height // 2), (width // 2, height * 2 // 3)],
              [(width // 2, height // 3), (width * 3 // 4, height // 4), (width - 4, height // 6)],
              [(width // 3, height // 2), (6, height * 3 // 5), (width // 2, height - 6)]]
    stages = []
    for stage in range(hits):
        s = base.copy()
        for path in cracks[:stage]:
            plot(s, polyline(path), (20, 20, 24), 2)
            plot(s, polyline([(x + 1, y) for x, y in path]), GOLD_DARK)
        stages.append(s.convert_alpha())
    return stages


def make_gate(width, height):
    """The Sunken Temple Gate: a carved stone door with gold inlay."""
    s = canvas(width, height)
    polygon(s, [(0, height), (0, 24), (width // 2, 0), (width, 24), (width, height)], OUTLINE)
    polygon(s, [(4, height), (4, 26), (width // 2, 5), (width - 4, 26), (width - 4, height)],
            STONE_DARK)
    plot(s, bresenham(width // 2, 30, width // 2, height - 1), OUTLINE, 2)   # the seam
    cx, cy = width // 2, height // 2 - 10
    for r in (6, 12, 18):                                                     # spiral rings
        ring(s, cx, cy, r, GOLD_DARK)
    for k in range(8):                                                        # sun rays
        a = k * pi / 4
        plot(s, bresenham(round(cx + cos(a) * 22), round(cy + sin(a) * 22),
                          round(cx + cos(a) * 30), round(cy + sin(a) * 30)), GOLD)
    for y in range(height - 40, height, 8):
        plot(s, bresenham(10, y, width - 11, y), (60, 62, 70))
    return s.convert_alpha()


def make_prompt(text):
    """Small text tag with a shadow, e.g. the "Up: Rest" hint over an altar."""
    font = pygame.font.Font(None, 20)
    front = font.render(text, True, (240, 226, 180))
    back = font.render(text, True, OUTLINE)
    s = canvas(front.get_width() + 1, front.get_height() + 1)
    s.blit(back, (1, 1))
    s.blit(front, (0, 0))
    return s.convert_alpha()
