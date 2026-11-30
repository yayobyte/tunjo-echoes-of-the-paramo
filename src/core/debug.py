"""
F3 debug overlay: FPS, physics steps, player state and raw controller input.

Rendering text allocates Surfaces, so the overlay only re-renders its text
10 times per second into one cached panel and blits that panel every frame.
The font is created once.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import pygame

REFRESH = 0.1                 # seconds between text refreshes
PANEL_COLOR = (0, 0, 0, 160)
TEXT_COLOR = (220, 235, 240)
LINE_HEIGHT = 30              # the overlay is drawn on the 1920x1080 layer


class DebugOverlay:
    """Semi-transparent text panel in the top-left corner."""

    def __init__(self):
        """Create the font once; the panel is built on first refresh."""
        self.visible = False
        self.font = pygame.font.Font(None, 32)
        self.panel = None
        self.timer = 0.0

    def toggle(self):
        """Show or hide the overlay."""
        self.visible = not self.visible
        self.timer = 0.0

    def draw(self, surface, frame_dt, lines_source):
        """Refresh the cached panel if due, then blit it.

        lines_source is a callable, so the text is only collected when the
        panel is actually rebuilt.
        """
        if not self.visible:
            return
        self.timer -= frame_dt
        if self.panel is None or self.timer <= 0:
            self.panel = self._render(lines_source())
            self.timer = REFRESH
        surface.blit(self.panel, (8, 8))

    def _render(self, lines):
        """Build the panel Surface for the given lines."""
        rendered = [self.font.render(line, True, TEXT_COLOR) for line in lines]
        width = max((r.get_width() for r in rendered), default=0) + 20
        panel = pygame.Surface((width, len(rendered) * LINE_HEIGHT + 14), pygame.SRCALPHA)
        panel.fill(PANEL_COLOR)
        for i, text in enumerate(rendered):
            panel.blit(text, (10, 7 + i * LINE_HEIGHT))
        return panel
