# Demo video script (about 4:30)

The course asks for a video showing the screens, the gameplay and the main features. This script shows each rubric criterion at least once, in about 4 minutes 30 seconds. Each section lists what to **show** and what to **say**; the lines are suggestions, so say them in your own words.

## Before recording

- Record the game **fullscreen at 1920×1080** (the Ally X, or the Mac fullscreen), plus a few seconds of code in an editor for section 5.
- **Shortcuts that save time** (from source: `.venv/bin/python main.py …`; on the Ally, as Steam launch options):

  | To film | Start with |
  | --- | --- |
  | A room directly | `--room <id>`, e.g. `--room fog_caves`, `--room condor_nest` |
  | The F3 overlay on the Ally (no F3 key) | `--debug` |
  | The double jump without fighting the condor first | F4, with the F3 overlay open (dev key) |
  | Jumping between rooms | PageUp / PageDown, with the overlay open |
  | The results and name entry quickly | `--room ridge_of_frailejones`, then F4 and walk right to the gate |

- **Close the F3 overlay** before the gameplay shots, so it only appears in section 5.
- Record with the music and sound on: six music loops crossfade between areas.
- **Before the name-entry shot,** clear the high scores (delete `scores.json` in the data folder, see `README.md`) so the new run makes the table, or keep old runs to show a full table.

## Script

### 1. Title and concept (0:00–0:25)
**Show:** the splash card (Universidad Tecnológica de Pereira · Computación Gráfica), then the title screen with its slow pan and mist, then press A.
**Say:**
- "This is *Tunjo: Echoes of the Páramo*, my final project for Computer Graphics: a 2D Metroidvania made in Python with pygame-ce."
- "You play Tunjo, a small golden votive figure, climbing the páramo to find where a grey fog is coming from."

### 2. A world drawn by code, in front of painted landscapes (0:25–0:55)
**Show:**
- New Game: the Lagoon Shore (the Cocora valley behind), then walk into the Frailejón Slopes (the páramo);
- pause so the five background layers slide at different speeds, and the near plants pass in front of Tunjo;
- the fog bands, the vines, the still water's reflection, the spores drifting;
- a beetle walking on all seven legs.

**Say:**
- "The ground you play on is drawn by code. Each room is made in Tiled with just collision tiles and objects, and the game draws the terrain from that when the room loads: rock textured with noise, mossy edges along Bézier curves, vines, water, fog and glows, at full 1080p."
- "Behind it, each area has five painted layers of a real Colombian landscape: the Cocora valley, Chingaza, Salento, the Cueva del Esplendor and Guatavita. Each layer moves at its own speed, and a foreground passes in front of the character."
- "The characters are 3D models, made and rigged in Tripo AI, animated with my own Blender scripts where needed, and rendered into sprite sheets."
- "Everything heavy is built once into cached images, so each frame only copies them."

### 3. Mechanics (0:55–1:45)
**Show** (Frailejón Slopes → Altar of the Mist → Fog Caves):
1. Short taps and full jumps (variable height); walk off a ledge and jump late (coyote time).
2. Slash a Moss Beetle: the white flash, knockback, hit-stop and shake; gold nuggets popping out and being collected.
3. Get hit once: the mask lost, the blink. Hold Heal (Y) to drink a gourd.
4. Rest at the altar: "Tunjo rests… game saved".
5. In the Fog Caves: pogo off the spikes or a moth (Down + Attack in the air); break the cracked wall in 3 hits and take the Golden Heart.

**Say:**
- "Movement is hand-written physics at a fixed 120 steps per second: I choose the jump height and compute the launch speed from v₀ = √(2gh); releasing Jump cuts the rise; coyote time and a jump buffer forgive late and early presses."
- "Collisions are axis-aligned boxes against the tile grid, resolved one axis at a time."
- "Combat is a three-way slash. The downward one is a pogo that bounces off enemies and spikes."
- "Altars heal and save."

