"""
Shared pieces of every menu screen: fonts, text, panels, the menu list,
controller-friendly navigation and the button hints.

Hand-written algorithms in the UI:
- panel frames: two Bresenham rectangles (src/raster/lines);
- corner ornaments: cubic Bezier curls (src/raster/bezier);
- the selection marker: a scanline-filled diamond (src/raster/scanline).
Every panel is built once and cached; text is rendered once per string and
kept, so a menu frame only blits cached Surfaces.

Navigation (Nav): a press moves once; holding a direction repeats after
REPEAT_DELAY every REPEAT_RATE seconds, so long lists and the letter
picker are quick with a stick or a D-pad.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import pygame

from src.core.config import GAME_ROOT, GOLD, GOLD_DARK, INTERNAL_H, INTERNAL_W
from src.raster.bezier import rasterize
from src.raster.lines import bresenham
from src.raster.paint import fill_spans, plot
from src.raster.scanline import polygon_spans

UI_DIR = GAME_ROOT / "assets" / "ui"
TEXT = (236, 232, 220)
TEXT_DIM = (150, 165, 172)
DISABLED = (92, 100, 108)
SHADOW = (8, 10, 16)
PANEL_FILL = (12, 16, 24, 215)

REPEAT_DELAY = 0.35
REPEAT_RATE = 0.09
DIRECTIONS = ("up", "down", "left", "right")

_fonts = {}
_texts = {}


# -- text ----------------------------------------------------------------------

def font(size):
    """pygame's default font at a size, created once per size."""
    if size not in _fonts:
        _fonts[size] = pygame.font.Font(None, size)
    return _fonts[size]


def text(string, size=28, color=TEXT, shadow=True):
    """Rendered text (with a soft shadow), cached by its arguments."""
    key = (string, size, color, shadow)
    if key not in _texts:
        front = font(size).render(string, True, color)
        if shadow:
            back = font(size).render(string, True, SHADOW)
            surface = pygame.Surface((front.get_width() + 2, front.get_height() + 2),
                                     pygame.SRCALPHA)
            surface.blit(back, (2, 2))
            surface.blit(front, (0, 0))
            front = surface
        if len(_texts) > 600:                 # menus never need this many; stay bounded
            _texts.clear()
        _texts[key] = front.convert_alpha()
    return _texts[key]


def blit_center(surface, image, cx, y):
    """Blit an image horizontally centered on cx, top at y."""
    surface.blit(image, (round(cx - image.get_width() / 2), round(y)))


# -- panels and backgrounds ------------------------------------------------------

def make_panel(width, height):
    """Dark translucent panel with a double gold frame and corner curls."""
    panel = pygame.Surface((width, height), pygame.SRCALPHA)
    panel.fill(PANEL_FILL)
    for inset, color in ((3, GOLD_DARK), (7, (*GOLD_DARK, 110))):
        x0, y0, x1, y1 = inset, inset, width - 1 - inset, height - 1 - inset
        for segment in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)):
            plot(panel, bresenham(*segment), color)
    # A Bezier curl in each corner, mirrored by the corner's signs.
    for sx, sy, ox, oy in ((1, 1, 0, 0), (-1, 1, width - 1, 0),
                           (1, -1, 0, height - 1), (-1, -1, width - 1, height - 1)):
        def p(x, y):
            return ox + sx * x, oy + sy * y
        plot(panel, rasterize(p(12, 30), p(12, 12), p(22, 10), p(34, 12)), GOLD, 2)
        plot(panel, rasterize(p(14, 22), p(16, 16), p(20, 15), p(24, 17)), GOLD)
    return panel.convert_alpha()


def panel(assets, width, height):
    """A cached panel of this size."""
    return assets.get(("ui_panel", width, height), lambda: make_panel(width, height), "global")


def _menu_background():
    """The title painting, darkened, or a gradient if it's missing."""
    try:
        image = pygame.image.load(str(UI_DIR / "title_background.png"))
        w, h = image.get_size()
        image = pygame.transform.smoothscale(image, (round(w * INTERNAL_H / h), INTERNAL_H))
        x = (image.get_width() - INTERNAL_W) // 2
        background = image.subsurface((x, 0, INTERNAL_W, INTERNAL_H)).copy()
        background.fill((105, 108, 122), special_flags=pygame.BLEND_RGB_MULT)
        return background.convert()
    except (pygame.error, FileNotFoundError, ValueError):
        background = pygame.Surface((INTERNAL_W, INTERNAL_H))
        for y in range(INTERNAL_H):
            k = y / INTERNAL_H
            background.fill((round(14 + 30 * k), round(20 + 40 * k), round(36 + 40 * k)),
                            (0, y, INTERNAL_W, 1))
        return background.convert()


