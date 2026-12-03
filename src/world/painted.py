"""
Painted parallax: a stack of high-resolution painted layers per biome.

Every biome's folder assets/backgrounds/<biome>/ holds a layers.json and
its paintings (a biome without one, or with a damaged one, shows only its
sky gradient, with a notice). New art needs no code: drop the images in
the folder and list them.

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
  gentler than horizontal);
- lift: where the image's BOTTOM sits, as a fraction of the view height
  above the view's bottom edge, when the camera is at the bottom of the
  room (0: on the edge; 0.3: a third of the screen up; negative: partly
  below the screen). Higher in the room, the layer slides down by
  (room bottom - camera) * vspeed;
- align "top": the image's TOP sits on the screen's top instead (a sky);
  the sky gradient behind it fills anything below;
- front: drawn in front of the characters (after Tunjo and the creatures,
  above the front fog). The fog's colour wash is not baked into it;
- opacity: 0..1, multiplied into the image's alpha once at load (default
  1), e.g. so a foreground never hides a hazard. Not a whole-surface alpha:
  combined with per-pixel alpha that takes SDL's slow blit path.

A "props" layer instead places single objects, sparsely: trees, rocks, a
hut passing very near the lens, in front of the characters:
    {"props": ["fore_a.png", "fore_b.png"], "speed": 1.5, "spacing": 900,
     "chance": 0.6, "lift": -0.03, "front": true}
- the layer's scroll line is cut into slots `spacing` world px wide; slot n
  holds one object with probability `chance`, which image and where in the
  slot drawn from a generator seeded with n and the room, so placement is
  stable as the camera moves, differs between rooms, and costs nothing per
  slot until it's on screen;
- a room can override `spacing` and `chance` with the Tiled map properties
  fore_spacing and fore_chance (a narrow room barely scrolls, so the biome's
  spacing would leave an object always or never on screen there);
- or place them by hand with the map property fore_at, e.g.
  "fore_palm.png@120, fore_banana.png@1780": each object is centred on the
  screen when the camera's centre is at that room x, and passes from there
  at the layer's speed,
      screen x of its centre = view_w / 2 + (x - camera centre x) * speed * K
  so a room where the play fills the middle can have objects only at its
  ends. With fore_at, no slot objects are drawn;
- speed and lift as for the other layers (the object's bottom sits on the
  layer's bottom line); the images come from tools/prep_terrain.py --kind
  fore, already dark, soft and translucent. They stay solid when Tunjo
  passes behind them (a fade was tried and felt wrong), so they are only
  used in rooms where the play doesn't happen near the bottom of the view.

Drawing: a layer is a translation, screen x = -(camera_x * speed * 3)
modulo the image width, tiled across the screen (2-3 blits per layer).
Only the image's opaque bounding box is blitted.

Below a back layer's bottom edge: when Tunjo jumps, the terrain drops out
of the view faster than a slow layer, and the strip between the layer's
bottom and the ground would show the pale sky behind. So each back layer
continues downward with a filler built once at load and drawn only where
it's on screen. Stretching the image's last row straight down turned every
leaf into a vertical streak, so the filler is soft instead:
- its colour per column is the layer's bottom FILLER_BAND rows averaged and
  blurred sideways (smooth-scaled down to 1/FILLER_BLUR of the width, then
  back up): the painting's colours, without its detail;
- it darkens gently with depth (x1.0 to x FILLER_DARK over its height);
- its top FILLER_FADE px overlap the painting with alpha rising 0 -> 255,
  so the detail melts into it instead of stopping on a line.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import json
import random

import pygame

from src.core.config import GAME_ROOT, VIEW_H, VIEW_W, WORLD_SCALE

BACKGROUNDS_DIR = GAME_ROOT / "assets" / "backgrounds"
K = WORLD_SCALE
FILLER_BAND = 48        # screen px of the layer's bottom averaged into the filler
FILLER_BLUR = 64        # sideways blur: the band is scaled down to width / this
FILLER_DARK = 0.7       # the filler's darkest, at its bottom
FILLER_FADE = 48        # screen px the filler overlaps the painting, fading in


def make_filler(image):
    """The soft continuation below a back layer (see the module docstring)."""
    w, h = image.get_size()
    band = image.subsurface((0, h - min(FILLER_BAND, h), w, min(FILLER_BAND, h))).copy()
    band.fill((0, 0, 0, 255), special_flags=pygame.BLEND_RGBA_MAX)       # opaque
    soft = pygame.transform.smoothscale(band, (max(1, w // FILLER_BLUR), 1))
    row = pygame.transform.smoothscale(soft, (w, 1))
    height = VIEW_H * K + FILLER_FADE
    filler = pygame.transform.scale(row, (w, height)).convert_alpha()
    shade = pygame.Surface((1, height), pygame.SRCALPHA)
    for y in range(height):
        depth = max(0, y - FILLER_FADE) / max(1, height - FILLER_FADE)
        g = round(255 * (1 - (1 - FILLER_DARK) * depth))
        a = round(255 * min(1.0, y / FILLER_FADE))
        shade.set_at((0, y), (g, g, g, a))
    filler.blit(pygame.transform.scale(shade, (w, height)), (0, 0),
                special_flags=pygame.BLEND_RGBA_MULT)
    return filler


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
            self.filler = make_filler(image)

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
                surface.blit(self.filler, (x, bottom - FILLER_FADE),
                             (0, 0, width, gap + FILLER_FADE))
            x += width


class PropLayer:
    """Sparse single objects near the lens (see the module docstring)."""

    def __init__(self, images, speed, vspeed, lift, spacing, chance, seed, fixed=None):
        """images: converted Surfaces; spacing in world px; fixed: a list of
        (image, room x) placed by hand (fore_at), used instead of the slots."""
        self.images = images
        self.fixed = fixed
        self.speed, self.vspeed, self.lift = speed, vspeed, lift
        self.slot = spacing * K
        self.chance = chance
        self.seed = seed
        self.cache = {}                          # slot -> (image, x in slot) or None

    def slot_object(self, n):
        """The object of slot n (or None), drawn once and remembered."""
        if n not in self.cache:
            rng = random.Random(n * 7919 + self.seed * 104729)
            item = None
            if rng.random() < self.chance:
                image = rng.choice(self.images)
                item = (image, rng.uniform(0, max(0.0, self.slot - image.get_width())))
            self.cache[n] = item
        return self.cache[n]

    def draw(self, surface, offset, room_h):
        """Blit the objects whose slots (or fixed places) are on screen."""
        cx, cy = offset
        below = max(0.0, room_h - VIEW_H) - cy
        bottom = round((VIEW_H - self.lift * VIEW_H + below * self.vspeed) * K)
        if self.fixed is not None:
            view_w = surface.get_width()
            centre = cx + VIEW_W / 2
            for image, x in self.fixed:
                sx = round(view_w / 2 + (x - centre) * self.speed * K - image.get_width() / 2)
                if -image.get_width() < sx < view_w:
                    surface.blit(image, (sx, bottom - image.get_height()))
            return
        scroll = cx * self.speed * K
        view_w = surface.get_width()
        widest = max(i.get_width() for i in self.images)
        first = int((scroll - widest) // self.slot)
        last = int((scroll + view_w) // self.slot)
        for n in range(first, last + 1):
            item = self.slot_object(n)
            if item is not None:
                image, dx = item
                surface.blit(image, (round(n * self.slot + dx - scroll),
                                     bottom - image.get_height()))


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


def load_painted(biome_name, room_h, seed=0, props_override=None):
    """The biome's PaintedStack, or None if it has no layers.json (or a
    damaged one: a message, never a crash; only the sky gradient shows)."""
    folder = BACKGROUNDS_DIR / biome_name
    path = folder / "layers.json"
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        layers = []
        over = {k: v for k, v in (props_override or {}).items() if v is not None}
        for entry in data["layers"]:
            if "props" in entry:                                 # sparse near objects
                speed = float(entry.get("speed", 1.5))
                images = {name: pygame.image.load(str(folder / name)).convert_alpha()
                          for name in entry["props"]}
                fixed = None
                if over.get("at"):                               # placed by hand
                    fixed = []
                    for part in str(over["at"]).split(","):
                        name, _, x = part.strip().partition("@")
                        fixed.append((images[name], float(x)))
                layers.append(PropLayer(
                    list(images.values()),
                    speed, float(entry.get("vspeed", speed / 2)), float(entry.get("lift", 0.0)),
                    float(over.get("spacing", entry.get("spacing", 900))),
                    float(over.get("chance", entry.get("chance", 0.6))), seed, fixed))
                layers[-1].front = bool(entry.get("front", True))
                continue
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
              f"Showing the sky only.", flush=True)
        return None
