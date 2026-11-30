"""
Menu screens: splash, main menu, pause, options, controls, credits and a
Yes/No confirmation. Every one works with the controller alone.

Screen flow (the scene state machine):

    splash -> title -> MAIN MENU
    MAIN MENU: New Game -> play           Continue -> play (at the last altar)
               Options / Controls / High Scores / Credits -> back to the menu
               Quit -> confirm -> close the game
    play: Pause -> PAUSE (Resume, Map, Options, Controls, Quit to menu ->
                           confirm -> MAIN MENU)
          Map -> MAP SCREEN -> play
          death -> wake at the last altar (inside play)
          temple gate -> RESULTS -> NAME ENTRY (if the score makes the top
                         10) -> HIGH SCORES -> MAIN MENU

Overlays (pause, map, options from pause, confirm) draw the scene below
them first, darkened, so the game stays visible and frozen behind them:
the paused scene gets no fixed_update, so its timer stops too.

Sound: full-screen menus ask for the "menu" music; overlays keep the
room's track playing. Moving, selecting and going back tick (ui_move,
ui_confirm, ui_back).

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import pygame

from src.core.config import GOLD, GOLD_DARK, INTERNAL_H, INTERNAL_W, UI_SCALE as S
from src.core.scene import Scene
from src.persistence.settings import VOLUME_STEPS
from src.raster.bezier import rasterize
from src.raster.paint import plot
from src.ui.widgets import (TEXT, TEXT_DIM, Menu, MenuItem, Nav, blit_center, dim_layer,
                            hints, logo, menu_background, panel, text)

CX = INTERNAL_W // 2
SELECT_BACK = [("A", "Enter", "select"), ("B", "Esc", "back")]


class MenuScene(Scene):
    """Base for menu screens: navigation, background or underlay, hints."""

    hint_pairs = SELECT_BACK

    def __init__(self, app, underlay=None):
        """underlay: a scene to draw (darkened) behind this one, or None."""
        self.app = app
        self.underlay = underlay
        self.nav = Nav()
        self.time = 0.0

    def frame_update(self, inp, frame_dt):
        """Navigation (with its menu ticks), then the screen's own logic."""
        self.time += frame_dt
        moved, confirm, back = self.nav.update(inp, frame_dt)
        audio = self.app.audio
        if audio:
            if back:
                audio.play("ui_back")
            elif confirm:
                audio.play("ui_confirm")
            elif moved:
                audio.play("ui_move")
        self.on_input(inp, moved, confirm, back)

    @property
    def music(self):
        """Full-screen menus play the menu track; overlays keep the room's."""
        return "menu" if self.underlay is None else None

    def on_input(self, inp, moved, confirm, back):
        """Override: react to this frame's navigation."""

    @property
    def uses_world_layer(self):
        """Only overlays need the world layer (the paused game behind them)."""
        return self.underlay is not None

    def draw(self, canvas, alpha):
        """World layer: the paused scene's world, if any."""
        if self.underlay is not None:
            self.underlay.draw(canvas, 1.0)

    def draw_backdrop(self, ui):
        """The paused scene's UI darkened, or the menu painting."""
        if self.underlay is not None:
            self.underlay.draw_ui(ui, 1.0)
            ui.blit(dim_layer(self.app.assets), (0, 0))
        else:
            ui.blit(menu_background(self.app.assets), (0, 0))

    def draw_hints(self, ui):
        """Button hints at the bottom, for the device in use."""
        blit_center(ui, hints(self.app.input, self.hint_pairs), CX, INTERNAL_H - 32)

    def debug_lines(self):
        """The screen's name for the F3 overlay."""
        return [f"screen: {type(self).__name__}"]


# -- splash ----------------------------------------------------------------------

