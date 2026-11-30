"""
Update screen: shown by tunjo.sh while it pulls the latest version from
GitHub and checks the Python dependencies, so a slow network shows a
"Updating..." screen instead of a black screen (or nothing at all in
Steam's Game Mode, where the terminal is invisible).

How it talks to tunjo.sh: the script appends lines "kind|message" to a
status file whose path is the first argument.
    status|<message>   work in progress: the message is shown
    done|<message>     finished: the message stays for HOLD_TIME, then
                       this window closes and the script launches the game
The window never blocks the update. If it can't open, or the player closes
it, tunjo.sh carries on. It also closes itself after GIVE_UP seconds.

It imports nothing from src/ except the midpoint circle (for the spinner
dots), and loads its images at start-up, before git starts changing files.

Usage (normally only from tunjo.sh):
    python update_screen.py <status file> [--windowed]

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import sys
import time
from math import cos, pi, sin
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(GAME_DIR))

# Smooth fitting when the window is smaller than 1920x1080 (see core/game.py).
import os  # noqa: E402

os.environ.setdefault("SDL_RENDER_SCALE_QUALITY", "linear")

import pygame  # noqa: E402

from src.raster.circle import disc_spans  # noqa: E402
from src.raster.paint import fill_disc_spans  # noqa: E402

W, H = 1920, 1080         # full resolution, like the game's UI layer: sharp text
GOLD = (232, 186, 74)
TEXT = (236, 232, 220)
DIM = (150, 170, 178)
HOLD_TIME = 1.2          # s the final message stays on screen
GIVE_UP = 150.0          # s; tunjo.sh's own timeouts end well before this
DOTS = 10
SPIN_RADIUS = 40
DOT_RADIUS = 8


def load_background():
    """The title painting, darkened; a plain dark gradient if it's missing."""
    try:
        image = pygame.image.load(str(GAME_DIR / "assets" / "ui" / "title_background.png"))
        w, h = image.get_size()
        image = pygame.transform.smoothscale(image, (round(w * H / h), H)).convert()
        background = image.subsurface(((image.get_width() - W) // 2, 0, W, H)).copy()
        background.fill((80, 84, 96), special_flags=pygame.BLEND_RGB_MULT)
        return background
    except (pygame.error, FileNotFoundError, ValueError):
        background = pygame.Surface((W, H))
        for y in range(H):
            k = y / H
            background.fill((round(14 + 30 * k), round(20 + 40 * k), round(36 + 40 * k)),
                            (0, y, W, 1))
        return background


def load_logo():
    """The title logo scaled to 800 px wide, or None."""
    try:
        logo = pygame.image.load(str(GAME_DIR / "assets" / "ui" / "title_logo.png"))
        w, h = logo.get_size()
        return pygame.transform.smoothscale(logo, (800, round(h * 800 / w))).convert_alpha()
    except (pygame.error, FileNotFoundError):
        return None


def make_dot(radius):
    """A small gold disc (midpoint circle spans) for the spinner."""
    dot = pygame.Surface((2 * radius + 1, 2 * radius + 1), pygame.SRCALPHA)
    fill_disc_spans(dot, disc_spans(radius, radius, radius), GOLD)
    return dot.convert_alpha()


def text(font, message, color):
    """Text with a soft shadow, rendered once per message."""
    front = font.render(message, True, color)
    back = font.render(message, True, (8, 10, 16))
    surface = pygame.Surface((front.get_width() + 4, front.get_height() + 4), pygame.SRCALPHA)
    surface.blit(back, (4, 4))
    surface.blit(front, (0, 0))
    return surface


def read_status(path):
    """Last (kind, message) written by tunjo.sh, or None."""
    try:
        lines = Path(path).read_text(encoding="utf-8").strip().splitlines()
    except OSError:
        return None
    if not lines or "|" not in lines[-1]:
        return None
    kind, message = lines[-1].split("|", 1)
    return kind, message


def log(message):
    """One line for tunjo.sh's launch log (stderr is copied there)."""
    print(f"[update_screen {time.strftime('%H:%M:%S')}] {message}", file=sys.stderr, flush=True)


def main():
    """Show the screen until tunjo.sh writes "done" (or the player closes it)."""
    started = time.perf_counter()
    log("started")
    status_path = sys.argv[1] if len(sys.argv) > 1 else ""
    windowed = "--windowed" in sys.argv
    pygame.init()
    flags = pygame.SCALED | (0 if windowed else pygame.FULLSCREEN)
    screen = pygame.display.set_mode((W, H), flags, vsync=1)
    log(f"window open after {time.perf_counter() - started:.1f} s "
        f"(video driver: {pygame.display.get_driver()})")
    pygame.display.set_caption("Tunjo: updating")
    pygame.mouse.set_visible(windowed)
    clock = pygame.time.Clock()

    background, logo = load_background(), load_logo()
    dot = make_dot(DOT_RADIUS)
    font, small = pygame.font.Font(None, 64), pygame.font.Font(None, 44)
    hint = text(small, "This can take a moment, depending on your internet connection.", DIM)
    current = ("status", "Checking GitHub for the latest version...")
    message = text(font, current[1], TEXT)
    elapsed, done_timer, poll = 0.0, None, 0.0
    seconds_shown, seconds_text = -1, None

    while elapsed < GIVE_UP:
        dt = clock.tick(60) / 1000.0
        elapsed += dt
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                log("closed by the player")
                return
        poll -= dt
        if poll <= 0:                                  # read the file 10 times/s
            poll = 0.1
            status = read_status(status_path)
            if status and status != current:
                current = status
                message = text(font, current[1], GOLD if current[0] == "done" else TEXT)
                if current[0] == "done":
                    done_timer = HOLD_TIME
        if done_timer is not None:
            done_timer -= dt
            if done_timer <= 0:
                log("finished: " + current[1])
                return

        screen.blit(background, (0, 0))
        if logo:
            screen.blit(logo, ((W - logo.get_width()) // 2, 80))
        cx, cy = W // 2, 660
        if current[0] != "done":
            # Spinner: DOTS dots on a circle; brightness trails the lead dot.
            lead = elapsed * 1.6 % 1.0 * DOTS
            for k in range(DOTS):
                angle = 2 * pi * k / DOTS - pi / 2
                behind = (lead - k) % DOTS
                dot.set_alpha(round(255 * max(0.15, 1 - behind / DOTS)))
                screen.blit(dot, (round(cx + SPIN_RADIUS * cos(angle)) - DOT_RADIUS,
                                  round(cy + SPIN_RADIUS * sin(angle)) - DOT_RADIUS))
            if int(elapsed) != seconds_shown:          # re-render once per second
                seconds_shown = int(elapsed)
                seconds_text = text(small, f"{seconds_shown} s", DIM)
            screen.blit(seconds_text, ((W - seconds_text.get_width()) // 2, cy + 180))
            screen.blit(hint, ((W - hint.get_width()) // 2, H - 100))
        screen.blit(message, ((W - message.get_width()) // 2, cy + 80))
        pygame.display.flip()
    log(f"gave up after {GIVE_UP:.0f} s without a final message")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except Exception as error:                      # never block the launch
        log(f"error: {error!r}")
    finally:
        pygame.quit()
