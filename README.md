# Tunjo: Echoes of the Páramo

A 2D Metroidvania vertical slice built in Python with pygame-ce for the Computer Graphics course (Computación Gráfica, Universidad Tecnológica de Pereira), Unit 6 final project. The course's assignment documents are in [docs/course/](docs/course/).

You play Tunjo, a small golden votive figure awakened at the edge of a drained sacred lagoon in the high Andean páramo. A grey mist is draining color and life from the land. To find its source, Tunjo has to climb to a sunken temple.

The design lives in [docs/GDD.md](docs/GDD.md).

[![Watch the intro video](web/assets/art/hero_1920x620.png)](https://tunjo-echoes-of-the-paramo-web.vercel.app/#video)

▶ **[Watch the intro video](https://tunjo-echoes-of-the-paramo-web.vercel.app/#video)** on the game's website, or open [intro_video.mp4](intro_video.mp4) in this repository.

> **Status:** all 8 phases done (Phase 7: delivery documents). The full game loop works, from the splash screen to the top-10 table, and runs from source or as a packaged build made with PyInstaller (Linux and macOS). The world is drawn at full 1080p over painted parallax backgrounds of Colombian landscapes, and every character is a sprite sheet rendered from a Tripo AI 3D model (animated placeholders drawn in code are the fallback). Hits have weight (hit-stop, screen shake, squash and stretch, dust), every action has a sound, and six music loops crossfade between areas. For grading: the [GDD](docs/GDD.md), the [rubric checklist](docs/RUBRIC.md) and the [video script](docs/video_script.md).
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

**Windows:** download `Tunjo-windows-….zip` from the [latest release](https://github.com/yayobyte/tunjo-echoes-of-the-paramo/releases/latest), extract it and run `Tunjo.exe`: nothing to install. GitHub Actions builds it on every version tag. Developers can instead install from source with one PowerShell command, which updates itself. See [docs/WINDOWS_INSTALL.md](docs/WINDOWS_INSTALL.md).

`pygame-ce` installs under its own name but is imported as `pygame`. Don't install classic `pygame` in the same environment.

## Folder map

| Folder | Contents |
| --- | --- |
| `main.py` | Entry point |
| `tunjo.sh`, `update_screen.py`, `steam_art.py` | Steam launcher and installer, its "Updating…" screen, and the Steam library art copier |
| `install.ps1`, `tunjo.ps1` | Windows installer (the PowerShell one-liner) and launcher |
| `src/core/` | Game loop, fixed timestep, scene machine, input mapping, camera, asset cache, pools |
| `src/raster/` | Hand-written graphics algorithms (Bresenham, midpoint circle, Bézier, scanline fill, noise) |
| `src/world/` | Tiled room loader, doors, auto-tiler, procedural terrain and backgrounds |
| `src/entities/` | Player, enemies, boss, projectiles, pickups, altars |
| `src/physics/` | Hand-written AABB physics against the tile grid |
| `src/fx/` | Particles, glows, screen shake, hit-stop, fog |
| `src/ui/` | HUD, menus, map, name entry |
| `src/persistence/` | Save slot, high scores, settings |
| `src/audio/` | The mixer manager (music crossfades, sound priorities), the sound bank and its synthesizer |
| `assets/` | Sprites, audio, fonts and `CREDITS.md` |
| `niveles/` | Rooms made in Tiled (JSON export) and the world graph |
| `data/` | Default settings and controller bindings |
| `tools/` | Blender sprite renderer (`render_sprites.py`), sheet packer (`pack_sheets.py`) and the PyInstaller build (`build.sh`) |
| `art_src/` | Source `.blend` files and the Steam library art (`steamgriddb/`); not loaded by the game |
| `docs/` | GDD, rubric checklist (`RUBRIC.md`), development log (`DEVLOG.md`), Steam, Windows and build guides (`STEAM_INSTALL.md`, `WINDOWS_INSTALL.md`, `BUILD.md`), video script, and the course's assignment documents (`course/`) |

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
| Map | M or Tab | LB or View |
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
   | `sealed_wall` | rectangle over solid tiles | `opens_after` = a boss kind: can't be broken; once that boss is beaten it crumbles (a reward moment) the first time Tunjo comes near |
   | `hint` | rectangle (where it shows) | `text` (`{jump}`, `{attack}`, `{down}`… become the key or button in use); optional `after` / `until` = `boss:<kind>`, `ability:<name>`, `wall:<name>` or `used:<action>`; optional `anchor_x`, `anchor_y` (the glyph's point, room pixels) |
   | `glow` | rectangle | `radius`, `color` (e.g. `#3c8c82`) |
   | `gate` | rectangle | — |
   | `water` | thin rectangle resting on the ground | — (still water, purely visual: a reflection and drifting ripples) |
   | `waterfall` | tall rectangle against a back wall | optional `speed` (streak scroll, px/s, default 90); drawn behind the terrain, mist rises at its foot |

4. **Map properties** (Map → Map Properties): `biome` (lagoon, paramo, cave, cliff, temple), `fog_level` (0–1), `music`, `title`.

   **Painted backgrounds.** A biome's background is a stack of painted layers in `assets/backgrounds/<biome>/` (every biome has five: sky, far, mid, near and a foreground that passes in front of Tunjo). `layers.json` in that folder lists them back to front, with each layer's `speed` (parallax: below 1 behind the play, above 1 in front), `lift` (how high the image's bottom sits) and optional `align: "top"`, `vspeed`, `front` and `opacity` (see `src/world/painted.py`). To add or replace a layer:
   1. put the source image in `art_src/backgrounds/<biome>/<layer>.png`;
   2. run `python3 tools/prep_background.py <biome>/<layer>`. It scales the image to 1080 px tall and makes it tile. Add `--key-sky 40` if it has a painted sky to remove, `--seam-mode fade` for soft or tall layers (a plain cross-fade where the image repeats), `--append <other panel>` to join a second panel and make the layer wider, or `--alpha-clip 150,235` to remove a faint halo a generator left around the shapes;
   3. list it in `layers.json`.

   A biome without a `layers.json` (or with a damaged one) shows only its sky gradient, with a notice in the log. The prompts and commands behind each biome's paintings are in `art_src/backgrounds/<biome>/SOURCE.txt`.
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

Each character in the game is a **sprite sheet**: one PNG with every frame, plus a JSON file saying where each frame is. Until a character has one, the game draws an animated placeholder in code. When you add a sheet, the game uses it on the next launch, with no code changes. The F3 overlay's `sprites:` line shows which characters use a sheet.

Two scripts do the work:
- `tools/render_sprites.py` runs inside Blender. It films the character from the side and saves every animation frame as a PNG.
- `tools/pack_sheets.py` runs with the game's Python. It crops and shrinks those frames, packs them into a sheet, and writes the JSON.
- `tools/leg_walk.py` (only for many-legged creatures whose Tripo walk leaves legs still) runs inside Blender. It finds each leg from its foot and keys a new walk in which every leg steps, in two alternating groups.
- `tools/wing_flap.py` (for winged creatures Tripo can't animate) runs inside Blender. It finds the wing chains in the skeleton and keys a flap (with an optional elbow bend and body lean), a dive pose and a perched pose with the wings folded.
- `tools/texture_variant.py` runs inside Blender. It saves a copy of a character with its texture recoloured (`gold`, or `cracks`: only the gold cracks brightened), for colour variants such as the freed condor, rendered with the same camera into the same sheet.
- `tools/toad_moves.py` (for the Lagoon Toad on Tripo's non-humanoid rig) runs inside Blender. It keys `sit` (breathing), `spit` (rearing back, then a lunge; the game's `puff`) and `hop`, moving the body with the legs planted on the ground.
- `tools/puff_rig.py` (the toad's first take) rigs the unrigged toad with body, head and throat bones and keys an inflation instead.

You don't need to know Blender beyond opening a file and importing a model.

### The characters and their animations

| Character | Folder name | Animations the game asks for | Suggested `--height` |
| --- | --- | --- | --- |
| Tunjo | `tunjo` | `idle`, `run`, `jump`, `fall`, `attack_side`, `attack_up`, `attack_down`, `heal`, `hurt`, `dead` | 44 |
| Moss Beetle | `moss_beetle` | `walk` | 26 (its box is 28 px wide) |
| Fog Moth | `fog_moth` | `fly`, `dive` | 24 (37 wide with the wings) |
| Lagoon Toad | `lagoon_toad` | `sit`, `puff` (about to spit) | 28 (fills its 32×24 box) |
| Stone Condor | `stone_condor` | `perch`, `fly` (optional: `perch_p2`, `fly_p2`, `perch_free`, `fly_free`) | 68 (with the raised wings) |

**Missing animations are fine.** The game shows the closest one instead:
- `fall` → `jump` → `idle`;
- `dive` → `fly`;
- the three attacks → `attack` → `idle`;
- `dead` → `hurt` → `idle`.

So a Tunjo with only `idle` and `run` already works.

### Step by step

1. **In Tripo:**
   1. Make the model.
   2. Use **Rig** (auto-rig).
   3. Add the **animation presets** you want (idle, run, jump, attack…). Choose *in place* versions when offered, so the character doesn't walk out of the frame.
   4. Export as **GLB** (or FBX) **with the animations**.
2. **In Blender**, once:
   1. **File → New → General.**
   2. Press **A** then **X** to delete the default cube, camera and light.
   3. **File → Import → glTF 2.0** (or FBX) and pick the export.
   4. Press **Space** to check that it moves.
   5. **File → External Data → Pack Resources**, so the textures travel with the file.
   6. **File → Save As** `art_src/tunjo.blend`.
3. **List the animations.** Blender names them its own way (e.g. `Armature|Run_Loop`):
   ```bash
   # Mac: Blender lives in the app bundle
   /Applications/Blender.app/Contents/MacOS/Blender -b art_src/tunjo.blend -P tools/render_sprites.py -- --list
   # Linux: blender -b ...   (Flatpak: flatpak run org.blender.Blender -b ...)
   ```
4. **Render the frames.** Give each game name its Blender animation. A short name is enough when it's part of Blender's name (`run` finds `Armature|Run_Loop`). Use `game=Blender name` when they differ:
   ```bash
   /Applications/Blender.app/Contents/MacOS/Blender -b art_src/tunjo.blend -P tools/render_sprites.py -- \
       --out art_src/renders/tunjo --size 256 --fps 12 \
       --actions "idle,run,jump,fall=Falling_Idle,attack_side=Slash,hurt=Hit_Reaction"
   ```
   It frames the character once for all animations, so size and floor never jump between them. It also gives it the toon look: 3 flat shading bands and a dark outline. Rendering takes a few seconds per animation.
5. **Pack the sheet:**
   ```bash
   .venv/bin/python tools/pack_sheets.py --in art_src/renders/tunjo --out assets/sprites/tunjo --height 44
   ```
6. **Play.** Run the game. The F3 overlay should say `sprites: sheets tunjo: sheet (N frames)`. The rendered frames in `art_src/renders/` are only needed to pack again; the game reads `assets/sprites/` only.

Other options:
- `render_sprites.py`: `--bands 2` (harder shading), `--outline 0` (no outline), `--no-toon` (the original materials), `--turn 180` (rotate the character).
- `render_sprites.py`: `--actions "jump=Jump@15-23,fall=Jump@23-30"` takes part of an animation by its Blender frames, so one motion can give two game animations, or the wind-up can be cut so an attack strikes on its first frames. `--in-place run,hurt` removes the forward travel that many presets have.
- `pack_sheets.py`: `--fps` (animation speed), `--speed dead=1.5` (one animation faster or slower), `--once` (which animations play once instead of looping), `--facing left`, `--brightness` and `--warmth` (a dark texture renders muddy at game size: e.g. `--brightness 1.75` brings a gold figure back to the palette), `--resolution 3` (a high-resolution sheet, 3 sheet pixels per game pixel, drawn on the full 1920×1080 screen with smooth edges: what Tunjo uses), and for pixel-art sheets `--colors N` (one shared palette, median cut) and `--outline RRGGBB` (a 1-px outline).

### Troubleshooting

| Problem | Fix |
| --- | --- |
| `ERROR: no armature in this file` | The model was exported without its rig. Rig it in Tripo and export again with animations. |
| `ERROR: no action matches 'jump'` | The message lists the real names. Use `--actions "jump=<real name>"`. |
| The character faces left in the game | Render again with `--turn 180`, or pack with `--facing left`. |
| You see its front or back, not its side | Render again with `--turn 90` (or `-90`). |
| Too small or too big next to the scenery | Pack again with another `--height` (Tunjo's collision box is 40 px tall). |
| It slides out of the frame, or is tiny in a huge frame | The animation moves the whole character (root motion). Pick Tripo's *in place* preset. |
| Grey or black instead of colors | The textures weren't packed: in Blender, **File → External Data → Pack Resources**, save, render again. |
| An animation is missing in the game | Check the names in the table above; a missing one falls back (see above). The terminal prints `[sprites] …` if the JSON is damaged; the game then uses the placeholder. |

## Music and sound

- **Music** is chosen per room by its Tiled `music` property. The game looks for `assets/audio/music/<name>.ogg` (or `.wav`, `.mp3`, `.flac`). The names used now:
  - `menu` (title and menus);
  - `exploration` (the lagoon, the slopes, the ridge, the chasm);
  - `caves`, `altar`, `boss`, `temple`.

  Changing area crossfades over 1.6 s. A missing track is just silence. Each track is held decoded in memory (about 10 MB per minute), so **loops of 1–2 minutes** are best.
- **The six tracks are in** (Artlist AI music, Lyria 3 Pro). The generated sources are in `art_src/music/`. Each was turned into a seamless loop by [tools/make_loop.py](tools/make_loop.py):
  - it finds the beat and cuts a whole number of bars out of the middle (past the intro, before the fade-out);
  - it cross-fades the seam;
  - it levels the loop to −18 LUFS;
  - it encodes OGG Vorbis with `oggenc`.

  To redo a track:
  ```bash
  python3 tools/make_loop.py art_src/music/boss.mp3 assets/audio/music/boss.ogg --skip 2 --before-end 3
  ```
  It needs `ffmpeg` and `oggenc` (macOS: `brew install ffmpeg vorbis-tools`); the game itself needs neither. Don't encode loops with ffmpeg's own Vorbis encoder: it damages the end of the file, and the seam clicks.
- **Sound effects** are made in code by a small synthesizer, so there are no files to ship. To replace one, put a file with its name in `assets/audio/sfx/` (e.g. `jump.wav`). The names are in [src/audio/sfx.py](src/audio/sfx.py).
  - Three are replaced by short musical **stingers** made from Artlist clips: `pickup`, `boss_defeated` and `finish` (`make_loop.py --stinger 4 --lufs -16`).
  - An effect longer than 1.5 s **ducks** the music to 35 % while it plays.
  - **22 effects are Kenney CC0 recordings**, built from `art_src/sfx/sfx_map.json` (source files, cut, pitch, level in the mix) by:
    ```bash
    python3 tools/prep_sfx.py                 # all, or --only hit,slash
    ```
    To change a sound, edit its entry and run it again; to go back to the synthesized one, delete `assets/audio/sfx/<name>.ogg`.
- List every added file and its license in [assets/CREDITS.md](assets/CREDITS.md).
- Volumes are in **Options**. Without an audio device the game runs muted.

## Building for the ROG Ally X (Bazzite / Steam)

Two ways to run it. The full guide is [docs/BUILD.md](docs/BUILD.md).

- **From source, auto-updating:** Steam runs `tunjo.sh`, which pulls the latest version on every launch. See [docs/STEAM_INSTALL.md](docs/STEAM_INSTALL.md).
- **Packaged build, no Python needed:** `tools/build.sh` makes `dist/Tunjo/` with PyInstaller (`--onedir`). On the Ally it runs inside a distrobox of the same Fedora version as Bazzite:
  ```bash
  distrobox create --name tunjo-build --image registry.fedoraproject.org/fedora-toolbox:$(rpm -E %fedora)
  distrobox enter tunjo-build -- sudo dnf install -y python3 python3-pip binutils git
  distrobox enter tunjo-build -- ~/Games/Tunjo/tools/build.sh
  ```
  Then add `dist/Tunjo/Tunjo` to Steam as a non-Steam game.

Whichever you use, set the shortcut's **controller layout to Gamepad** in Steam. With a keyboard layout the game sees no controller. [docs/BUILD.md](docs/BUILD.md) has the full Steam Input checklist, the macOS guide (from source, or `tools/build.sh` → `dist/Tunjo.app`) and the performance notes.

## Credits
See [assets/CREDITS.md](assets/CREDITS.md).

---

Tools / AI assistance: Python, pygame-ce, Tiled, Blender, Tripo AI. Code and documentation written with Claude Code (Claude Opus 5.5, Anthropic).
