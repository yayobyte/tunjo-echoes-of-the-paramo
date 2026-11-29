# Tunjo: Echoes of the Páramo

A 2D Metroidvania vertical slice built in Python with pygame-ce for the Computer Graphics course (UTP), Unidad 6 final project.

You play Tunjo, a small golden votive figure awakened at the edge of a drained sacred lagoon in the high Andean páramo. A grey mist is draining color and life from the land. To find its source, Tunjo has to climb to a sunken temple.

The design lives in [docs/GDD.md](docs/GDD.md).

> **Status:** Phase 1 of 8 (movement feel). Tunjo runs and jumps through a movement test room, with keyboard or controller.

---

## Install and run

Requirements: Python 3.12 or newer and `pygame-ce` 2.5.8.

```bash
# from the repository root (it already has a .venv with pygame-ce)
.venv/bin/pip install -r unidad-6/game/requirements.txt
.venv/bin/python unidad-6/game/main.py --windowed   # development window
.venv/bin/python unidad-6/game/main.py              # fullscreen
```

`pygame-ce` installs under its own name but is imported as `pygame`. Don't install classic `pygame` in the same environment.

## Folder map

| Folder | Contents |
| --- | --- |
| `main.py` | Entry point |
| `src/core/` | Game loop, fixed timestep, scene machine, input mapping, camera, asset cache, pools |
| `src/raster/` | Hand-written graphics algorithms (Bresenham, midpoint circle, Bézier, scanline fill, noise) |
| `src/world/` | Tiled room loader, doors, auto-tiler, procedural terrain and backgrounds |
| `src/entities/` | Player, enemies, boss, projectiles, pickups, altars |
| `src/physics/` | Hand-written AABB physics against the tile grid |
| `src/fx/` | Particles, glows, screen shake, hit-stop, fog |
| `src/ui/` | HUD, menus, map, name entry |
| `src/persistence/` | Save slot, high scores, settings |
| `assets/` | Sprites, audio, fonts and `CREDITS.md` |
| `niveles/` | Rooms made in Tiled (JSON export) and the world graph |
| `data/` | Default settings and controller bindings |
| `tools/` | Blender sprite renderer and sheet packer |
| `art_src/` | Source `.blend` files (not loaded by the game) |
| `docs/` | GDD and video script |

Saved games and high scores are **not** stored here. They go to the per-user data folder: `~/Library/Application Support/` on macOS and `~/.local/share/` on Linux.

## Controls

Keyboard and controller work at the same time. Bindings live in [data/bindings.json](data/bindings.json); edit that file to remap without touching code.

| Action | Keyboard | Controller (Xbox layout / ROG Ally X) |
| --- | --- | --- |
| Move | A / D or ← / → | Left stick or D-pad |
| Jump (hold for a higher jump) | Space | A |
| Drop through a one-way platform | S or ↓ + Space | Down + A |
| Quit (until the pause menu exists, Phase 4) | Esc | Start |
| Debug overlay | F3 | — |

Attack, heal and map are already bound but do nothing until Phases 3–4.

**Dev keys** (only while the F3 overlay is open): **F4** toggles the double jump (normally unlocked by the Condor Feather), and **F5** respawns at the start.

The F3 overlay shows FPS, Tunjo's state, position, velocity and timers, and the **raw controller input**: the connected pad's name, the buttons pressed and the stick values. Use it on the ROG Ally X to check that every button arrives as expected.

### The test room (Phase 1)
A temporary playground, 3 screens wide, with one obstacle per mechanic, each labeled on the wall:
- ledges 2, 3 and 4 tiles high (4 is the highest single jump) and one of 6 tiles (double jump);
- a pit (falling in respawns you);
- a stack of one-way platforms;
- a low ceiling;
- a tall shaft whose last step needs the double jump.

The real rooms replace it in Phase 2.

## Editing rooms with Tiled
*To be written in Phase 2.*

## Sprite pipeline (Tripo → Blender → sprite sheets)
*To be written in Phase 5.*

## Building for the ROG Ally X (Bazzite / Steam)
*To be written in Phase 6.*

## Credits
See [assets/CREDITS.md](assets/CREDITS.md).

---

Tools / AI assistance: Python, pygame-ce, Tiled, Blender, Tripo AI. Code and documentation written with Claude Code (Claude Opus 5.5, Anthropic).
