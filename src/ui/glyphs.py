"""
Button glyphs and rich text: "{jump}  Jump" becomes a drawn button icon
followed by the word, for the device the player is using.

Glyphs (drawn once per name and height, at full resolution):
- controller face buttons (Xbox layout): a colored disc with its letter,
  A green, B red, X blue, Y yellow. The disc is a midpoint-circle fill
  with a darker rim and a small highlight;
- the left stick pushed one way ("Left stick down"): a dark disc with a
  scanline arrow;
- other controller buttons (LB, RB, View, Menu, the D-pad): a dark pill
  (two discs joined by a scanline rectangle) with the name in it;
- keyboard keys: a keycap, a dark rounded box with a light Bresenham
  frame and the key's name ("Space", "J").

Rich text: a newline in the string forces a line break. A string with {action} tokens (jump, attack, heal, down, up,
map, pause...) is split into words and tokens. Each token becomes the
glyph of the first key or button bound to that action on the device in
use (InputMapper.action_names). Words are rendered with the UI font and
its shadow. The pieces are laid out left to right, wrapped at `wrap`
design units, each line centered, glyphs centered on the text's height.
The result is one Surface, built once per (string, size, color, device,
wrap) and cached.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import re

import pygame

from src.core.config import UI_SCALE as S
from src.raster.circle import disc_spans
from src.raster.lines import bresenham
from src.raster.paint import fill_disc_spans, fill_spans, plot
from src.raster.scanline import polygon_spans
from src.ui.widgets import font, text

TOKEN = re.compile(r"\{(\w+)\}")
FACE = {"A": (88, 176, 64), "B": (210, 60, 52), "X": (48, 120, 214), "Y": (232, 184, 40)}
KEY_FILL, KEY_EDGE, KEY_TEXT = (34, 40, 52), (196, 204, 210), (236, 232, 220)
PILL_FILL = (40, 44, 54)
_glyphs = {}
_rich = {}
CAP_PER_SIZE = None        # capital height in pixels per design font size (measured)


def darker(color, k=0.6):
    """The same color, darker (for rims)."""
    return tuple(round(c * k) for c in color)


def face_button(letter, height):
    """A colored Xbox face button: disc, rim, highlight, white letter."""
    r = height // 2
    s = pygame.Surface((2 * r + 1, 2 * r + 1), pygame.SRCALPHA)
    color = FACE[letter]
    fill_disc_spans(s, disc_spans(r, r, r), darker(color))
    fill_disc_spans(s, disc_spans(r, r, r - max(1, height // 14)), color)
    fill_disc_spans(s, disc_spans(r - r // 3, r - r // 3, max(1, r // 5)),
                    tuple(min(255, c + 70) for c in color))
    label = letter_surface(letter, round(height * 0.5), (255, 255, 255))
    s.blit(label, (r - label.get_width() // 2, r - label.get_height() // 2))
    return s.convert_alpha()


def letter_surface(string, cap_pixels, color):
    """A short label whose capital letters are about `cap_pixels` tall.
    The UI font's capital height per design size unit is measured once."""
    global CAP_PER_SIZE
    if CAP_PER_SIZE is None:
        probe = font(40).render("H", True, (255, 255, 255)).get_bounding_rect().height
        CAP_PER_SIZE = probe / 40
    f = font(max(4, round(cap_pixels / CAP_PER_SIZE)))
    return f.render(string, True, color)


