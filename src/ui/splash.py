"""
Splash: the course card shown before the title (any button skips it).

Everything on it is drawn by the game's own algorithms, once, at full
resolution:
- background: a night-sky gradient (one fill per row), faint stars
  (midpoint-circle discs), a páramo ridge (1D fractal value noise closed
  into a polygon and scanline-filled) and a band of drifting fog (the
  game's tileable value-noise fog texture);
- card: the menus' gold-framed panel (Bresenham frame, Bézier corner curls);
- ornament: two Bresenham rules growing out from a scanline-filled diamond,
  with a Bézier curl on each side of it.

The card's elements appear one after another: each fades in while rising
a few units into place (an ease-out curve), and the ornament's rules grow
outward from the center. The whole screen fades in at the start and out at
the end.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import random

import pygame

from src.core.config import GOLD, GOLD_DARK, INTERNAL_H, INTERNAL_W, UI_H, UI_SCALE as S, UI_W
from src.fx.fog import make_fog_texture
from src.raster.bezier import rasterize
from src.raster.circle import disc_spans
from src.raster.lines import bresenham
from src.raster.noise import fractal_1d
from src.raster.paint import fill_disc_spans, fill_spans, plot
from src.raster.scanline import polygon_spans
from src.ui.menus import MenuScene
from src.ui.widgets import SHADOW, TEXT, TEXT_DIM, blit_center, font, panel, text

CX = INTERNAL_W // 2
SKY_TOP, SKY_BOTTOM = (8, 11, 20), (26, 38, 54)
RIDGE_FAR, RIDGE_NEAR = (22, 32, 44), (12, 18, 26)
CARD_W, CARD_H, CARD_TOP = 600, 200, 138
RISE = 8                     # design units an element rises while fading in
APPEAR = 0.45                # seconds each element takes to appear


def ease_out(t):
    """0..1 -> 0..1, fast then gentle (cubic ease-out)."""
    t = min(1.0, max(0.0, t))
    return 1 - (1 - t) ** 3


ACUTE = {"Á": "A", "É": "E", "Í": "I", "Ó": "O", "Ú": "U"}


def spaced_text(string, size, color, tracking):
    """Text with extra space between letters (design units), plus a shadow.

    pygame can't track letters, so each character is rendered alone and
    placed by its own advance width plus the tracking. pygame's default
    font (only used if the UI font is missing) squashes accented capitals
    (Ó) to fit its line height, so with it those are drawn as the plain
    capital plus an acute accent: a short Bresenham stroke.
    """
    f = font(size)
    from src.ui import widgets                   # whether the UI font loaded (after font())
    acute = {} if widgets.UI_FONT_LOADED else ACUTE
    pad = 6 * S                                   # room above the capitals for accents
    glyphs = [(ch, f.render(acute.get(ch, ch), True, color),
               f.render(acute.get(ch, ch), True, SHADOW)) for ch in string]
    gap = round(tracking * S)
    width = sum(g.get_width() for _, g, _ in glyphs) + gap * (len(glyphs) - 1) + 3
    surface = pygame.Surface((width, f.get_height() + pad + 3), pygame.SRCALPHA)
    x = 0
    for ch, front, back in glyphs:
        surface.blit(back, (x + 2, pad + 2))
        surface.blit(front, (x, pad))
        if ch in acute:
            box = front.get_bounding_rect()
            x0, y0 = x + box.centerx - S, pad + box.top - 2 * S
            stroke = list(bresenham(x0, y0, x0 + 3 * S, y0 - 3 * S))
            plot(surface, [(px + 2, py + 2) for px, py in stroke], SHADOW, S)
            plot(surface, stroke, color, S)
        x += front.get_width() + gap
    return surface.convert_alpha()


def build_background():
    """Night sky, stars, two páramo ridges (full resolution, built once)."""
    sky = pygame.Surface((UI_W, UI_H))
    for y in range(UI_H):
        t = y / (UI_H - 1)
        sky.fill(tuple(round(a + (b - a) * t) for a, b in zip(SKY_TOP, SKY_BOTTOM)),
                 (0, y, UI_W, 1))
    rng = random.Random(7)
    for _ in range(90):                          # faint stars, denser near the top
        x, y = rng.randrange(UI_W), int(rng.random() ** 1.8 * UI_H * 0.6)
        shade = rng.randint(70, 150)
        fill_disc_spans(sky, disc_spans(x, y, rng.choice((1, 1, 2))),
                        (shade, shade + 6, shade + 16))
    for color, base, amp, freq, seed in ((RIDGE_FAR, 0.80, 0.16, 0.0016, 11),
                                         (RIDGE_NEAR, 0.90, 0.12, 0.0026, 23)):
        points = [(x, UI_H * base - UI_H * amp * fractal_1d(x * freq, octaves=4, seed=seed))
                  for x in range(0, UI_W + 12, 12)]
        fill_spans(sky, polygon_spans([(0, UI_H)] + points + [(UI_W, UI_H)]), color)
    return sky.convert()


def build_fog():
    """A wide, soft fog band from the game's noise fog texture."""
    band = pygame.transform.smoothscale(make_fog_texture((120, 136, 150), seed=3),
                                        (UI_W, 300 * S // 2))
    band.set_alpha(70)
    return band


def build_ornament(width=320):
    """Diamond in the middle, a curl on each side, rules out to the ends."""
    w, h = width * S, 22 * S
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    cx, cy = w // 2, h // 2
    r = 6 * S
    fill_spans(s, polygon_spans([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]), GOLD)
    for side in (-1, 1):
        def p(x, y):
            return cx + side * x * S, cy + y * S
        plot(s, rasterize(p(9, 0), p(16, -8), p(26, -8), p(30, 0)), GOLD, S)
        plot(s, rasterize(p(30, 0), p(34, 6), p(42, 4), p(44, 0)), GOLD, S)
        plot(s, bresenham(cx + side * 48 * S, cy, cx + side * (width // 2 - 2) * S, cy),
             GOLD_DARK, S)
    return s.convert_alpha()


class SplashScene(MenuScene):
    """A short course card before the title; any button skips it."""

    DURATION = 3.4
    FADE = 0.5

    def __init__(self, app, make_next):
        """make_next(): builds the next scene (the title)."""
        super().__init__(app)
        self.make_next = make_next
        self.background = build_background()
        self.fog = build_fog()
        self.card = panel(app.assets, CARD_W, CARD_H).copy()   # faded on its own
        self.ornament = build_ornament()
        # (image, top y, appear time): copies, so set_alpha never touches
        # the shared text cache.
        self.items = [
            (spaced_text("UNIVERSIDAD TECNOLÓGICA DE PEREIRA", 17, GOLD, 2.2), 156, 0.25),
            (text("Computación Gráfica", 44, TEXT).copy(), 186, 0.45),
            (text("Final project  ·  Unit 6", 22, TEXT_DIM).copy(), 278, 1.05),
            (text("Made with Python and pygame-ce", 18, TEXT_DIM).copy(), INTERNAL_H - 54, 1.3),
        ]
        self.ornament_at = 0.75

    def on_input(self, inp, moved, confirm, back):
        """Leave when time is up or on any button."""
        if self.time >= self.DURATION or (self.time > 0.3 and (confirm or back)):
            self.next_scene = self.make_next()

    def draw_ui(self, ui, alpha):
        """Background, drifting fog, the card, then each element as it appears."""
        t = self.time
        ui.blit(self.background, (0, 0))
        shift = int(t * 14 * S) % UI_W                 # fog drift, wrapping around
        fog_y = INTERNAL_H - 190
        ui.surface.blit(self.fog, (-shift, fog_y * S))
        ui.surface.blit(self.fog, (UI_W - shift, fog_y * S))

        card = ease_out(t / APPEAR)
        self.card.set_alpha(round(255 * card))
        blit_center(ui, self.card, CX, CARD_TOP + RISE * (1 - card))

        for image, y, start in self.items:
            k = ease_out((t - start) / APPEAR)
            if k <= 0:
                continue
            image.set_alpha(round(255 * k))
            blit_center(ui, image, CX, y + RISE * (1 - k))

        grow = ease_out((t - self.ornament_at) / 0.6)    # rules grow from the center
        if grow > 0:
            w, h = self.ornament.get_size()
            shown = max(2, round(w * grow))
            x = (w - shown) // 2
            ui.blit(self.ornament, (CX - shown / S / 2, 246), area=pygame.Rect(x, 0, shown, h))

        fade = min(1.0, t / self.FADE, max(0.0, (self.DURATION - t) / self.FADE))
        if fade < 1:
            shade = round(255 * fade)
            ui.fill((shade, shade, shade), special_flags=pygame.BLEND_RGB_MULT)
