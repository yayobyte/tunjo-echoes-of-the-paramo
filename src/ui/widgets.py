"""
Shared pieces of every menu screen: fonts, text, panels, the menu list,
controller-friendly navigation and the button hints. The UI font is Fira
Sans Condensed SemiBold (see font()).

Hand-written algorithms in the UI:
- panel frames: two Bresenham rectangles (src/raster/lines);
- corner ornaments: cubic Bezier curls (src/raster/bezier);
- the selection marker: a scanline-filled diamond (src/raster/scanline).
Every panel is built once and cached; text is rendered once per string and
kept, so a menu frame only blits cached Surfaces.

Resolution: the UI is drawn on the full 1920x1080 layer (see core/game.py),
but every screen is laid out in DESIGN UNITS: the same 960x540 coordinates
as the world. UiLayer multiplies positions and rectangles by UI_SCALE, and
everything built here (text, panels, markers) is rendered at UI_SCALE x
its design size. So a screen says "blit at (480, 200)" and the pixels land
at (960, 400), at full resolution. ui_size() gives an image's size in
design units, for centering.

Navigation (Nav): a press moves once; holding a direction repeats after
REPEAT_DELAY every REPEAT_RATE seconds, so long lists and the letter
picker are quick with a stick or a D-pad.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import pygame

from src.core.config import GAME_ROOT, GOLD, GOLD_DARK, UI_H, UI_SCALE, UI_W

FONTS_DIR = GAME_ROOT / "assets" / "fonts"
# Font families: (file, scale). The scale makes capitals as tall as pygame's
# default font at the same design size, so layouts keep their proportions.
FONT_FAMILIES = {
    "ui": ("FiraSansCondensed-SemiBold.ttf", 0.75),          # menus, HUD, cards, splash
    "hint": ("AlegreyaSans-Regular.ttf", 0.78),              # in-world hints: humanist, lighter
}
UI_FONT_LOADED = None       # set by the first font() call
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

S = UI_SCALE

_fonts = {}
_texts = {}


# -- the full-resolution layer ---------------------------------------------------

class UiLayer:
    """The 1920x1080 window, addressed in design units (960x540)."""

    def __init__(self, surface):
        """surface: the display surface (UI_W x UI_H)."""
        self.surface = surface

    def blit(self, image, pos, area=None, special_flags=0):
        """Blit a full-resolution image at a design-unit position."""
        self.surface.blit(image, (round(pos[0] * S), round(pos[1] * S)), area, special_flags)

    def fill(self, color, rect=None, special_flags=0):
        """Fill a design-unit rectangle (or everything)."""
        if rect is not None:
            x, y, w, h = rect
            rect = (round(x * S), round(y * S), round(w * S), round(h * S))
        self.surface.fill(color, rect, special_flags)


def ui_size(image):
    """An image's size in design units."""
    return image.get_width() / S, image.get_height() / S


# -- text ----------------------------------------------------------------------

def font(size, family="ui"):
    """A font at a DESIGN size (rendered UI_SCALE x larger).

    family "ui" is Fira Sans Condensed SemiBold, used everywhere; "hint" is
    Alegreya Sans Regular, a lighter humanist face for the in-world hints
    (both in assets/fonts/, SIL OFL 1.1). Their capitals are taller than
    pygame's default font at the same size, so sizes are scaled (see
    FONT_FAMILIES): every screen keeps the layout it was designed with. If
    a file is missing, pygame's default font is used (and UI_FONT_LOADED
    is False)."""
    global UI_FONT_LOADED
    key = (size, family)
    if key not in _fonts:
        name, scale = FONT_FAMILIES.get(family, FONT_FAMILIES["ui"])
        try:
            _fonts[key] = pygame.font.Font(str(FONTS_DIR / name), max(1, round(size * S * scale)))
            UI_FONT_LOADED = True if UI_FONT_LOADED is None else UI_FONT_LOADED
        except (OSError, pygame.error):
            _fonts[key] = pygame.font.Font(None, size * S)
            UI_FONT_LOADED = False
    return _fonts[key]


def text(string, size=28, color=TEXT, shadow=True, family="ui"):
    """Rendered full-resolution text (with a soft shadow), cached."""
    key = (string, size, color, shadow, family)
    if key not in _texts:
        front = font(size, family).render(string, True, color)
        if shadow:
            back = font(size, family).render(string, True, SHADOW)
            offset = 2 * S // 2 + 1                  # 3 px at 1920x1080
            surface = pygame.Surface((front.get_width() + offset, front.get_height() + offset),
                                     pygame.SRCALPHA)
            surface.blit(back, (offset, offset))
            surface.blit(front, (0, 0))
            front = surface
        if len(_texts) > 600:                 # menus never need this many; stay bounded
            _texts.clear()
        _texts[key] = front.convert_alpha()
    return _texts[key]


