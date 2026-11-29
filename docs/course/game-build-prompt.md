# Prompt: build "Tunjo: Echoes of the Páramo" (Pygame Metroidvania vertical slice)

> Paste everything below the line into Claude Code, opened at the repository root.
> Work goes one phase at a time. After each phase, test the game, then reply "next phase" or ask for changes.

---

You are helping me build my final project for the Computer Graphics course at UTP. It's a 2D **Metroidvania vertical slice** in **Python + pygame-ce**, with a hand-crafted, atmospheric look. I'm building it solo. I develop on macOS, and I'd like it to run on my **ASUS ROG Ally X running Bazzite (SteamOS-like)** with a controller.

## 0. Read first

1. `unidad-6/requirement.txt`: the assignment, deliverables and rubric. Every requirement there must be met.
2. `unidad-6/gdd_template.txt`: the section list of the Game Design Document (GDD) I must hand in.
3. `unidad-6/game-prep-checklist.md`: my decisions (scope, room map, asset pipeline, tools).
4. `unidad-6/documentation.txt`: the course guide (≈8,000 lines). **Don't read it all.** Grep it. The useful parts are:
   - chapter 7: levels as data and room transitions;
   - chapter 8: screen state machine, pause, persistence, atomic JSON writes, top-10 scores;
   - chapter 9: audio mixer and channels.
   Follow its ideas where they fit, but **we diverge on purpose** (see §3).
5. `CLAUDE.md` at the repo root. Its rules apply (do only what is asked, run before delivering, academic honesty, AI disclosure in file headers), **with one exception: this project is entirely in English.** That covers code, identifiers (snake_case, PEP 8), comments, docs and in-game text.

## 1. The game

- **Premise:** a high Andean páramo, inspired by Muisca imagery. A small golden votive figure, a *tunjo*, wakes at the edge of a drained sacred lagoon. A creeping grey mist ("the Hollow Fog") is draining color and life from the páramo. The tunjo climbs toward a sunken temple to find the source.
  - The world, creatures and story are **original**.
  - Don't reproduce any existing game's characters, art, names or levels.
  - Don't turn real deities into enemies.
- **Core verbs:** run, jump (variable height), melee slash (horizontal, upward, and downward "pogo" in the air), take damage with knockback and invulnerability frames, heal at a cost, rest at altars (save point and respawn).
- **Ability gate:** the **Condor Feather (double jump)**, earned by freeing the corrupted stone condor (mini-boss). It opens the tall shaft in room 2.
- **Rooms (about 8):** follow the map in `game-prep-checklist.md` §3.
- **Enemies:**
  - crawler: patrols, turns at ledges;
  - flyer: hovers, then dives at the player;
  - optional spitter: lobs a projectile on an arc;
  - mini-boss: stone condor with 2–3 telegraphed attacks and a second phase at 50 % HP.
- **Scoring (the course requires persistent scores or times):**
  - completion time, gold dust collected and deaths are tracked;
  - a top-10 table of best runs is saved locally, with name entry that works on a controller (on-screen letter picker);
  - one save slot stores the last altar, abilities, max HP and collected items.
- **Target play time:** 15–25 minutes.

## 2. Look and feel ("a canvas that feels alive")

