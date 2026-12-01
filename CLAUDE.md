# CLAUDE.md: context for AI assistants in this repository

**Tunjo: Echoes of the Páramo** is a 2D Metroidvania vertical slice in Python and pygame-ce. It's the Unit 6 final project of the Computer Graphics course (Computación Gráfica, Universidad Tecnológica de Pereira). The author develops on macOS and plays on an ASUS ROG Ally X running Bazzite, launched from Steam as a non-Steam game.

Read these before working:
- [docs/DEVLOG.md](docs/DEVLOG.md): every decision so far, the fixes made in each phase, and what hasn't been verified. **Keep it updated** at the end of each piece of work.
- [docs/course/game-build-prompt.md](docs/course/game-build-prompt.md): the phased build spec (§7 lists the phases). Its paths say `unidad-6/game/`, which is the old location; the game is now at this repo's root.
- [docs/course/requirement.txt](docs/course/requirement.txt): the course rubric. [docs/GDD.md](docs/GDD.md): the design document.

## Working rules

1. **Phase by phase.** The game is built in the phases of the build prompt §7. Phases 0–7 are done. An art and audio upgrade followed in its own phases (`docs/art-audio-upgrade-prompt.md`, `docs/ART_AUDIO_BIBLE.md`), A–G, all done: painted backgrounds, a full-resolution world, every character's sprite from a Tripo model (`docs/tripo-prompts.md`), music and sound. Open: the Lagoon Toad's moves, the condor's phase-2 texture. Still the author's: the GDD's Word/PDF export, the video and the delivery date. After each phase, stop and report:
   - what changed;
   - a headless screenshot;
   - what to try by hand;
   - what couldn't be verified.

   Don't start the next phase until the author says "next phase".
2. **Everything in English:** code, comments, docstrings, UI text, docs. Spanish appears only in names that belong to the world or the university (páramo, frailejón, Universidad Tecnológica de Pereira), with correct accents.
3. **No automated test code in the repo.** Verify by running the game headless from a scratch folder outside the repo:
   - `SDL_VIDEODRIVER=dummy`, plus `TUNJO_DATA_DIR=<scratch folder>` so the author's saves are never touched;
   - scripted inputs and screenshots;
   - before delivering, run every changed file.
4. **Honesty:** never invent playtest results, timings or bugs the author didn't experience. Say plainly what was verified headless and what needs a real screen, controller or the Ally.
5. **AI disclosure:** every source file's header docstring ends with `Tools / AI assistance: written with Claude Code (<model>, Anthropic).`
6. **Do only what is asked.** Propose extras; don't implement them unasked.
7. **Git: the author commits and pushes.** Don't commit unless asked. The branch is `main`.
8. **Privacy:** keep the author's email out of files and requests. The developer name shown in the game is the `DEVELOPER` constant in `src/ui/title_scene.py`, which the author chose.
9. **The author's own files and edits are respected.** They wrote `src/ui/title_scene.py`, the Steam Grid DB art in `art_src/steamgriddb/` and the title images. If a change of theirs breaks a requirement, tell them instead of reverting it.

## Technical rules (graded or required by the course)

- **Stack:** Python 3.12+ and `pygame-ce==2.5.8` only (imported as `pygame`). No Pymunk, no pytmx; numpy only if justified. Run with `.venv/bin/python main.py --windowed`.
- **Hand-written algorithms** in `src/raster/`: Bresenham, midpoint circle, cubic Bézier, scanline polygon fill, value noise.
  - They must really be used in the game; each file says where.
  - Game art and UI shapes avoid `pygame.draw` and use these instead. The author's `title_scene.py` uses `pygame.draw`; that's accepted.
- **Hand-written physics:** AABB collision against the tile grid, resolved one axis at a time (`src/physics/`).
- **Memory management is graded:**
  - `AssetCache` scopes: "global" persists; "room" is unloaded on every room change;
  - pools for particles and projectiles;
  - `convert()` / `convert_alpha()` on every image;
  - no Surfaces or fonts created per frame;
  - the F3 overlay shows pool and cache usage.