def blit_center(ui, image, cx, y):
    """Blit a full-resolution image centered on design x = cx, top at y."""
    ui.blit(image, (cx - image.get_width() / S / 2, y))


# -- panels and backgrounds ------------------------------------------------------

def make_panel(width, height):
    """Dark translucent panel with a double gold frame and corner curls.

    width and height are design units; the Surface is UI_SCALE x larger and
    the curves are rasterized at that resolution, so they stay smooth.
    """
    w, h = width * S, height * S
    panel = pygame.Surface((w, h), pygame.SRCALPHA)
    panel.fill(PANEL_FILL)
    for inset, color in ((3 * S, GOLD_DARK), (7 * S, (*GOLD_DARK, 110))):
        x0, y0, x1, y1 = inset, inset, w - 1 - inset, h - 1 - inset
        for segment in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)):
            plot(panel, bresenham(*segment), color, S)
    # A Bezier curl in each corner, mirrored by the corner's signs.
    for sx, sy, ox, oy in ((1, 1, 0, 0), (-1, 1, w - 1, 0),
                           (1, -1, 0, h - 1), (-1, -1, w - 1, h - 1)):
        def p(x, y):
            return ox + sx * x * S, oy + sy * y * S
        plot(panel, rasterize(p(12, 30), p(12, 12), p(22, 10), p(34, 12)), GOLD, 2 * S)
        plot(panel, rasterize(p(14, 22), p(16, 16), p(20, 15), p(24, 17)), GOLD, S)
    return panel.convert_alpha()


def panel(assets, width, height):
    """A cached panel of this design size."""
    return assets.get(("ui_panel", width, height), lambda: make_panel(width, height), "global")


def _menu_background():
    """The title painting, darkened, or a gradient if it's missing."""
    try:
        image = pygame.image.load(str(UI_DIR / "title_background.png"))
        w, h = image.get_size()
        image = pygame.transform.smoothscale(image, (round(w * UI_H / h), UI_H))
        x = (image.get_width() - UI_W) // 2
        background = image.subsurface((x, 0, UI_W, UI_H)).copy()
        background.fill((105, 108, 122), special_flags=pygame.BLEND_RGB_MULT)
        return background.convert()
    except (pygame.error, FileNotFoundError, ValueError):
        background = pygame.Surface((UI_W, UI_H))
        for y in range(UI_H):
            k = y / UI_H
            background.fill((round(14 + 30 * k), round(20 + 40 * k), round(36 + 40 * k)),
                            (0, y, UI_W, 1))
        return background.convert()


def _logo(width):
    """The title logo at a given DESIGN width (full resolution), or None."""
    try:
        image = pygame.image.load(str(UI_DIR / "title_logo.png"))
        w, h = image.get_size()
        width *= S
        return pygame.transform.smoothscale(image, (width, round(h * width / w))).convert_alpha()
    except (pygame.error, FileNotFoundError):
        return None


def menu_background(assets):
    """Cached darkened painting for the menu screens (blit at (0, 0))."""
    return assets.get("ui_menu_background", _menu_background, "global")


def logo(assets, width=360):
    """Cached logo."""
    return assets.get(("ui_logo", width), lambda: _logo(width), "global")


def dim_layer(assets):
    """Cached black layer that darkens a paused game behind a menu."""
    def build():
        layer = pygame.Surface((UI_W, UI_H), pygame.SRCALPHA)
        layer.fill((0, 0, 0, 150))
        return layer.convert_alpha()
    return assets.get("ui_dim", build, "global")


def diamond(assets, size=8):
    """Cached selection marker: a gold diamond (scanline fill), design size."""
    def build():
        r = size * S
        marker = pygame.Surface((r * 2 + 1, r * 2 + 1), pygame.SRCALPHA)
        fill_spans(marker, polygon_spans([(r, 0), (2 * r, r), (r, 2 * r), (0, r)]), GOLD)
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

    def draw(self, ui, assets, cx, top):
        """Draw every item centered on cx; the selected one gold, with a marker."""
        marker = diamond(assets)
        marker_w, marker_h = ui_size(marker)
        for i, item in enumerate(self.items):
            label = item.label + (f"   {item.value()}" if item.value else "")
            if not item.enabled():
                color = DISABLED
            elif i == self.index:
                color = GOLD
            else:
                color = TEXT
            image = text(label, self.size, color)
            width, height = ui_size(image)
            y = top + i * self.spacing
            blit_center(ui, image, cx, y)
            if i == self.index:
                ui.blit(marker, (cx - width / 2 - marker_w - 12, y + height / 2 - marker_h / 2))
