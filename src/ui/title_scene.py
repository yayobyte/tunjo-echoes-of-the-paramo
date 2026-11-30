"""
Title screen: the game's name, "Press (A) to start" and the developer.

Layers, back to front:
    1. the páramo painting, panning slowly left and right;
    2. two mist bands drifting at different speeds (parallax);
    3. gold motes rising and flickering (additive glow);
    4. dark gradients at the top and bottom, so the text reads on any part
       of the painting;
    5. the logo (gently floating), the pulsing prompt and the credit line;
    6. a black fade (in when the screen opens, out when the player starts).

The pan uses a cosine so it slows down and reverses smoothly at each end
instead of bouncing:
    x(t) = -travel * (1 - cos(2*pi*t / PERIOD)) / 2

Resolution: the title is drawn on the full-resolution UI layer (1920x1080,
see core/game.py), so the painting, the logo and the text stay sharp. The
sizes below are the original 960x540 values multiplied by S = UI_SCALE.

Memory: every Surface (scaled images, text, glows, gradients, mist, the
fade) is built once in __init__; each frame only blits them.

The prompt shows the controller's A button when a pad is connected (an Xbox
pad, or a Steam controller / ROG Ally X through Steam Input, which expose
the Xbox layout) and the Space key otherwise. Both are the Jump button.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
Title art (painting and logo) generated with Artlist AI by the developer.
"""

import random
from math import cos, pi, sin

import pygame

from src.core.config import GAME_ROOT, GOLD, GOLD_DARK, MIST, UI_H, UI_SCALE as S, UI_W
from src.core.scene import Scene

UI_DIR = GAME_ROOT / "assets" / "ui"
DEVELOPER = "Cristian (Yayo) Gutierrez"

PAN_PERIOD = 70.0        # seconds for a full left-right-left pan
LOGO_WIDTH = 520 * S     # logo width (520 on the 960x540 design)
LOGO_TOP = 22 * S
FADE_IN = 1.2            # seconds
FADE_OUT = 0.6
INPUT_DELAY = 0.4        # ignore presses right at startup
MOTE_COUNT = 36

XBOX_A_GREEN = (60, 176, 67)
TEXT_LIGHT = (236, 232, 220)
SHADOW = (8, 10, 16)


# -- one-time surface builders ------------------------------------------------

def load_scaled(path, height=None, width=None):
    """Load an image and scale it (once) to the given height or width."""
    image = pygame.image.load(str(path))
    w, h = image.get_size()
    if height is not None:
        size = (round(w * height / h), height)
    else:
        size = (width, round(h * width / w))
    image = pygame.transform.smoothscale(image, size)
    return image.convert_alpha() if image.get_flags() & pygame.SRCALPHA else image.convert()


def vertical_shade(width, height, top_alpha, bottom_alpha):
    """Black band whose alpha goes linearly from top_alpha to bottom_alpha."""
    band = pygame.Surface((width, height), pygame.SRCALPHA)
    for y in range(height):
        t = y / max(height - 1, 1)
        band.fill((0, 0, 0, round(top_alpha + (bottom_alpha - top_alpha) * t)),
                  (0, y, width, 1))
    return band


def soft_glow(radius, color):
    """Radial glow: concentric circles whose brightness fades with
    (1 - r/R)^2, so the center is hot and the edge vanishes smoothly."""
    glow = pygame.Surface((radius * 2, radius * 2))
    for r in range(radius, 0, -1):
        k = (1 - r / radius) ** 2
        pygame.draw.circle(glow, tuple(round(c * k) for c in color),
                           (radius, radius), r)
    return glow.convert()   # black = no light when blitted with BLEND_ADD


