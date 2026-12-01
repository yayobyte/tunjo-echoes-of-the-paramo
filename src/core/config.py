"""
Global constants: resolution, timing, tile size, paths and the base palette.

Every module imports its numbers from here, so tuning the game never means
hunting for magic numbers.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from pathlib import Path

GAME_TITLE = "Tunjo: Echoes of the Páramo"

# --- Display -----------------------------------------------------------------
VIEW_W = 640              # the view of the WORLD, in world pixels (physics, rooms,
VIEW_H = 360              # camera and Tiled all use world pixels)
WORLD_SCALE = 3           # screen pixels per world pixel: the world is DRAWN at
                          # 1920x1080, every shape rasterized at this scale
                          # (src/raster/hires.py), not scaled up afterwards
INTERNAL_W = 960          # UI design units: screens are laid out in 960x540
INTERNAL_H = 540          # coordinates, whatever the world's view size
UI_SCALE = 2              # the UI layer (text, HUD, menus, title art) is drawn
UI_W = INTERNAL_W * UI_SCALE      # at full 1920x1080, so it stays sharp
UI_H = INTERNAL_H * UI_SCALE
WORLD_TO_UI = INTERNAL_W / VIEW_W  # a world screen point -> UI design units (1.5)
FPS_CAP = 120             # render cap; vsync usually limits it first

# --- Timing ------------------------------------------------------------------
PHYSICS_HZ = 120                  # fixed physics rate (steps per second)
STEP = 1.0 / PHYSICS_HZ           # seconds per physics step
MAX_FRAME_TIME = 0.25             # clamp after a hitch: avoids a "spiral of death"

# --- World -------------------------------------------------------------------
TILE = 24                 # tile size in pixels (26.7 x 15 tiles per screen)

# --- Paths -------------------------------------------------------------------
GAME_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = GAME_ROOT / "data"
BINDINGS_FILE = DATA_DIR / "bindings.json"

# --- Palette (cold páramo + gold as the only warm accent) ---------------------
SKY_TOP = (18, 28, 52)
SKY_BOTTOM = (70, 104, 120)
ROCK = (46, 58, 66)
ROCK_EDGE = (92, 118, 104)        # mossy lip on exposed top edges
PLANK = (120, 98, 70)
GOLD = (232, 186, 74)
GOLD_DARK = (150, 104, 38)
MIST = (190, 205, 210)
TEXT_DIM = (150, 170, 178)