class SplashScene(MenuScene):
    """A short course card before the title; any button skips it."""

    DURATION = 2.6
    FADE = 0.6

    def __init__(self, app, make_next):
        """make_next(): builds the next scene (the title)."""
        super().__init__(app)
        self.make_next = make_next
        self.ornament = self._ornament()

    @staticmethod
    def _ornament():
        """A symmetric gold flourish: two Bezier curves (built once, full res)."""
        s = pygame.Surface((300 * S, 24 * S), pygame.SRCALPHA)

        def p(x, y):
            return x * S, y * S
        plot(s, rasterize(p(150, 12), p(110, 0), p(60, 24), p(2, 12)), GOLD_DARK, 2)
        plot(s, rasterize(p(150, 12), p(190, 0), p(240, 24), p(298, 12)), GOLD_DARK, 2)
        return s.convert_alpha()

    def on_input(self, inp, moved, confirm, back):
        """Leave when time is up or on any button."""
        if self.time >= self.DURATION or (self.time > 0.3 and (confirm or back)):
            self.next_scene = self.make_next()

    def draw_ui(self, ui, alpha):
        """Centered text, fading in and out."""
        ui.fill((6, 8, 12))
        blit_center(ui, text("Universidad Tecnológica de Pereira  ·  Computación Gráfica",
                                  30, TEXT), CX, 200)
        blit_center(ui, self.ornament, CX, 240)
        blit_center(ui, text("Final project", 24, TEXT_DIM), CX, 276)
        blit_center(ui, text("Made with Python and pygame-ce", 22, TEXT_DIM), CX, 318)
        t = self.time
        fade = min(1.0, t / self.FADE, max(0.0, (self.DURATION - t) / self.FADE))
        if fade < 1:
            shade = round(255 * fade)
            ui.fill((shade, shade, shade), special_flags=pygame.BLEND_RGB_MULT)


# -- main menu -------------------------------------------------------------------

class MainMenuScene(MenuScene):
    """New Game, Continue, Options, Controls, High Scores, Credits, Quit."""

    def __init__(self, app):
        """Build the menu; Continue is greyed out without a save."""
        super().__init__(app)
        app.assets.unload("room")               # no room is loaded behind the menu
        self.menu = Menu([
            MenuItem("New Game", self.new_game),
            MenuItem("Continue", self.continue_game, enabled=app.saves.exists,
                     hint="Continues from the last altar you rested at"),
            MenuItem("Options", lambda: self.go(OptionsScene(app, back_to=self))),
            MenuItem("Controls", lambda: self.go(ControlsScene(app, back_to=self))),
            MenuItem("High Scores", self.high_scores),
            MenuItem("Credits", lambda: self.go(CreditsScene(app, back_to=self))),
            MenuItem("Quit", self.quit),
        ], size=30, spacing=38)

    def go(self, scene):
        """Switch to another screen."""
        self.next_scene = scene

    def new_game(self):
        """Start a run; if a save exists, say it will be replaced at the next rest."""
        if self.app.saves.exists():
            self.go(ConfirmScene(self.app, "Start a new game?",
                                 "Your saved game is replaced the next time you rest.",
                                 on_yes=self.start_new, back_to=self))
        else:
            self.start_new()

    def start_new(self):
        """The play scene with a fresh Progress."""
        from src.world.play_scene import PlayScene
        self.go(PlayScene(self.app, self.app.dev_room, self.app.dev_door))

    def continue_game(self):
        """The play scene at the saved altar, or a notice if the save is bad."""
        progress, error = self.app.saves.load()
        if progress is None:
            self.app.notices.append(error or "There is no saved game")
            return
        from src.world.play_scene import PlayScene
        self.go(PlayScene(self.app, progress=progress))

    def high_scores(self):
        """The top-10 table."""
        from src.ui.results import HighScoresScene
        self.go(HighScoresScene(self.app))

    def quit(self):
        """Ask before closing the game."""
        self.go(ConfirmScene(self.app, "Quit the game?", None, on_yes=self.close,
                             back_to=self))

    def close(self):
        """Close the game (called from the confirmation)."""
        self.quit_requested = True

    def on_input(self, inp, moved, confirm, back):
        """Move and select; Back moves to Quit."""
        self.menu.update(moved, confirm)
        if back:
            self.menu.index = len(self.menu.items) - 1

    def draw_ui(self, ui, alpha):
        """Painting, logo, menu panel, notices and hints."""
        ui.blit(menu_background(self.app.assets), (0, 0))
        image = logo(self.app.assets, 330)
        if image:
            blit_center(ui, image, CX, 18)
        top = 196
        ui.blit(panel(self.app.assets, 340, self.menu.height() + 36), (CX - 170, top - 20))
        self.menu.draw(ui, self.app.assets, CX, top)
        hint = self.menu.selected.hint
        if hint:
            blit_center(ui, text(hint, 20, TEXT_DIM), CX, top + self.menu.height() + 26)
        if self.app.notices:
            blit_center(ui, text(self.app.notices[-1], 20, (230, 160, 120)), CX,
                        INTERNAL_H - 60)
        self.draw_hints(ui)