def stick(direction, height):
    """The left stick pushed one way: a dark disc with a ring and an arrow
    (scanline triangle) pointing in that direction."""
    r = height // 2
    s = pygame.Surface((2 * r + 1, 2 * r + 1), pygame.SRCALPHA)
    fill_disc_spans(s, disc_spans(r, r, r), PILL_FILL)
    fill_disc_spans(s, disc_spans(r, r, r - max(2, height // 8)), (62, 68, 80))
    a = r * 0.55
    tips = {"up": [(r, r - a), (r + a, r + a * 0.4), (r - a, r + a * 0.4)],
            "down": [(r, r + a), (r + a, r - a * 0.4), (r - a, r - a * 0.4)],
            "left": [(r - a, r), (r + a * 0.4, r - a), (r + a * 0.4, r + a)],
            "right": [(r + a, r), (r - a * 0.4, r - a), (r - a * 0.4, r + a)]}
    fill_spans(s, polygon_spans([(round(x), round(y)) for x, y in tips[direction]]), KEY_TEXT)
    return s.convert_alpha()


def pill(name, height):
    """A dark rounded pill with a button's name (LB, View, D-pad up...)."""
    label = letter_surface(name, round(height * 0.42), KEY_TEXT)
    r = height // 2
    w = max(height, label.get_width() + height)
    s = pygame.Surface((w, height + 1), pygame.SRCALPHA)
    for cx in (r, w - r - 1):
        fill_disc_spans(s, disc_spans(cx, r, r), PILL_FILL)
    fill_spans(s, polygon_spans([(r, 0), (w - r - 1, 0), (w - r - 1, height), (r, height)]),
               PILL_FILL)
    s.blit(label, ((w - label.get_width()) // 2, (height + 1 - label.get_height()) // 2))
    return s.convert_alpha()


def keycap(name, height):
    """A keyboard key: dark box, light frame, its name."""
    label = letter_surface(name, round(height * 0.42), KEY_TEXT)
    pad = height // 4
    w = max(height, label.get_width() + 2 * pad)
    s = pygame.Surface((w, height), pygame.SRCALPHA)
    c = max(2, height // 6)                                    # cut corners: a rounded look
    shape = [(c, 0), (w - 1 - c, 0), (w - 1, c), (w - 1, height - 1 - c),
             (w - 1 - c, height - 1), (c, height - 1), (0, height - 1 - c), (0, c)]
    fill_spans(s, polygon_spans(shape), KEY_FILL)
    for a, b in zip(shape, shape[1:] + shape[:1]):
        plot(s, bresenham(*a, *b), KEY_EDGE, max(1, height // 22))
    fill_spans(s, polygon_spans([(c, height - 1 - c // 2), (w - 1 - c, height - 1 - c // 2),
                                 (w - 1 - c, height - 1), (c, height - 1)]), darker(KEY_EDGE))
    s.blit(label, ((w - label.get_width()) // 2, (height - label.get_height()) // 2 - 1))
    return s.convert_alpha()


def glyph(device, name, height):
    """The glyph for a key or button name, cached."""
    key = (device, name, height)
    if key not in _glyphs:
        if device == "controller" and name in FACE:
            _glyphs[key] = face_button(name, height)
        elif device == "controller" and name.startswith("Left stick "):
            _glyphs[key] = stick(name.split()[-1], height)
        elif device == "controller":
            _glyphs[key] = pill(name, height)
        else:
            _glyphs[key] = keycap(name, height)
    return _glyphs[key]


def binding(inp, action):
    """(device, first key or button name) for an action on the device in use."""
    if inp is None:
        return "keyboard", action.capitalize()
    device = "controller" if inp.last_device == "controller" else "keyboard"
    keys, buttons = inp.action_names(action)
    return device, (buttons if device == "controller" else keys).split(" / ")[0]


def rich_text(string, size, color, inp, wrap=None, shadow=True, family="ui"):
    """The string with its {action} tokens drawn as glyphs (see the module
    docstring), wrapped at `wrap` design units if given. Cached."""
    device = "controller" if inp is not None and inp.last_device == "controller" else "keyboard"
    names = {a: binding(inp, a) for a in TOKEN.findall(string)}
    cache_key = (string, size, color, device, wrap, shadow, family,
                 tuple(sorted(names.items())))
    if cache_key in _rich:
        return _rich[cache_key]
    f = font(size, family)
    line_h = f.get_height()
    glyph_h = round(line_h * 0.78)
    space = f.size(" ")[0]

    # A word is a list of pieces: text, or a glyph for a token ("{down}," = glyph + ",").
    # A newline in the string forces a line break (a None marker).
    words = []
    for part in string.replace("\n", " \n ").split(" "):
        if part == "\n":
            words.append(None)
            continue
        if not part:
            continue
        pieces = []
        for n, chunk in enumerate(TOKEN.split(part)):
            if not chunk:
                continue
            if n % 2 == 1 and chunk in names:          # odd chunks are token names
                pieces.append((glyph(*names[chunk], glyph_h), True))
            else:
                pieces.append((text(chunk, size, color, shadow, family), False))
        words.append((pieces, sum(p.get_width() for p, _ in pieces)))

    # Greedy wrap, word by word.
    limit = wrap * S if wrap else None
    lines, row, width = [], [], 0
    for word in words:
        if word is None:                               # forced line break
            lines.append((row, width))
            row, width = [], 0
            continue
        add = word[1] + (space if row else 0)
        if limit and row and width + add > limit:
            lines.append((row, width))
            row, width, add = [], 0, word[1]
        row.append(word)
        width += add
    lines.append((row, width))

    total_w = max(1, max(w for _, w in lines))
    step = line_h - S
    out = pygame.Surface((total_w + 3, step * (len(lines) - 1) + line_h + 3), pygame.SRCALPHA)
    for n, (row, w) in enumerate(lines):
        x, y0 = (total_w - w) // 2, n * step
        for i, (pieces, _) in enumerate(row):
            if i:
                x += space
            for surf, is_glyph in pieces:
                y = y0 + (line_h - surf.get_height()) // 2 if is_glyph else y0
                out.blit(surf, (x, y))
                x += surf.get_width()
    if len(_rich) > 200:
        _rich.clear()
    _rich[cache_key] = out.convert_alpha()
    return _rich[cache_key]