def _logo(width):
    """The title logo at a given width, or None."""
    try:
        image = pygame.image.load(str(UI_DIR / "title_logo.png"))
        w, h = image.get_size()
        return pygame.transform.smoothscale(image, (width, round(h * width / w))).convert_alpha()
    except (pygame.error, FileNotFoundError):
        return None


def menu_background(assets):
    """Cached darkened painting for the menu screens."""
    return assets.get("ui_menu_background", _menu_background, "global")


def logo(assets, width=360):
    """Cached logo."""
    return assets.get(("ui_logo", width), lambda: _logo(width), "global")


def dim_layer(assets):
    """Cached black layer that darkens a paused game behind a menu."""
    def build():
        layer = pygame.Surface((INTERNAL_W, INTERNAL_H), pygame.SRCALPHA)
        layer.fill((0, 0, 0, 150))
        return layer.convert_alpha()
    return assets.get("ui_dim", build, "global")


def diamond(assets, size=8):
    """Cached selection marker: a gold diamond (scanline fill)."""
    def build():
        marker = pygame.Surface((size * 2 + 1, size * 2 + 1), pygame.SRCALPHA)
        fill_spans(marker, polygon_spans([(size, 0), (2 * size, size), (size, 2 * size),
                                          (0, size)]), GOLD)
        return marker.convert_alpha()
    return assets.get(("ui_diamond", size), build, "global")


# -- input -----------------------------------------------------------------------

class Nav:
    """Directional presses with hold-to-repeat, plus confirm and back."""

    def __init__(self):
        """No direction held yet."""
        self.timers = {}

    def update(self, inp, dt):
        """(set of directions this frame, confirm pressed, back pressed)."""
        moved = set()
        for direction in DIRECTIONS:
            if direction in inp.frame_pressed:
                moved.add(direction)
                self.timers[direction] = REPEAT_DELAY
            elif direction in inp.held and direction in self.timers:
                self.timers[direction] -= dt
                if self.timers[direction] <= 0:
                    moved.add(direction)
                    self.timers[direction] += REPEAT_RATE
            else:
                self.timers.pop(direction, None)
        confirm = bool(inp.frame_pressed & {"confirm", "jump"})
        back = "back" in inp.frame_pressed
        return moved, confirm, back


def hints(inp, pairs):
    """Button hints for the bottom of a screen, for the device in use.

    pairs: [(controller button, keyboard key, what it does)].
    """
    pad = inp.last_device == "controller"
    parts = [f"{button if pad else key}: {action}" for button, key, action in pairs]
    return text("     ".join(parts), 20, TEXT_DIM)


# -- the menu list -------------------------------------------------------------------

class MenuItem:
    """One line of a menu.

    on_confirm(): called on Confirm. value(): optional text shown after the
    label (e.g. a volume). on_adjust(step): optional; Left/Right call it
    with -1 / +1. enabled(): optional; disabled items are skipped.
    """

    def __init__(self, label, on_confirm=None, value=None, on_adjust=None, enabled=None,
                 hint=None):
        """Store the label and callbacks."""
        self.label = label
        self.on_confirm = on_confirm
        self.value = value
        self.on_adjust = on_adjust
        self.enabled = enabled or (lambda: True)
        self.hint = hint


class Menu:
    """A vertical list of MenuItems with a selection."""

    def __init__(self, items, size=30, spacing=40):
        """Select the first enabled item."""
        self.items = items
        self.size, self.spacing = size, spacing
        self.index = 0
        if not items[0].enabled():
            self.move(1)

    def move(self, step):
        """Move the selection, skipping disabled items and wrapping around."""
        for _ in range(len(self.items)):
            self.index = (self.index + step) % len(self.items)
            if self.items[self.index].enabled():
                return

    @property
    def selected(self):
        """The selected item."""
        return self.items[self.index]

    def update(self, moved, confirm):
        """Apply this frame's navigation."""
        if "up" in moved:
            self.move(-1)
        if "down" in moved:
            self.move(1)
        item = self.selected
        if item.on_adjust:
            if "left" in moved:
                item.on_adjust(-1)
            if "right" in moved:
                item.on_adjust(1)
        if confirm and item.on_confirm and item.enabled():
            item.on_confirm()

    def height(self):
        """Pixel height of the list."""
        return len(self.items) * self.spacing

    def draw(self, surface, assets, cx, top):
        """Draw every item centered on cx; the selected one gold, with a marker."""
        marker = diamond(assets)
        for i, item in enumerate(self.items):
            label = item.label + (f"   {item.value()}" if item.value else "")
            if not item.enabled():
                color = DISABLED
            elif i == self.index:
                color = GOLD
            else:
                color = TEXT
            image = text(label, self.size, color)
            y = top + i * self.spacing
            blit_center(surface, image, cx, y)
            if i == self.index:
                mx = cx - image.get_width() / 2 - marker.get_width() - 12
                surface.blit(marker, (round(mx), round(y + image.get_height() / 2
                                                         - marker.get_height() / 2)))
