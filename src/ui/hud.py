"""
In-game HUD: health masks, water gourds, gold, the boss's health bar and
short message banners.

Masks and gourds are tiny midpoint-circle drawings (src/raster/circle):
a full mask is a gold disc with a dark rim and a highlight; an empty one is
only its outline. They are built once.

Memory: text is rendered only when it changes (the gold count) or when a
new message arrives; every frame only blits cached Surfaces. The heal and
boss bars are plain Surface.fill rectangles.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import pygame

from src.core.config import GOLD, GOLD_DARK, INTERNAL_H, INTERNAL_W, MIST
from src.entities.player import HEAL_TIME
from src.raster.circle import circle_points, disc_spans
from src.raster.paint import fill_disc_spans, plot

SHADOW = (10, 12, 18)
WATER = (120, 190, 210)
WATER_DARK = (50, 90, 110)
BANNER_TIME = 3.0        # seconds a message stays (fading for the last 0.6 s)


def mask_sprites():
    """Full and empty health masks, 20x20."""
    full = pygame.Surface((20, 20), pygame.SRCALPHA)
    fill_disc_spans(full, disc_spans(10, 10, 9), SHADOW)
    fill_disc_spans(full, disc_spans(10, 10, 8), GOLD_DARK)
    fill_disc_spans(full, disc_spans(9, 9, 6), GOLD)
    fill_disc_spans(full, disc_spans(7, 7, 2), (255, 240, 200))
    empty = pygame.Surface((20, 20), pygame.SRCALPHA)
    fill_disc_spans(empty, disc_spans(10, 10, 9), (*SHADOW, 150))
    plot(empty, circle_points(10, 10, 8), GOLD_DARK)
    return full.convert_alpha(), empty.convert_alpha()


def gourd_sprites():
    """Full and empty water gourds, 14x18: two stacked discs."""
    sprites = []
    for body, outline in ((WATER, SHADOW), ((0, 0, 0, 0), WATER_DARK)):
        s = pygame.Surface((14, 18), pygame.SRCALPHA)
        for cx, cy, r in ((7, 12, 5), (7, 5, 3)):
            fill_disc_spans(s, disc_spans(cx, cy, r + 1), outline)
            fill_disc_spans(s, disc_spans(cx, cy, r), body)   # (0,0,0,0) clears it
        s.fill(outline, (6, 0, 3, 2))                      # the stopper
        sprites.append(s.convert_alpha())
    return sprites


def shadowed(font, text, color):
    """Text with a 2 px drop shadow, rendered once."""
    front = font.render(text, True, color)
    back = font.render(text, True, SHADOW)
    s = pygame.Surface((front.get_width() + 2, front.get_height() + 2), pygame.SRCALPHA)
    s.blit(back, (2, 2))
    s.blit(front, (0, 0))
    return s.convert_alpha()


class Hud:
    """Draws the HUD over the play scene."""

    def __init__(self):
        """Build sprites and fonts once."""
        self.mask_full, self.mask_empty = mask_sprites()
        self.gourd_full, self.gourd_empty = gourd_sprites()
        self.gold_icon = pygame.Surface((12, 12), pygame.SRCALPHA)
        fill_disc_spans(self.gold_icon, disc_spans(6, 6, 5), GOLD_DARK)
        fill_disc_spans(self.gold_icon, disc_spans(5, 5, 3), GOLD)
        self.gold_icon = self.gold_icon.convert_alpha()
        self.font = pygame.font.Font(None, 24)
        self.banner_font = pygame.font.Font(None, 32)
        self.gold_value = None
        self.gold_text = None
        self.banner = None
        self.banner_timer = 0.0
        self.boss_label = shadowed(self.font, "The Stone Condor", MIST)

    def show(self, text):
        """Show a message banner for a few seconds."""
        self.banner = shadowed(self.banner_font, text, (240, 226, 180))
        self.banner_timer = BANNER_TIME

    def update(self, dt):
        """Age the banner."""
        self.banner_timer = max(0.0, self.banner_timer - dt)

    def draw(self, surface, player, progress, boss=None):
        """Masks, gourds and gold at the top-left; boss bar; banner."""
        x = 16
        for i in range(player.max_hp):
            surface.blit(self.mask_full if i < player.hp else self.mask_empty, (x + i * 22, 14))
        y = 40
        for i in range(player.max_gourds):
            surface.blit(self.gourd_full if i < player.gourds else self.gourd_empty,
                         (x + i * 18, y))
        if player.healing:
            surface.fill(SHADOW, (x, y + 21, 52, 4))
            surface.fill(WATER, (x + 1, y + 22, round(50 * player.heal_timer / HEAL_TIME), 2))

        if progress.gold != self.gold_value:            # re-render only on change
            self.gold_value = progress.gold
            self.gold_text = shadowed(self.font, str(progress.gold), GOLD)
        gx = x + max(player.max_gourds, 1) * 18 + 14
        surface.blit(self.gold_icon, (gx, y + 4))
        surface.blit(self.gold_text, (gx + 16, y + 1))

        if boss is not None and boss.engaged and boss.hp > 0:
            width = 360
            bx, by = (INTERNAL_W - width) // 2, INTERNAL_H - 34
            surface.blit(self.boss_label, (bx, by - 20))
            surface.fill(SHADOW, (bx - 2, by - 2, width + 4, 10))
            surface.fill((60, 50, 40), (bx, by, width, 6))
            surface.fill(GOLD, (bx, by, round(width * boss.hp / boss.max_hp), 6))

        if self.banner_timer > 0:
            self.banner.set_alpha(round(255 * min(1.0, self.banner_timer / 0.6)))
            surface.blit(self.banner, ((INTERNAL_W - self.banner.get_width()) // 2, 96))