# -- confirmation ------------------------------------------------------------------

class ConfirmScene(MenuScene):
    """A Yes/No question. No is selected first; Back means No."""

    def __init__(self, app, question, detail, on_yes, back_to, underlay=None):
        """on_yes(): what Yes does (it usually sets the caller's next_scene)."""
        super().__init__(app, underlay)
        self.question, self.detail = question, detail
        self.on_yes, self.back_to = on_yes, back_to
        self.menu = Menu([MenuItem("No", self.no), MenuItem("Yes", self.yes)],
                         size=30, spacing=40)

    def no(self):
        """Go back unchanged."""
        self.next_scene = self.back_to

    def yes(self):
        """Run the action; if it chose a screen, go there, else go back."""
        self.back_to.next_scene = None
        self.on_yes()
        if self.back_to.quit_requested:
            self.quit_requested = True
        else:
            self.next_scene = self.back_to.next_scene or self.back_to
            self.back_to.next_scene = None

    def on_input(self, inp, moved, confirm, back):
        """Yes/No; Back = No."""
        self.menu.update(moved, confirm)
        if back:
            self.no()

    def draw_ui(self, ui, alpha):
        """The question in a panel."""
        self.draw_backdrop(ui)
        ui.blit(panel(self.app.assets, 520, 230), (CX - 260, 150))
        blit_center(ui, text(self.question, 34, TEXT), CX, 180)
        if self.detail:
            blit_center(ui, text(self.detail, 22, TEXT_DIM), CX, 222)
        self.menu.draw(ui, self.app.assets, CX, 270)
        self.draw_hints(ui)


# -- pause -----------------------------------------------------------------------

class PauseScene(MenuScene):
    """In-game pause: the run's timer and the world are frozen."""

    def __init__(self, app, play):
        """play: the paused play scene, drawn behind and resumed later."""
        super().__init__(app, underlay=play)
        self.play = play
        self.menu = Menu([
            MenuItem("Resume", self.resume),
            MenuItem("Map", self.open_map),
            MenuItem("Options", lambda: self.go(OptionsScene(app, back_to=self, underlay=play))),
            MenuItem("Controls", lambda: self.go(ControlsScene(app, back_to=self,
                                                               underlay=play))),
            MenuItem("Quit to Menu", self.quit_to_menu),
        ], size=30, spacing=40)

    def go(self, scene):
        """Switch to another screen."""
        self.next_scene = scene

    def resume(self):
        """Back to the game."""
        self.go(self.play)

    def open_map(self):
        """The map screen, returning to the game."""
        from src.ui.map_screen import MapScene
        self.go(MapScene(self.app, self.play))

    def quit_to_menu(self):
        """Ask first: progress since the last rest is lost."""
        self.go(ConfirmScene(self.app, "Quit to the main menu?",
                             "Progress since your last rest at an altar is lost.",
                             on_yes=self.to_menu, back_to=self, underlay=self.play))

    def to_menu(self):
        """Leave the run (called from the confirmation)."""
        self.next_scene = MainMenuScene(self.app)

    def on_input(self, inp, moved, confirm, back):
        """Pause or Back resumes."""
        self.menu.update(moved, confirm)
        if back or "pause" in inp.frame_pressed:
            self.resume()

    def draw_ui(self, ui, alpha):
        """The frozen game, darkened, with the menu."""
        self.draw_backdrop(ui)
        ui.blit(panel(self.app.assets, 320, 310), (CX - 160, 110))
        blit_center(ui, text("Paused", 40, GOLD), CX, 130)
        self.menu.draw(ui, self.app.assets, CX, 186)
        self.draw_hints(ui)

    def debug_lines(self):
        """The paused game's lines."""
        return ["screen: PauseScene"] + self.play.debug_lines()


