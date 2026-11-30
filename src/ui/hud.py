"""
In-game HUD: health masks, water gourds, gold, the boss's health bar and
short message banners.

It is drawn on the full-resolution UI layer (see core/game.py), laid out in
design units (960x540) through a UiLayer. Masks and gourds are midpoint-
circle drawings (src/raster/circle) rasterized at UI_SCALE x their design
size, so their edges are smooth: a full mask is a gold disc with a dark rim
and a highlight; an empty one is only its outline. They are built once.

Memory: text is rendered only when it changes (the gold count) or when a
new message arrives; every frame only blits cached Surfaces. The heal and
boss bars are plain fill rectangles.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import pygame

from src.core.config import GOLD, GOLD_DARK, INTERNAL_H, INTERNAL_W, MIST, UI_SCALE as S
from src.entities.player import HEAL_TIME
from src.raster.circle import circle_points, disc_spans
from src.raster.paint import fill_disc_spans, plot
from src.ui.widgets import font, text, ui_size

SHADOW = (10, 12, 18)
WATER = (120, 190, 210)
WATER_DARK = (50, 90, 110)
BANNER_TIME = 3.0        # seconds a message stays (fading for the last 0.6 s)


def disc(surface, cx, cy, r, color):
    """Midpoint-circle disc given in design units, drawn at full resolution."""
    fill_disc_spans(surface, disc_spans(round(cx * S), round(cy * S), round(r * S)), color)


def mask_sprites():
    """Full and empty health masks, 20x20 design units."""
    full = pygame.Surface((20 * S, 20 * S), pygame.SRCALPHA)
    disc(full, 10, 10, 9, SHADOW)
    disc(full, 10, 10, 8, GOLD_DARK)
    disc(full, 9.5, 9.5, 6.5, GOLD)
    disc(full, 7.5, 7.5, 2, (255, 240, 200))
    empty = pygame.Surface((20 * S, 20 * S), pygame.SRCALPHA)
    disc(empty, 10, 10, 9, (*SHADOW, 150))
    for r in (8 * S, 8 * S - 1):                       # a 2-pixel ring
        plot(empty, circle_points(10 * S, 10 * S, r), GOLD_DARK)
    return full.convert_alpha(), empty.convert_alpha()


def gourd_sprites():
    """Full and empty water gourds, 14x18 design units: two stacked discs."""
    sprites = []
    for body, outline in ((WATER, SHADOW), ((0, 0, 0, 0), WATER_DARK)):
        s = pygame.Surface((14 * S, 18 * S), pygame.SRCALPHA)
        for cx, cy, r in ((7, 12, 5), (7, 5, 3)):
            disc(s, cx, cy, r + 1, outline)
            disc(s, cx, cy, r, body)                   # (0,0,0,0) clears it
        s.fill(outline, (6 * S, 0, 3 * S, 2 * S))      # the stopper
        sprites.append(s.convert_alpha())
    return sprites


def gold_icon():
    """Small gold coin, 12x12 design units."""
    icon = pygame.Surface((12 * S, 12 * S), pygame.SRCALPHA)
    disc(icon, 6, 6, 5, GOLD_DARK)
    disc(icon, 5.5, 5.5, 3.5, GOLD)
    return icon.convert_alpha()


class Hud:
    """Draws the HUD over the play scene."""

    def __init__(self):
        """Build sprites once."""
        self.mask_full, self.mask_empty = mask_sprites()
        self.gourd_full, self.gourd_empty = gourd_sprites()
        self.gold_icon = gold_icon()
        self.banner = None
        self.banner_timer = 0.0
        self.boss_label = text("The Stone Condor", 24, MIST)

    def show(self, message):
        """Show a message banner for a few seconds (its own Surface: it fades)."""
        front = font(32).render(message, True, (240, 226, 180))
        back = font(32).render(message, True, SHADOW)
        banner = pygame.Surface((front.get_width() + 3, front.get_height() + 3), pygame.SRCALPHA)
        banner.blit(back, (3, 3))
        banner.blit(front, (0, 0))
        self.banner = banner.convert_alpha()
        self.banner_timer = BANNER_TIME

    def update(self, dt):
        """Age the banner."""
        self.banner_timer = max(0.0, self.banner_timer - dt)

    def draw(self, ui, player, progress, boss=None):
        """Masks, gourds and gold at the top-left; boss bar; banner."""
        x = 16
        for i in range(player.max_hp):
            ui.blit(self.mask_full if i < player.hp else self.mask_empty, (x + i * 22, 14))
        y = 40
        for i in range(player.max_gourds):
            ui.blit(self.gourd_full if i < player.gourds else self.gourd_empty, (x + i * 18, y))
        if player.healing:
            ui.fill(SHADOW, (x, y + 21, 52, 4))
            ui.fill(WATER, (x + 1, y + 22, 50 * player.heal_timer / HEAL_TIME, 2))

        gx = x + max(player.max_gourds, 1) * 18 + 14
        ui.blit(self.gold_icon, (gx, y + 4))
        ui.blit(text(str(progress.gold), 24, GOLD), (gx + 16, y + 1))   # cached per value

        if boss is not None and boss.engaged and boss.hp > 0:
            width = 360
            bx, by = (INTERNAL_W - width) / 2, INTERNAL_H - 34
            ui.blit(self.boss_label, (bx, by - 20))
            ui.fill(SHADOW, (bx - 2, by - 2, width + 4, 10))
            ui.fill((60, 50, 40), (bx, by, width, 6))
            ui.fill(GOLD, (bx, by, width * boss.hp / boss.max_hp, 6))

        if self.banner_timer > 0:
            self.banner.set_alpha(round(255 * min(1.0, self.banner_timer / 0.6)))
            ui.blit(self.banner, ((INTERNAL_W - ui_size(self.banner)[0]) / 2, 96))
