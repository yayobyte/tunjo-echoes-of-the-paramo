"""
Scene interface: what the game loop asks of every screen.

For now: title -> play scene. Phase 4 adds the full state machine:
menus, pause, map, results.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""


class Scene:
    """Base class. The loop calls these methods in this order each frame.

    To change screens, a scene sets next_scene; the loop switches to it at
    the end of the frame.
    """

    next_scene = None

    def handle_event(self, event, inp):
        """One pygame event (after the InputMapper has seen it)."""

    def frame_update(self, inp, frame_dt):
        """Once per rendered frame: UI-rate logic (menus, dev keys)."""

    def fixed_update(self, step_input, dt):
        """Zero or more times per frame at the fixed physics rate."""

    def draw(self, surface, alpha):
        """Draw the scene; alpha in [0, 1) interpolates between steps."""

    def debug_lines(self):
        """Lines of text for the F3 overlay."""
        return []
