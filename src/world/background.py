"""
Parallax background: sky gradient plus 3–4 silhouette layers.

Parallax is a translation scaled by depth. A layer with factor f moves f
times as fast as the camera:
    layer_offset = camera_offset * f       (f < 1: far away, moves slowly)
Each layer is built wide and tall enough for the whole room:
    W = view_w + (room_w - view_w) * f_x
so it never runs out at the edges.

Silhouettes: a ridge line from 1D fractal value noise, closed down to the
layer's bottom and filled with the scanline algorithm. Far layers are
lighter and closer to the sky color (atmospheric perspective); near
layers are darker. Style variants:
- mountains: páramo peaks, with tiny frailejón silhouettes (trunk + a
  midpoint-circle rosette) on the nearest ridge, and a stepped temple on
  the far ridge in the temple biome;
- cave: jagged rock hanging from the top and rising from the bottom;
- cliffs: sharper, higher-frequency peaks.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import random

import pygame

from src.core.config import INTERNAL_H, INTERNAL_W
from src.raster.circle import disc_spans
from src.raster.noise import fractal_1d
from src.raster.paint import fill_disc_spans, fill_spans
from src.raster.scanline import polygon_spans

FACTORS = (0.10, 0.22, 0.38, 0.55)        # far -> near horizontal parallax
VERTICAL_RATIO = 0.5                      # vertical parallax is gentler
RIDGE_STEP = 6                            # px between ridge samples


def build_sky(top, bottom):
    """Screen-size vertical gradient, one fill per row."""
    sky = pygame.Surface((INTERNAL_W, INTERNAL_H))
    for y in range(INTERNAL_H):
        t = y / (INTERNAL_H - 1)
        sky.fill(tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)),
                 (0, y, INTERNAL_W, 1))
    return sky.convert()


def ridge(width, base_y, amplitude, frequency, seed, sharp=False):
    """Ridge points [(x, y)] from fractal noise; sharp folds the noise into peaks."""
    points = []
    for x in range(0, width + RIDGE_STEP, RIDGE_STEP):
        n = fractal_1d(x * frequency, octaves=4, seed=seed)
        if sharp:
            n = 1 - abs(n * 2 - 1)               # fold: rounded hills -> sharp peaks
        points.append((x, base_y - amplitude * n))
    return points


class ParallaxBackground:
    """Sky + layers for one room, built once at room load."""

    def __init__(self, biome, room_w, room_h, seed):
        """Build every layer surface for this biome and room size."""
        self.sky = build_sky(biome.sky_top, biome.sky_bottom)
        self.layers = []                         # (surface, fx, fy)
        rng = random.Random(seed)
        count = len(biome.layers)
        factors = FACTORS[-count:]
        for i, (color, fx) in enumerate(zip(biome.layers, factors)):
            fy = fx * VERTICAL_RATIO
            width = int(INTERNAL_W + max(0, room_w - INTERNAL_W) * fx) + 2
            height = int(INTERNAL_H + max(0, room_h - INTERNAL_H) * fy) + 2
            layer = pygame.Surface((width, height), pygame.SRCALPHA)
            depth = i / max(1, count - 1)        # 0 far .. 1 near
            layer_seed = seed * 31 + i
            if biome.layer_style == "cave":
                self._cave_layer(layer, color, depth, layer_seed)
            else:
                self._mountain_layer(layer, color, depth, layer_seed, biome, rng,
                                     sharp=biome.layer_style == "cliffs",
                                     nearest=i == count - 1, farthest=i == 0)
            self.layers.append((layer.convert_alpha(), fx, fy))

    def _mountain_layer(self, layer, color, depth, seed, biome, rng, sharp, nearest, farthest):
        """Peaks closed down to the layer bottom, scanline-filled."""
        width, height = layer.get_size()
        base_y = height - INTERNAL_H * (0.18 + 0.22 * (1 - depth))
        amplitude = INTERNAL_H * (0.30 - 0.12 * depth)
        frequency = 0.004 + 0.004 * depth
        points = ridge(width, base_y, amplitude, frequency, seed, sharp)
        polygon = [(0, height)] + points + [(width, height)]
        fill_spans(layer, polygon_spans(polygon), color)
        if nearest and biome.frailejones > 0:
            self._frailejon_silhouettes(layer, points, color, rng)
        if farthest and biome.name == "temple":
            self._temple_silhouette(layer, points, color)

    def _cave_layer(self, layer, color, depth, seed):
        """Rock hanging from the top and rising from the bottom."""
        width, height = layer.get_size()
        reach = INTERNAL_H * (0.12 + 0.18 * depth)
        frequency = 0.006 + 0.006 * depth
        top = ridge(width, 0, -reach, frequency, seed, sharp=True)
        fill_spans(layer, polygon_spans([(0, 0)] + top + [(width, 0)]), color)
        bottom = ridge(width, height, reach, frequency, seed + 99, sharp=True)
        fill_spans(layer, polygon_spans([(0, height)] + bottom + [(width, height)]), color)

    def _frailejon_silhouettes(self, layer, points, color, rng):
        """Tiny frailejones along the nearest ridge: trunk + disc rosette."""
        dark = tuple(max(0, c - 10) for c in color)
        index = rng.randint(2, 8)
        while index < len(points) - 2:
            x, y = points[index]
            trunk_h = rng.randint(8, 16)
            layer.fill(dark, (round(x) - 1, round(y) - trunk_h, 2, trunk_h + 2))
            fill_disc_spans(layer, disc_spans(round(x), round(y) - trunk_h, rng.randint(3, 5)), dark)
            index += rng.randint(3, 14)

    def _temple_silhouette(self, layer, points, color):
        """A stepped temple on the far ridge, near the room's right side."""
        x, y = points[int(len(points) * 0.7)]
        steps = [(x - 60, y), (x - 60, y - 14), (x - 44, y - 14), (x - 44, y - 28),
                 (x - 26, y - 28), (x - 26, y - 44), (x + 26, y - 44), (x + 26, y - 28),
                 (x + 44, y - 28), (x + 44, y - 14), (x + 60, y - 14), (x + 60, y)]
        fill_spans(layer, polygon_spans(steps), tuple(max(0, c - 8) for c in color))

    def draw(self, surface, camera_offset):
        """Sky, then each layer translated by camera_offset * factor."""
        surface.blit(self.sky, (0, 0))
        cx, cy = camera_offset
        for layer, fx, fy in self.layers:
            surface.blit(layer, (-round(cx * fx), -round(cy * fy)))
