"""
Play scene (Phase 1): Tunjo in the movement test room.

It owns the room, the player and the camera, and runs them at the fixed
physics rate. Drawing order: sky (screen-fixed, cached), room tiles (cached,
scrolled by the camera), player.

Dev keys, active only while the F3 overlay is visible:
    F4  toggle the double jump (normally unlocked by the Condor Feather)
    F5  respawn at the start

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import pygame

from src.core.camera import Camera
from src.core.config import INTERNAL_H, INTERNAL_W, SKY_BOTTOM, SKY_TOP
from src.core.scene import Scene
from src.entities.player import Player
from src.world.test_room import build_test_room


def build_sky(width, height):
    """Vertical gradient, one Surface.fill per row, built once."""
    sky = pygame.Surface((width, height))
    for y in range(height):
        t = y / (height - 1)
        color = tuple(round(a + (b - a) * t) for a, b in zip(SKY_TOP, SKY_BOTTOM))
        sky.fill(color, (0, y, width, 1))
    return sky.convert()


class PlayScene(Scene):
    """Gameplay: room + player + camera."""

    def __init__(self, debug_overlay):
        """Build the room and place Tunjo and the camera at the spawn."""
        self.debug = debug_overlay
        self.room = build_test_room()
        self.player = Player(self.room.spawn)
        self.camera = Camera(INTERNAL_W, INTERNAL_H)
        self.camera.set_room(*self.room.grid.pixel_size)
        self.camera.snap_to(*self.player.body.center)
        self.sky = build_sky(INTERNAL_W, INTERNAL_H)
        self.steps_this_frame = 0

    def handle_event(self, event, inp):
        """Dev keys (only with the overlay open)."""
        if event.type != pygame.KEYDOWN or not self.debug.visible:
            return
        if event.key == pygame.K_F4:
            self.player.abilities ^= {"double_jump"}
        elif event.key == pygame.K_F5:
            self.player.respawn()
            self.camera.snap_to(*self.player.body.center)

    def frame_update(self, inp, frame_dt):
        """Reset the per-frame step counter shown in the overlay."""
        self.steps_this_frame = 0

    def fixed_update(self, step_input, dt):
        """One physics step: player, then camera."""
        self.steps_this_frame += 1
        self.player.step(dt, step_input, self.room.grid)
        cx, cy = self.player.body.center
        self.camera.update(dt, cx, cy, self.player.facing)

    def draw(self, surface, alpha):
        """Sky, the visible part of the room, then Tunjo."""
        surface.blit(self.sky, (0, 0))
        offset = self.camera.offset(alpha)
        surface.blit(self.room.surface, (0, 0),
                     pygame.Rect(offset, (INTERNAL_W, INTERNAL_H)))
        self.player.draw(surface, offset, alpha)

    def debug_lines(self):
        """Player and camera state for the overlay."""
        p, b = self.player, self.player.body
        return [
            f"state={p.state} facing={p.facing:+d} ground={b.on_ground}",
            f"pos=({b.x:7.1f},{b.y:7.1f}) vel=({b.vx:+7.1f},{b.vy:+7.1f})",
            f"coyote={max(p.coyote_timer, 0):.2f} buffer={max(p.buffer_timer, 0):.2f} "
            f"air_jumps={p.air_jumps} drop={p.drop_timer:.2f}",
            f"abilities={sorted(p.abilities) or '-'}  (F4 double jump, F5 respawn)",
            f"camera=({self.camera.cx:.0f},{self.camera.cy:.0f}) "
            f"steps/frame={self.steps_this_frame}",
        ]
