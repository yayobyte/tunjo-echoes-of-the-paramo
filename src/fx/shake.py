"""
Screen shake driven by "trauma".

Hits add trauma (0..1), which drains at DECAY per second. The camera is
displaced by
    offset = MAX_OFFSET * trauma^2 * (2 n(t) - 1)       per axis
where n is the hand-written 1D value noise (src/raster/noise.py) sampled
at FREQUENCY per second, with a different seed for x and y. Squaring the
trauma makes small hits subtle and big ones violent, and noise moves
smoothly instead of jumping between random offsets like random() would.

The Options screen's "Screen shake" setting turns the displacement off
(trauma still drains, so turning it on later doesn't replay old hits).

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from src.core.config import WORLD_SCALE
from src.raster.noise import value_noise_1d

MAX_OFFSET = 7.0         # world px at full trauma (x3 on screen: about 21 px)
DECAY = 1.8              # trauma lost per second
FREQUENCY = 24.0         # noise samples per second


class ScreenShake:
    """Trauma that decays; offset() is added to the camera offset."""

    def __init__(self):
        """No trauma."""
        self.trauma = 0.0
        self.time = 0.0

    def add(self, amount):
        """A hit: more trauma, capped at 1."""
        self.trauma = min(1.0, self.trauma + amount)

    def update(self, dt):
        """Drain the trauma and advance the noise clock."""
        self.time += dt
        self.trauma = max(0.0, self.trauma - DECAY * dt)

    def offset(self, enabled=True):
        """(dx, dy) in world pixels, snapped to whole screen pixels; (0, 0)
        when disabled or calm."""
        if not enabled or self.trauma <= 0:
            return 0, 0
        amplitude = MAX_OFFSET * self.trauma * self.trauma
        t = self.time * FREQUENCY
        k = WORLD_SCALE
        return (round(amplitude * (2 * value_noise_1d(t, seed=17) - 1) * k) / k,
                round(amplitude * (2 * value_noise_1d(t, seed=29) - 1) * k) / k)