def mist_band(width, height, alpha, seed):
    """A wide, soft strip of fog made of overlapping translucent ellipses.
    It is twice the screen width so it can scroll and wrap seamlessly."""
    rng = random.Random(seed)
    band = pygame.Surface((width, height), pygame.SRCALPHA)
    puff = pygame.Surface((width, height), pygame.SRCALPHA)
    for _ in range(26):
        w = rng.randint(180 * S, 380 * S)
        h = rng.randint(height // 3, height)
        x = rng.randint(-w // 2, width - w // 2)
        y = rng.randint(0, height - h)
        puff.fill((0, 0, 0, 0))
        pygame.draw.ellipse(puff, (*MIST, alpha), (x, y, w, h))
        # Draw it again shifted by the band width so the strip wraps.
        pygame.draw.ellipse(puff, (*MIST, alpha), (x - width, y, w, h))
        pygame.draw.ellipse(puff, (*MIST, alpha), (x + width, y, w, h))
        band.blit(puff, (0, 0))
    return band


def text_with_shadow(font, text, color):
    """Render text once with a drop shadow behind it."""
    front = font.render(text, True, color)
    back = font.render(text, True, SHADOW)
    offset = 2 * S
    surface = pygame.Surface((front.get_width() + offset, front.get_height() + offset),
                             pygame.SRCALPHA)
    surface.blit(back, (offset, offset))
    surface.blit(front, (0, 0))
    return surface


def xbox_a_glyph(font, size):
    """The Xbox A button: a green disc with a white 'A'."""
    glyph = pygame.Surface((size + 2 * S, size + 2 * S), pygame.SRCALPHA)
    center = (size // 2 + S, size // 2 + S)
    pygame.draw.circle(glyph, SHADOW, (center[0] + S, center[1] + 2 * S), size // 2)
    pygame.draw.circle(glyph, XBOX_A_GREEN, center, size // 2)
    pygame.draw.circle(glyph, (210, 245, 210), center, size // 2, 2 * S)
    letter = font.render("A", True, (255, 255, 255))
    glyph.blit(letter, letter.get_rect(center=(center[0], center[1] + 1)))
    return glyph


def key_cap_glyph(font, label):
    """A keyboard key: a rounded light rectangle with the key's name."""
    text = font.render(label, True, SHADOW)
    w, h = text.get_width() + 22 * S, text.get_height() + 8 * S
    glyph = pygame.Surface((w + 2 * S, h + 3 * S), pygame.SRCALPHA)
    pygame.draw.rect(glyph, SHADOW, (S, 3 * S, w, h), border_radius=6 * S)
    pygame.draw.rect(glyph, TEXT_LIGHT, (0, 0, w, h), border_radius=6 * S)
    pygame.draw.rect(glyph, GOLD_DARK, (0, 0, w, h), 2 * S, border_radius=6 * S)
    glyph.blit(text, text.get_rect(center=(w // 2, h // 2 + S)))
    return glyph


def compose_prompt(font, glyph):
    """'Press <glyph> to start' as one Surface, vertically centered."""
    before = text_with_shadow(font, "Press", TEXT_LIGHT)
    after = text_with_shadow(font, "to start", TEXT_LIGHT)
    gap = 12 * S
    width = before.get_width() + glyph.get_width() + after.get_width() + gap * 2
    height = max(before.get_height(), glyph.get_height())
    prompt = pygame.Surface((width, height), pygame.SRCALPHA)
    x = 0
    for part in (before, glyph, after):
        prompt.blit(part, (x, (height - part.get_height()) // 2))
        x += part.get_width() + gap
    return prompt


# -- gold motes ----------------------------------------------------------------

class Mote:
    """One rising speck of gold dust (reused: it respawns at the bottom)."""

    def __init__(self, rng):
        """Start at a random height so the screen is populated from frame 1."""
        self.rng = rng
        self.reset(start_y=rng.uniform(0, UI_H))

    def reset(self, start_y=None):
        """Place the mote below the screen with a new speed and sway."""
        rng = self.rng
        self.x = rng.uniform(0, UI_W)
        self.y = UI_H + 10 * S if start_y is None else start_y
        self.speed = rng.uniform(8 * S, 22 * S)  # px/s upward
        self.sway = rng.uniform(6 * S, 18 * S)   # px of side-to-side drift
        self.phase = rng.uniform(0, 2 * pi)
        self.big = rng.random() < 0.3            # a few larger, nearer motes

    def update(self, dt):
        """Rise; when off the top, start again at the bottom."""
        self.y -= self.speed * dt
        self.phase += dt * 1.3
        if self.y < -10 * S:
            self.reset()

    def position(self):
        """Current screen position, with the sine sway applied."""
        return self.x + sin(self.phase) * self.sway, self.y


# -- the scene ---------------------------------------------------------------

class TitleScene(Scene):
    """Title screen. Jump (A / Space) or Confirm fades into the game."""

    uses_world_layer = False     # everything here is on the full-res UI layer

    def __init__(self, make_next_scene):
        """Build every Surface once.

        make_next_scene is a function that returns the scene to start
        (the play scene), called only when the player presses start.
        """
        self.make_next_scene = make_next_scene
        self.next_scene = None
        self.time = 0.0
        self.leaving = False
        self.leave_timer = 0.0

        self.background = load_scaled(UI_DIR / "title_background.png", height=UI_H)
        self.pan_travel = self.background.get_width() - UI_W
        self.logo = load_scaled(UI_DIR / "title_logo.png", width=LOGO_WIDTH)

        self.top_shade = vertical_shade(UI_W, 200 * S, 150, 0)
        self.bottom_shade = vertical_shade(UI_W, 190 * S, 0, 200)
        self.mists = [  # (surface, y, speed in px/s)
            (mist_band(UI_W * 2, 120 * S, 22, seed=1), 300 * S, 9.0 * S),
            (mist_band(UI_W * 2, 90 * S, 30, seed=2), 400 * S, 16.0 * S),
        ]
        self.glow_small = soft_glow(6 * S, GOLD)
        self.glow_big = soft_glow(11 * S, GOLD)
        rng = random.Random(7)
        self.motes = [Mote(rng) for _ in range(MOTE_COUNT)]

        prompt_font = pygame.font.Font(None, 34 * S)
        glyph_font = pygame.font.Font(None, 30 * S)
        credit_font = pygame.font.Font(None, 24 * S)
        self.prompt_pad = compose_prompt(prompt_font, xbox_a_glyph(glyph_font, 32 * S))
        self.prompt_keys = compose_prompt(prompt_font, key_cap_glyph(glyph_font, "SPACE"))
        self.credit = text_with_shadow(credit_font, f"Made with love by {DEVELOPER}", MIST)

        self.fade = pygame.Surface((UI_W, UI_H))
        self.fade.fill((0, 0, 0))
        self.pad_connected = False

    # -- update --------------------------------------------------------------

    def frame_update(self, inp, frame_dt):
        """Animate, and start the game on Jump / Confirm."""
        self.time += frame_dt
        self.pad_connected = bool(inp.controllers or inp.joysticks)
        for mote in self.motes:
            mote.update(frame_dt)

        if self.leaving:
            self.leave_timer += frame_dt
            if self.leave_timer >= FADE_OUT:
                self.next_scene = self.make_next_scene()
        elif self.time > INPUT_DELAY and inp.frame_pressed & {"jump", "confirm"}:
            self.leaving = True

    # -- draw ----------------------------------------------------------------

    def draw_ui(self, ui, alpha):
        """All layers, back to front (see the module docstring)."""
        surface = ui.surface              # full-resolution pixels
        t = self.time
        pan = -self.pan_travel * (1 - cos(2 * pi * t / PAN_PERIOD)) / 2
        surface.blit(self.background, (round(pan), 0))

        for band, y, speed in self.mists:
            x = -((t * speed) % UI_W)
            surface.blit(band, (round(x), y))

        for mote in self.motes:
            x, y = mote.position()
            glow = self.glow_big if mote.big else self.glow_small
            r = glow.get_width() // 2
            surface.blit(glow, (round(x) - r, round(y) - r),
                         special_flags=pygame.BLEND_ADD)

        surface.blit(self.top_shade, (0, 0))
        surface.blit(self.bottom_shade, (0, UI_H - self.bottom_shade.get_height()))

        bob = sin(t * 1.2) * 3 * S
        surface.blit(self.logo, ((UI_W - self.logo.get_width()) // 2,
                                 round(LOGO_TOP + bob)))

        self._draw_prompt(surface, t)
        self._draw_credit(surface)

        fade = self._fade_alpha()
        if fade > 0:
            self.fade.set_alpha(fade)
            surface.blit(self.fade, (0, 0))

    def _draw_prompt(self, surface, t):
        """The start prompt, pulsing (faster once pressed)."""
        prompt = self.prompt_pad if self.pad_connected else self.prompt_keys
        if self.leaving:
            prompt.set_alpha(255 if int(self.leave_timer * 16) % 2 else 120)
        else:
            prompt.set_alpha(round(150 + 105 * (0.5 + 0.5 * sin(t * 3.0))))
        surface.blit(prompt, prompt.get_rect(center=(UI_W // 2, 412 * S)))

    def _draw_credit(self, surface):
        """'A game by ...' between two thin gold rules at the bottom."""
        rect = self.credit.get_rect(center=(UI_W // 2, UI_H - 30 * S))
        surface.blit(self.credit, rect)
        y = rect.centery
        pygame.draw.line(surface, GOLD_DARK,
                         (rect.left - 70 * S, y), (rect.left - 14 * S, y), S)
        pygame.draw.line(surface, GOLD_DARK,
                         (rect.right + 12 * S, y), (rect.right + 68 * S, y), S)

    def _fade_alpha(self):
        """Black overlay alpha: fading in at start, out when leaving."""
        if self.leaving:
            return round(255 * min(self.leave_timer / FADE_OUT, 1.0))
        if self.time < FADE_IN:
            return round(255 * (1 - self.time / FADE_IN))
        return 0

    def debug_lines(self):
        """Title state for the F3 overlay."""
        return [f"title: t={self.time:5.1f}s leaving={self.leaving} "
                f"pad={self.pad_connected} motes={len(self.motes)}"]
