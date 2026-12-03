"""
Code-drawn sprites for enemies, the boss, projectiles, pickups and props.

The creatures (beetle, moth, toad, condor) are PLACEHOLDERS: each maker
returns an AnimationSet (src/core/animation.py) with the animation names
the game asks for, and is used only while assets/sprites/<entity>/ has no
packed sheet from the Tripo -> Blender pipeline. Projectiles, pickups and
props are always drawn in code.

Everything is built ONCE and kept in the AssetCache "global" scope, at
screen resolution: the shapes are designed in world pixels and rasterized
at WORLD_SCALE (src/raster/hires.py) with the hand-written algorithms:
    scanline polygon fill   bodies, wings, feathers, the altar, the gate
    midpoint circle         eyes, shells, gold, the heart, outlines
    Bresenham lines         legs, cracks, carvings
    cubic Bezier            the feather's spine

Creatures are drawn facing right; the AnimationSet mirrors them once for
the left, and builds the white hit-flash frames.

Pickups and props are painted when their art exists in assets/items/
(made by tools/prep_terrain.py --kind sprite); without it the code-drawn
versions below are used:
    gold_pile, coin          a heap of Muisca tejuelos (the hammered gold
                             discs the Muisca traded with) and one tejuelo:
                             the nugget enemies drop, and the HUD's gold icon
    golden_heart, condor_feather   the two relics
    altar_dark, altar_lit    the altar, cold and with its flame (used only
                             as a pair, so the two always match)
    gate                     the Sunken Temple Gate, scaled to its Tiled rect
    wall_crack_0, _1, _2     a breakable wall's damage stages, painted (cracks
                             spreading, gold light leaking through), scaled
                             to cover its Tiled rect; used only as a set
    wall_stone               otherwise, the walls' stonework, with the gold
                             cracks of each damage stage drawn on it
    fog_seal                 the Fog Seal, scaled to cover its Tiled rect
                             (its ends cropped, never stretched)

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from math import atan2, cos, pi, sin

import pygame

from src.core.animation import from_frames
from src.core.config import GAME_ROOT, GOLD, GOLD_DARK, WORLD_SCALE
from src.raster.hires import canvas, curve, disc, line, pixel, polygon, polyline, rect, ring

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


# -- enemies -------------------------------------------------------------------

def make_beetle():
    """Moss Beetle (crawler), 32x22: a domed stone shell with moss on top.

    Animation: "walk" (2 frames, legs alternating)."""
    frames = []
    for leg_shift in (0, 2):
        s = canvas(32, 22)
        for i, x in enumerate((8, 15, 22)):          # three legs, alternating
            dx = leg_shift if i % 2 else -leg_shift
            line(s, (x, 15), (x - 3 + dx, 21), OUTLINE, 2)
        disc(s, 16, 16, 14, OUTLINE)                 # shell: a disc cut at the base
        disc(s, 16, 16, 12, STONE_DARK)
        disc(s, 15, 15, 10, STONE)
        disc(s, 14, 12, 8, MOSS)
        disc(s, 13, 10, 4, MOSS_DARK)
        rect(s, (0, 0, 0, 0), 0, 18, 32, 4)          # flat underside (legs show below)
        for i, x in enumerate((8, 15, 22)):
            dx = leg_shift if i % 2 else -leg_shift
            line(s, (x, 17), (x - 3 + dx, 21), OUTLINE, 2)
        disc(s, 27, 14, 4, OUTLINE)                  # head
        disc(s, 27, 14, 3, STONE_DARK)
        pixel(s, 28, 13, GOLD, 2)                    # one gold eye
        frames.append(s)
    return from_frames("moss_beetle", {"walk": (frames, 0.125, True)})


def make_moth():
    """Fog Moth (flyer), 36x28: two pairs of grey wings around a small body.

    Animations: "fly" (2 frames of wing flap), "dive" (the same, twice as
    fast)."""
    frames = []
    for lift in (0, 6):
        s = canvas(36, 28)
        polygon(s, [(18, 12), (2, 2 + lift), (6, 16 - lift // 2), (18, 16)], OUTLINE)
        polygon(s, [(18, 12), (4, 4 + lift), (8, 15 - lift // 2), (18, 15)], MOTH)
        polygon(s, [(18, 14), (5, 25 - lift // 2), (16, 22)], MOTH_DARK)
        polygon(s, [(18, 12), (34, 2 + lift), (30, 16 - lift // 2), (18, 16)], OUTLINE)
        polygon(s, [(18, 12), (32, 4 + lift), (28, 15 - lift // 2), (18, 15)], MOTH)
        polygon(s, [(18, 14), (31, 25 - lift // 2), (20, 22)], MOTH_DARK)
        disc(s, 18, 14, 4, OUTLINE)
        disc(s, 18, 14, 3, (70, 72, 80))
        pixel(s, 20, 13, (210, 230, 240))           # pale eye
        line(s, (19, 10), (23, 4), OUTLINE)          # antennae
        line(s, (17, 10), (14, 4), OUTLINE)
        frames.append(s)
    return from_frames("fog_moth", {"fly": (frames, 1 / 9, True),
                                    "dive": (frames, 1 / 18, True)})


def make_toad():
    """Lagoon Toad (spitter), 38x28: a squat body.

    Animations: "sit" and "puff" (the telegraph just before spitting)."""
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
            pixel(s, cx + 1, 7 - puff, OUTLINE)
        line(s, (22, 16 - puff), (36, 16 - puff), OUTLINE)            # mouth
        frames[name] = ([s], 1.0, True)
    return from_frames("lagoon_toad", frames)


def make_condor():
    """The Stone Condor, 96x72: perched (wings folded) and flying (spread).

    Animations: "perch", "fly" (phase 1, dim cracks), "perch_p2", "fly_p2"
    (phase 2, bright cracks), "perch_free", "fly_free" (freed, gold). The
    anchor is 10 px above the frame's bottom: where the talons grip."""
    sprites = {}
    for variant, crack in (("", GOLD_DARK), ("_p2", (255, 214, 110)), ("_free", GOLD)):
        body = STONE if variant != "_free" else (226, 190, 120)
        dark = STONE_DARK if variant != "_free" else GOLD_DARK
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
            disc(s, 68, 22, 6, (180, 180, 176) if variant != "_free" else (250, 236, 200))
            polygon(s, [(70, 10), (82, 12), (88, 18), (80, 20), (72, 20)], OUTLINE)
            polygon(s, [(71, 12), (81, 13), (85, 17), (79, 18), (72, 18)], dark)
            pixel(s, 78, 14, crack, 2)
            # Glowing cracks: Bresenham polylines across the stone.
            for path in ([(36, 30), (42, 38), (40, 46), (48, 52)],
                         [(54, 24), (58, 32), (64, 34)],
                         [(30, 44), (36, 48)]):
                polyline(s, path, crack, 2 if variant == "_p2" else 1)
            sprites[pose + variant] = ([s], 1.0, True)
    return from_frames("stone_condor", sprites, anchor=(48, 62))