# -- options -----------------------------------------------------------------------

class OptionsScene(MenuScene):
    """Volumes, fullscreen and screen shake; saved when leaving."""

    hint_pairs = [("A", "Enter", "toggle"), ("Left / Right", "Left / Right", "adjust"),
                  ("B", "Esc", "back")]

    def __init__(self, app, back_to, underlay=None):
        """back_to: the screen to return to."""
        super().__init__(app, underlay)
        self.back_to = back_to
        self.saved_message = None
        s = app.settings

        def volume(name, label):
            return MenuItem(label,
                            value=lambda: self.bar(getattr(s, name)),
                            on_adjust=lambda step: self.set_volume(name, step))

        self.menu = Menu([
            volume("master_volume", "Master volume"), volume("music_volume", "Music volume"),
            volume("sfx_volume", "SFX volume"),
            MenuItem("Fullscreen", self.toggle_fullscreen,
                     value=lambda: "On" if s.fullscreen else "Off",
                     on_adjust=lambda step: self.toggle_fullscreen()),
            MenuItem("Screen shake", self.toggle_shake,
                     value=lambda: "On" if s.screen_shake else "Off",
                     on_adjust=lambda step: self.toggle_shake()),
            MenuItem("Back", self.leave),
        ], size=28, spacing=40)

    @staticmethod
    def bar(value):
        """A text bar for a 0..10 volume."""
        return "|" * value + "." * (VOLUME_STEPS - value) + f"  {value}"

    def set_volume(self, name, step):
        """Change one volume by a step, within 0..10."""
        value = getattr(self.app.settings, name) + step
        setattr(self.app.settings, name, max(0, min(VOLUME_STEPS, value)))
        if self.app.audio:
            self.app.audio.apply_settings(self.app.settings)     # heard at once

    def toggle_fullscreen(self):
        """Switch the display now."""
        s = self.app.settings
        s.fullscreen = not s.fullscreen
        self.app.game.set_fullscreen(s.fullscreen)

    def toggle_shake(self):
        """Screen shake on/off."""
        self.app.settings.screen_shake = not self.app.settings.screen_shake

    def leave(self):
        """Save and go back."""
        error = self.app.settings.save()
        if error:
            self.app.notices.append(f"Settings not saved: {error}")
        self.next_scene = self.back_to

    def on_input(self, inp, moved, confirm, back):
        """Adjust with Left/Right; Back saves and leaves."""
        self.menu.update(moved, confirm)
        if back:
            self.leave()

    def draw_ui(self, ui, alpha):
        """The options panel."""
        self.draw_backdrop(ui)
        ui.blit(panel(self.app.assets, 520, 320), (CX - 260, 90))
        blit_center(ui, text("Options", 40, GOLD), CX, 110)
        self.menu.draw(ui, self.app.assets, CX, 166)
        self.draw_hints(ui)


# -- controls ------------------------------------------------------------------------

