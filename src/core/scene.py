"""
Scene interface: what the game loop asks of every screen.

The screens and how they connect (src/ui/menus.py has the full diagram):
splash -> title -> main menu -> play <-> pause / map -> results ->
name entry -> high scores -> main menu.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""


class Scene:
    """Base class. The loop calls these methods in this order each frame.

    To change screens, a scene sets next_scene; the loop switches to it at
    the end of the frame. Setting quit_requested closes the game.
    """

    next_scene = None
    quit_requested = False
    uses_world_layer = True      # False: the screen is UI only (menus, title)
    music = None                 # track name to play; None keeps the current one

    def handle_event(self, event, inp):
        """One pygame event (after the InputMapper has seen it)."""

    def frame_update(self, inp, frame_dt):
        """Once per rendered frame: UI-rate logic (menus, dev keys)."""

    def fixed_update(self, step_input, dt):
        """Zero or more times per frame at the fixed physics rate."""

    def draw(self, surface, alpha):
        """Draw the WORLD layer (960x540); alpha in [0, 1) interpolates
        between steps."""

    def draw_ui(self, ui, alpha):
        """Draw the UI layer (full resolution) through a UiLayer."""

    def debug_lines(self):
        """Lines of text for the F3 overlay."""
        return []
