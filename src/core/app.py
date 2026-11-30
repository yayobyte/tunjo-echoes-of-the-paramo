"""
App: the services every screen needs, gathered in one place and passed to
each scene, so scenes don't reach for globals.

    game      the loop (fullscreen switch)
    audio     AudioManager (sound effects and music)
    debug     F3 overlay          assets    AssetCache
    input     InputMapper         world     the validated world graph
    settings  Settings            saves     the save slot
    scores    the top-10 table    notices   messages to show once in the
                                            main menu (e.g. a damaged file)
    dev_room / dev_door   the --room / --door command-line options

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from dataclasses import dataclass, field


@dataclass
class App:
    """Shared services (see the module docstring)."""

    game: object
    world: object
    settings: object
    saves: object
    scores: object
    notices: list = field(default_factory=list)
    dev_room: str = None
    dev_door: str = None

    @property
    def debug(self):
        """The F3 overlay."""
        return self.game.debug

    @property
    def audio(self):
        """The AudioManager."""
        return self.game.audio

    @property
    def assets(self):
        """The AssetCache."""
        return self.game.assets

    @property
    def input(self):
        """The InputMapper."""
        return self.game.input
