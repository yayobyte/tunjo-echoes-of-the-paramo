# Rubric checklist

How *Tunjo: Echoes of the Páramo* meets each item of the assignment (`docs/course/requirement.txt`): the rubric rows, the weighted criteria, the deliverables and the learning outcomes. Each row says **where** the evidence is and **how to see it**. The *Self-assessment* column is for the author's optional self-evaluation (*Rúbrica diligenciada en autoevaluación*); it is left blank on purpose.

Paths are relative to the repository root. "F3" means the debug overlay (also opened by starting the game with `--debug`).

## 1. Rubric criteria

| Criterion (RAA) | What "Excellent" asks for | Evidence | How to see it | Self-assessment |
| --- | --- | --- | --- | --- |
| **GDD design and documentation** (RAA5) | Well structured, clear, coherent, solid technical narrative | `docs/GDD.md` (every section of the course template, updated to the finished game); `README.md`; `docs/DEVLOG.md` (every decision and fix, and what is and isn't verified); `docs/BUILD.md`, `docs/STEAM_INSTALL.md`, `docs/WINDOWS_INSTALL.md`; a docstring on every module, class and top-level function, explaining the math | Read the GDD; open any file in `src/` | |
| **Graphics algorithms implemented** (RAA2) | Rasterization algorithms implemented by hand and working | `src/raster/lines.py` (Bresenham), `circle.py` (midpoint circle), `bezier.py` (cubic Bézier: Bernstein and de Casteljau), `scanline.py` (scanline polygon fill), `noise.py` (value noise, fractal and tileable). Written by hand. The game world, characters, HUD, map and menus never use `pygame.draw`; only the title screen (`src/ui/title_scene.py`, written by the author) uses it, for its glow, mist puffs and button glyph. Each algorithm file's header says where it is used | GDD 6.2 table; the scenery of any room; the map screen; the slash | |
| **Use of graphics primitives** (RAA2) | Primitives well represented, varied and precise | Lines, circles, discs, curves, filled polygons and noise textures build: the terrain, its moss edges, grass, planks and spikes (`src/world/terrain.py`), the swaying vines (`decor.py`), water and waterfalls (`src/fx/water.py`), the characters' placeholders and props (`src/entities/sprites.py`, `tunjo_art.py`), the slash arcs (`combat.py`), the HUD masks (`src/ui/hud.py`), the map (`map_screen.py`), the panels and ornaments (`widgets.py`) | Play any room; open the map; pause | |
| **Application of animations** (RAA4) | Smooth, synchronized animations, using graphics structures | The animation system driven by sprite-sheet JSON (`src/core/animation.py`): every character's sheet rendered from a rigged 3D model, with code-drawn placeholders as the fallback; the creatures' moves keyed by the project's Blender scripts (`tools/leg_walk.py`, `wing_flap.py`, `toad_moves.py`); squash and stretch; hit flash; particle pools (`src/fx/particles.py`); swaying vines; five-layer painted parallax; fades; the condor's Bézier flight. Physics runs at a fixed 120 Hz and drawing interpolates between steps, so motion is smooth at any frame rate (`src/core/game.py`) | Run, jump and land; fight the condor | |
| **Memory management and structure** (RAA1) | Modular, efficient code with good memory management | Packages by responsibility (`core`, `raster`, `physics`, `world`, `entities`, `fx`, `ui`, `persistence`, `audio`). Memory: `AssetCache` with a global and a per-room scope, the room scope dropped on every room change (`src/core/assets.py`); fixed pools for particles (256) and projectiles (48); every image `convert()`ed; no Surfaces or fonts created per frame. Measured (DEVLOG, Phase G): the world drawn in 4.3–5.0 ms per frame on the Mac at 1080p; memory steady over two laps of all eight rooms (no growth on the second lap) | F3: `cache:` and pool lines change as you move between rooms | |
| **User interface and navigation** (RAA3) | Clear navigation, complete menu, working controls | Splash, title, main menu, Continue, Options (volumes, fullscreen, shake), Controls (read from `data/bindings.json`), High Scores, Credits, pause, map, confirmations, results, name entry (`src/ui/`). Keyboard and controller at the same time; every screen works with the controller alone | Navigate every menu with a pad only | |
| **Creativity and innovation** (RAA4) | Original proposal with novel mechanics | An original world inspired by the páramo and Muisca tunjos (GDD 5); terrain generated from collision data; painted parallax of real Colombian landscapes (Cocora, Chingaza, Salento, the Cueva del Esplendor, Guatavita); a Tripo → Blender → sprite-sheet pipeline (`tools/`); synthesized sound effects; runs on a handheld from Steam, updating itself from GitHub | The whole game; GDD 1 and 6 | |
| **Final presentation and delivery** (RAA5, RAA6) | Professional, complete, on time, with an explanatory video | The video script (`docs/video_script.md`); builds for Linux, macOS (`tools/build.sh`) and Windows (GitHub Actions release); install guides | Follow `docs/BUILD.md` or the Windows download | |

## 2. Weighted criteria

| Criterion | Weight | Where it's met |
| --- | --- | --- |
| GDD design and documentation | 20 % | Row 1 above |
| Game mechanics | 20 % | GDD 4.2. Movement with variable jump, coyote time and jump buffer (`src/entities/player.py`); three-way slash and pogo (`combat.py`); healing; 3 enemy types (`enemies.py`); a two-phase boss (`condor.py`); the ability gate; altars and respawn (`src/world/play_scene.py`); breakable walls and pickups (`items.py`); AABB physics with one-way platforms (`src/physics/`) |
| User interface and navigation | 15 % | Row 6 above |
| Graphics and sound | 10 % | Graphics: rows 2–4. Sound: `src/audio/` (30 effects: 24 recordings built by `tools/prep_sfx.py` (23 CC0, 1 CC-BY), 3 musical stingers, 3 synthesized, with a synthesized fallback for each; footsteps timed to the run animation; a 16-channel priority policy; six Artlist music loops with crossfades and ducking; live volumes; works muted). Loops made by `tools/make_loop.py`: beat detection by autocorrelation, bar-aligned seams |
| Scores / times system | 10 % | The run timer (stops when paused); the score formula (GDD 4.2, `src/core/progress.py`); the top-10 table and the save slot (`src/persistence/`), written atomically (temporary file + `os.replace`) in the user's data folder, with damaged files falling back to defaults |
| Creativity and innovation | 10 % | Row 7 above |
| Final delivery and presentation | 15 % | Row 8 above |

## 3. Deliverables

| Deliverable | Status | Where |
| --- | --- | --- |
| Complete GDD (Word or PDF) | Written (`docs/GDD.md`, version 1.0); **the Word/PDF export is still to be made by the author** | `docs/GDD.md` |
| Working source code (modular, documented) | Done | `main.py`, `src/` |
| Organized folder (`/src`, `/assets`, `/niveles`, `/data`) | Done; also `/docs`, `/tools`, `/art_src` | Repository root |
| Demonstration video | **Script ready; the video is still to be recorded** | `docs/video_script.md` |
| Self-assessed rubric (optional) | The *Self-assessment* column above, for the author | This file |

## 4. Learning outcomes

| Outcome | Where the project shows it |
| --- | --- |
| **RAA1** Vector algebra and geometric transformations in 2D | Camera translation and clamping, parallax, sprite mirroring, squash and stretch (area-preserving scaling), the 3× world scale, the boss camera framing two targets; vector math in the moth's dive, the feather fan, knockback (`src/core/camera.py`, `src/entities/`) |
| **RAA2** Rasterization algorithms for primitives and curves | `src/raster/` (row 2 of section 1) |
| **RAA3** Interactive interfaces with events and controls | The input layer: actions mapped from keyboard and controller, hot-plug, dead zone (`src/core/input.py`, `data/bindings.json`); the menus (`src/ui/`) |
| **RAA4** A working game with physics, animation and real-time control | Fixed-timestep loop with interpolation (`src/core/game.py`); hand-written physics (`src/physics/`); animation system; the scene state machine (`src/core/scene.py`) |
| **RAA5** Communicating and documenting graphics work | GDD, README, DEVLOG, build guides, docstrings that explain the math, the video |
| **RAA6** Autonomy with emerging tools | Tiled, a Tripo AI → Blender → sprite pipeline, AI-assisted programming (declared in every file), PyInstaller builds, Steam on Bazzite, GitHub Actions |

## 5. Known gaps at delivery (stated openly)

- **Character art:** every character uses a sprite sheet rendered from a Tripo AI model. The Stone Condor's phase-2 look (brighter cracks) waits for a texture with gold cracks, and shows the phase-1 look meanwhile; the Lagoon Toad's moves are to be revisited.
- **Still to do by the author:** export the GDD to Word/PDF, record the video, fill in the delivery date.

---

*Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic) from the finished project; the self-assessment is the author's.*
