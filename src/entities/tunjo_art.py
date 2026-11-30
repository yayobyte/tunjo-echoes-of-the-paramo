"""
Tunjo's code-drawn placeholder: a small golden votive figure with every
animation the game asks for, used until assets/sprites/tunjo/ holds the
packed sheet from the Tripo -> Blender pipeline (src/core/animation.py).

Animations (all facing right, 30x46 frames, anchor at the feet):
    idle (2 frames, breathing)   run (4)       jump    fall
    heal (2, glowing)            hurt          dead
    attack_side                  attack_up     attack_down
Unlisted names fall back (e.g. "double_jump" -> "jump"). A sheet may give
one "attack" for all three directions.

The figure is flat, like the Muisca tunjos it's inspired by: a trapezoid
body, a square head with a three-point crown, stick limbs. Every shape uses
the hand-written raster algorithms:
    scanline polygon fill   body, head, crown, limbs (each limb is a thin
                            quad built around its bone segment)
    midpoint circle         the spiral on the chest
    Bresenham lines         the belt, the mouth, the closed eyes

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from math import hypot

import pygame

from src.core.animation import from_frames
from src.core.config import GOLD, GOLD_DARK
from src.raster.circle import circle_points
from src.raster.lines import bresenham
from src.raster.paint import fill_spans, plot
from src.raster.scanline import polygon_spans

W, H = 30, 46
EDGE = (88, 58, 22)                 # the outline: dark bronze, not black
SHADE = GOLD_DARK                   # limbs behind the body
LIGHT = (255, 228, 150)             # heal glow and highlights
EYE = (40, 28, 16)


def polygon(surface, points, color):
    """Scanline-filled polygon."""
    fill_spans(surface, polygon_spans(points), color)


def limb(surface, p0, p1, width, color):
    """A thick segment: the quad around p0-p1, scanline-filled.

    The quad's corners are p0 and p1 pushed sideways by half the width
    along the unit normal n = (-dy, dx) / |d|."""
    (x0, y0), (x1, y1) = p0, p1
    length = max(1e-6, hypot(x1 - x0, y1 - y0))
    nx, ny = -(y1 - y0) / length * width / 2, (x1 - x0) / length * width / 2
    polygon(surface, [(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
                      (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], color)


def outlined_limb(surface, p0, p1, color):
    """A 3 px limb with a 1 px dark edge."""
    limb(surface, p0, p1, 5, EDGE)
    limb(surface, p0, p1, 3, color)


def figure(feet, hands, dy=0, eyes="open", glow=False):
    """One frame of Tunjo, facing right.

    feet / hands: ((front x, y), (back x, y)); dy shifts the upper body
    down (breathing, the run's bounce); glow brightens the gold (heal)."""
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    gold = LIGHT if glow else GOLD
    (front_foot, back_foot), (front_hand, back_hand) = feet, hands
    hip_y, shoulder_y = 31 + dy, 19 + dy

    # Back limbs first, in the darker gold, so the body covers their roots.
    outlined_limb(s, (13, hip_y), back_foot, SHADE)
    outlined_limb(s, (13, shoulder_y), back_hand, SHADE)

    # Body: a trapezoid, outlined by drawing a slightly bigger one under it.
    polygon(s, [(8, 16 + dy), (21, 16 + dy), (22, 34 + dy), (7, 34 + dy)], EDGE)
    polygon(s, [(9, 17 + dy), (20, 17 + dy), (21, 33 + dy), (8, 33 + dy)], gold)
    plot(s, bresenham(9, 28 + dy, 20, 28 + dy), SHADE)                 # belt
    plot(s, circle_points(15, 22 + dy, 2), SHADE)                       # chest spiral
    s.set_at((15, 22 + dy), SHADE)

    # Head with a three-point crown; the face looks right.
    for x in (8, 12, 16):
        polygon(s, [(x, 6 + dy), (x + 2, 0 + dy), (x + 4, 6 + dy)], EDGE)
        polygon(s, [(x + 1, 6 + dy), (x + 2, 2 + dy), (x + 3, 6 + dy)], gold)
    polygon(s, [(7, 5 + dy), (22, 5 + dy), (23, 16 + dy), (7, 16 + dy)], EDGE)
    polygon(s, [(8, 6 + dy), (21, 6 + dy), (22, 15 + dy), (8, 15 + dy)], gold)
    if eyes == "open":
        s.fill(EYE, (17, 9 + dy, 2, 2))
    else:                                       # squeezed shut: hurt, dead
        plot(s, bresenham(16, 9 + dy, 19, 11 + dy), EYE)
    plot(s, bresenham(16, 13 + dy, 20, 13 + dy), SHADE)                # mouth

    # Front limbs over the body.
    outlined_limb(s, (16, hip_y), front_foot, gold)
    outlined_limb(s, (16, shoulder_y), front_hand, gold)
    return s


def make_tunjo():
    """Tunjo's placeholder AnimationSet (see the module docstring)."""
    idle = [figure(((18, 45), (11, 45)), ((19, 30), (10, 30))),
            figure(((18, 45), (11, 45)), ((19, 31), (10, 31)), dy=1)]
    run = [figure(((24, 44), (5, 44)), ((8, 28), (23, 26))),
           figure(((16, 45), (12, 41)), ((14, 31), (16, 31)), dy=-1),
           figure(((6, 44), (23, 44)), ((23, 26), (8, 28))),
           figure(((13, 41), (16, 45)), ((16, 31), (14, 31)), dy=-1)]
    jump = figure(((20, 41), (10, 43)), ((23, 12), (8, 13)), dy=-1)
    fall = figure(((18, 45), (10, 44)), ((26, 20), (4, 21)))
    heal = [figure(((19, 45), (10, 45)), ((17, 11), (12, 11)), glow=False),
            figure(((19, 45), (10, 45)), ((17, 10), (12, 10)), glow=True)]
    hurt = figure(((20, 44), (9, 44)), ((4, 14), (25, 13)), eyes="shut")
    dead = pygame.transform.rotate(figure(((18, 45), (11, 45)), ((19, 30), (10, 30)),
                                          eyes="shut"), -90)
    attack = figure(((22, 45), (7, 45)), ((29, 19), (9, 27)))
    attack_up = figure(((19, 45), (10, 45)), ((18, 0), (9, 26)))
    attack_down = figure(((19, 42), (11, 43)), ((19, 45), (8, 22)))
    return from_frames("tunjo", {
        "idle": (idle, 0.5, True),
        "run": (run, 0.09, True),
        "jump": ([jump], 1.0, True),
        "fall": ([fall], 1.0, True),
        "heal": (heal, 0.12, True),
        "hurt": ([hurt], 1.0, True),
        "dead": ([dead], 1.0, False),
        "attack_side": ([attack], 1.0, False),
        "attack_up": ([attack_up], 1.0, False),
        "attack_down": ([attack_down], 1.0, False),
    })
