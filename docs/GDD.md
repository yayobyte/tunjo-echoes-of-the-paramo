# Tunjo: Echoes of the Páramo
### Game Design Document, version 1.0 (final, Phase 7)

Computer Graphics (Computación Gráfica), Universidad Tecnológica de Pereira · Unit 6 final project · solo project
Engine: Python + pygame-ce 2.5.8 · Genre: 2D Metroidvania (vertical slice)
Repository: https://github.com/yayobyte/tunjo-echoes-of-the-paramo

> This version describes the game **as built**. Every number is the value currently in the code. A value still open to tuning by playtesting is listed in [Open decisions](#92-open-decisions). Chapter 9 maps each item of the course rubric to where the game meets it. The full checklist is in `docs/RUBRIC.md`.

---

## Table of contents
1. [Introduction](#1-introduction)
2. [Monetization](#2-monetization)
3. [Planning and Costs](#3-planning-and-costs)
4. [Mechanics and Game Elements](#4-mechanics-and-game-elements)
5. [Background](#5-background)
6. [Art](#6-art)
7. [Interface](#7-interface)
8. [Development Roadmap](#8-development-roadmap)
9. [Appendix: requirement mapping and open decisions](#9-appendix)

---

## 1. Introduction

### 1.1 Short description of the concept
*Tunjo: Echoes of the Páramo* is a side-view 2D action platformer in the Metroidvania tradition. The player explores eight interconnected rooms in the high Andean páramo and fights creatures twisted by a grey mist. An ability earned from a mini-boss opens a path that was out of reach at the start.

The core experience is **precise, responsive movement in a world that feels alive**:
- parallax mountains, drifting fog and spores;
- swaying frailejones (the tall, furry-leaved plants of the páramo);
- light glowing from the lagoon.

The playable ground (rock, moss, grass, planks, spikes, water, waterfalls, vines) is built from each room's collision tiles by graphics algorithms written by hand for the course; the ground, its grassy edges, its side faces, the planks and the spikes are filled with painted textures made in each biome's painting style, so the platforms belong to the same world as the backgrounds. Closest to the screen, in the cliff rooms and the caves, a sparse layer of dark, soft-focus objects (a wax palm, a banana plant, a stalagmite) passes now and then in front of Tunjo, faster than the world, for depth. In the rooms where the play happens low in the view they are placed by hand, only where they pass Tunjo for a moment: two wax palms and a banana plant in the Lagoon Shore, a wax palm in the middle of the Condor Nest, giant frailejones in the Frailejón Slopes and the Ridge of Frailejones, a broken carved stela at the entrance of the Sunken Temple Gate. The Altar of Mist has none. Behind it, each biome has a stack of painted parallax layers of a real Colombian landscape.

The project is a **vertical slice**: one zone of 8 rooms, completed in about 15–25 minutes. It is built so it can grow later.

### 1.2 Short description of the story and characters
A small golden votive figure, a **tunjo**, wakes at the edge of a sacred lagoon that has been drained. The **Hollow Fog**, a grey mist that drains color and life from everything it touches, is creeping down from the mountains. Guided by the faint glow of the lagoon, Tunjo climbs the páramo toward a sunken temple where the fog seems to begin.

On the way, Tunjo frees the **Stone Condor**, the ancient guardian of the heights, who has been petrified and corrupted by the fog. In gratitude the condor leaves one of its feathers, which lets Tunjo jump a second time in mid-air.

### 1.3 Purpose, target audience and platforms
- **Purpose:**
  - **Course:** apply the course's content in one integrated project: vector math and transformations, hand-written rasterization algorithms, real-time animation and physics, interactive interfaces, and persistence.
  - **Player:** a short, atmospheric challenge with a sense of discovery.
- **Target audience:** teenagers and adults (13+) who enjoy atmospheric 2D platformers and exploration. Combat is light; there is no gore.
- **Platforms** (keyboard and controller on all of them):

  | Platform | How it runs |
  | --- | --- |
  | **macOS** (development) | From source (`main.py`), or a packaged app built with `tools/build.sh` |
  | **Linux / Bazzite** on the **ASUS ROG Ally X** handheld | From Steam as a non-Steam game: `tunjo.sh` updates and starts it, or a packaged build. Controller through Steam Input |
  | **Windows** | A ready-to-run download (`Tunjo.exe`, built by GitHub Actions), or a one-command install from source |

- **Display:** 1920×1080 (the Ally X's screen). The world is drawn at full resolution: it is laid out in world pixels (a 640×360 view), and every shape is rasterized at 3 screen pixels per world pixel, so edges are smooth and fine. Text, HUD and menus are drawn at 1920×1080 too.

---

## 2. Monetization

The course project is **free**, delivered as source code. The model below is a **hypothetical** exercise showing how the full game could be sold if it were finished after the course.

### 2.1 Monetization model
**Premium, one-time purchase**, with no ads, no microtransactions and no loot boxes. Story-driven exploration games are usually sold this way, and ads or pay-to-progress would break the atmosphere.
- **Distribution (hypothetical):** itch.io first, with a free demo built from this vertical slice; Steam later. Steam charges a one-time Steam Direct fee per game.
- **Demo strategy:** the vertical slice itself is the free demo; the full game would add more zones and abilities.

### 2.2 Products and prices (hypothetical)

| Product | Contents | Price (USD) |
| --- | --- | --- |
| Demo | This vertical slice: 1 zone, 1 ability, 1 mini-boss | Free |
| Full game | 4–5 zones, 4 abilities, bosses, full story | 9.99 |
| Soundtrack | Original Andean-inspired music | 3.99 |
| Supporter bundle | Full game + soundtrack + digital art book | 14.99 |

---

## 3. Planning and Costs

### 3.1 The team
Solo project. One person covers every role:

| Role | Tasks |
| --- | --- |
| Game design | GDD, rules, room layout, balancing |
| Programming | Engine, physics, algorithms, entities, UI, persistence, audio (with AI assistance from Claude Code, declared in every file) |
| Art | Color palette and procedural terrain; painted parallax backgrounds, title and Steam art (Artlist AI); the Tripo AI → Blender character pipeline |
| Level design | The 8 rooms in the Tiled editor |
| Audio | Sound effects (CC0 recordings, Artlist stingers, synthesis as the fallback); music (six Artlist AI loops) |
| QA and delivery | Playtesting on Mac and the ROG Ally X, builds for Linux, macOS and Windows, video, documentation |

### 3.2 Development time estimate
The course budgets **24 hours**. A vertical slice with a 3D-to-sprite pipeline realistically needs more, so the estimate was stated honestly from the start. The work was done in phases, each ending with a working game, so the project could be handed in at the end of any of them.

| Phase | Content | Estimate (h) | Status |
| --- | --- | --- | --- |
| 0 | Setup, GDD | 3 | Done |
| 1 | Movement feel: loop, input, player physics, camera | 6 | Done |
| 2 | World: Tiled loader, doors, procedural terrain and backgrounds | 9 | Done |
| 3 | Combat, enemies, altars, mini-boss, double jump | 10 | Done |
| 4 | Menus, map, scores, save slot | 6 | Done |
| 5 | Art pipeline, animations, game feel, audio | 10 | Done; then the art and audio upgrade (camera, music, sound, painted backgrounds, the high-resolution world, every creature's Tripo sprite) |
| 6 | Performance and builds (ROG Ally X, macOS, Windows) | 4 | Done |
| 7 | Delivery: final GDD, video script, rubric checklist | 3 | Done |
| | **Total** | **≈ 51** | |

Real hours were not logged per phase. The development log (`docs/DEVLOG.md`) records what each phase changed and what was verified.

### 3.3 Associated costs

| Item | Cost |
| --- | --- |
| Python, pygame-ce, Tiled, Blender, PyInstaller | Free (open source) |
| Font: pygame's built-in default (GNU FreeFont) | Free |
| Tripo AI (3D models, rigging) | Existing personal membership; no extra cost |
| Artlist (AI music, title and Steam art) | Existing personal membership (AI Suite); no extra cost |
| GitHub (repository, Windows builds with Actions) | Free for a public repository |
| Hardware (Mac for development, ROG Ally X for testing) | Already owned |
| **Required total** | **USD 0** |

---

## 4. Mechanics and Game Elements

### 4.1 Detailed description of the game concept
The player moves through connected rooms seen from the side. The camera follows Tunjo inside each room. Leaving through a door fades the screen and loads the neighboring room.

The **goal** is to reach the Sunken Temple Gate (room 8). The way is blocked by a tall shaft in room 2 that cannot be climbed with a single jump. To pass it, the player must:
1. drop through the open hole in room 2 into the Updraft Chasm (room 6) and make the way down it on the rising wind (gliding over spike ledges, weaving down a shaft, riding a gust up over a wall), to the Stone Condor's nest (room 5);
2. free the Stone Condor to earn the **Condor Feather (double jump)**;
3. return to room 2 and climb the shaft. There are two ways back up:
   - up the Updraft Chasm on its rising wind, back out of the hole (rising out of an open hole carries Tunjo onto the ledge beside it);
   - up the nest's platforms through the Fog Caves (room 4) and the Altar of the Mist (room 3). This side of room 2 is cut off from the shaft by the **Fog Seal**, a stone that can't be broken while the condor is corrupted and is gone once it's freed.

The Fog Caves and the Altar can also be visited before the fight, climbing out of the nest before the condor wakes.

This "locked path → ability → return" loop is the defining structure of the genre.

**Victory:** touching the temple gate in room 8 ends the slice and shows the results screen.
**Defeat:** reaching 0 health wakes Tunjo at the last altar rested at, or at the start. There is no game over; deaths are counted and lower the score.

### 4.2 Detailed description of the game mechanics
Each rule states what happens, under what condition, and the consequence. One tile is 24 px; Tunjo's collision box is 18×40 px.

**Movement** (hand-written physics at a fixed 120 steps per second):
- **Run:** holding left/right accelerates Tunjo toward 230 px/s (2,600 px/s² on the ground, 1,700 in the air). Releasing decelerates faster (3,400 px/s²), so stops are precise.
- **Jump:** the jump height is chosen (4.2 tiles) and the launch speed derived from it: v₀ = √(2·g·h), with g = 2,000 px/s². **Releasing Jump while rising multiplies the upward speed by 0.45** (variable jump height): a tap gives a short hop, a hold a full jump.
- **Gravity shaping:** falling uses 1.35 × g, for a weightier fall; near the top of a jump, while Jump is held, 0.6 × g, a short hang that makes landings easier to aim. Fall speed is capped at 900 px/s.
- **Coyote time:** a jump pressed up to 0.10 s after walking off a ledge still counts as grounded.
- **Jump buffer:** a jump pressed up to 0.12 s before landing fires on landing.
- **One-way platforms:** Tunjo can jump up through them and stand on them. Down + Jump drops through.
- **Rising wind (updrafts):** columns of air in the Updraft Chasm, seen as a pale haze with wisps flowing up. Inside one, holding Jump carries Tunjo up; letting go, he glides down slowly and can steer. The wind breathes in gusts. It is placed in Tiled (`updraft` areas with a rise and a glide speed) and works with hand-written physics.
- **Double jump** (after the Condor Feather): one extra jump in mid-air, 3 tiles high. It recharges on landing, and after a pogo.

**Combat:**
- **Slash:** Attack swings a golden arc in front of Tunjo. The hitbox lasts 0.12 s, a new swing needs 0.35 s, and it deals 1 damage. Holding Up slashes upward. A press up to 0.10 s early is remembered.
- **Pogo:** in the air, Down + Attack slashes downward. Hitting an enemy, a projectile or spikes **bounces Tunjo up** (3.2 tiles). Some gaps are crossed this way.
- **Projectiles can be slashed** out of the air.
- **Taking damage:** touching an enemy, a projectile or spikes costs 1 health mask. Tunjo flashes white, is knocked back, loses control for 0.2 s, and is **invulnerable for 1.0 s** (blinking).
- **Spikes and falling out of a room** cost a mask and put Tunjo back on the last safe ground.
- **Enemies** flash white and are knocked back when hit (except the heavy toad), and drop gold when defeated: *tejuelos*, the small hammered gold discs the Muisca traded with (the gold piles in the rooms are heaps of them). The altars, the breakable walls, the Fog Seal, the temple gate and the two relics are painted in the same style.
- **Hit-stop and shake:** a successful hit freezes the whole world for 45 ms (70 ms on a kill, 90 ms when Tunjo is hurt, 250 ms when the condor falls), and the screen shakes in proportion. The shake can be turned off in Options.

**Health and healing:**
- Tunjo starts with **5 health masks**.
- **Water gourds** (healing charges): Tunjo carries 2. Holding Heal for 0.8 s while standing on the ground uses one gourd and restores 2 masks; Tunjo can't move meanwhile. Taking damage cancels it and keeps the gourd. Heal must be released before the next one starts.
- **Altars:** pressing Up beside a lit altar rests there. That refills health and gourds, sets the respawn point and **saves the game**. Defeated enemies return, everywhere.
- **Death:** at 0 masks, Tunjo falls. After 1.2 s the screen fades, and Tunjo wakes at the last altar (or the start) with full health. The death counts against the score, enemies return, and collected gold is kept.

**Breakable walls:** two walls crack when slashed and open after 3 hits. The one in the Fog Caves hides the **Golden Heart**.

**Scoring and time** (the course requires persistent scores or times):
- The run timer counts only while playing. It stops in menus, the map and pause.
- **Score** at the gate:
  `score = 10 × gold + 500 (if the condor was freed) + max(0, 1800 − seconds) − 100 × deaths`, never below 0.
  The slice holds 115 gold in piles, plus 43 more from defeating each enemy once (enemies return, so more can be earned).
- **High scores:** the **top 10 runs** (name, score, time, gold, deaths, condor, date) are stored on disk. Each finished run is stored once, even if a screen is confirmed twice.
- **Save slot:** one slot stores the last altar, abilities, max health, gourds, collected items, broken walls, gold, deaths and time. **Continue** restarts at that altar with that progress, not at an exact position; the menu says so. **New Game** doesn't delete the save (it's replaced at the next rest, and the menu warns about it). Reaching the gate deletes it, so a finished run can't be continued.
- **Where data lives:** in the user's data folder, never the game folder: `~/Library/Application Support/Tunjo` (macOS), `~/.local/share/tunjo` (Linux), `%APPDATA%\Tunjo` (Windows). Files are written atomically (a temporary file, then a rename). A damaged file falls back to defaults with a message, never a crash.

### 4.3 Controls
Keyboard and controller work at the same time. Bindings are stored in `data/bindings.json` (editable without code). On the ROG Ally X, Steam Input presents the built-in controls as an Xbox controller; the shortcut must use Steam's Gamepad layout.

| Action | Keyboard | Controller (Xbox layout / ROG Ally X) |
| --- | --- | --- |
| Move | A / D or ← / → | Left stick or D-pad |
| Jump (hold for higher) | Space | A |
| Drop through a one-way platform | S or ↓ + Space | Down + A |
| Attack (hold Up: slash up; hold Down in the air: pogo) | J | X |
| Heal (hold) | K | Y |
| Rest at an altar | W or ↑ beside it | Up |
| Map | M or Tab | LB or View |
| Pause | Esc or P | Menu |
| Menus: select / back | Enter or Space / Esc | A / B |
| Debug overlay (development) | F3, or start with `--debug` | — |

**Every screen, including name entry, can be used with the controller alone.** The in-game Controls screen reads `bindings.json`, so it always matches.

### 4.4 Levels and missions
One zone, the **Páramo de las Brumas** (the Misty Páramo), in 8 rooms. Rooms are built in the Tiled editor (`niveles/*.tmj`): only the collision tiles and the objects are placed there, and the game draws the terrain from them (the backgrounds are painted per biome). The game checks at start-up that every door leads to a door that leads back.

```
                  [7 Ridge of Frailejones] ──── [8 Sunken Temple Gate]  END
                          │  (shaft: needs double jump)
 [1 Lagoon Shore] ── [2 Frailejón Slopes] ─┄┄─ [3 Altar of the Mist] ── [4 Fog Caves]
     START             ↓ hatch  ┄┄ Fog Seal:          SAVE                    │
                       │        opens when the condor is freed      [5 Stone Condor Nest]
                       ↓                                              MINI-BOSS
                 [6 Updraft Chasm] ───────────────────────────────────────┘
                  down to the nest; back up with the double jump   reward: Condor Feather
```

| # | Room | Size (screens) | Purpose | Enemies | Items / features | Exits |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Lagoon Shore | 2 × 1 | Start; teaches movement and jumping, no enemies | — | 5 gold piles, the lagoon's glow | → 2 |
| 2 | Frailejón Slopes | 2.5 × 2 | Teaches attacking; shows the shaft that can't be climbed yet | 2 Moss Beetles | 4 gold piles; the tall shaft (gate); the **Fog Seal** between the shaft and the east side, open once the condor is freed | ← 1, ↓ 6 (an open hole marked by a down arrow), ↑ 7 (double jump), → 3 (from the east side) |
| 3 | Altar of the Mist | 1 × 1 | An altar: rest and save | — | Altar | ← 2 (the east side), → 4 |
| 4 | Fog Caves | 2 × 2 | Platforming over spikes; teaches the pogo | 1 Moss Beetle, 2 Fog Moths | Breakable wall → **Golden Heart**; 4 gold piles | ← 3, ↓ 5 |
| 5 | Stone Condor Nest | 1.5 × 1 | Mini-boss arena; the doors lock during the fight | The Stone Condor | **Condor Feather** and an altar, after the fight (the save before the fight is at the bottom of the Updraft Chasm) | ↑ 4, ← 6 |
| 6 | Updraft Chasm | 1 × 3 | An updraft descent: glide over a spike field, weave down a shaft between spike nubs, ride a gust up over a wall, glide down to the nest's door; the same wind carries Tunjo back up | 2 Fog Moths, 1 Lagoon Toad | 4 gold piles (one on the wall's top, one in a spike-guarded alcove); an altar by the door to the nest, the save before the fight (a lost fight restarts there) | → 5, ↑ 2 |
| 7 | Ridge of Frailejones | 3 × 1 | Combines every skill: double jump, pogo, combat | 2 Moss Beetles, 2 Fog Moths, 1 Lagoon Toad | 6 gold piles, a second breakable wall | ↓ 2, → 8 |
| 8 | Sunken Temple Gate | 1 × 1 | End of the slice | — | The gate: touching it ends the run | ← 7 |

The fog thickens toward the temple (each room's `fog_level`, from 0.1 at the lagoon to 0.75 at the gate).

**Mission (single goal):** reach the Sunken Temple Gate. **Optional:** find the Golden Heart, and collect gold and avoid deaths for a better score.

### 4.5 Items, weapons and power-ups

| Item | Effect | Where |
| --- | --- | --- |
| **Gold dust** | +amount gold (score); piles placed in Tiled, and nuggets dropped by enemies (3 per beetle or moth, 5 per toad) | Every room except 3, 5 and 8 |
| **Water gourd** | A healing charge; refilled at altars | Start with 2 |
| **Golden Heart** | +1 max health, permanent, refills health | Behind the breakable wall in room 4 |
| **Condor Feather** | Double jump, permanent | Appears in room 5 when the Stone Condor is freed |
| **Altar** | Heal, refill gourds, respawn point, save | Rooms 3 and 5 (room 5's lights up after the fight) |
| **Tunjo's slash** | The only weapon: a golden arc, sideways, up, or down (pogo) | — |

---

## 5. Background

### 5.1 Detailed story and plot
High in the Andes, above the cloud line, lies the páramo: cold grassland of frailejones, moss and still lagoons. Long ago, people brought small golden figures, *tunjos*, to its sacred lagoon as offerings. The lagoon kept them, and its light kept the páramo alive.

One season the lagoon drained, and the **Hollow Fog** came down from the peaks. Where it settles, color fades and creatures turn grey and hostile. The fog's source is hidden beyond a ruined temple swallowed by the mountain.

**Act structure of the slice:**
1. **Awakening (rooms 1–3):** Tunjo wakes in the mud of the dry lagoon, the last trace of its glow inside. Tunjo learns to move, meets the first grey creatures, and finds an altar that still holds a little of the lagoon's light.
2. **The guardian (rooms 4–5):** through the Fog Caves, Tunjo reaches the nest of the Stone Condor. The guardian, petrified by the fog, attacks. When defeated, the stone cracks, the freed condor flies away, and it leaves a feather behind.
3. **The ascent (rooms 6–8):** with the feather, Tunjo rides the updrafts back to the slopes, climbs the ridge, and reaches the gate of the sunken temple. The fog is thicker here, and the gate pulses with grey light. *To be continued.*

The story is told through the environment and short banners (pickups, the condor's freedom, the gate), with no dialogue.

### 5.2 Characters

| Character | Role | Description | Behavior |
| --- | --- | --- | --- |
| **Tunjo** | Hero | A small, flat golden figure with a three-point crown and a spiral on the chest, about 2 tiles tall. Glows faintly | Player-controlled: run, jump, slash in three directions, pogo, heal, rest; double jump later |
| **Moss Beetle** | Enemy (crawler) | A domed stone beetle with moss on its back and one gold eye | Patrols its platform at 45 px/s and turns at walls, ledges and spikes. 2 HP |
| **Fog Moth** | Enemy (flyer) | A grey moth | Hovers near its spot. When Tunjo is within 200 px it glows for 0.5 s (the telegraph), then dives in a straight line at 330 px/s, and flies back. 2 HP |
| **Lagoon Toad** | Enemy (spitter) | A heavy toad with fog-grey skin | Sits still. Every 2.5 s, if Tunjo is in range, it puffs up for 0.4 s (the telegraph) and lobs a glob along a parabola aimed at Tunjo. Isn't knocked back. 3 HP |
| **The Stone Condor** | Mini-boss | A huge condor of cracked grey stone, glowing gold through the cracks | 20 HP; attacks below |

**Stone Condor attacks** (each is telegraphed so the player can react):
- **Awakening:** a stone statue on its perch until Tunjo comes near; it shakes, glows and cries, and the doors lock.
- **Swoop:** rises, then dives across the arena along a **cubic Bézier curve** from one perch to the other. The path's lowest point passes just above the floor: a standing Tunjo is hit, a jumping one clears it. Its shadow on the floor warns where it passes.
- **Feather volley:** wings up and a glow, then a fan of stone feathers aimed at Tunjo: 3 in phase 1, 5 in phase 2.
- **Ground slam** (phase 2 only): hovers above Tunjo, shivers, crashes down and sends two shockwaves along the floor (jump over them), then sits stunned for 1 s: the best moment to strike.
- **Phase 2** starts at half health: brighter cracks, about 30 % shorter waits, faster swoops, and the slam.
- **Defeat:** the stone shakes and sheds ash, bursts into feathers, and the freed golden condor flies away. The Condor Feather appears and the nest's altar lights up.

**Cultural note.** The world is *inspired by* Andean and Muisca imagery: the páramo, frailejones, sacred lagoons, golden votive figures. The creatures and story are original. The drained lagoon echoes the real history of lakes such as Guatavita, partly drained by colonial-era expeditions searching for gold; the game shows that history only as empty ruins reclaimed by the páramo (tapia pisada walls, fallen clay-tile roofs, a loose wooden balcony in the background), without people or violence. The sunken stepped temple in the Guatavita crater is invented: no such building stands there, and its carvings are generic spirals and nested squares, not copies of real Muisca pieces. No real deity or sacred figure is portrayed as an enemy, and the inspiration is acknowledged here and in the credits.

### 5.3 Environments and places

| Biome | Rooms | Look | Atmosphere |
| --- | --- | --- | --- |
| **Lagoon shore** | 1 | A low shore under a dusk sky; the last still water of the drained lagoon, with a wobbling reflection; the Cocora valley's wax palms and an abandoned Salento house in the painted background | Calm, thin fog |
| **Páramo slopes and ridge** | 2, 3, 7 | Mossy rock and grass; behind, a painted páramo (Chingaza, Sumapaz): snowy peaks, a frailejón plateau with glacial lagoons and the hamlet's ruins, big frailejones close by | Drifting spores, fog bands moving |
| **Fog caves** | 4 | Dark rock, hanging vines, spikes; behind, a cavern like the Cueva del Esplendor, daylight falling through a hole in its roof onto a waterfall | Narrow, dim, a single cold glow |
| **Condor nest and chasm** | 5, 6 | A high cliff ledge; a deep vertical chasm with a waterfall down its back wall; below, wax palms and a colonial town like Salento in full colour | Open sky, falling feathers |
| **Temple gate** | 8 | A carved stone gate with gold inlay; behind, the Guatavita crater with a half-sunken (invented) stepped temple in its dark lake | Thick grey fog, ash |

---

## 6. Art

### 6.1 General aesthetic
A **cold, misty páramo with gold as the only warm color**:
- the background palette is blues, blue-greens, mossy greens and ochres;
- **gold** marks everything important to the player: Tunjo, gold dust, altars, the condor's cracks, the gate;
- fog greys the scenery, but never Tunjo.

The intended feel is a **painted canvas that breathes**: layered depth, constant subtle motion (wind, fog, particles), and soft light.

### 6.2 Visual approach
- **Rendering layers:** the world is drawn straight onto the 1920×1080 screen. It's laid out in world pixels (the camera, physics and Tiled use a 640×360 view and 24-px tiles), and each piece of art is built once at 3 screen pixels per world pixel: the hand-written algorithms rasterize the same world-pixel shapes at 3× (`src/raster/hires.py`), so curves, circles and terrain edges have fine, smooth edges instead of 3×3 blocks. Sprite-sheet characters (Tunjo and the creatures) are drawn last, above the front fog; then text, HUD and menus, laid out in 960×540 design units. (The game first had a pixel-art look, a 640×360 world tripled with nearest-neighbour scaling; the author chose a detailed high-resolution look instead.)
- **Camera:** a 640×360 view (Tunjo is 12.5 % of the screen height, 135 px on a 1080p screen), chosen over the first 960×540 view so the characters read on a 7-inch screen. It follows Tunjo with a look-ahead, a dead zone and exponential smoothing, clamped to the room. **During the boss fight** it aims halfway between Tunjo and the condor on both axes, never letting Tunjo come closer than 110×70 px to the edge; the condor is on screen whenever it is close enough to hit Tunjo, and its floor shadow warns of the rest of the swoop. Enemy ranges fit the view: the toad spits from up to 300×170 px, and the condor wakes when Tunjo is within 280 px.
- **The terrain is drawn by code**, from each room's collision layer, with the algorithms written by hand; **the backgrounds are painted** (see Painted parallax below). The heavy work runs once when a room loads, and the result is cached as images, so each frame only copies them.
- **Characters** are **sprite-sheet animations** read from JSON files (frame rectangles, durations, loop flags, the anchor at the feet):
  1. modeled and rigged in **Tripo AI** with animation presets;
  2. rendered in **Blender** by `tools/render_sprites.py`: an orthographic side camera framed once for all animations, a **toon look** (2–3 flat shading bands and an inverted-hull outline), a transparent background;
  3. packed by `tools/pack_sheets.py` into one sheet and its JSON at **3× the world's resolution** (Tunjo: 132 px tall for his 44-px body). Their frames are drawn on the 1920×1080 screen at that resolution, so the character keeps the face, crown and chest spiral of the 3D model, with smooth edges. Characters are drawn above the front fog (the fog never greys Tunjo).

  Until a character's sheet exists, the game uses an **animated placeholder drawn in code** with the same animation names (Tunjo: idle, run, jump, fall, three attacks, heal, hurt, dead). Swapping in the real art needs no code change; this was checked with a test character rendered in Blender. *Current state:* **Tunjo** uses his Tripo AI sheet: a three-quarter view, so the flat figure shows its face and chest spiral; 10 animations. The Moss Beetle, the Fog Moth, the Lagoon Toad and the Stone Condor use 3D-rendered sheets too: modelled and rigged in Tripo AI, their moves keyed in Blender by the project's scripts where Tripo's animations were humanoid only (`tools/leg_walk.py`, `wing_flap.py`, `toad_moves.py`). The condor's freed look is its texture turned gold (`tools/texture_variant.py`); its phase-2 look waits for a texture with gold cracks.

| Algorithm (hand-written, `src/raster/`) | Where it appears in the game |
| --- | --- |
| **Bresenham line** | Map screen (room frames, links between doors, seal markers), cracks on breakable walls and the condor, carvings on altars and the gate, menu panel frames, the hint rune, the feather icon's barbs, the belt and eyes on Tunjo, ripples on still water |
| **Midpoint circle** | The slash arcs (concentric circles cut to the swing's sector), health masks and gourds in the HUD, map altars, glow halos, particles, shells and eyes of the enemies, the mist puffs at a waterfall's foot |
| **Cubic Bézier curve** | Hanging vines and the moss edges along the terrain, the swaying edges of a waterfall, the Stone Condor's swoop path, the feather's spine (and the feather icon on the message cards), menu, splash and reward ornaments |
| **Scanline polygon fill** (with an edge table and an active edge list, so a large shape at 1080p only tests the edges crossing each row) | Water bodies and waterfall sheets, the moss lips and spike thorns, terrain shapes, the bodies of every character (Tunjo's limbs are thin filled quads), the menu's selection diamond, the message icons (heart, seal, altar) and the map's seal markers |
| **Value noise** | Rock texture, the drifting fog, the splash screen's ridge line, the screen shake (smooth random motion), the wobble of water reflections and the drift of ripples, the streaks scrolling down a waterfall |
| **AABB collision** (`src/physics/`) | Tunjo, enemies and gold nuggets against the tile grid, one axis at a time; one-way platforms |
| **Projectile motion** | Jumps (v₀ = √(2gh)), the Lagoon Toad's aimed glob (solved for a flight time), gold drops |
| **2D transformations** | Camera translation, parallax, sprite mirroring, squash and stretch (scaling that keeps the area), world to screen (× 3, every shape rasterized at screen resolution), the water reflection (a vertical flip, y' = 2·surface − y − 1) |

- **Layers (back to front):**
  1. sky gradient;
  2. the painted parallax layers behind the play (see below);
  3. fog bands;
  4. waterfalls;
  5. terrain;
  6. decor (grass, moss, vines), then still water;
  7. props, characters and the slash;
  8. particles and light;
  9. foreground fog;
  10. the painted foreground layer, passing in front of Tunjo.
- **Painted parallax:** each biome's background is a stack of high-definition painted layers, each inspired by a real Colombian landscape. The lagoon is the Cocora valley and Salento (Quindío), in five layers:
  1. a dusk sky;
  2. the far Central Andes with a snowy volcano;
  3. the misty valley of wax palms;
  4. a near slope with palms, a fence and an abandoned Salento house;
  5. dark plants passing in front of Tunjo.

  The páramo is Chingaza and Sumapaz: snowy peaks, a frailejón plateau with glacial lagoons and the hamlet's ruins, big frailejones close behind the play. The cliff (the condor's nest and the updraft chasm) looks down on a colonial town like Salento in full colour (whitewashed houses with red tile roofs, doors and balconies in bright colours, a church tower), with coffee, wax palms and the Central Cordillera around it.

  The caves are the Cueva del Esplendor (Jardín, Antioquia): a cavern wall lit by a shaft of daylight through a hole in the roof, a waterfall, stalagmites and rimstone pools. The temple is the crater of Lake Guatavita: a round forested rim in mist, a dark lake and the half-sunken invented temple with a faint glow in its doorway.

  Each layer moves at its own speed (parallax), and the foreground moves faster than the world. The layers were made with AI image generation, each layer described in words (a reference image passed its style on too strongly), with a continuation panel where a layer would repeat on screen. `tools/prep_background.py` scales each one to 1080 px and makes it tile; where the image ends meet, a skyline morph is used for hard silhouettes and a cross-fade for soft layers. Before the paintings, the backgrounds were silhouette ridges drawn by code (noise and scanline fill) with wax palms, frailejones and ruins; they were removed once every biome had its paintings.
- **Motion and game feel:**
  - squash and stretch on jump and landing (stronger for harder landings);
  - dust puffs from Tunjo's feet;
  - swaying vines and frailejones (a wind function);
  - screen shake and hit-stop on hits, a white flash on damage;
  - ambient particles per biome (spores, gold glints, mist, feathers, ash) from a fixed pool;
  - soft additive glows (Tunjo, altars, pickups, enemy telegraphs).

### 6.3 Music
Andean-inspired instrumentation, mostly quiet and atmospheric: **quena** (flute), **charango**, soft **bombo** (drum) and wind.
- **Six tracks:**
  - `menu` (title and menus);
  - `exploration` (rooms 1, 2, 6 and 7);
  - `caves`;
  - `altar`;
  - `boss`;
  - `temple`.

  Each room names its track in Tiled. When the area changes, the tracks **crossfade over 1.6 s**. Each track is held fully decoded in memory to allow the overlap, about 10 MB per minute, at most two at once.
- **Sources:** original tracks generated with **Artlist's AI music generator** (existing membership). Its terms allow AI-generated output to be used commercially on standard plans, as part of a larger project like this game. Tracks from Artlist's **stock catalog** are not used: their license requires an Enterprise plan for games. Every track is credited in `assets/CREDITS.md`.
- **Current state:** all six tracks are in (Lyria 3 Pro, instrumental, from the briefs in `docs/ART_AUDIO_BIBLE.md`). `tools/make_loop.py` turns each generated track into a seamless loop:
  - it finds the beat from the onset envelope's autocorrelation;
  - it cuts a whole number of bars from the middle, past the intro and before the fade-out;
  - it cross-fades the seam with equal-power curves;
  - it levels the loop to −18 LUFS and encodes OGG Vorbis.

  The loops are 46–112 s long, 9 MB in all; at most two are held decoded (up to about 33 MB during a crossfade). A track is replaced by saving it as `assets/audio/music/<name>.ogg`.
- The game is fully playable with the sound off: every audio cue has a visual cue too.

### 6.4 Sound ambience
- **Sound effects** come from three sources, by name (`src/audio/sfx.py` lists all 30):
  - **24 recordings**: 23 from Kenney's CC0 packs (impacts on stone for the stone creatures, a metal ring in Tunjo's hurt because he is gold, grass footsteps, coins, a blade, menu clicks). They're cut, layered, pitched and leveled by `tools/prep_sfx.py` from a mapping file (`art_src/sfx/sfx_map.json`), so the whole set rebuilds with one command; and the Stone Condor's cry, a bald eagle's scream (CC-BY 3.0, pla1554alaska, OpenGameArt) pitched down, bit-crushed and echoed over a stone rumble, so it sounds like a huge stone bird;
  - **3 musical stingers** from Artlist (an ability, the condor freed, the end);
  - **3 synthesized sounds** for the magic: healing, resting and the fog doors. (The double jump is now a recorded whoosh, pitched up, with a soft gold chime.)
- **The synthesizer** (`src/audio/synth.py`, like the jsfxr tool) still holds a recipe for every sound (waveform, pitch slide, vibrato, arpeggio and volume envelope) and is the fallback whenever a file is missing.
- **Footsteps** follow the run animation: its sheet holds two strides, with the feet widest apart at frames 2.5, 6, 10 and 14, so a step sounds at each contact (every 0.33 s), alternating two grass recordings.
- **The Fog Seal** has its own sound: low stone and a gold bell. Like the stingers, it is longer than 1.5 s, so it ducks the music.
  - Three are: `pickup`, `boss_defeated` and `finish` are short musical **stingers** (4–5 s, cut from Artlist clips at a quiet moment and faded).
  - While an effect longer than 1.5 s plays, the music is **ducked** to 35 % and eased back afterwards, so the stinger and the track don't clash.
  - **Tunjo:** jump, double jump, land, slash, pogo, hurt, heal, death.
  - **Combat:** hit, enemy defeated, boss hit, boss defeated, wall hit and break, parry (slashing a projectile).
  - **Enemies:** the toad's spit, the condor's cry, feather volley and slam.
  - **World:** gold, ability pickup, altar rest, door, the end.
  - **Menus:** move, select, back.
- **Mixing:** 16 channels, each with a role:
  - outcome sounds (death, boss defeated, the end) have their own channel and silence the rest;
  - Tunjo's own sounds have another;
  - when the shared channels are full, an action sound takes over a minor one (gold, landings);
  - two channels carry the music crossfade.

  Master, music and effects volumes are set in Options and apply at once. Without an audio device the game runs muted.
- **Not implemented:** ambient loops (wind, dripping water). The biome particles carry the ambience visually.

---

## 7. Interface

### 7.1 Basic menu designs
All screens share one style: the title painting (or the paused game, darkened) behind a dark panel with a gold frame and Bézier corner ornaments. The selected option is marked with a gold diamond. The button hints at the bottom match the device in use (keyboard keys, or controller buttons).

```
TITLE SCREEN                          MAIN MENU
+--------------------------------+    +--------------------------------+
|  (painted páramo, slow pan,    |    |        [title logo]            |
|   mist bands, gold motes)      |    |                                |
|        [title logo]            |    |   ◆ New Game                   |
|                                |    |     Continue  (greyed if none) |
|   (A) Press to begin           |    |     Options                    |
|                                |    |     Controls                   |
|   A game by <developer>        |    |     High Scores                |
+--------------------------------+    |     Credits                    |
                                      |     Quit                       |
                                      +--------------------------------+

IN-GAME HUD                           PAUSE
+--------------------------------+    +--------------------------------+
| ◉◉◉◉○                          |    |            Paused              |
| ◆◆  ● 128                      |    |   ◆ Resume                     |
| masks / gourds / gold          |    |     Map                        |
|           (the room)           |    |     Options                    |
|   [ The Stone Condor ▬▬▬▬▬ ]   |    |     Controls                   |
|   (boss bar, only in a fight)  |    |     Quit to Menu               |
+--------------------------------+    |   (game frozen and dimmed)     |
                                      +--------------------------------+

MAP (visited rooms, links, altars)    NAME ENTRY (controller-friendly)
+--------------------------------+    +--------------------------------+
|    [7]━━━━[8]                  |    |   New high score!              |
|     ┃                          |    |   Name:  T U N _               |
| [1]━[2]━[3]━[4]                |    |   A B C D E F G H I J          |
|     ┃         ┃                |    |   K L M N O P Q R S T          |
|    [6]┄┄┄┄┄┄[5]  (┄ unvisited) |    |   U V W X Y Z 0 1 2 3          |
|  ◉ you (pulsing)  ○ altar      |    |   4 5 6 7 8 9 - . ! ?          |
+--------------------------------+    |   SPACE   DEL   OK             |
                                      +--------------------------------+
HIGH SCORES                           RESULTS
+--------------------------------+    +--------------------------------+
|  #  NAME   SCORE  TIME  GOLD ☠ |    |   The Sunken Temple Gate       |
|  1  MARA   2 340  14:02  184 1 |    |   Time   14:02  Gold 184  ☠ 1  |
|  2  ...    (new run in gold)   |    |   10×184 + 500 + 958 − 100     |
|  (top 10, saved on disk)       |    |   Score  3 198                 |
+--------------------------------+    +--------------------------------+
```

- **Messages** (`src/ui/cards.py`) come in three styles, all drawn with the game's algorithms:
  - **item messages**, for items gained: floating text near the top, with no box: a drawn icon, a gold title and one line, e.g. *Golden Heart / Maximum health +1*, over a soft dark band that fades out at every edge;
  - **toasts**, for routine notices like *Game saved*: quiet, in the bottom-right corner, on the same soft band;
  - **rewards**, for milestones (the condor freed, the Fog Seal broken, the temple gate): a gold glow, a large title, and an ornament that grows from the center.

  Key and button names follow the device in use, drawn as glyphs (`src/ui/glyphs.py`): a keycap on the keyboard ("Space"), or the Xbox button in its color on a controller (A green, B red, X blue, Y yellow); the stick appears as a disc with an arrow.
- **Font:** the UI uses **Fira Sans Condensed SemiBold** (SIL OFL 1.1, bundled in `assets/fonts/`), chosen by the author over Barlow and Saira Condensed for readability on a 7-inch screen. It is scaled so its capitals match the old default font's height, which keeps every screen's layout. The in-world hints use **Alegreya Sans** (SIL OFL 1.1), a lighter, humanist face chosen by the author, so the help reads as the world speaking rather than a menu. The title screen keeps its own font.
- **In-world hints** (`src/world/hints.py`, Tiled `hint` areas): where a first-time player can get stuck, a faint rune pulses in the world and a short, large pale line fades in above it, clear of Tunjo, while he is near. They fade away once they're no longer needed. There are seven, chosen by the author after an audit of the route:
  - jump and strike at the start (they stay, and show whenever Tunjo passes by);
  - the Fog Seal and its guardian;
  - the two holes on the way to the condor (the slopes' hole to the chasm, the caves' hole to the nest): open, no plank, each marked by a bobbing down arrow until the condor is freed;
  - the cracked heart wall;
  - the chasm's rising wind ("Fall into it, and hold Jump to climb" at the top, "Hold Jump and ride the wind up" at the lift);
  - the cracked ridge wall;
  - once the condor is freed, the double jump: "Double jump: (Jump), then (Jump) again in the air" with a small drawing of the move (two dashed arcs, a dot for the first press, a ring marked 2 for the second), before the caves' spike fields (seen as soon as Tunjo comes up from the nest), at the foot of the caves' climb, and at the bottom and top of the slopes' shaft;
  - the map ("LB / Tab: Open the map") at the Altar of Mist, and at the slopes' hole (under the arrow's line before the condor, on its own after).
- **The map screen** has no panel: the paused game, dimmed, behind a soft dark backdrop that fades out toward its edges, with the title and a gold ornament, like the reward moments.
- **The new-ability screen:** picking up the Condor Feather pauses the game on a full screen in the map's style: "Condor Feather", "New ability: Double jump", the glowing feather, a large drawing of the move (the same dashed arcs as the in-world hints: a dot marked 1 where the jump starts, a ring marked 2 where Jump is pressed again in the air), "Press (Jump), then press (Jump) again in the air" with the button of the device in use, and "Reach higher ledges and cross wider gaps". A or Space continues (after half a second, so a press already under way can't skip it).
- **The seal-breaking moment:** when the condor is freed, a reward card says the Fog Seal far away breaks. The first time Tunjo comes near the seal afterwards, it trembles, then bursts into fog, ash and gold, with a strong shake and a reward card. The map marks seals: grey while sealed, gold once broken.
- **Splash:** a short course card before the title: the university and course names, "Final project · Unit 6" and the tools, on a gold-framed card over a night sky with stars, a páramo ridge and drifting fog. Its parts fade in one after another and the ornament grows from the center; everything is drawn by the game's own algorithms (`src/ui/splash.py`). Any button skips it.
- **Options:** master, music and effects volume (0–10 bars, heard at once), fullscreen on/off, screen shake on/off. Saved when leaving.
- **Controls:** the three-column table (action, keyboard, controller) read from `bindings.json`, plus tips (slash up, pogo, drop through, double jump).
- **Credits:** the developer, the course, the tools and AI assistance, the cultural note; `assets/CREDITS.md` lists every asset and license.
- **Confirmations** (Quit, Quit to Menu, New Game over a save): "No" is selected first, and Back means No.

### 7.2 Flow diagram

```mermaid
flowchart TD
    Splash -->|after 3.4 s or any button| Title
    Title -->|any button| Menu[Main menu]
    Menu -->|New Game| Confirm1{Save exists?}
    Confirm1 -->|no| Game
    Confirm1 -->|yes| Confirm[Confirmation: replaced at next rest]
    Confirm -->|Yes| Game
    Confirm -->|No / Back| Menu
    Menu -->|Continue, only if a save exists| Game
    Menu --> Options & Help[Controls] & Scores[High scores] & Credits
    Options & Help & Scores & Credits -->|Back| Menu
    Menu -->|Quit| Confirm3[Confirmation] -->|Yes| Exit((Exit))
    Game -->|Pause| Pause
    Pause -->|Resume / Pause / Back| Game
    Pause --> PauseOptions[Options] & PauseHelp[Controls] -->|Back| Pause
    Pause -->|Map| Map
    Pause -->|Quit to Menu| Confirm2[Confirmation] -->|Yes| Menu
    Confirm2 -->|No / Back| Pause
    Game -->|Map| Map -->|Map / Back| Game
    Game -->|0 health| Respawn[Wake at last altar, +1 death] --> Game
    Game -->|touch temple gate| Results
    Results -->|score in top 10| Name[Name entry] --> Scores2[High scores] --> Menu
    Results -->|not in top 10| Scores2
```

| From | Input / event | To |
| --- | --- | --- |
| Splash | 3.4 s, or any button | Title |
| Title | Any button | Main menu |
| Main menu | New Game (no save) | Game |
| Main menu | New Game (save exists) | Confirmation (the save is replaced at the next rest) |
| Main menu | Continue (save exists) | Game, at the saved altar |
| Main menu | Options / Controls / High Scores / Credits | That screen; Back returns |
| Main menu | Quit | Confirmation → close the game |
| Game | Pause (Menu / Esc / P) | Pause (world frozen, timer stopped) |
| Pause | Resume, Pause again or Back | Game |
| Pause | Quit to Menu | Confirmation → Main menu (progress since the last altar is lost) |
| Game | Map (LB / View / M / Tab) | Map → Game |
| Game | Health reaches 0 | Wake at the last altar (+1 death) |
| Game | Touch the temple gate | Results (the save slot is deleted) |
| Results | Continue | Name entry if the score makes the top 10, then High scores → Main menu |

Each press is consumed by one screen only: switching screens drops pending presses, so the press that leaves one screen never acts on the next.

---

## 8. Development Roadmap

| Milestone | Phases | Result | Target | Status |
| --- | --- | --- | --- | --- |
| **Milestone 1: playable world** | 0 Setup and GDD · 1 Movement feel · 2 World | Tunjo runs and jumps through all 8 rooms, with procedural scenery and doors | Course weeks 13–14 | Done |
| **Milestone 2: complete game loop** | 3 Combat and progression · 4 Screens and persistence | Enemies, Stone Condor, double jump, altars, menus, save, top-10 scores | Course weeks 15–16 | Done |
| **Milestone 3: polish and delivery** | 5 Art and audio · 6 Builds · 7 Delivery | Animation system and sprite pipeline, game feel, sound, builds for Ally X / macOS / Windows, final GDD, video script | Finals week | Done; then the art and audio upgrade: music, sound, painted backgrounds, every character's sprite |
| **Delivery date** | — | Source code, GDD (Word/PDF), video, organized folder | Finals week (exact date: *to be filled in*) | |

At the end of each phase the game ran and could be shown.

---

## 9. Appendix

### 9.1 Requirement mapping
How each rubric criterion and deliverable of the assignment is met. The detailed checklist, with the exact files and how to see each item, is in `docs/RUBRIC.md`.

| Rubric criterion (weight) | How the game meets it | Where |
| --- | --- | --- |
| GDD and documentation (20 %) | This document; README; a development log; install and build guides; a docstring on every module, class and top-level function | `docs/`, `README.md` |
| Graphics algorithms implemented by hand | Bresenham, midpoint circle, cubic Bézier, scanline polygon fill, value noise; all used in the game (6.2) | `src/raster/` |
| Use of graphics primitives | Lines, circles, curves, filled polygons and noise textures across the terrain, parallax, characters, HUD, map and menus | `src/world/`, `src/entities/`, `src/ui/` |
| Animations | Sprite-sheet animation system (3D-rendered sheets for every character, code-drawn placeholders as the fallback); squash and stretch; particles; swaying vines; painted parallax; fades | `src/core/animation.py`, `src/fx/`, `src/world/decor.py` |
| Memory management and structure | Asset cache with a per-room scope unloaded on every room change; object pools for particles and projectiles; every image converted; nothing created per frame; the F3 overlay shows pools and cache | `src/core/assets.py`, `src/fx/particles.py`, `src/entities/projectiles.py` |
| Game mechanics (20 %) | Movement with coyote time and jump buffer, three-way slash and pogo, healing, 3 enemy types and a two-phase boss, an ability gate, altars | `src/entities/`, `src/physics/` |
| User interface and navigation (15 %) | Splash, title, main menu, pause, map, options, controls, high scores, credits, results, name entry; everything with the controller alone | `src/ui/` |
| Graphics and sound (10 %) | Procedural terrain and placeholder characters, painted parallax backgrounds, 3D-rendered character sheets; recorded and synthesized sound effects with a priority mixer; six music loops with crossfades | `src/world/`, `src/audio/` |
| Scores / times system (10 %) | Run timer, score formula, top-10 table and save slot, written atomically, safe against damaged files | `src/persistence/` |
| Creativity and innovation (10 %) | An original Andean-inspired world; terrain generated from collision data; painted parallax of real Colombian landscapes; a 3D-to-sprite pipeline; runs on a handheld from Steam | Whole game |
| Final delivery and presentation (15 %) | Builds for three systems; video script | `docs/video_script.md`, `docs/BUILD.md` |
| Organized folder (`/src`, `/assets`, `/niveles`, `/data`) | As required | Project root |

### 9.2 Open decisions
| Decision | Status |
| --- | --- |
| Exact jump height, speeds, damage and HP values | The values in 4.2 are the ones in the code. The author has played the full route; they work as they are |
| Whether 2 water gourds make the slice too easy | The full playthrough found the Stone Condor a bit hard, not too easy; **decided:** kept as it is |
| Score formula weights | Implemented as in 4.2; to be checked after several full runs that time, gold and deaths all matter |
| Whether the Lagoon Toad is included | **Decided (Phase 3):** included, in the Updraft Chasm and on the Ridge |
| Title/UI font | **Decided for now:** pygame's built-in font, rendered at full resolution. A pixel font remains an option |
| Music | **Decided:** Artlist AI generation (see 6.3). The six tracks are still to be generated. Before any commercial release, re-check Artlist's current license for AI output used in games |
| Character art | **Done:** Tripo AI → Blender → sheets for Tunjo and every creature (the condor's phase-2 look waits for a gold-crack texture; the Lagoon Toad's moves are to be revisited) |
| Delivery date | Fill in with the course calendar |

---

*Tools / AI assistance: GDD drafted with Claude Code (Claude Opus 5.5, Anthropic) from the author's decisions, and updated to the finished game in Phase 7; to be reviewed by the author before delivery.*
