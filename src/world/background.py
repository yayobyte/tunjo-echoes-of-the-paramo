"""
Parallax background: sky gradient plus painted layers, or 3–4 code-drawn
silhouette layers.

Painted: a biome with assets/backgrounds/<biome>/layers.json is drawn from
its stack of painted layers (src/world/painted.py), back ones here and a
front one after the characters (draw_front). The code-drawn ridges below
are the fallback for a biome without paintings.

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
- mountains: páramo peaks, with a stepped temple on the far ridge in the
  temple biome;
- cave: jagged rock hanging from the top and rising from the bottom;
- cliffs: sharper, higher-frequency peaks.

Scenery (src/world/scenery.py) is drawn into the layers once, here:
- wax palms on the second-farthest layer (biome.palms);
- thin streams down the peaks of the second-nearest layer (biome.streams);
- frailejones with Bézier rosettes on the nearest ridge, and small
  clusters on the next one in the páramo;
- colonial ruins from the room's Tiled `ruin` points. A point at room x is
  drawn where it is seen when the camera is centered on x:
      layer_x = VIEW_W / 2 + (x - VIEW_W / 2) * f
  on the layer its `depth` names (far, mid or near).

Resolution: every layer is a Surface at screen resolution (its size in
world pixels times WORLD_SCALE); ridges, scenery and ruins are laid out in
world pixels and rasterized at that scale (src/raster/hires.py).

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import random

import pygame

from src.core.config import VIEW_H, VIEW_W, WORLD_SCALE
from src.raster.hires import polygon, size
from src.raster.noise import fractal_1d
from src.world import scenery
from src.world.painted import load_painted

K = WORLD_SCALE

FACTORS = (0.10, 0.22, 0.38, 0.55)        # far -> near horizontal parallax
VERTICAL_RATIO = 0.5                      # vertical parallax is gentler
RIDGE_STEP = 3                            # world px between ridge samples
RUIN_SCALE = {"far": 0.7, "mid": 1.0, "near": 1.3}


def build_sky(top, bottom):
    """Screen-size vertical gradient, one fill per row."""
    w, h = VIEW_W * K, VIEW_H * K
    sky = pygame.Surface((w, h))
    for y in range(h):
        t = y / (h - 1)
        sky.fill(tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)), (0, y, w, 1))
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

    def __init__(self, biome, room_w, room_h, seed, ruins=()):
        """Build every layer surface for this biome and room size.
        ruins: (room x, kind, depth) from the room's Tiled `ruin` points."""
        self.sky = build_sky(biome.sky_top, biome.sky_bottom)
        self.layers = []                         # (surface, fx, fy)
        self.bounds = None                       # opaque box of each layer (see draw)
        self.painted = load_painted(biome.name, room_h)
        if self.painted is not None:
            return                               # painted layers replace the ridges
        rng = random.Random(seed)
        count = len(biome.layers)
        factors = FACTORS[-count:]
        depth_index = {"far": min(1, count - 1), "mid": max(0, count - 2), "near": count - 1}
        for i, (color, fx) in enumerate(zip(biome.layers, factors)):
            fy = fx * VERTICAL_RATIO
            width = int(VIEW_W + max(0, room_w - VIEW_W) * fx) + 2
            height = int(VIEW_H + max(0, room_h - VIEW_H) * fy) + 2
            layer = pygame.Surface((width * K, height * K), pygame.SRCALPHA)
            depth = i / max(1, count - 1)        # 0 far .. 1 near
            layer_seed = seed * 31 + i
            if biome.layer_style == "cave":
                self._cave_layer(layer, color, depth, layer_seed)
            else:
                points = self._mountain_layer(layer, color, depth, layer_seed, biome, rng,
                                              sharp=biome.layer_style == "cliffs",
                                              nearest=i == count - 1, farthest=i == 0)
                self._scenery(layer, points, color, i, count, biome, rng)
                for x, kind, where in ruins:
                    if depth_index.get(where, depth_index["mid"]) == i:
                        lx = VIEW_W / 2 + (x - VIEW_W / 2) * fx
                        scenery.ruin(layer, lx, scenery.ground_at(points, lx) + 3, kind, color,
                                     random.Random(seed + round(x)), RUIN_SCALE.get(where, 1.0))
            self.layers.append((layer.convert_alpha(), fx, fy))

    @staticmethod
    def _scenery(layer, points, color, i, count, biome, rng):
        """Palms, streams and frailejones on one mountain layer."""
        if biome.palms > 0 and i == min(1, count - 1):
            scenery.palm_grove(layer, points, color, rng, biome.palms, (22, 46))
        if biome.streams and i == count - 2:
            scenery.streams(layer, points, color, rng,
                            max(1, round(biome.streams * size(layer)[0] / 900)))
        if biome.frailejones >= 0.3 and i == count - 2:
            scenery.frailejon_row(layer, points, color, rng, (5, 9), (70, 180), (3, 6))
        if biome.frailejones > 0 and i == count - 1:
            scenery.frailejon_row(layer, points, color, rng, (10, 20), (24, 90), (1, 2))

    def _mountain_layer(self, layer, color, depth, seed, biome, rng, sharp, nearest, farthest):
        """Peaks closed down to the layer bottom, scanline-filled."""
        width, height = size(layer)
        base_y = height - VIEW_H * (0.18 + 0.22 * (1 - depth))
        amplitude = VIEW_H * (0.30 - 0.12 * depth)
        frequency = 0.004 + 0.004 * depth
        points = ridge(width, base_y, amplitude, frequency, seed, sharp)
        polygon(layer, [(0, height)] + points + [(width, height)], color)
        if farthest and biome.name == "temple":
            self._temple_silhouette(layer, points, color)
        return points

    def _cave_layer(self, layer, color, depth, seed):
        """Rock hanging from the top and rising from the bottom."""
        width, height = size(layer)
        reach = VIEW_H * (0.12 + 0.18 * depth)
        frequency = 0.006 + 0.006 * depth
        top = ridge(width, 0, -reach, frequency, seed, sharp=True)
        polygon(layer, [(0, 0)] + top + [(width, 0)], color)
        bottom = ridge(width, height, reach, frequency, seed + 99, sharp=True)
        polygon(layer, [(0, height)] + bottom + [(width, height)], color)

    def _temple_silhouette(self, layer, points, color):
        """A stepped temple on the far ridge, near the room's right side."""
        x, y = points[int(len(points) * 0.7)]
        steps = [(x - 60, y), (x - 60, y - 14), (x - 44, y - 14), (x - 44, y - 28),
                 (x - 26, y - 28), (x - 26, y - 44), (x + 26, y - 44), (x + 26, y - 28),
                 (x + 44, y - 28), (x + 44, y - 14), (x + 60, y - 14), (x + 60, y)]
        polygon(layer, steps, tuple(max(0, c - 8) for c in color))

    def draw(self, surface, camera_offset):
        """Sky, then each layer translated by camera_offset * factor. Only
        a layer's opaque bounding box is blitted (found once, at the first
        draw: the fog's wash is baked in after building): the empty sky
        above a ridge would cost as much to blend as the ridge."""
        if self.bounds is None:
            self.bounds = [layer.get_bounding_rect() for layer, _, _ in self.layers]
        surface.blit(self.sky, (0, 0))
        if self.painted is not None:
            self.painted.draw_back(surface, camera_offset)
            return
        cx, cy = camera_offset
        for (layer, fx, fy), box in zip(self.layers, self.bounds):
            surface.blit(layer, (box.x - round(cx * fx * K), box.y - round(cy * fy * K)), box)

    def draw_front(self, surface, camera_offset):
        """Painted layers in front of the characters (none for code ridges)."""
        if self.painted is not None:
            self.painted.draw_front(surface, camera_offset)
