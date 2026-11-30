# Tunjo: Echoes of the Páramo

A 2D Metroidvania vertical slice built in Python with pygame-ce for the Computer Graphics course (Computación Gráfica, Universidad Tecnológica de Pereira), Unit 6 final project. The course's assignment documents are in [docs/course/](docs/course/).

You play Tunjo, a small golden votive figure awakened at the edge of a drained sacred lagoon in the high Andean páramo. A grey mist is draining color and life from the land. To find its source, Tunjo has to climb to a sunken temple.

The design lives in [docs/GDD.md](docs/GDD.md).

> **Status:** Phase 4 of 8 (screens and persistence). The full game loop works: splash, title, main menu, pause, map, options, controls, credits, results, name entry and the top-10 table, with a save slot written at every altar. Text, HUD and menus are drawn at full 1920×1080. Art and audio arrive in Phase 5.
>
> Decisions, fixes and what is still unverified are recorded in [docs/DEVLOG.md](docs/DEVLOG.md).

---

## Install and run

Requirements: Python 3.12 or newer and `pygame-ce` 2.5.8.

```bash
# from the repository root
python3 -m venv .venv                          # once
.venv/bin/pip install -r requirements.txt
.venv/bin/python main.py --windowed            # development window
.venv/bin/python main.py                       # fullscreen
```

On the ROG Ally X (or any Linux), `./tunjo.sh` does all of this by itself: it creates `.venv` on the first launch, pulls the latest version, installs new dependencies when `requirements.txt` changes, and starts the game.

**Installing in Steam:** download only `tunjo.sh` into an empty folder and add it to Steam as a non-Steam game. Its first launch clones the game into that folder, installs it and adds the library art. The steps are in [docs/STEAM_INSTALL.md](docs/STEAM_INSTALL.md).

`pygame-ce` installs under its own name but is imported as `pygame`. Don't install classic `pygame` in the same environment.

## Folder map

| Folder | Contents |
| --- | --- |
| `main.py` | Entry point |
| `tunjo.sh`, `update_screen.py`, `steam_art.py` | Steam launcher and installer, its "Updating…" screen, and the Steam library art copier |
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
| `art_src/` | Source `.blend` files and the Steam library art (`steamgriddb/`); not loaded by the game |
| `docs/` | GDD, development log (`DEVLOG.md`), Steam install guide (`STEAM_INSTALL.md`), video script, and the course's assignment documents (`course/`) |

Settings, the save slot and high scores are **not** stored here. They go to the per-user data folder:

| System | Folder |
| --- | --- |
| macOS | `~/Library/Application Support/Tunjo/` |
| Linux / Bazzite | `~/.local/share/tunjo/` (or `$XDG_DATA_HOME/tunjo/`) |

It holds `settings.json`, `save.json` and `scores.json`. Files are written atomically (a temporary file, then a rename), so a crash never leaves one half-written. A damaged or hand-edited file is never fatal: the game falls back to defaults and says so in the main menu. Delete the folder to start completely fresh, or set `TUNJO_DATA_DIR` to use another folder.

## Controls

Keyboard and controller work at the same time. Bindings live in [data/bindings.json](data/bindings.json); edit that file to remap without touching code.

| Action | Keyboard | Controller (Xbox layout / ROG Ally X) |
| --- | --- | --- |
| Move | A / D or ← / → | Left stick or D-pad |
| Jump (hold for a higher jump) | Space | A |
| Drop through a one-way platform | S or ↓ + Space | Down + A |
| Attack (hold ↑ to slash up; hold ↓ in the air to pogo) | J | X |
| Heal (hold while standing: a gourd becomes 2 masks) | K | Y |
| Rest at a lit altar | W or ↑ beside it | Up |
| Map | M or Tab | View |
| Pause | Esc or P | Menu (Start) |
| Menus: select / back | Enter or Space / Esc | A / B |
| Debug overlay | F3 | — |

Every screen, including the name entry for high scores (an on-screen letter grid), works with the controller alone. The in-game **Controls** screen reads `bindings.json`, so it always matches.

