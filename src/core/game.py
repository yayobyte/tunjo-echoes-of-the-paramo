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

Screens: the active scene sets `next_scene` to switch screens (title, menus,
play, pause, map, results...) and `quit_requested` to close the game. Esc /
Start are handled by the scenes (pause, back), not here.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import time

import pygame

from src.core.assets import AssetCache
from src.core.config import (BINDINGS_FILE, FPS_CAP, GAME_TITLE, INTERNAL_H,
                             INTERNAL_W, MAX_FRAME_TIME, STEP)
from src.core.debug import DebugOverlay
from src.core.input import InputMapper


class Game:
    """Window, input, the active scene and the main loop."""

    def __init__(self, windowed):
        """Open the window (fullscreen unless windowed) and the input."""
        pygame.init()
        flags = pygame.SCALED | (0 if windowed else pygame.FULLSCREEN)
        self.window = pygame.display.set_mode((INTERNAL_W, INTERNAL_H), flags, vsync=1)
        pygame.display.set_caption(GAME_TITLE)
        # For tunjo.sh's launch log: when the game's window actually exists.
        print(f"[game {time.strftime('%H:%M:%S')}] window open "
              f"(video driver: {pygame.display.get_driver()})", flush=True)
        pygame.mouse.set_visible(windowed)
        self.clock = pygame.time.Clock()
        self.input = InputMapper(BINDINGS_FILE)
        self.debug = DebugOverlay()
        self.assets = AssetCache()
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

                accumulator += self.frame_dt
                while accumulator >= STEP:
                    self.scene.fixed_update(self.input.take_step_input(), STEP)
                    accumulator -= STEP

                self.scene.draw(self.window, accumulator / STEP)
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
        return lines + self.scene.debug_lines() + self.input.describe()