def make_shadow(width):
    """Flat dark ellipse on the floor under a flying boss."""
    s = canvas(64, 64)
    disc(s, 32, 32, 30, (0, 0, 0, 120))
    size = (width * WORLD_SCALE, width * WORLD_SCALE // 5)
    return pygame.transform.smoothscale(s, size).convert_alpha()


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
    curve(feather, (1, 5), (8, 3), (16, 7), (25, 5), GOLD_DARK)
    feather = feather.convert_alpha()
    rotations = [pygame.transform.rotate(feather, -k * 360 / 16).convert_alpha()
                 for k in range(16)]

    wave = canvas(30, 20)
    polygon(wave, [(0, 20), (6, 8), (12, 2), (18, 2), (24, 8), (30, 20)], OUTLINE)
    polygon(wave, [(3, 20), (8, 9), (13, 4), (17, 4), (22, 9), (27, 20)], (170, 160, 130))
    line(wave, (9, 12), (21, 12), GOLD)
    return {"spit": spit.convert_alpha(), "feather": rotations,
            "shockwave": wave.convert_alpha()}


def feather_index(vx, vy):
    """Which of the 16 feather rotations points along (vx, vy)."""
    angle = atan2(vy, vx)                       # screen angle, y down
    return round(angle / (2 * pi) * 16) % 16


# -- pickups and props ---------------------------------------------------------

ITEMS_DIR = GAME_ROOT / "assets" / "items"


def painted_item(name):
    """assets/items/<name>.png, converted; None if it's missing or unreadable
    (a notice; the caller draws its own)."""
    path = ITEMS_DIR / f"{name}.png"
    if not path.is_file():
        return None
    try:
        return pygame.image.load(str(path)).convert_alpha()
    except pygame.error as error:
        print(f"[items] assets/items/{name}.png: {error}. Drawing it in code.", flush=True)
        return None


def make_items():
    """Gold, the Golden Heart and the Condor Feather pickups."""
    gold = canvas(18, 12)
    for cx, cy, r in ((5, 8, 3), (12, 8, 4), (9, 5, 3)):
        disc(gold, cx, cy, r, GOLD_DARK)
        disc(gold, cx - 1, cy - 1, r - 1, GOLD)
    pixel(gold, 8, 3, WHITE)

    nugget = canvas(7, 7)
    disc(nugget, 3, 3, 3, GOLD_DARK)
    disc(nugget, 3, 3, 2, GOLD)
    pixel(nugget, 2, 2, WHITE)

    heart = canvas(28, 26)
    for color, shrink in ((GOLD_DARK, 0), (GOLD, 2)):
        disc(heart, 8, 9, 7 - shrink, color)
        disc(heart, 19, 9, 7 - shrink, color)
        polygon(heart, [(2 + shrink, 11), (25 - shrink, 11), (14, 25 - shrink)], color)
    disc(heart, 8, 7, 2, (255, 240, 200))

    feather = canvas(18, 40)
    polygon(feather, [(9, 0), (16, 10), (14, 30), (9, 38), (4, 30), (2, 10)], GOLD_DARK)
    polygon(feather, [(9, 3), (14, 11), (12, 29), (9, 34), (6, 29), (4, 11)], GOLD)
    curve(feather, (9, 2), (8, 14), (10, 26), (9, 39), (120, 80, 30))
    return {"gold": painted_item("gold_pile") or gold.convert_alpha(),
            "nugget": painted_item("coin") or nugget.convert_alpha(),
            "golden_heart": painted_item("golden_heart") or heart.convert_alpha(),
            "double_jump": painted_item("condor_feather") or feather.convert_alpha()}


def make_altar():
    """Stone altar with a bowl: 'dark' (unlit) and 'lit' (gold flame)."""
    dark, lit = painted_item("altar_dark"), painted_item("altar_lit")
    if dark is not None and lit is not None:
        return {"dark": dark, "lit": lit}
    sprites = {}
    for state in ("dark", "lit"):
        s = canvas(44, 52)
        polygon(s, [(8, 52), (12, 26), (32, 26), (36, 52)], OUTLINE)
        polygon(s, [(10, 51), (13, 28), (31, 28), (34, 51)], STONE)
        polygon(s, [(2, 26), (6, 18), (38, 18), (42, 26)], OUTLINE)       # the bowl
        polygon(s, [(4, 25), (7, 20), (37, 20), (40, 25)], STONE_DARK)
        for y in (34, 42):                                                # carved bands
            line(s, (13, y), (31, y), STONE_DARK)
        ring(s, 22, 38, 3, GOLD_DARK if state == "lit" else STONE_DARK)  # spiral eye
        if state == "lit":
            polygon(s, [(14, 19), (18, 8), (22, 0), (26, 8), (30, 19)], GOLD_DARK)
            polygon(s, [(17, 19), (20, 10), (22, 4), (24, 10), (27, 19)], GOLD)
            disc(s, 22, 15, 3, (255, 240, 190))
        sprites[state] = s.convert_alpha()
    return sprites


def cover(image, width, height):
    """The image scaled to cover a width x height (world px) rect, keeping
    its aspect, centre-cropped: never stretched."""
    w, h = width * WORLD_SCALE, height * WORLD_SCALE
    k = max(w / image.get_width(), h / image.get_height())
    image = pygame.transform.smoothscale(image, (round(image.get_width() * k),
                                                 round(image.get_height() * k)))
    box = pygame.Rect(0, 0, w, h)
    box.center = image.get_rect().center
    return image.subsurface(box).copy().convert_alpha()


def make_wall(width, height, hits, rock_texture, sealed=False):
    """Breakable wall: one Surface per damage stage, cracks growing per hit.
    width, height in world pixels; rock_texture at screen resolution.
    sealed: the Fog Seal, one stage: its painting if there is one."""
    if sealed:
        seal = painted_item("fog_seal")
        if seal is not None:
            return [cover(seal, width, height)]
    painted = [painted_item(f"wall_crack_{i}") for i in range(3)]
    if all(p is not None for p in painted):              # the painted damage stages
        return [cover(painted[round(i * 2 / max(1, hits - 1))], width, height)
                for i in range(hits)]
    base = canvas(width, height)
    bw, bh = base.get_size()
    stone = painted_item("wall_stone")
    if stone is not None:                                    # painted stonework
        for ty in range(0, bh, stone.get_height()):
            for tx in range(0, bw, stone.get_width()):
                base.blit(stone, (tx, ty))
    else:
        base.fill((*STONE_DARK, 255))
        for ty in range(0, bh, rock_texture.get_height()):
            for tx in range(0, bw, rock_texture.get_width()):
                base.blit(rock_texture, (tx, ty), special_flags=pygame.BLEND_RGB_MULT)
        for y in range(0, height, 20):                               # stacked blocks
            line(base, (0, y), (width - 1, y), OUTLINE, 0.67)
            x = 0 if (y // 20) % 2 else width // 2
            line(base, (x, y), (x, min(y + 19, height - 1)), OUTLINE, 0.67)
    for p0, p1 in (((0, 0), (width - 1, 0)), ((0, 0), (0, height - 1)),
                   ((width - 1, 0), (width - 1, height - 1)),
                   ((0, height - 1), (width - 1, height - 1))):
        line(base, p0, p1, OUTLINE)
    cracks = [[(width // 2, height // 3), (width // 3, height // 2), (width // 2, height * 2 // 3)],
              [(width // 2, height // 3), (width * 3 // 4, height // 4), (width - 4, height // 6)],
              [(width // 3, height // 2), (6, height * 3 // 5), (width // 2, height - 6)]]
    stages = []
    for stage in range(hits):
        s = base.copy()
        for path in cracks[:stage]:
            polyline(s, path, (20, 20, 24), 1.4)
            polyline(s, [(x + 1, y) for x, y in path], GOLD_DARK, 0.67)
        stages.append(s.convert_alpha())
    return stages


def make_gate(width, height):
    """The Sunken Temple Gate: a carved stone door with gold inlay."""
    painted = painted_item("gate")
    if painted is not None:
        return pygame.transform.smoothscale(painted, (width * WORLD_SCALE,
                                                      height * WORLD_SCALE)).convert_alpha()
    s = canvas(width, height)
    polygon(s, [(0, height), (0, 24), (width // 2, 0), (width, 24), (width, height)], OUTLINE)
    polygon(s, [(4, height), (4, 26), (width // 2, 5), (width - 4, 26), (width - 4, height)],
            STONE_DARK)
    line(s, (width // 2, 30), (width // 2, height - 1), OUTLINE, 2)         # the seam
    cx, cy = width // 2, height // 2 - 10
    for r in (6, 12, 18):                                                     # spiral rings
        ring(s, cx, cy, r, GOLD_DARK)
    for k in range(8):                                                        # sun rays
        a = k * pi / 4
        line(s, (round(cx + cos(a) * 22), round(cy + sin(a) * 22)),
             (round(cx + cos(a) * 30), round(cy + sin(a) * 30)), GOLD)
    for y in range(height - 40, height, 8):
        line(s, (10, y), (width - 11, y), (60, 62, 70))
    return s.convert_alpha()