- **Resolution:** internal **960×540**, scaled ×2 to 1920×1080 (the Ally X's screen). Use `pygame.SCALED`, fullscreen with vsync, and a windowed option for development. Physics runs on a fixed timestep (e.g. 120 Hz) with an accumulator; rendering uses interpolation.
- **Layers, back to front:**
  1. sky gradient;
  2. 3–4 parallax layers of mountains, ridges and frailejón silhouettes, **generated in code**;
  3. fog bands;
  4. the terrain itself;
  5. decor (grass tufts, hanging moss, vines);
  6. entities;
  7. foreground silhouettes;
  8. particles and light.
- **Terrain art is procedural, built from the Tiled collision layer:**
  - auto-tiling with edge/corner detection;
  - rock fill textured with value noise;
  - moss/grass lips drawn along exposed top edges with Bézier curves;
  - hanging vines along ceilings;
  - darker interior toward solid mass.
  - Each room's static art is rendered **once** to cached Surfaces when the room loads, never per frame.
- **Life in the scene:**
  - ambient particles (spores, gold dust, drifting mist), reused from a pool;
  - frailejones and vines swaying with a wind function;
  - glowing lagoon light and soft additive glows (pre-rendered radial gradients blended with `BLEND_ADD`);
  - a fog that tints rooms based on story progress.
- **Game feel:**
  - hit-stop on landing a hit, screen shake, flash on damage;
  - squash and stretch on jumping and landing;
  - dust puffs;
  - coyote time and jump buffering;
  - a camera with look-ahead, dead zone and room bounds.
- **Palette:** cold páramo blues and greens, mossy ochres, and **gold as the only warm accent** (the hero, collectibles, the altars). Fog desaturates; the hero stays gold.
- **Characters** come from sprite sheets that I produce (§5). Until then, every entity uses a **code-drawn placeholder** with the same animation states, so nothing is blocked on art.

## 3. Technical requirements and decisions

- **Stack:** Python 3.12+, `pygame-ce==2.5.8` (already in the repo `.venv`; it imports as `pygame`). Don't add Pymunk. `numpy` is allowed only if you justify it (e.g. noise generation at load time). Use no other runtime dependencies. Rooms come from **Tiled's JSON export**, read with our own loader (no pytmx).
- **Own physics, not Pymunk:** AABB collision against the tile grid, resolved one axis at a time; gravity; terminal velocity; one-way platforms; knockback. This is a graded "algorithms implemented by hand" item, so comment the math.
- **Hand-written graphics algorithms are a graded rubric item.** Put them in `src/raster/` and **really use them in the game**, not just in a demo:
  - Bresenham lines and the midpoint circle: map screen, slash arcs, UI frames;
  - cubic Bézier: vines, moss lips, the boss's swoop path, UI ornaments;
  - scanline polygon fill: mountain silhouettes, rock shapes;
  - value/Perlin-style noise: textures and fog.
  These run at **load time into cached Surfaces**, because per-pixel Python is too slow per frame. Write a one-line doc in each file saying where the algorithm is used.
- **Memory management is graded too:**
  - an asset cache with explicit per-room load/unload;
  - object pools for particles and projectiles;
  - `convert()` / `convert_alpha()` on every image;
  - no per-frame allocation of Surfaces or fonts;
  - a debug overlay (F3) showing FPS, entity count, pool usage, cache size and raw controller input.
- **Input:** one action-mapping layer (`move_x`, `jump`, `attack`, `heal`, `dash_reserved`, `map`, `pause`, `confirm`, `back`) fed by the keyboard **and** the gamepad.
  - The gamepad goes through `pygame.joystick`: hot-plug (`JOYDEVICEADDED`/`REMOVED`), an analog-stick dead zone plus the D-pad, and the Xbox layout (on Bazzite, Steam Input exposes the Ally as a virtual Xbox controller).
  - Bindings live in a JSON file so they can be fixed without code changes.
  - Every menu must be fully usable with **only** the controller.
- **Screens (state machine):** splash → title → main menu (New Game, Continue, Options, Controls/Help, High Scores, Credits, Quit) → game. In game: pause (Resume, Options, Quit to menu with confirmation), map screen, death/respawn at the last altar, slice-complete results → name entry → high scores.
  - Options: master/music/SFX volume, fullscreen toggle, screen shake on/off.
- **Persistence:** JSON files in the per-user data directory (`~/Library/Application Support/<game>` on macOS, `$XDG_DATA_HOME` or `~/.local/share/<game>` on Linux). Never write inside the game folder, because it may be read-only once packaged. Write atomically (temp file + `os.replace`), and validate on load: corrupt data means falling back to defaults, never a crash.
- **Audio:** music per area with crossfade; SFX on separate channels with priorities; works muted. Placeholder SFX from jsfxr-style generation are fine until I replace them.
- **Performance target:** a stable 60 FPS on the Ally X at 960×540 internal (and fine on the Mac). If you have to choose, favor cached surfaces and fewer blits over effects.
- **Repo rules:** no automated test suite (repo rule). Do verify each phase by running the game headless (`SDL_VIDEODRIVER=dummy`) with scripted inputs **from the scratchpad, not the repo**, and save a screenshot I can look at. Report honestly what you verified and what you couldn't (e.g. real controller feel).

## 4. Folder layout (the course requires `/src`, `/assets`, `/niveles`, `/data`)

```
unidad-6/game/
├── main.py                  # entry point
├── requirements.txt
├── README.md                # how to install, run, play, build
├── src/
│   ├── core/                # game loop, fixed timestep, scene/state machine, input mapping, camera, asset cache, pools
│   ├── raster/              # hand-written algorithms: bresenham, midpoint circle, bezier, scanline fill, noise
│   ├── world/               # Tiled loader, room, auto-tiler, procedural terrain & backgrounds, transitions
│   ├── entities/            # player, enemies, boss, projectiles, pickups, altar
│   ├── physics/             # AABB vs tiles, bodies, hitboxes/hurtboxes
│   ├── fx/                  # particles, lights/glow, screen shake, hit-stop, weather/fog
│   ├── ui/                  # HUD, menus, map screen, name entry, fonts
│   └── persistence/         # save slot, high scores, settings
├── assets/
│   ├── sprites/             # <entity>/<sheet>.png + <entity>.json (frames, durations, anchor, hitbox)
│   ├── audio/  fonts/
│   └── CREDITS.md           # every external asset: author, source, license
├── niveles/                 # Tiled .tmj rooms + tileset definition + world.json (room graph & doors)
├── data/                    # default settings and bindings (user saves go to the user data dir)
├── tools/
│   ├── render_sprites.py    # Blender script (see §5)
│   └── pack_sheets.py       # frames → sprite sheet + JSON metadata
├── art_src/                 # my .blend files (not loaded by the game)
└── docs/
    ├── GDD.md               # follows gdd_template.txt; I export it to Word/PDF
    └── video_script.md
```

## 5. Sprite pipeline: Tripo → Blender → sheets

I'm comfortable with **basic** Blender only, so automate everything you can.

- **`tools/render_sprites.py`** is run as `blender -b file.blend -P tools/render_sprites.py -- --out assets/sprites/hero --size 128 --fps 12 --actions idle,run,...`. It must:
  - find the armature and its actions;
  - add an orthographic side camera framed on the character's bounds, the same for every action;
  - apply a **toon look**: a Shader-to-RGB ramp with 2–3 bands plus an inverted-hull outline (solidify modifier with flipped normals and a black material);
  - render with a transparent background and EEVEE;
  - export each frame of each action as PNG;
  - put the anchor at the feet.
  It prints clear errors when something is missing (no armature, no actions).
- **`tools/pack_sheets.py`** packs the frames into one sheet per entity, plus a JSON file with frame rects, per-frame durations, anchor, a default hitbox, and loop/once flags.
- The game's animation system reads that JSON. Swapping placeholder for real art must need **zero code changes**.
- Write step-by-step instructions in `README.md`, written for a Blender beginner: from Tripo export (FBX/GLB, rigged, with animation presets) to a running sheet. Add a short troubleshooting list (wrong facing, character too small, missing animation).

## 6. Rooms with Tiled

- Provide a Tiled template with:
  - a `collision` tile layer (solid, one-way, spikes) using a simple helper tileset that only marks tile types;
  - an `objects` layer (`player_spawn`, `door` with `target_room` + `target_door`, enemy spawns, `altar`, `ability_pickup`, `gold`, `breakable_wall`, `camera_bounds`);
  - room properties: `biome`, `music`, `fog_level`, `parallax_preset`.
- Build the ~8 rooms of the slice yourself as a first pass. Use the gate logic from §1 and real room sizes, typically 2–4 screens wide or tall.
- Describe in `README.md` how I edit a room and test it straight away: a dev shortcut that launches the game directly into a given room.

## 7. Phases (stop after each one and wait for me)

Each phase ends with the game running, a short summary of what changed, a headless screenshot, what I should try by hand, and anything you couldn't verify. Don't start the next phase until I say so.

1. **Phase 0: setup and design.** Create the folder structure, `requirements.txt` and the README skeleton. Draft `docs/GDD.md` covering every section of the template (including the *Monetización* and *Planificación y Costes* sections, treated realistically for a student project), plus the screen flow diagram and the room map. Ask me for the final game and hero names.
2. **Phase 1: movement feel.** Game loop, fixed timestep, input layer (keyboard and gamepad), the player's physics and state machine, camera, and one test room drawn with plain rectangles. Coyote time, jump buffer and variable jump.
3. **Phase 2: world.** Tiled loader, room transitions through doors, procedural terrain and parallax backgrounds using `src/raster/`, ambient particles, fog, glow. All 8 rooms laid out and walkable.
4. **Phase 3: combat and progression.** Slash with hitboxes, pogo, damage and knockback, HP masks and healing, the 3 enemy types, hazards, breakable walls, the altar (save/respawn), the condor mini-boss, the double-jump unlock and the gated shaft.
5. **Phase 4: screens and persistence.** All menus, pause, the map screen, options, controls screen, credits, results, controller name entry, top-10 high scores, the save slot. Everything controller-navigable.
6. **Phase 5: art and audio.** The Blender and packing tools, the animation system driven by sheet JSON, placeholders kept as fallback. Juice: hit-stop, shake, squash/stretch, dust. Music and SFX with the mixer, `CREDITS.md`.
7. **Phase 6: Ally X build.** A performance pass (profile, cache, pool). Fullscreen scaled, vsync. Packaging with **PyInstaller `--onedir` for Linux x86_64 inside a distrobox** on Bazzite (exact commands), adding it to Steam as a *non-Steam game*, and a Steam Input checklist. Also a macOS run guide.
8. **Phase 7: delivery.** Finish the GDD, `docs/video_script.md` (3–5 min: concept, world, mechanics, the algorithms and where they appear, menus and scores, controller demo), and a final rubric checklist mapping each criterion in `requirement.txt` to the file or feature that satisfies it.

## 8. Code quality

- Modular, with small classes and clear ownership; no god objects.
- Docstrings on every module, class and public function.
- Comments explain the *why* and the math.
- Each file header ends with "Tools / AI assistance" (Claude Code, model name).
- Never invent playtest results, timings or bugs I didn't experience.
- If a request of mine conflicts with the course requirements or would break the time budget, tell me before doing it.