**Dev keys** (only while the F3 overlay is open): **F4** toggles the double jump (normally unlocked by the Condor Feather), **F5** respawns, **F6** reloads the room, and **PageUp / PageDown** switch rooms.

The F3 overlay shows FPS, Tunjo's state, position, velocity and timers, and the **raw controller input**: the connected pad's name, the buttons pressed and the stick values. Use it on the ROG Ally X to check that every button arrives as expected.

## Editing rooms with Tiled

Rooms are made in [Tiled](https://www.mapeditor.org) (free). In Tiled you only draw **where things are**: the ground, platforms, spikes, doors, enemies and items. **All the art is generated by the game**: textured rock, moss and grass, frailejones, vines, parallax mountains, fog and glows. So a room is designed with simple boxes.

### Files in `niveles/`

| File | What it is |
| --- | --- |
| `world.json` | The room list, the starting room and each room's position on the map screen |
| `<room>.tmj` | One room (open these in Tiled) |
| `collision.tsj` + `collision.png` | Helper tileset with 3 tiles: **solid** (grey), **one-way** (plank) and **spike** (red) |

### Editing a room
1. Open the `.tmj` file in Tiled.
2. **Layer `collision`:** paint with the 3 helper tiles.
   - Solid tiles are ground and walls.
   - One-way platforms can be jumped through from below.
   - Spikes point away from the solid tile they sit on.
3. **Layer `objects`:** add rectangles or points and set their **Class** (called *Type* in older Tiled):

   | Class | Shape | Properties |
   | --- | --- | --- |
   | `player_spawn` | point (where the feet go) | — (only the start room needs one) |
   | `door` | rectangle **touching a room edge** | name = the door's id; `target_room`, `target_door` |
   | `enemy` | point | `kind` = crawler, flyer, toad or stone_condor |
   | `gold` | point | `amount` |
   | `altar` | point | optional `appears_after` = a boss kind (stays dark until it's beaten) |
   | `ability_pickup` | point | `kind` = double_jump or golden_heart; optional `appears_after` |
   | `breakable_wall` | rectangle over solid tiles | `hits` |
   | `glow` | rectangle | `radius`, `color` (e.g. `#3c8c82`) |
   | `gate` | rectangle | — |

4. **Map properties** (Map → Map Properties): `biome` (lagoon, paramo, cave, cliff, temple), `fog_level` (0–1), `music`, `title`.
5. Save, using **File → Save** (Tiled's own JSON format, `.tmj`).

### Rules the game checks at start-up
- Tiles are 24 × 24, and the map is not infinite.
- Every door points to a door that points back. If not, the game stops with a message naming the door, so a typo can't break the game later.
- **Side doors** sit on the left or right edge, covering the walkable opening.
- **Vertical links:** the upper room has a hole in its floor covered by a **one-way hatch**, with the door rectangle in the hole below the hatch. The lower room has an opening in its ceiling with the door rectangle there. Going down = Down + Jump on the hatch; going up = jump into the ceiling opening (Tunjo is launched up through the hatch).

### Testing a room straight away
The `--room` option skips the splash, title and menus and starts a new run in that room:
```bash
.venv/bin/python main.py --windowed --room fog_caves             # start in a room
.venv/bin/python main.py --windowed --room fog_caves --door down  # arrive through a door
```
While playing, press **F3** to open the overlay. Then:
- **F6** reloads the current room after you save it in Tiled;
- **PageUp / PageDown** jump between rooms;
- the overlay shows a labelled marker on every Tiled object, plus health, gold, deaths, score, entity counts and pool usage.

## Sprite pipeline (Tripo → Blender → sprite sheets)
*To be written in Phase 5.*

## Building for the ROG Ally X (Bazzite / Steam)
For now the game runs from source through `tunjo.sh`; see [docs/STEAM_INSTALL.md](docs/STEAM_INSTALL.md). The packaged build is *to be written in Phase 6.*

## Credits
See [assets/CREDITS.md](assets/CREDITS.md).

---

Tools / AI assistance: Python, pygame-ce, Tiled, Blender, Tripo AI. Code and documentation written with Claude Code (Claude Opus 5.5, Anthropic).
