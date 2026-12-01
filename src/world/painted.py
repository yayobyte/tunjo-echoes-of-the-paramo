"""
Painted parallax: a stack of high-resolution painted layers per biome.

A biome whose folder assets/backgrounds/<biome>/ holds a layers.json is
drawn from paintings instead of the code-drawn ridges (background.py keeps
those as the fallback for a biome without one). New art needs no code:
drop the images in the folder and list them.

layers.json (back to front):
    {"layers": [
      {"image": "sky.png",   "speed": 0.02, "align": "top"},
      {"image": "far.png",   "speed": 0.08, "lift": 0.30},
      {"image": "mid.png",   "speed": 0.18, "lift": 0.10},
      {"image": "near.png",  "speed": 0.40, "lift": 0.0},
      {"image": "front.png", "speed": 1.35, "lift": -0.05, "front": true}
    ]}
- image: a PNG made by tools/prep_background.py, 1080 px tall (a screen
  height), tileable horizontally, transparent where the layer is empty;
- speed: the horizontal parallax factor, how far the layer moves for each
  world pixel the camera moves (below 1: behind the play; above 1: in
  front of it, passing faster than the world);
- vspeed: the vertical factor (default speed / 2: vertical parallax is
  gentler, as for the code-drawn ridges);
- lift: where the image's BOTTOM sits, as a fraction of the view height
  above the view's bottom edge, when the camera is at the bottom of the
  room (0: on the edge; 0.3: a third of the screen up; negative: partly
  below the screen). Higher in the room, the layer slides down by
  (room bottom - camera) * vspeed, like the code-drawn ridges;
- align "top": the image's TOP sits on the screen's top instead (a sky);
  the sky gradient behind it fills anything below;
- front: drawn in front of the characters (after Tunjo and the creatures,
  above the front fog). The fog's colour wash is not baked into it;
- opacity: 0..1, multiplied into the image's alpha once at load (default
  1), e.g. so a foreground never hides a hazard. Not a whole-surface alpha:
  combined with per-pixel alpha that takes SDL's slow blit path.

Drawing: a layer is a translation, screen x = -(camera_x * speed * 3)
modulo the image width, tiled across the screen (2-3 blits per layer).
Only the image's opaque bounding box is blitted.

Below a back layer's bottom edge: when Tunjo jumps, the terrain drops out
of the view faster than a slow layer, and the strip between the layer's
bottom and the ground would show the pale sky behind. So each back layer
continues downward with its own bottom row, made opaque and stretched
once at load (the filler), drawn only where it's on screen.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import json

import pygame

from src.core.config import GAME_ROOT, VIEW_H, WORLD_SCALE

BACKGROUNDS_DIR = GAME_ROOT / "assets" / "backgrounds"
K = WORLD_SCALE


class PaintedLayer:
    """One painted image and how it moves."""

    def __init__(self, image, speed, vspeed, lift, top, front):
        """image: a converted Surface; the rest as in layers.json."""
        self.image = image
        self.speed, self.vspeed = speed, vspeed
        self.lift, self.top, self.front = lift, top, front
        self.box = None                          # opaque bounding box, found at the first draw
        self.filler = None
        if not (top or front):
            w, h = image.get_size()
            row = image.subsurface((0, h - 1, w, 1)).copy()
            row.fill((0, 0, 0, 255), special_flags=pygame.BLEND_RGBA_MAX)   # opaque
            self.filler = pygame.transform.scale(row, (w, VIEW_H * K)).convert()

    def draw(self, surface, offset, room_h):
        """Tile the image across the screen at its parallax position."""
        if self.box is None:
            self.box = self.image.get_bounding_rect()
        cx, cy = offset
        width, height = self.image.get_size()
        if self.top:
            y = -round(cy * self.vspeed * K)
        else:
            # Bottom at (view bottom - lift) when the camera is at the room's bottom.
            below = max(0.0, room_h - VIEW_H) - cy             # world px above the room bottom
            bottom = (VIEW_H - self.lift * VIEW_H + below * self.vspeed) * K
            y = round(bottom) - height
        view_w = surface.get_width()
        x = -(round(cx * self.speed * K) % width)
        box = self.box
        bottom = y + height
        gap = surface.get_height() - bottom                    # strip below the layer
        while x < view_w:
            surface.blit(self.image, (x + box.x, y + box.y), box)
            if gap > 0 and self.filler is not None:
                surface.blit(self.filler, (x, bottom), (0, 0, width, gap))
            x += width


class PaintedStack:
    """A biome's painted layers, back and front."""

    def __init__(self, layers, room_h):
        """layers: PaintedLayers, back to front."""
        self.back = [layer for layer in layers if not layer.front]
        self.front = [layer for layer in layers if layer.front]
        self.room_h = room_h

    def draw_back(self, surface, offset):
        """The layers behind the play."""
        for layer in self.back:
            layer.draw(surface, offset, self.room_h)

    def draw_front(self, surface, offset):
        """The layers in front of the characters."""
        for layer in self.front:
            layer.draw(surface, offset, self.room_h)


def load_painted(biome_name, room_h):
    """The biome's PaintedStack, or None if it has no layers.json (or a
    damaged one: a message, never a crash; the code-drawn ridges are used)."""
    folder = BACKGROUNDS_DIR / biome_name
    path = folder / "layers.json"
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        layers = []
        for entry in data["layers"]:
            image = pygame.image.load(str(folder / entry["image"])).convert_alpha()
            opacity = float(entry.get("opacity", 1.0))
            if opacity < 1.0:
                image.fill((255, 255, 255, round(255 * max(0.0, opacity))),
                           special_flags=pygame.BLEND_RGBA_MULT)
            speed = float(entry.get("speed", 0.2))
            layers.append(PaintedLayer(
                image, speed, float(entry.get("vspeed", speed / 2)),
                float(entry.get("lift", 0.0)), entry.get("align") == "top",
                bool(entry.get("front", False))))
        if not layers:
            raise ValueError("no layers")
        return PaintedStack(layers, room_h)
    except (OSError, ValueError, KeyError, TypeError, pygame.error) as error:
        print(f"[background] {path.relative_to(GAME_ROOT)}: {error}. "
              f"Using the code-drawn ridges.", flush=True)
        return None
