"""
In-world hints: a faint glyph and a short line that appear where the
player may need guidance, and fade away when they are no longer needed.

Hints live in the rooms' Tiled data, as rectangles of type "hint":
    text    the line shown, e.g. "A cold wind rises from the dark below".
            {jump}, {attack}, {heal}, {up}... become the key or button for
            that action on the device in use ("[Space]" or "[A]").
    after   optional condition before which the hint is hidden;
    until   optional condition after which it is gone for good;
    anchor_x, anchor_y   optional point (room pixels) for the glyph;
            default: the top center of the rectangle.
Conditions: "boss:stone_condor", "ability:double_jump", "wall:<name>"
(a breakable or sealed wall of this room is broken), "used:<action>"
(the player has pressed jump / attack / heal this session).

While Tunjo is inside the rectangle, the hint's opacity rises toward 1;
outside, it falls back to 0 (FADE per second), so it breathes in and out
instead of popping. The glyph is drawn in the world (pixel art: a
Bresenham diamond outline around a small scanline-filled diamond, gently
pulsing);
the line is drawn on the full-resolution UI layer above it, in a pale,
quiet color, so it reads as part of the world rather than a system
message.

Memory: the glyph is built once per room; each line is rendered once per
device (keyboard or controller) and kept.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import re
from math import sin

import pygame

from src.raster.lines import bresenham
from src.raster.paint import fill_spans, plot
from src.raster.scanline import polygon_spans
from src.core.config import UI_SCALE as S
from src.ui.widgets import blit_center, font, text

FADE = 1.6                       # opacity change per second
WRAP = 300                       # design units: longer hints wrap onto more lines
LINE_SIZE = 18                   # design font size of a hint line
LINE_COLOR = (214, 220, 206)     # pale, cool: the world speaking, not the system
GLYPH_COLOR = (200, 210, 214)
TOKEN = re.compile(r"\{(\w+)\}")


def make_glyph():
    """A small rune: a Bresenham diamond outline around a dot (11x11)."""
    s = pygame.Surface((11, 11), pygame.SRCALPHA)
    for a, b in (((5, 0), (10, 5)), ((10, 5), (5, 10)), ((5, 10), (0, 5)), ((0, 5), (5, 0))):
        plot(s, bresenham(*a, *b), (*GLYPH_COLOR, 210))
    fill_spans(s, polygon_spans([(5, 3), (7, 5), (5, 7), (3, 5)]), (*GLYPH_COLOR, 160))
    return s.convert_alpha()


def with_buttons(string, inp):
    """Replace {action} tokens with the first key or button bound to that
    action on the device in use, in brackets ("[Space]" on a keyboard,
    "[A]" on a pad)."""
    if inp is None:
        return TOKEN.sub(lambda m: f"[{m.group(1)}]", string)
    pad = inp.last_device == "controller"

    def name(match):
        keys, buttons = inp.action_names(match.group(1))
        return f"[{(buttons if pad else keys).split(' / ')[0]}]"
    return TOKEN.sub(name, string)


def wrapped(string):
    """The line rendered (with its shadow), wrapped at WRAP design units and
    centered, as one Surface built once."""
    words, rows, row = string.split(), [], ""
    for word in words:
        trial = f"{row} {word}".strip()
        if row and font(LINE_SIZE).size(trial)[0] > WRAP * S:
            rows.append(row)
            row = word
        else:
            row = trial
    rows.append(row)
    images = [text(r, LINE_SIZE, LINE_COLOR) for r in rows]
    w = max(i.get_width() for i in images)
    step = images[0].get_height() - S
    out = pygame.Surface((w, step * (len(images) - 1) + images[-1].get_height()), pygame.SRCALPHA)
    for n, image in enumerate(images):
        out.blit(image, ((w - image.get_width()) // 2, n * step))
    return out.convert_alpha()


class Hint:
    """One hint area (see the module docstring)."""

    def __init__(self, obj, room_id):
        """Read the Tiled object."""
        self.rect = pygame.Rect(round(obj.x), round(obj.y), round(obj.width), round(obj.height))
        self.text = str(obj.props.get("text", ""))
        self.after = obj.props.get("after")
        self.until = obj.props.get("until")
        self.anchor = (float(obj.props.get("anchor_x", obj.x + obj.width / 2)),
                       float(obj.props.get("anchor_y", obj.y)))
        self.room_id = room_id
        self.alpha = 0.0
        self.lines = {}            # device -> rendered line

    def line(self, inp):
        """The text with its {action} tokens for the device in use, rendered once."""
        device = inp.last_device if inp else "keyboard"
        if device not in self.lines:
            self.lines[device] = wrapped(with_buttons(self.text, inp))
        return self.lines[device]


class HintLayer:
    """Every hint of a room, updated and drawn by the play scene."""

    def __init__(self, room, progress):
        """Collect the room's "hint" objects."""
        self.progress = progress
        self.hints = [Hint(o, room.room_id) for o in room.objects_of("hint")]
        self.glyph = make_glyph() if self.hints else None
        self.time = 0.0

    def met(self, condition, learned, room_id):
        """Is a condition string true now? (None counts as not met.)"""
        if not condition:
            return False
        kind, _, value = str(condition).partition(":")
        p = self.progress
        return {"boss": value in p.bosses,
                "ability": value in p.abilities,
                "wall": f"{room_id}:{value}" in p.broken,
                "used": value in learned}.get(kind, False)

    def update(self, dt, player, learned):
        """Fade each hint toward visible (Tunjo inside, conditions right) or hidden."""
        self.time += dt
        cx, cy = player.body.center
        for h in self.hints:
            wanted = (h.rect.collidepoint(cx, cy) and not player.dead
                      and (h.after is None or self.met(h.after, learned, h.room_id))
                      and not self.met(h.until, learned, h.room_id))
            target = 1.0 if wanted else 0.0
            step = FADE * dt
            h.alpha = min(target, h.alpha + step) if h.alpha < target else max(target, h.alpha - step)

    def draw_world(self, surface, offset):
        """The glyphs, pulsing softly (world layer)."""
        for h in self.hints:
            if h.alpha <= 0:
                continue
            pulse = 0.75 + 0.25 * sin(self.time * 2.4)
            self.glyph.set_alpha(round(255 * h.alpha * pulse))
            x, y = h.anchor
            surface.blit(self.glyph, (round(x - 5 - offset[0]), round(y - 16 - offset[1])))

    def draw_ui(self, ui, offset, world_to_ui, inp, quiet=False):
        """The lines just above the glyphs (UI layer, full resolution).
        quiet: a reward card is on screen; the hints step back for it."""
        for h in self.hints:
            if h.alpha <= 0 or quiet:
                continue
            image = h.line(inp)
            image.set_alpha(round(255 * h.alpha))
            x, y = h.anchor
            rise = 4 * (1 - h.alpha)                    # drifts up a little as it appears
            height = image.get_height() / S
            blit_center(ui, image, (x - offset[0]) * world_to_ui,
                        (y - 20 - offset[1]) * world_to_ui - height + rise)
