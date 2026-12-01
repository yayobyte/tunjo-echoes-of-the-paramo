"""
Message cards: how the game tells the player something, instead of a bare
line of text.

Three kinds, all drawn on the full-resolution UI layer (design units):
- "card":   floating text near the top: a drawn icon and a gold title,
            one short line below (an item gained: "Condor Feather /
            Press A again in mid-air"). No box: a soft dark band that
            fades out at every edge keeps it readable over the fog;
- "toast":  a quiet one-line notice in the bottom-right corner ("Game
            saved") on the same kind of soft band;
- "reward": a big moment in the middle of the screen, for the milestones
            (the condor freed, the Fog Seal broken, the temple gate): a
            soft gold glow (additive, see src/fx/glow.py), the icon, the
            title, a gold ornament that grows from the center (the
            splash's) and the line under it.

Every card is built ONCE when it is shown, from the game's own algorithms:
- the soft band is an alpha ramp computed per 2x2 block (no frame);
- the icons are drawn with them too: a feather (a Bézier spine with
  barbs), a heart (two midpoint-circle discs over a scanline triangle), the
  seal (a scanline diamond with a ring), an altar (stepped scanline
  blocks).
Per frame only alpha and position change (an ease-out slide in, a fade
out). Cards queue: one at a time, a reward waits for the card before it.
Toasts are independent of the queue.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import pygame

from src.core.config import GOLD, GOLD_DARK, INTERNAL_H, INTERNAL_W, UI_SCALE as S
from src.fx.glow import make_glow
from src.raster.bezier import rasterize
from src.raster.circle import circle_points, disc_spans
from src.raster.lines import bresenham
from src.raster.paint import fill_disc_spans, fill_spans, plot
from src.raster.scanline import polygon_spans
from src.ui.glyphs import rich_text
from src.ui.splash import build_ornament
from src.ui.widgets import SHADOW, TEXT, TEXT_DIM, font

CX = INTERNAL_W // 2
TIMES = {"card": 3.8, "toast": 2.4, "reward": 5.0}     # seconds shown
FADE_IN, FADE_OUT = 0.35, 0.6


def ease_out(t):
    """0..1 -> 0..1, fast then gentle (cubic)."""
    t = min(1.0, max(0.0, t))
    return 1 - (1 - t) ** 3


def label(string, size, color):
    """Full-resolution text with a soft shadow (built once per card)."""
    f = font(size)
    front, back = f.render(string, True, color), f.render(string, True, SHADOW)
    out = pygame.Surface((front.get_width() + 3, front.get_height() + 3), pygame.SRCALPHA)
    out.blit(back, (3, 3))
    out.blit(front, (0, 0))
    return out


# -- icons (design size 22x22, drawn at full resolution) -------------------------------

def icon(kind):
    """A small drawn icon, or None."""
    if kind is None:
        return None
    s = pygame.Surface((22 * S, 22 * S), pygame.SRCALPHA)

    def p(x, y):
        return round(x * S), round(y * S)
    if kind == "feather":
        spine = list(rasterize(p(4, 19), p(8, 12), p(12, 6), p(18, 3)))
        plot(s, spine, GOLD, S)
        for i in range(2, len(spine) - 4, max(1, len(spine) // 7)):
            x, y = spine[i]
            plot(s, bresenham(x, y, x + 5 * S, y + 3 * S), GOLD_DARK, S)
            plot(s, bresenham(x, y, x - 2 * S, y - 5 * S), GOLD_DARK, S)
    elif kind == "heart":
        fill_disc_spans(s, disc_spans(*p(7.5, 8), round(4.5 * S)), GOLD)
        fill_disc_spans(s, disc_spans(*p(14.5, 8), round(4.5 * S)), GOLD)
        fill_spans(s, polygon_spans([p(3, 9.5), p(19, 9.5), p(11, 19)]), GOLD)
        fill_disc_spans(s, disc_spans(*p(7, 7), round(1.5 * S)), (255, 240, 200))
    elif kind == "seal":
        fill_spans(s, polygon_spans([p(11, 2), p(20, 11), p(11, 20), p(2, 11)]), (96, 104, 112))
        plot(s, circle_points(*p(11, 11), round(4 * S)), GOLD, S)
        fill_disc_spans(s, disc_spans(*p(11, 11), round(1.6 * S)), GOLD)
    elif kind == "altar":
        for x0, y0, x1, y1 in ((3, 16, 19, 20), (6, 12, 16, 16), (9, 8, 13, 12)):
            fill_spans(s, polygon_spans([p(x0, y0), p(x1, y0), p(x1, y1), p(x0, y1)]), GOLD_DARK)
        fill_disc_spans(s, disc_spans(*p(11, 5), round(2.2 * S)), GOLD)
    else:
        return None
    return s.convert_alpha()


# -- building the three kinds -------------------------------------------------------------

def soft_band(w, h, strength=150):
    """A dark backdrop that fades out at every edge (no frame, no corners):
    alpha = strength * k(x) * k(y), with k rising smoothly over the outer
    quarter of each side. It keeps text readable over bright fog without
    looking like a box. Built once per message."""
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    def k(t, edge):
        return min(1.0, t / edge, (1 - t) / edge) if edge > 0 else 1.0
    for y in range(0, h, 2):
        ky = k(y / max(1, h - 1), 0.35)
        for x in range(0, w, 2):
            a = round(strength * ky * k(x / max(1, w - 1), 0.25))
            if a:
                s.fill((6, 8, 14, a), (x, y, 2, 2))
    return s


def build_card(title, line, icon_kind, inp=None):
    """An item message: icon and gold title on one line, the line below,
    floating over a soft band (no box). The line may hold {action} tokens,
    drawn as button glyphs (src/ui/glyphs)."""
    t = label(title, 26, GOLD)
    l = rich_text(line, 18, TEXT, inp) if line else None
    ic = icon(icon_kind)
    gap = 8 * S
    head_w = t.get_width() + ((ic.get_width() + gap) if ic else 0)
    body_w = max(head_w, l.get_width() if l else 0)
    pad_x, pad_y = 70 * S, 14 * S
    w = body_w + 2 * pad_x
    h = pad_y * 2 + t.get_height() + (l.get_height() if l else 0)
    s = soft_band(w, h)
    x = (w - head_w) // 2
    if ic:
        s.blit(ic, (x, pad_y + (t.get_height() - ic.get_height()) // 2))
        x += ic.get_width() + gap
    s.blit(t, (x, pad_y))
    if l:
        s.blit(l, ((w - l.get_width()) // 2, pad_y + t.get_height() - 2 * S))
    return s.convert_alpha()


def build_toast(line, icon_kind):
    """A quiet corner notice: a small icon and one dim line on a soft band."""
    l = label(line, 18, TEXT_DIM)
    ic = icon(icon_kind)
    pad_x, pad_y = 26 * S, 8 * S
    gap = (ic.get_width() + 6 * S) if ic else 0
    w = pad_x * 2 + gap + l.get_width()
    h = pad_y * 2 + max(l.get_height(), 22 * S if ic else 0)
    s = soft_band(w, h, 120)
    if ic:
        s.blit(ic, (pad_x, (h - ic.get_height()) // 2))
    s.blit(l, (pad_x + gap, (h - l.get_height()) // 2))
    return s.convert_alpha()


def build_reward(title, line, icon_kind):
    """The milestone: glow, icon, a large gold title, ornament, line.
    Returns (image, ornament, ornament_y); the ornament grows while shown,
    and the glow is a separate additive layer (see MessageCards)."""
    t = label(title, 38, GOLD)
    l = label(line, 22, TEXT) if line else None
    ic = icon(icon_kind)
    ornament = build_ornament(300)
    w = max(t.get_width(), l.get_width() if l else 0, ornament.get_width()) + 160 * S
    h = 190 * S
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    y = 18 * S
    if ic:
        big = pygame.transform.smoothscale(ic, (ic.get_width() * 3 // 2, ic.get_height() * 3 // 2))
        s.blit(big, ((w - big.get_width()) // 2, y))
        y += big.get_height() + 6 * S
    s.blit(t, ((w - t.get_width()) // 2, y))
    y += t.get_height() + 30 * S                     # room for the ornament (drawn live)
    ornament_y = y - 22 * S
    if l:
        s.blit(l, ((w - l.get_width()) // 2, y))
    return s.convert_alpha(), ornament, ornament_y


class MessageCards:
    """Queued cards and rewards, plus independent toasts (see the docstring)."""

    def __init__(self):
        """Nothing shown yet."""
        self.queue = []                 # (kind, payload) waiting
        self.current = None             # dict: kind, image, time, ...
        self.toast = None

    def show(self, title, line="", icon_kind=None, kind="card", inp=None):
        """Queue a card or a reward, or replace the toast. inp: the input
        mapper, so {action} tokens in a card's line show the right glyph."""
        if kind == "toast":
            self.toast = {"image": build_toast(title, icon_kind), "time": 0.0}
            return
        self.queue.append((kind, title, line, icon_kind, inp))

    def update(self, dt):
        """Age what is shown; start the next card when one ends."""
        if self.toast:
            self.toast["time"] += dt
            if self.toast["time"] >= TIMES["toast"]:
                self.toast = None
        if self.current:
            self.current["time"] += dt
            if self.current["time"] >= TIMES[self.current["kind"]]:
                self.current = None
        if self.current is None and self.queue:
            kind, title, line, icon_kind, inp = self.queue.pop(0)
            if kind == "reward":
                image, ornament, oy = build_reward(title, line, icon_kind)
                glow = make_glow(round(image.get_height() * 0.6), (232, 186, 74), 0.5, scale=1)
                self.current = {"kind": kind, "image": image, "ornament": ornament,
                                "ornament_y": oy, "glow": glow, "glow_work": glow.copy(),
                                "time": 0.0}
            else:
                self.current = {"kind": kind, "image": build_card(title, line, icon_kind, inp),
                                "time": 0.0}

    @staticmethod
    def _alpha(t, total):
        """Fade in, hold, fade out."""
        return min(ease_out(t / FADE_IN), max(0.0, (total - t) / FADE_OUT), 1.0)

    def draw(self, ui):
        """Draw the current card or reward, and the toast."""
        if self.current:
            c = self.current
            t, total = c["time"], TIMES[c["kind"]]
            alpha = self._alpha(t, total)
            image = c["image"]
            w, h = image.get_width() / S, image.get_height() / S
            image.set_alpha(round(255 * alpha))
            if c["kind"] == "card":
                y = 40 - 10 * (1 - ease_out(t / FADE_IN))          # drifts down into place
                ui.blit(image, (CX - w / 2, y))
            else:
                top = INTERNAL_H * 0.30 - h / 2 + 10 * (1 - ease_out(t / 0.6))
                # The glow is added to the screen; its brightness follows the fade
                # (the working copy is rescaled in place, no new Surface).
                glow, work = c["glow"], c["glow_work"]
                work.blit(glow, (0, 0))
                shade = round(255 * alpha)
                work.fill((shade, shade, shade), special_flags=pygame.BLEND_RGB_MULT)
                gw, gh = glow.get_width() / S, glow.get_height() / S
                ui.blit(work, (CX - gw / 2, top + h / 2 - gh / 2),
                        special_flags=pygame.BLEND_RGB_ADD)
                ui.blit(image, (CX - w / 2, top))
                ornament = c["ornament"]
                grow = ease_out((t - 0.4) / 0.8)
                if grow > 0:
                    ow, oh = ornament.get_size()
                    shown = max(2, round(ow * grow))
                    ornament.set_alpha(round(255 * alpha))
                    ui.blit(ornament, (CX - shown / S / 2, top + c["ornament_y"] / S),
                            area=pygame.Rect((ow - shown) // 2, 0, shown, oh))
        if self.toast:
            image = self.toast["image"]
            image.set_alpha(round(255 * self._alpha(self.toast["time"], TIMES["toast"])))
            w, h = image.get_width() / S, image.get_height() / S
            ui.blit(image, (INTERNAL_W - w - 4, INTERNAL_H - h - 8))

    @property
    def busy(self):
        """True while a card or reward is on screen (for the overlay)."""
        return self.current is not None

    @property
    def reward_showing(self):
        """True while a reward is on screen (in-world hints step back)."""
        return self.current is not None and self.current["kind"] == "reward"
