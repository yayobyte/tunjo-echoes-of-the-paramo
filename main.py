"""
Tunjo: Echoes of the Páramo - entry point.

Usage:
    python main.py              # fullscreen (unless turned off in Options)
    python main.py --windowed   # window, for development

    python main.py --windowed --room fog_caves            # dev: skip the menus and
    python main.py --windowed --room fog_caves --door down  # start a run in a room
    python main.py --debug      # start with the F3 overlay open (e.g. on the
                                # ROG Ally X, which has no F3 key: add
                                # --debug to the Steam launch options)

Screens: splash -> title -> main menu -> play (see src/ui/menus.py).
Esc / Start pauses during play. F3 shows the debug overlay and enables the
dev keys.

Saved data (settings, save slot, high scores) lives in the user data
folder, not here: see src/persistence/storage.py.

Tools / AI assistance: Python 3, pygame-ce 2.5.8. Written with Claude Code
(Claude Opus 5.5, Anthropic).
"""

import argparse
import sys
from pathlib import Path

# Make "src" importable however the script is launched.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.audio.mixer import AudioManager  # noqa: E402
from src.core.app import App  # noqa: E402
from src.core.config import GAME_ROOT, GAME_TITLE  # noqa: E402
from src.core.game import Game  # noqa: E402
from src.persistence.save_slot import SaveSlot  # noqa: E402
from src.persistence.scores import HighScores  # noqa: E402
from src.persistence.settings import load_settings  # noqa: E402
from src.ui.menus import MainMenuScene  # noqa: E402
from src.ui.splash import SplashScene  # noqa: E402
from src.ui.title_scene import TitleScene  # noqa: E402
from src.world.play_scene import PlayScene  # noqa: E402
from src.world.tiled import RoomFormatError  # noqa: E402
from src.world.world import World  # noqa: E402


def parse_args():
    """Command-line options."""
    parser = argparse.ArgumentParser(description=GAME_TITLE)
    parser.add_argument("--windowed", action="store_true",
                        help="run in a window instead of fullscreen")
    parser.add_argument("--room", help="dev: start in this room (id from niveles/world.json)")
    parser.add_argument("--door", help="dev: arrive through this door of --room")
    parser.add_argument("--debug", action="store_true",
                        help="start with the debug overlay (F3) open")
    return parser.parse_args()


def load_world():
    """Read world.json and check every door once, at start-up."""
    world = World(GAME_ROOT / "niveles")
    problems = world.validate()
    if problems:
        raise RoomFormatError("world.json / door errors:\n  " + "\n  ".join(problems))
    return world


def main():
    """Load settings and data, open the window, and run the first screen."""
    args = parse_args()
    settings, settings_error = load_settings()
    world = load_world()
    game = Game(windowed=args.windowed or not settings.fullscreen)
    game.audio = AudioManager(settings)
    game.debug.visible = args.debug
    app = App(game=game, world=world, settings=settings, saves=SaveSlot(world.rooms),
              scores=HighScores(), dev_room=args.room, dev_door=args.door)
    app.notices.extend(m for m in (settings_error, app.scores.message) if m)

    if args.room:                                  # dev shortcut: straight into a room
        first = PlayScene(app, args.room, args.door)
    else:
        first = SplashScene(app, lambda: TitleScene(lambda: MainMenuScene(app)))
    game.run(first)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