### 4. The guardian and the ability gate (1:45–2:40)
**Show** (`--room condor_nest`, or arrive from the caves):
1. The statue waking: the shake, glow and cry; the doors lock.
2. A swoop with its shadow on the floor; jump over it.
3. A feather volley; slash a feather out of the air.
4. Phase 2: faster swoops, five feathers, the slam and its two shockwaves; hit it while it's stunned.
5. The defeat: the stone bursts, the golden condor flies away, the Condor Feather appears. Take it.
6. Cut to the tall shaft in the Frailejón Slopes: climb it with the double jump.

**Say:**
- "The Stone Condor has two phases. Its swoop follows a cubic Bézier curve between its perches, tuned so a standing player is hit and a jumping one clears it."
- "Freeing it gives the Condor Feather, a double jump, and that opens the shaft that blocked the way at the start: the locked path, the ability, the return. That's the core of a Metroidvania."

### 5. The algorithms, on screen (2:40–3:30)
**Show:**
1. Press F3 (or start with `--debug`): the overlay with the frame time, pools and cache.
2. Change rooms (PageDown) and point at the room cache size changing: the previous room's art is unloaded.
3. Open the **map** (M / View): rooms framed with Bresenham lines, links between doors, altars as midpoint circles, Tunjo's pulsing marker.
4. A slash in slow motion if your recorder can: the arc made of midpoint circles.
5. A few seconds of `src/raster/`: each file's header says where it is used.

**Say:**
- "The course algorithms are written by hand in `src/raster`, and every one is used in the game."
  - Bresenham: the map, cracks, frames.
  - Midpoint circle: the slash arcs, the health masks, the particles.
  - Bézier: the moss, the vines and the condor's flight.
  - Scanline polygon fill: the terrain shapes, the water and every placeholder character's body.
  - Value noise: the rock, the fog and even the screen shake.
- "Memory is managed on purpose: an asset cache whose room scope is dropped on every room change, fixed pools for particles and projectiles, and nothing created per frame. This overlay shows them live."
- "The sound effects are recordings cut and leveled by a script, with a synthesizer behind them as the fallback: every sound also has a short recipe, like the jsfxr tool."

### 6. Menus, saving and scores (3:30–4:10)
**Show:**
1. Pause (Menu): the frozen, darkened game; Options with the volume bars (change one and hear it), screen shake, fullscreen; Controls.
2. Finish a run at the Sunken Temple Gate: the results with the score formula.
3. The **name entry on the controller** (the letter grid), then the high-score table with the new run highlighted.
4. Back in the main menu, Continue is greyed out: a finished run can't be continued. Show Credits.

**Say:**
- "Every screen works with the controller alone, including the name entry."
- "The score combines gold, time, deaths and the freed condor. The top 10 and the save slot are written atomically to the user's data folder, and a damaged file falls back to defaults instead of crashing."

### 7. On the ROG Ally X, and closing (4:10–4:35)
**Show:**
- The Ally in Steam's Game Mode: the game in the library with its art, launching (the "Updating…" screen), a few seconds of play with the built-in controls.
- Optionally, the GitHub release page with the Windows download.

**Say:**
- "It runs on my ROG Ally X from Steam, updating itself from GitHub on launch, and there are builds for macOS and a ready-to-run Windows download."
- "The design, the decisions and the full mapping to the rubric are in the GDD and the repository. Thanks for watching."

## Checklist: what the video must show (rubric)

| Rubric item | Section |
| --- | --- |
| Hand-written algorithms working | 2, 4, 5 |
| Graphics primitives | 2, 5 |
| Animations | 2, 3, 4 |
| Memory management and structure | 5 |
| UI and navigation (menus, help, credits, scores) | 6 |
| Game mechanics | 3, 4 |
| Scores / times, persistent | 6 |
| Creativity | 1, 2, 4, 7 |
| Screens, gameplay, main functions (the deliverable) | All |

---

*Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic) from the finished game; narration to be adapted by the author.*