class ControlsScene(MenuScene):
    """The controls, read from data/bindings.json (so it's never out of date)."""

    hint_pairs = [("B", "Esc", "back")]
    ROWS = [("Move", "move"), ("Jump (hold for higher)", "jump"),
            ("Attack", "attack"), ("Heal (hold)", "heal"), ("Rest at an altar", "up"),
            ("Map", "map"), ("Pause", "pause"), ("Menu: select", "confirm"),
            ("Menu: back", "back")]
    NOTES = ["Up + Attack: slash upward      Down + Attack in the air: pogo",
             "Down + Jump on a plank: drop through      Jump in mid-air: double jump "
             "(Condor Feather)"]

    def __init__(self, app, back_to, underlay=None):
        """back_to: the screen to return to."""
        super().__init__(app, underlay)
        self.back_to = back_to
        self.rows = [(label,) + app.input.action_names(action) for label, action in self.ROWS]

    def on_input(self, inp, moved, confirm, back):
        """Any back or confirm leaves."""
        if back or confirm:
            self.next_scene = self.back_to

    def draw_ui(self, ui, alpha):
        """Three columns: action, keyboard, controller."""
        self.draw_backdrop(ui)
        ui.blit(panel(self.app.assets, 760, 440), (CX - 380, 40))
        blit_center(ui, text("Controls", 40, GOLD), CX, 58)
        columns = (CX - 330, CX - 30, CX + 170)
        for x, title in zip(columns, ("Action", "Keyboard", "Controller")):
            ui.blit(text(title, 22, TEXT_DIM), (x, 104))
        for i, row in enumerate(self.rows):
            y = 132 + i * 30
            for x, value in zip(columns, row):
                ui.blit(text(value, 24, TEXT), (x, y))
        for i, note in enumerate(self.NOTES):
            blit_center(ui, text(note, 20, TEXT_DIM), CX, 412 + i * 22)
        self.draw_hints(ui)


# -- credits ---------------------------------------------------------------------------

class CreditsScene(MenuScene):
    """Who made what, the tools, and the cultural note."""

    hint_pairs = [("B", "Esc", "back")]

    def __init__(self, app, back_to):
        """back_to: the screen to return to."""
        super().__init__(app)
        self.back_to = back_to
        from src.ui.title_scene import DEVELOPER
        self.lines = [
            ("A game by", 22, TEXT_DIM), (DEVELOPER, 32, GOLD), ("", 10, TEXT),
            ("Computer Graphics (Computación Gráfica), UTP  ·  Unit 6 final project", 22, TEXT),
            ("", 10, TEXT),
            ("Code: Python and pygame-ce, with AI assistance from Claude Code (Anthropic)",
             22, TEXT),
            ("Rooms: Tiled  ·  Characters: Tripo AI and Blender  ·  Title art: Artlist AI",
             22, TEXT),
            ("All scenery is drawn in code with hand-written algorithms:", 22, TEXT),
            ("Bresenham, midpoint circle, cubic Bézier, scanline fill, value noise", 22, TEXT_DIM),
            ("", 10, TEXT),
            ("Inspired by the páramo and the Muisca golden figures (tunjos) of the Andes.",
             22, TEXT),
            ("The creatures and the story are original.", 22, TEXT_DIM),
            ("Full list of assets and licenses: assets/CREDITS.md", 20, TEXT_DIM),
        ]

    def on_input(self, inp, moved, confirm, back):
        """Any back or confirm leaves."""
        if back or confirm:
            self.next_scene = self.back_to

    def draw_ui(self, ui, alpha):
        """Centered lines on a panel."""
        ui.blit(menu_background(self.app.assets), (0, 0))
        ui.blit(panel(self.app.assets, 800, 430), (CX - 400, 50))
        blit_center(ui, text("Credits", 40, GOLD), CX, 68)
        y = 120
        for line, size, color in self.lines:
            if line:
                blit_center(ui, text(line, size, color), CX, y)
            y += size + 6
        self.draw_hints(ui)