- **Rendering: two layers** (`src/core/game.py`).
  - **World layer:** `scene.draw(window, alpha)` draws the world straight onto the 1920×1080 window, at full resolution (since the art upgrade's hi-res step; the pixel-art ×3 scale-up is gone).
    - The world is laid out in **world pixels**: a `VIEW_W`×`VIEW_H` (640×360) view, 24-px tiles; physics, the camera and Tiled use them. World code uses `VIEW_W/H`, never `INTERNAL_W/H`.
    - Every piece of world art is built at `WORLD_SCALE` (3) screen pixels per world pixel: generators keep world-pixel geometry and draw through `src/raster/hires.py` (polygon, disc, ring, line, curve, rect), which rasterizes it at 3× with the hand-written algorithms.
    - Positions on screen are `(world − camera) × WORLD_SCALE`; the camera offset is snapped to screen pixels.
    - Sprite-sheet characters are queued by `AnimationSet.draw` and drawn last, above the front fog (`flush_hires` in `src/core/animation.py`); code-drawn placeholders are drawn in place.
  - **UI layer:** `scene.draw_ui(ui, alpha)` draws text, HUD, menus and title art at full 1920×1080.
  - UI code is laid out in **design units** (960×540 coordinates, `INTERNAL_W/H`); a world screen point becomes design units with `WORLD_TO_UI` (1.5). `UiLayer` multiplies positions by `UI_SCALE` (2). Everything built for the UI (`widgets.text`, `panel`, `diamond`, HUD sprites) is rendered at 2×. Use `ui_size(image)` for an image's size in design units.
  - Menu and title screens set `uses_world_layer = False`.
- **Scenes** (`src/core/scene.py`):
  - methods: `handle_event`, `frame_update` (UI rate), `fixed_update` (physics at 120 Hz), `draw`, `draw_ui`, `debug_lines`;
  - switching screens: set `next_scene`; closing the game: set `quit_requested`;
  - services (world, settings, saves, scores, assets, input) come through `App` (`src/core/app.py`).
- **Sprites:** creatures are `AnimationSet`s (`src/core/animation.py`), loaded from `assets/sprites/<name>/<name>.json` (made by `tools/render_sprites.py` + `tools/pack_sheets.py`) or the code-drawn placeholder. New art must need no code changes.
- **Feel and sound:** rules report cue names; `src/world/feedback.py` maps them to a sound, shake and hit-stop. `AudioManager` (`src/audio/mixer.py`) is the only code that touches `pygame.mixer`.
- **Input:** actions only, never raw keys. The bindings are in `data/bindings.json`. Every screen must work with the controller alone.
- **Persistence** (`src/persistence/`):
  - JSON in the per-user data folder, never in the repo: `~/Library/Application Support/Tunjo` on macOS, `~/.local/share/tunjo` on Linux;
  - writes are atomic (temporary file, then `os.replace`);
  - a bad file falls back to defaults with a notice, never a crash.
- **Rooms:**
  - Tiled JSON in `niveles/` is the source of truth, read by our own loader;
  - room art is generated in code from the collision layer;
  - `--room <id> [--door <name>]` starts a run straight in a room.
- **Performance target:** a steady 60 FPS on the Ally X. Heavy work happens at load time, into cached Surfaces.

## Running and deploying

- **Mac:**
  ```bash
  .venv/bin/python main.py --windowed [--room fog_caves] [--debug]
  ```
  `--debug` opens the F3 overlay at start. With the overlay open, the dev keys are: F4 toggles the double jump, F5 respawns, F6 reloads the room, PageUp/PageDown switch rooms.
- **Ally X:** Steam runs `tunjo.sh`. On each launch it:
  1. **install mode:** if `tunjo.sh` was downloaded on its own (no `main.py` next to it), it clones the repo into its own folder (which must hold nothing else), so it becomes the repo's `tunjo.sh`;
  2. creates `.venv` on a fresh clone;
  3. runs `git pull --ff-only` while `update_screen.py` shows "Updating…";
  4. runs `pip install -r requirements.txt` when that file changed;
  5. runs `steam_art.py`, which copies `art_src/steamgriddb/` into Steam's `grid/` folder for this shortcut (standard library only; reads `shortcuts.vdf`, never writes it);
  6. starts the game.

  So **adding a dependency means adding it to `requirements.txt`.** Renaming or moving the art in `art_src/steamgriddb/` means updating `ART` in `steam_art.py`. The launch log is at `~/.local/state/tunjo/launch.log`. The end-user steps are in [docs/STEAM_INSTALL.md](docs/STEAM_INSTALL.md); keep it in sync with `tunjo.sh`.
- **Packaged build:** `tools/build.sh` (PyInstaller `--onedir`, Linux and macOS) bundles `main.py` + `assets/`, `niveles/`, `data/` into `dist/Tunjo/` (and `dist/Tunjo.app` on macOS). Everything the game reads at run time must be under one of those folders and found through `GAME_ROOT`; a new data folder needs a new `--add-data` line. On the Ally it's built in a distrobox of Bazzite's Fedora version. Steps, Steam Input checklist and the macOS guide: [docs/BUILD.md](docs/BUILD.md).
- **Windows download:** `.github/workflows/windows-build.yml` (GitHub Actions, on `v*` tags or by hand) builds `Tunjo.exe` with the same data folders as `tools/build.sh`, start-tests it headless, zips it with a README and attaches it to the release. Keep its `--add-data` lines in step with `tools/build.sh`.
- **Windows:** `install.ps1` (run as a one-liner: `irm …/install.ps1 | iex`) installs Git/Python with winget, clones into `%LOCALAPPDATA%\Programs\Tunjo`, builds `.venv` and adds shortcuts that run `tunjo.ps1`, the Windows twin of `tunjo.sh` (same update steps, log in `%LOCALAPPDATA%\Tunjo\launch.log`). Keep both `.ps1` files ASCII-only and Windows PowerShell 5.1 compatible, and change `tunjo.sh` and `tunjo.ps1` together. Steps in [docs/WINDOWS_INSTALL.md](docs/WINDOWS_INSTALL.md).
