"""
Tunjo: Echoes of the Páramo - entry point.

Usage:
    python main.py              # fullscreen (as on the ROG Ally X)
    python main.py --windowed   # window, for development

    python main.py --windowed --room fog_caves            # start in a room
    python main.py --windowed --room fog_caves --door down
    python main.py --debug      # start with the F3 overlay open (e.g. on the
                                # ROG Ally X, which has no F3 key: add
                                # --debug to the Steam launch options)

Esc (or Start on a controller) quits until the pause menu exists in
Phase 4. F3 shows the debug overlay and enables the dev keys.

Tools / AI assistance: Python 3, pygame-ce 2.5.8. Written with Claude Code
(Claude Opus 5.5, Anthropic).
"""

import argparse
import sys
from pathlib import Path

# Make "src" importable however the script is launched.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.core.config import GAME_TITLE  # noqa: E402
from src.core.game import Game  # noqa: E402
from src.ui.title_scene import TitleScene  # noqa: E402
from src.world.play_scene import PlayScene  # noqa: E402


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


def main():
    """Create the game and open the title screen, which starts the play scene."""
    args = parse_args()
    game = Game(windowed=args.windowed)
    game.debug.visible = args.debug
    game.run(TitleScene(lambda: PlayScene(game.debug, game.assets, args.room, args.door)))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
