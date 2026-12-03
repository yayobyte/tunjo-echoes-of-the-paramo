"""
The new-ability screen: shown once, when Tunjo picks up the Condor Feather,
in place of the small message card, so the player learns the move before
playing on.

Like the map screen it is an overlay: the paused game behind, dimmed, a
soft dark backdrop that fades out toward its edges, a gold title and the
splash's ornament. Then:
- the painted Condor Feather (assets/items/condor_feather.png), on a
  soft gold glow;
- a large drawing of the double jump: the same drawing as the in-world
  hints (src/world/hints.make_double_jump_diagram), scaled up, so the
  player meets it again in the caves and the slopes;
- the instruction, with the Jump button of the device in use drawn in it
  (the controller's A or the Space key), and what the move is for;
- one button hint: A / Space (or Enter) to continue.

The screen ignores input for READY seconds after it opens, so a press that
was already under way (Tunjo jumping onto the feather) can't skip it.

Memory: everything is built once when the screen opens (the drawing and
the glow in the global cache); per frame it only blits.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import pygame

from src.core.config import GOLD, INTERNAL_W, UI_SCALE as S
from src.entities.sprites import painted_item
from src.fx.glow import draw_glow, make_glow
from src.ui.glyphs import rich_text
from src.ui.map_screen import BACKDROP, _backdrop
from src.ui.menus import MenuScene
from src.ui.splash import build_ornament
from src.ui.widgets import TEXT, TEXT_DIM, blit_center, text
from src.world.hints import DIAGRAM_H, DIAGRAM_W, make_double_jump_diagram

CX = INTERNAL_W // 2
READY = 0.5                      # s before Continue is accepted
DIAGRAM_SCALE = 2.2              # the hint's drawing, this much larger
DIAGRAM_COLOR = (236, 228, 200)  # warmer than the hint's pale line: a reward


class AbilityScene(MenuScene):
    """The Condor Feather's double jump, explained. Confirm continues."""

    hint_pairs = [("A", "Space", "continue")]

    def __init__(self, app, play):
        """play: the paused play scene (drawn behind, resumed after)."""
        super().__init__(app, underlay=play)
        self.play = play
        assets = app.assets
        self.backdrop = assets.get("map_backdrop", _backdrop, "global")
        self.ornament = assets.get("map_ornament", lambda: build_ornament(300), "global")
        self.diagram = assets.get("ability_diagram",
                                  lambda: make_double_jump_diagram(DIAGRAM_SCALE, DIAGRAM_COLOR),
                                  "global")
        feather = painted_item("condor_feather")
        self.feather = (pygame.transform.smoothscale(
            feather, (round(feather.get_width() * 0.8), round(feather.get_height() * 0.8)))
            if feather is not None else None)
        self.glow = assets.get(("glow_ui", 60), lambda: make_glow(60 * S, GOLD, 0.9, scale=1),
                               "global")
        inp = app.input
        self.how = rich_text("Press {jump}, then press {jump} again in the air", 30, TEXT, inp,
                             family="hint").copy()
        self.why = text("Reach higher ledges and cross wider gaps", 22, TEXT_DIM, family="hint")

    def on_input(self, inp, moved, confirm, back):
        """Continue (Confirm) once the screen has settled."""
        if self.time >= READY and confirm:
            self.next_scene = self.play

    def draw_ui(self, ui, alpha):
        """Frozen game, backdrop, title, feather, the drawing, the words."""
        self.draw_backdrop(ui)
        ui.blit(self.backdrop, (CX - BACKDROP[0] / 2, 270 - BACKDROP[1] / 2))
        blit_center(ui, text("Condor Feather", 34, GOLD), CX, 46)
        blit_center(ui, self.ornament, CX, 82)
        blit_center(ui, text("New ability: Double jump", 26, TEXT), CX, 100)
        top = 140
        if self.feather is not None:                  # the relic, glowing softly
            fx = CX - DIAGRAM_W * DIAGRAM_SCALE / 2 - 40
            fy = top + DIAGRAM_H * DIAGRAM_SCALE / 2
            draw_glow(ui.surface, self.glow, (fx * S, fy * S), scale=1)
            blit_center(ui, self.feather, fx, fy - self.feather.get_height() / S / 2)
        blit_center(ui, self.diagram, CX + 30, top)
        y = top + DIAGRAM_H * DIAGRAM_SCALE + 18
        blit_center(ui, self.how, CX, y)
        blit_center(ui, self.why, CX, y + self.how.get_height() / S + 10)
        if self.time >= READY:
            self.draw_hints(ui)

    def debug_lines(self):
        """The paused game's lines."""
        return ["screen: AbilityScene"] + self.play.debug_lines()
