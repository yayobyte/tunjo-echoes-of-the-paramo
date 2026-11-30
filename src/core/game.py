"""
Game loop with a fixed physics timestep.

Why fixed: physics that runs with whatever time a frame took behaves
differently on a 60 Hz Mac and a 120 Hz Ally X (jump heights change,
collisions get skipped after a hitch). Instead, real time is added to an
accumulator, and physics runs in exact steps of 1/120 s while enough time
has built up:

    accumulator += frame_time           (clamped to MAX_FRAME_TIME)
    while accumulator >= STEP:
        fixed_update(STEP); accumulator -= STEP
    alpha = accumulator / STEP          # fraction of a step left over
    draw(alpha)                         # interpolate positions by alpha

Rendering at any rate then shows smooth motion, and the simulation stays
deterministic.

Two layers per frame:
    1. the scene draws the WORLD into `canvas` (640x360): terrain, parallax,
       entities, particles. It is then tripled to 1920x1080 with nearest-
       neighbour scaling (an integer scale, so every pixel becomes the same
       3x3 block and the procedural pixel art stays crisp);
       High-resolution characters (sheets with a "resolution") are queued
       while the world is drawn and drawn onto the window right after the
       scale-up (src/core/animation.py, flush_hires);
    2. the scene draws the UI (text, HUD, menus, title art) straight onto
       the 1920x1080 window through a UiLayer (src/ui/widgets.py), so text
       and images keep their full resolution instead of being scaled up.
Screens without a world (menus, title) skip layer 1. pygame.SCALED then fits
the 1920x1080 window to the display (1:1 on the ROG Ally X).

Screens: the active scene sets `next_scene` to switch screens (title, menus,
play, pause, map, results...) and `quit_requested` to close the game. Esc /
Start are handled by the scenes (pause, back), not here.

Audio: every frame the AudioManager (src/audio/mixer.py) is told which
music the active scene wants (its `music` attribute; None keeps the
current track), and crossfades when that changes.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import os
import time

# pygame.SCALED fits the 1920x1080 frame to the display. pygame-ce does that
# with "nearest" sampling unless told otherwise; when the window is SMALLER
# than 1920x1080 (a laptop, a Mac in points) nearest drops whole rows and
# columns and text gets jagged edges. "linear" blends them instead. At 1:1
# (the ROG Ally X, fullscreen 1920x1080) it changes nothing, and the world
# layer is already tripled with nearest by our own code, so it stays crisp.
# An environment variable is used because SDL lets it override pygame's own
# default; it must be set before the window is created.
os.environ.setdefault("SDL_RENDER_SCALE_QUALITY", "linear")

import pygame  # noqa: E402

from src.audio.mixer import pre_init
from src.core.animation import flush_hires
from src.core.assets import AssetCache
from src.core.config import (BINDINGS_FILE, FPS_CAP, GAME_TITLE, MAX_FRAME_TIME,
                             STEP, UI_H, UI_W, VIEW_H, VIEW_W)
from src.core.debug import DebugOverlay
from src.core.input import InputMapper
from src.ui.widgets import UiLayer


def fit_window_to_desktop():
    """Development window: shrink it to fit a smaller desktop (a laptop).

    The game still draws at 1920x1080; pygame.SCALED scales it to the
    window. Only a window that doesn't fit is resized: to the largest
    16:9 size within 90% of the desktop.
    """
    try:
        desk_w, desk_h = pygame.display.get_desktop_sizes()[0]
        scale = min(1.0, 0.9 * desk_w / UI_W, 0.9 * desk_h / UI_H)
        if scale < 1.0:
            window = pygame.Window.from_display_module()
            window.size = (round(UI_W * scale), round(UI_H * scale))
            window.position = pygame.WINDOWPOS_CENTERED
    except (pygame.error, AttributeError, IndexError):
        pass                       # keep the default size


class Game:
    """Window, input, the active scene and the main loop."""

    def __init__(self, windowed):
        """Open the window (fullscreen unless windowed) and the input."""
        pre_init()                         # the mixer format, before pygame.init()
        pygame.init()
        flags = pygame.SCALED | (0 if windowed else pygame.FULLSCREEN)
        self.window = pygame.display.set_mode((UI_W, UI_H), flags, vsync=1)
        pygame.display.set_caption(GAME_TITLE)
        if windowed:
            fit_window_to_desktop()
        self.canvas = pygame.Surface((VIEW_W, VIEW_H)).convert()
        self.ui = UiLayer(self.window)
        # For tunjo.sh's launch log: when the game's window actually exists.
        print(f"[game {time.strftime('%H:%M:%S')}] window open "
              f"(video driver: {pygame.display.get_driver()})", flush=True)
        pygame.mouse.set_visible(windowed)
        self.clock = pygame.time.Clock()
        self.input = InputMapper(BINDINGS_FILE)
        self.debug = DebugOverlay()
        self.assets = AssetCache()
        self.audio = None                  # AudioManager, set by main.py
        self.scene = None
        self.running = True
        self.frame_dt = 0.0

    def run(self, scene):
        """Run the loop until the window closes or the player quits."""
        self.scene = scene
        accumulator = 0.0
        try:
            while self.running:
                self.frame_dt = min(self.clock.tick(FPS_CAP) / 1000.0, MAX_FRAME_TIME)
                self.process_events()
                self.scene.frame_update(self.input, self.frame_dt)
                if self.audio:
                    self.audio.update(self.scene.music)

                accumulator += self.frame_dt
                while accumulator >= STEP:
                    self.scene.fixed_update(self.input.take_step_input(), STEP)
                    accumulator -= STEP

                alpha = accumulator / STEP
                if self.scene.uses_world_layer:
                    self.scene.draw(self.canvas, alpha)
                    pygame.transform.scale(self.canvas, (UI_W, UI_H), self.window)
                    flush_hires(self.window)      # high-resolution characters
                self.scene.draw_ui(self.ui, alpha)
                self.debug.draw(self.window, self.frame_dt, self.debug_lines)
                pygame.display.flip()

                if self.scene.quit_requested:
                    self.running = False
                elif self.scene.next_scene is not None:
                    self.change_scene(self.scene.next_scene)
                    accumulator = 0.0
        finally:
            pygame.quit()

    def change_scene(self, scene):
        """Switch screens. Pending presses are dropped, so the press that
        left the old screen never reaches the new one (e.g. the A that
        starts the game does not also make Tunjo jump).

        The old scene's next_scene is reset, so a scene that is resumed
        later (the play scene after the pause menu) doesn't switch away
        again at once."""
        self.scene.next_scene = None
        self.scene = scene
        self.input.clear_presses()

    def process_events(self):
        """Feed events to the input mapper and the scene; handle global keys."""
        self.input.begin_frame()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            self.input.process_event(event)
            self.scene.handle_event(event, self.input)
        self.input.update()
        if "debug" in self.input.frame_pressed:
            self.debug.toggle()

    def set_fullscreen(self, fullscreen):
        """Switch between fullscreen and a window (Options screen)."""
        if bool(self.window.get_flags() & pygame.FULLSCREEN) != fullscreen:
            pygame.display.toggle_fullscreen()
        pygame.mouse.set_visible(not fullscreen)

    def debug_lines(self):
        """All overlay lines: timing, the scene's state, raw input."""
        lines = [f"fps={self.clock.get_fps():5.1f} frame={self.frame_dt * 1000:4.1f} ms"]
        audio = [self.audio.describe()] if self.audio else []
        return lines + self.scene.debug_lines() + audio + self.input.describe()
