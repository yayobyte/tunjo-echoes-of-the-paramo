"""
In-world hints: a faint glyph and a short line that appear where the
player may need guidance, and fade away when they are no longer needed.

Hints live in the rooms' Tiled data, as rectangles of type "hint":
    text    the line shown, e.g. "A cold wind rises from the dark below".
            A newline (\n) forces a line break.
            {jump}, {attack}, {heal}, {up}... become a drawn glyph for
            that action on the device in use: a keycap ("Space") or the
            colored Xbox button (src/ui/glyphs.py).
    after   optional condition before which the hint is hidden;
    until   optional condition after which it is gone for good;
    anchor_x, anchor_y   optional point (room pixels) for the glyph;
            default: the top center of the rectangle.
    arrow   optional "down": an arrow, bobbing toward the anchor, takes
            the place of the glyph (it points into the holes on the way
            to the Stone Condor). Its tip ends just above the anchor.
    diagram optional "double_jump": a small drawing above the line that
            shows the move: a dashed arc up from a dot (the first press),
            a ring in mid-air marked 2 (the second press), a second dashed
            arc higher, and a landing mark (make_double_jump_diagram).
Conditions: "boss:stone_condor", "ability:double_jump", "wall:<name>"
(a breakable or sealed wall of this room is broken), "used:<action>"
(the player has pressed jump / attack / heal this session).

While Tunjo is inside the rectangle, the hint's opacity rises toward 1;
outside, it falls back to 0 (FADE per second), so it breathes in and out
instead of popping. The glyph is drawn in the world (a Bresenham diamond
outline around a small scanline-filled diamond, at screen resolution,
gently pulsing), or the arrow (a scanline-filled shaft and head with a
Bresenham outline);
the line is drawn on the full-resolution UI layer above it, in a pale,
quiet color, so it reads as part of the world rather than a system
message.

Memory: the glyph, the arrow and the diagram are built once per room; each line is rendered once per
device (keyboard or controller) and kept.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from math import sin

import pygame

from src.raster.bezier import sample
from src.raster.circle import circle_points, disc_spans
from src.raster.hires import canvas, line, polygon
from src.raster.lines import bresenham
from src.raster.paint import fill_disc_spans, plot
from src.core.config import UI_SCALE as S, WORLD_SCALE
from src.ui.glyphs import rich_text
from src.ui.widgets import blit_center, text

FADE = 1.6                       # opacity change per second
WRAP = 560                       # design units: longer hints wrap onto more lines
LINE_SIZE = 36                   # design font size of a hint line (large: read at a glance)
TEXT_LIFT = 58                   # room px between the anchor and the text's bottom: clears
                                 # Tunjo (45 px) when he stands at a floor-level anchor
LINE_COLOR = (214, 220, 206)     # pale, cool: the world speaking, not the system
GLYPH_COLOR = (200, 210, 214)


def make_glyph():
    """A small rune: a Bresenham diamond outline around a dot (11x11)."""
    s = canvas(11, 11)
    for a, b in (((5, 0), (10, 5)), ((10, 5), (5, 10)), ((5, 10), (0, 5)), ((0, 5), (5, 0))):
        line(s, a, b, (*GLYPH_COLOR, 210), 0.67)
    polygon(s, [(5, 3), (7.5, 5.5), (5, 8), (2.5, 5.5)], (*GLYPH_COLOR, 160))
    return s.convert_alpha()


ARROW_W, ARROW_H = 18, 24        # room px: clearly bigger than the rune, read at a glance
ARROW_BOB = 4                    # room px the arrow bobs toward the hole
ARROW_RIM = (18, 22, 26)         # dark rim behind the arrow (contrast)


def make_arrow():
    """A down arrow (18x24): a filled shaft and head, outlined, on a dark rim
    so it reads over bright grass as well as dark rock."""
    s = canvas(ARROW_W, ARROW_H)
    outline = [(6, 1), (12, 1), (12, 12), (17, 12), (9, 23), (1, 12), (6, 12)]
    edges = list(zip(outline, outline[1:] + outline[:1]))
    for a, b in edges:
        line(s, a, b, (*ARROW_RIM, 150), 2.0)
    polygon(s, outline, (*GLYPH_COLOR, 200))
    for a, b in edges:
        line(s, a, b, (*GLYPH_COLOR, 255), 0.67)
    return s.convert_alpha()


DIAGRAM_W, DIAGRAM_H = 150, 66   # design units of the double-jump drawing
DIAGRAM_GAP = 6                   # design units between the drawing and the line


def make_double_jump_diagram(scale=1.0, color=None):
    """The double jump, drawn (design units, rendered at UI_SCALE x scale):
    two cubic Bezier arcs sampled into short segments, every other one drawn
    with Bresenham (dashed); a filled midpoint-circle dot where the jump
    starts (labelled 1), a midpoint-circle ring with four short rays where
    Jump is pressed again in the air (labelled 2), and a short landing mark.
    scale: 1 for the in-world hint, larger for the ability screen (the
    lines thicken with it: each Bresenham pixel becomes a k x k square)."""
    k = S * scale
    color = (*(color or LINE_COLOR), 235)
    s = pygame.Surface((round(DIAGRAM_W * k), round(DIAGRAM_H * k)), pygame.SRCALPHA)
    thick = max(2, round(2 * scale))

    def pt(p):
        return round(p[0] * k), round(p[1] * k)

    def stroke(pixels, width=thick):
        if width <= 2:
            plot(s, pixels, color, width)
            return
        lo = width // 2
        for x, y in pixels:
            s.fill(color, (x - lo, y - lo, width, width))

    ground = 60
    start, second, land = (14, ground), (64, 30), (136, ground)
    ring = pt(second)

    def dashed(p0, p1, p2, p3):
        pts = [pt(q) for q in sample(p0, p1, p2, p3, 36)]
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            near = (a[0] + b[0]) / 2 - ring[0], (a[1] + b[1]) / 2 - ring[1]
            if (i // 2) % 2 == 0 and near[0] ** 2 + near[1] ** 2 > (7 * k) ** 2:
                stroke(bresenham(*a, *b))               # two on, two off; none inside the ring
    dashed(start, (22, 22), (48, 18), second)                       # the first jump
    dashed(second, (78, 4), (112, 0), land)                         # the second, higher
    fill_disc_spans(s, disc_spans(*pt(start), round(3 * k)), color)  # press 1: on the ground
    cx, cy = pt(second)
    for r in range(round(5 * k) - max(1, thick // 2), round(5 * k) + 1):   # press 2: in the air
        plot(s, circle_points(cx, cy, r), color)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):               # a little burst
        stroke(bresenham(cx + round(dx * 8 * k), cy + round(dy * 8 * k),
                         cx + round(dx * 11 * k), cy + round(dy * 11 * k)))
    stroke(bresenham(*pt((land[0] - 8, ground + 2)), *pt((land[0] + 8, ground + 2))))
    for label, (x, y) in (("1", (start[0] - 9, ground - 16)), ("2", (second[0] + 12, second[1] - 16))):
        digit = text(label, round(16 * scale), color[:3], family="hint")
        s.blit(digit, (round(x * k), round(y * k)))
    return s.convert_alpha()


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
        self.arrow = obj.props.get("arrow") == "down"
        self.diagram = obj.props.get("diagram")
        self.room_id = room_id
        self.alpha = 0.0
        self.lines = {}            # device -> rendered line

    def line(self, inp):
        """The text with its {action} tokens for the device in use, rendered once."""
        device = inp.last_device if inp else "keyboard"
        if device not in self.lines:
            self.lines[device] = rich_text(self.text, LINE_SIZE, LINE_COLOR, inp, WRAP,
                                           family="hint").copy()
        return self.lines[device]


class HintLayer:
    """Every hint of a room, updated and drawn by the play scene."""

    def __init__(self, room, progress):
        """Collect the room's "hint" objects."""
        self.progress = progress
        self.hints = [Hint(o, room.room_id) for o in room.objects_of("hint")]
        self.glyph = make_glyph() if self.hints else None
        self.arrow = make_arrow() if any(h.arrow for h in self.hints) else None
        self.diagram = (make_double_jump_diagram()
                        if any(h.diagram == "double_jump" for h in self.hints) else None)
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
        """The glyphs, pulsing softly, and the arrows, bobbing (world layer)."""
        for h in self.hints:
            if h.alpha <= 0:
                continue
            if h.arrow:
                bob = ARROW_BOB * (0.5 + 0.5 * sin(self.time * 4.0))
                self.arrow.set_alpha(round(255 * h.alpha))
                x, y = h.anchor
                surface.blit(self.arrow, (round((x - ARROW_W / 2 - offset[0]) * WORLD_SCALE),
                                          round((y - ARROW_H - ARROW_BOB - 2 + bob - offset[1])
                                                * WORLD_SCALE)))
                continue
            pulse = 0.75 + 0.25 * sin(self.time * 2.4)
            self.glyph.set_alpha(round(255 * h.alpha * pulse))
            x, y = h.anchor
            surface.blit(self.glyph, (round((x - 5 - offset[0]) * WORLD_SCALE),
                                      round((y - 16 - offset[1]) * WORLD_SCALE)))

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
            # Fixed in the world, like the glyph: it scrolls with the room and
            # never follows Tunjo (anchors are placed so the text fits).
            height = image.get_height() / S
            ux = (x - offset[0]) * world_to_ui
            uy = (y - TEXT_LIFT - offset[1]) * world_to_ui - height + rise
            blit_center(ui, image, ux, uy)
            if h.diagram == "double_jump" and self.diagram is not None:   # the move, drawn above
                self.diagram.set_alpha(round(255 * h.alpha))
                blit_center(ui, self.diagram, ux, uy - DIAGRAM_GAP - DIAGRAM_H)
