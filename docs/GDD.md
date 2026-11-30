# Tunjo: Echoes of the Páramo
### Game Design Document — version 0.1 (Phase 0 draft)

Computer Graphics (UTP) · Unidad 6 final project · solo project
Engine: Python + pygame-ce · Genre: 2D Metroidvania (vertical slice)

> This is a living document. Numbers marked *(initial)* are starting values to be tuned during playtesting. When a value changes, the related rules and examples are updated too, not just the number. Undecided points are listed in [Open decisions](#open-decisions), each with how it will be resolved.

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
*Tunjo: Echoes of the Páramo* is a side-view 2D action platformer in the Metroidvania tradition. The player explores a set of interconnected rooms in the high Andean páramo and fights creatures twisted by a grey mist. An ability earned from a mini-boss opens a path that was out of reach at the start.

The core experience is **precise, responsive movement in a world that feels alive**:
- parallax mountains, drifting fog and spores;
- swaying frailejones (the tall, furry-leaved plants of the páramo);
- light glowing from the lagoon.

Everything is drawn by algorithms written by hand for the course.

The project is a **vertical slice**: one zone of about 8 rooms, completed in 15–25 minutes. It is built so it can grow later.

### 1.2 Short description of the story and characters
A small golden votive figure, a **tunjo**, wakes at the edge of a sacred lagoon that has been drained. The **Hollow Fog**, a grey mist that drains color and life from everything it touches, is creeping down from the mountains. Guided by the faint glow of the lagoon, Tunjo climbs the páramo toward a sunken temple where the fog seems to begin.

On the way, Tunjo frees the **Stone Condor**, the ancient guardian of the heights, who has been petrified and corrupted by the fog. In gratitude the condor gives Tunjo one of its feathers, which lets Tunjo jump a second time in mid-air.

### 1.3 Purpose, target audience and platforms
- **Purpose:**
  - **Course:** apply the course's content in one integrated project: vector math and transformations, hand-written rasterization algorithms, real-time animation and physics, interactive interfaces, and persistence.
  - **Player:** a short, atmospheric challenge with a sense of discovery.
- **Target audience:** teenagers and adults (13+) who enjoy atmospheric 2D platformers and exploration. Combat is light; there is no gore.
- **Platforms:**
  - **macOS**, where it is developed (keyboard or controller);
  - **Linux / Bazzite** (a SteamOS-like system) on an **ASUS ROG Ally X** handheld, launched from Steam as a non-Steam game with full controller support. This is a target, not a requirement.
  - Display: internal resolution 960×540, scaled ×2 to 1920×1080.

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
| Programming | Engine, physics, algorithms, entities, UI, persistence (with AI assistance, declared) |
| Art | Tripo AI 3D models, Blender sprite rendering, color palette, procedural scenery |
| Level design | Rooms in the Tiled editor |
| Audio | Selecting/editing sound effects and music |
| QA and delivery | Playtesting, build for the ROG Ally X, video, documentation |

### 3.2 Development time estimate
The course budgets **24 hours**. A polished vertical slice with a 3D-to-sprite pipeline realistically needs more, so the estimate is stated honestly. Each phase leaves a working game, so the project can be handed in at the end of any phase.

| Phase | Content | Estimate (h) |
| --- | --- | --- |
| 0 | Setup, GDD | 3 |
| 1 | Movement feel: loop, input, player physics, camera | 6 |
| 2 | World: Tiled loader, doors, procedural terrain and backgrounds | 9 |
| 3 | Combat, enemies, altars, mini-boss, double jump | 10 |
| 4 | Menus, map, scores, save slot | 6 |
| 5 | Art pipeline, animations, game feel, audio | 10 |
| 6 | Performance and ROG Ally X build | 4 |
| 7 | Delivery: GDD final, video | 3 |
| | **Total** | **≈ 51** |

### 3.3 Associated costs

| Item | Cost |
| --- | --- |
| Python, pygame-ce, Tiled, Blender, Audacity | Free (open source) |
| Fonts (Google Fonts, SIL OFL) | Free |
| Tripo AI (3D models, rigging) | Existing personal membership; no extra cost |
| Mixamo (extra animations, optional) | Free account |
| Artlist (AI music generation, Steam library art) | Existing personal membership (AI Suite); no extra cost |
| Hardware (Mac for development, ROG Ally X for testing) | Already owned |
| **Required total** | **USD 0** |

---

## 4. Mechanics and Game Elements

### 4.1 Detailed description of the game concept
The player moves through connected rooms seen from the side. The camera follows Tunjo inside each room. Leaving through a door loads the neighboring room.

The **goal** is to reach the Sunken Temple Gate (room 8). The way is blocked by a tall shaft in room 2 that cannot be climbed with a single jump. To pass it, the player must:
1. cross the Fog Caves (room 4);
2. free the Stone Condor (room 5) to earn the **Condor Feather (double jump)**;
3. return to room 2 by a shortcut (room 6) and climb.

This "locked path → ability → return" loop is the defining structure of the genre.

**Victory:** touching the temple gate in room 8 ends the slice and shows the results screen.
**Defeat:** reaching 0 health respawns Tunjo at the last altar rested at. There is no game over; deaths are counted and lower the score.

### 4.2 Detailed description of the game mechanics
Each rule states what happens, under what condition, and the consequence.

**Movement** (hand-written physics, one tile = 24 px *(initial)*):
- **Run:** holding left/right accelerates Tunjo to 230 px/s *(initial)*. Releasing decelerates quickly, so stops are precise.
- **Jump:** pressing Jump while grounded launches Tunjo up to about 4 tiles. **Releasing Jump early cuts the upward speed** (variable jump height), so short taps give short hops.
- **Coyote time:** a jump pressed up to 0.10 s *(initial)* after walking off a ledge still counts as grounded.
- **Jump buffer:** a jump pressed up to 0.12 s *(initial)* before landing fires on landing.
- **Gravity and fall:** constant gravity with a terminal fall speed, so long falls stay readable.
- **One-way platforms:** Tunjo can jump up through them and stand on them. Holding down + Jump drops through.
- **Double jump** (after the Condor Feather): one extra jump in mid-air, up to about 3 tiles. It recharges on landing.

**Combat:**
- **Slash:** Attack makes a short arc in front of Tunjo (0.35 s cooldown, 1 damage *(initial)*). Holding up slashes upward.
- **Pogo:** in the air, holding down + Attack slashes downward. Hitting an enemy or a spike **bounces Tunjo up**. This is how some gaps are crossed.
- **Taking damage:** touching an enemy, a projectile or spikes costs 1 health mask. Tunjo is knocked back, flashes, and is **invulnerable for 1.0 s** *(initial)*. Spikes also return Tunjo to the last safe ground.
- **Enemies** flash and are knocked back when hit, and drop gold dust when defeated.
- **Hit-stop:** a successful hit freezes the action for about 50 ms, and the screen shakes slightly. This makes hits feel heavy.

**Health and healing:**
- Tunjo starts with **5 health masks** *(initial)*.
- **Water gourds** (healing charges): Tunjo carries 2 *(initial)*. Holding Heal for 0.8 s while standing still uses one gourd and restores 2 masks. Taking damage while healing cancels it, and the gourd is not used.
- **Altars:**
  - resting at an altar (pressing Up beside it) refills health and gourds, sets the respawn point and **saves the game**;
  - enemies in other rooms respawn when you rest.

**Breakable walls:** some walls crack when slashed 3 times and hide secrets (a Golden Heart, extra gold).

**Scoring and time** (the course requires persistent scores or times):
- The run timer counts only while playing; it stops in menus and pause.
- Score at the end of the slice *(initial)*:
  `score = 10 × gold + 500 (condor freed) + max(0, 1800 − seconds) − 100 × deaths`, with a minimum of 0.
- **High scores:** the **top 10 runs** (name, score, time, gold, deaths, date) are stored on disk. Each finished run is saved once, even if the results screen is confirmed twice.
- **Save slot:** one slot stores the last altar, abilities, max health, gourds, collected items, gold, deaths and elapsed time. **Continue** restarts at that altar with that progress. It does not restore an exact position, and the menu says so to avoid false expectations.
- Data is written to the user's data folder, never the game folder. Corrupt files fall back to defaults with a message, never a crash.

### 4.3 Controls
Keyboard and controller work at the same time. Bindings are stored in a JSON file. On the ROG Ally X, Steam Input presents the built-in controls as an Xbox controller.

| Action | Keyboard | Controller (Xbox layout / ROG Ally X) |
| --- | --- | --- |
| Move | A / D or ← / → | Left stick or D-pad |
| Aim slash up / down, drop through platform | W / S or ↑ / ↓ | Left stick or D-pad up / down |
| Jump | Space | A |
| Attack | J | X |
| Heal (hold) | K | Y |
| Rest at altar / interact | W or ↑ | Up on stick or D-pad |
| Map | M or Tab | View (≡≡) |
| Pause | Esc or P | Menu (☰) |
| Menu confirm / back | Enter / Esc | A / B |
| Debug overlay (development) | F3 | — |

**Every menu, including name entry, can be used with the controller alone.**

### 4.4 Levels and missions
One zone, the **Páramo de las Brumas** (the Misty Páramo), in 8 rooms. Rooms are built in the Tiled editor. Room sizes are 1–4 screens wide or tall.

```
                  [7 Ridge of Frailejones] ──── [8 Sunken Temple Gate]  END
                          │  (needs double jump)
 [1 Lagoon Shore] ── [2 Frailejón Slopes] ── [3 Altar of the Mist] ── [4 Fog Caves]
     START             tall shaft ↑ locked          SAVE                    │
                             ↑                                    [5 Stone Condor Nest]
                             │                                       MINI-BOSS
                       [6 Updraft Chasm] ──────────────────────────────────┘
                        shortcut back to 2          reward: Condor Feather
```

| # | Room | Size (screens) | Purpose | Enemies | Items / features | Exits |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Lagoon Shore | 2 wide | Start; teaches movement and jump with no enemies | — | Gold dust trail | → 2 |
| 2 | Frailejón Slopes | 3 wide, 2 tall | Teaches attack; shows the shaft that can't be climbed yet | 2 Moss Beetles | Gold; tall shaft (gate) | ← 1, → 3, ↑ 7 (double jump), ↓ 6 (one-way, opens from below) |
| 3 | Altar of the Mist | 1 | First altar: rest and save | — | Altar | ← 2, → 4 |
| 4 | Fog Caves | 2 wide, 2 tall | Platforming over spikes; teaches pogo | Moss Beetles, Fog Moths | Breakable wall → **Golden Heart** (+1 max health) | ← 3, ↓ 5 |
| 5 | Stone Condor Nest | 1.5 wide | Mini-boss arena; doors lock during the fight | Stone Condor | **Condor Feather**; altar appears after the fight | ↑ 4, ← 6 |
| 6 | Updraft Chasm | 1 wide, 3 tall | Practice the double jump; shortcut back to room 2 | Fog Moths, Lagoon Toad | Gold | → 5, ↑ 2 |
| 7 | Ridge of Frailejones | 3 wide | Combines all skills: double jump, pogo, combat | All three types | Gold, second breakable wall | ↓ 2, → 8 |
| 8 | Sunken Temple Gate | 1 | End of the slice | — | The gate: touching it ends the run | ← 7 |

**Mission (single goal):** reach the Sunken Temple Gate. **Optional:** find the Golden Heart and collect as much gold dust as possible for a better score.

### 4.5 Items, weapons and power-ups

| Item | Effect | Where |
| --- | --- | --- |
| **Gold dust** | +1 gold (score); small piles and enemy drops | Everywhere |
| **Water gourd** | A healing charge; refilled at altars | Start with 2 |
| **Golden Heart** | +1 max health, permanent | Behind a breakable wall in room 4 |
| **Condor Feather** | Double jump, permanent | Reward for freeing the Stone Condor (room 5) |
| **Altar** | Heal, refill gourds, respawn point, save | Rooms 3 and 5 |
| **Tunjo's slash** | The only weapon: a golden arc | — |

---

## 5. Background

### 5.1 Detailed story and plot
High in the Andes, above the cloud line, lies the páramo: cold grassland of frailejones, moss and still lagoons. Long ago, people brought small golden figures, *tunjos*, to its sacred lagoon as offerings. The lagoon kept them, and its light kept the páramo alive.

One season the lagoon drained, and the **Hollow Fog** came down from the peaks. Where it settles, color fades and creatures turn grey and hostile. The fog's source is hidden beyond a ruined temple swallowed by the mountain.

**Act structure of the slice:**
1. **Awakening (rooms 1–3):** Tunjo wakes in the mud of the dry lagoon, the last trace of its glow inside. Tunjo learns to move, meets the first grey creatures, and finds an altar that still holds a little of the lagoon's light.
2. **The guardian (rooms 4–5):** through the Fog Caves, Tunjo reaches the nest of the Stone Condor. The guardian, petrified by the fog, attacks. When defeated, the stone cracks, the condor is freed, and it leaves a feather behind.
3. **The ascent (rooms 6–8):** with the feather, Tunjo rides the updrafts back to the slopes, climbs the ridge, and reaches the gate of the sunken temple. The fog is thicker here, and the gate pulses with grey light. *To be continued.*

The story is told with environment and short text panels (altars, the gate), with little dialogue.

### 5.2 Characters

| Character | Role | Description | Behavior |
| --- | --- | --- | --- |
| **Tunjo** | Hero | A small, flat golden figure with a simple face and spiral details, about 2 tiles tall. Glows faintly | Player-controlled. Run, jump, slash, pogo, heal, double jump later |
| **Moss Beetle** | Enemy (crawler) | A round, mossy stone beetle | Patrols a platform and turns at edges and walls. 2 HP, contact damage |
| **Fog Moth** | Enemy (flyer) | A grey moth that trails mist | Hovers near its spot. When Tunjo is close, it telegraphs (glows), then dives in a straight line and recovers. 2 HP |
| **Lagoon Toad** | Enemy (spitter, optional) | A heavy toad with fog-grey skin | Sits still and lobs a slow projectile in an arc (parabola) every 2.5 s *(initial)*. 3 HP |
| **The Stone Condor** | Mini-boss | A huge condor of cracked grey stone, glowing gold through the cracks | 20 HP *(initial)*; attacks below |

**Stone Condor attacks** (each is telegraphed so the player can react):
- **Swoop:** screeches and rises off-screen, then dives along a curved Bézier path across the arena. Its shadow on the floor warns where it will pass.
- **Feather volley:** lands and fires 3 stone feathers in a fan.
- **Ground slam** (phase 2 only): crashes down and sends a shockwave along the floor; the player must jump over it.
- **Phase 2** starts at 50 % HP: the cracks glow brighter, it attacks faster, and the slam is added.
- **Defeat:** the stone shatters, the freed condor flies away, the Condor Feather drops, and an altar lights up.

**Cultural note.** The world is *inspired by* Andean and Muisca imagery: the páramo, frailejones, sacred lagoons, golden votive figures. The creatures and story are original. No real deity or sacred figure is portrayed as an enemy, and the inspiration is acknowledged here and in the credits.

### 5.3 Environments and places

| Biome | Rooms | Look | Atmosphere |
| --- | --- | --- | --- |
| **Lagoon shore** | 1 | Cracked dry mud, reeds, a faint glow from the lagoon bed | Calm, dawn light, low fog |
| **Páramo slopes and ridge** | 2, 3, 7 | Rolling grass, moss-edged rocks, rows of frailejones, distant peaks in parallax | Wind, drifting spores, fog banks moving |
| **Fog caves** | 4 | Dark rock, hanging vines and moss, spikes | Narrow, dim, light only from gold and crystals |
| **Condor nest and chasm** | 5, 6 | A high cliff ledge with a nest of branches and bones of stone; a deep vertical chasm with updrafts | Open sky, strong wind, feathers in the air |
| **Temple gate** | 8 | Carved stone half-buried in the mountain | Thick fog, grey light, silence |

The fog grows thicker and greyer as the player gets closer to the temple (a per-room `fog_level`).

---

## 6. Art

### 6.1 General aesthetic
A **cold, misty páramo with gold as the only warm color**:
- the background palette is blues, blue-greens, mossy greens and ochres;
- **gold** marks everything important to the player: Tunjo, gold dust, altars, the condor's cracks, the gate;
- fog desaturates the scenery, but never Tunjo.

The intended feel is a **painted canvas that breathes**: layered depth, constant subtle motion (wind, fog, particles), and soft light.

### 6.2 Visual approach
- **Resolution:** 960×540 internal, scaled ×2 to 1920×1080. All sprites and tiles are designed for that internal size.
- **Characters:**
  1. modeled as stylized 3D figures in **Tripo AI** and rigged/animated (Tripo presets, Mixamo when needed);
  2. rendered in **Blender** from an orthographic side camera with a **toon shader** (2–3 color bands and a dark outline) on a transparent background;
  3. a script packs the frames into sprite sheets with a JSON description (frame rectangles, timing, anchor at the feet, hitbox).
  Until each sheet exists, the game draws a code-made placeholder with the same animation states.
- **Scenery is drawn by code, not painted**, using the course algorithms written by hand. The heavy work happens once when a room loads, and the result is cached as images, so it doesn't slow down each frame.

| Algorithm (hand-written, `src/raster/`) | Where it appears in the game |
| --- | --- |
| **Bresenham line** | Map screen (room links), slash trails, UI frames |
| **Midpoint circle** | Health masks, glow halos, map room markers, particles |
| **Cubic Bézier curve** | Hanging vines, moss and grass edges along the terrain, frailejón leaves, the Stone Condor's swoop path, UI ornaments |
| **Scanline polygon fill** | Mountain and ridge silhouettes in the parallax layers, rock shapes |
| **Value noise** | Rock texture, fog bands, sky variation |
| **AABB collision** (physics) | Tunjo and enemies against the tile grid, one axis at a time |
| **Parabolic motion** | Jumps, the Lagoon Toad's projectiles, gold drops |
| **2D transformations** (translation, scaling, mirroring) | Camera, parallax, sprite flip, squash and stretch |

- **Layers (back to front):**
  1. sky gradient;
  2. 3–4 parallax layers of mountains and frailejón silhouettes;
  3. fog bands;
  4. terrain;
  5. decor (grass, moss, vines);
  6. characters;
  7. foreground silhouettes;
  8. particles and light.
- **Motion and game feel:** squash and stretch on jump and land, dust puffs, swaying vines and frailejones (wind function), screen shake and hit-stop on hits, damage flash, ambient particles (spores, gold glints, mist).

### 6.3 Music
Andean-inspired instrumentation, mostly quiet and atmospheric: **quena** (flute), **charango**, soft **bombo** (drum) and wind.
- One track for exploration, one for the caves, one for the Stone Condor fight; tracks crossfade when the area changes.
- Sources: original tracks generated with **Artlist's AI music generator** (existing membership). Its terms allow AI-generated output to be used commercially on standard plans, as part of a larger project like this game. Tracks from Artlist's **stock catalog** are not used: their license requires an Enterprise plan for games. CC0 tracks (Freesound, OpenGameArt) are the fallback. Every track is credited, including the AI generator used.
- The game is fully playable with the sound off, because every audio cue has a visual cue too.

### 6.4 Sound ambience
- **Ambient loops:** wind on the slopes, dripping water in the caves, a distant condor call.
- **Effects:**
  - Tunjo: steps, jump, land, slash, hit, hurt, heal;
  - pickups: gold dust;
  - world: altar rest, door transition;
  - Stone Condor: screech, slam, stone shatter.
- **Mixing:** separate volumes for music and effects in Options. Important sounds (damage, boss telegraphs) take priority over ambient ones.

---

## 7. Interface

### 7.1 Basic menu designs
All screens use the same style: a misty background with a gold accent, a large serif title, and options navigated with the D-pad/stick or arrow keys. The selected option glows gold.

```
TITLE SCREEN                          MAIN MENU
+--------------------------------+    +--------------------------------+
|                                |    |  TUNJO                         |
|        T U N J O               |    |  Echoes of the Páramo          |
|   Echoes of the Páramo         |    |                                |
|                                |    |   > New Game                   |
|      press any button          |    |     Continue  (Altar of Mist)  |
|                                |    |     Options                    |
|  (fog drifting, Tunjo glowing) |    |     Controls / Help            |
+--------------------------------+    |     High Scores                |
                                      |     Credits                    |
                                      |     Quit                       |
                                      +--------------------------------+

IN-GAME HUD                           PAUSE
+--------------------------------+    +--------------------------------+
| ◉◉◉◉○  ◆◆   ✦ 128   12:34      |    |            PAUSED              |
| masks gourds gold   timer      |    |   > Resume                     |
|                                |    |     Options                    |
|           (the room)           |    |     Controls                   |
|                                |    |     Quit to menu               |
|                                |    |   (game frozen and dimmed)     |
+--------------------------------+    +--------------------------------+

MAP (rooms drawn with Bresenham)      NAME ENTRY (controller-friendly)
+--------------------------------+    +--------------------------------+
|    [7]━━━━[8]                  |    |   NEW RECORD! Score 2 340      |
|     ┃                          |    |   Name:  T U N _               |
| [1]━[2]━[3]━[4]                |    |   A B C D E F G H I J K L M    |
|     ┃         ┃                |    |   N O P Q R S T U V W X Y Z    |
|    [6]━━━━━━[5]                |    |   0 1 2 3 ← OK                 |
|  ◉ you are here   ▲ altar     |    |   (stick to move, A to pick)   |
+--------------------------------+    +--------------------------------+

HIGH SCORES                           RESULTS
+--------------------------------+    +--------------------------------+
|  #  NAME   SCORE  TIME  GOLD ☠ |    |   THE GATE IS REACHED          |
|  1  MARA   2 340  14:02  184 1 |    |   Time      14:02              |
|  2  ...                        |    |   Gold      184                |
|  (top 10, saved on disk)       |    |   Deaths    1                  |
|                                |    |   Score     2 340              |
+--------------------------------+    |   > Save score   Menu          |
                                      +--------------------------------+
```

Options: master, music and effects volume; fullscreen on/off; screen shake on/off.
Controls / Help: the controls table plus short gameplay tips.
Credits: the author, AI assistance, tools, and every external asset with its license.

### 7.2 Flow diagram

```mermaid
flowchart TD
    Splash --> Title
    Title -->|any button| Menu[Main menu]
    Menu -->|New Game| Confirm1{Save exists?}
    Confirm1 -->|no| Game
    Confirm1 -->|yes: overwrite?| Confirm[Confirmation]
    Confirm -->|Yes| Game
    Confirm -->|Back| Menu
    Menu -->|Continue, only if save exists| Game
    Menu --> Options & Help[Controls / Help] & Scores[High scores] & Credits
    Options & Help & Scores & Credits -->|Back| Menu
    Menu -->|Quit| Exit((Exit))
    Game -->|Pause| Pause
    Pause -->|Resume| Game
    Pause --> PauseOptions[Options] -->|Back| Pause
    Pause -->|Quit to menu| Confirm2[Confirmation] -->|Yes| Menu
    Confirm2 -->|Back| Pause
    Game -->|Map| Map -->|Map / Back| Game
    Game -->|0 health| Respawn[Respawn at last altar] --> Game
    Game -->|touch temple gate| Results
    Results -->|Save score| Name[Name entry] --> Scores
    Results -->|Menu| Menu
```

| From | Input / event | To |
| --- | --- | --- |
| Title | Any button / Enter | Main menu |
| Main menu | New Game (no save) | Game |
| Main menu | New Game (save exists) | Confirmation (overwrite) |
| Main menu | Continue (save exists) | Game, at the saved altar |
| Main menu | Options / Controls / High Scores / Credits | That screen |
| Info screens | Back (B / Esc) | Main menu |
| Game | Pause (Menu / Esc / P) | Pause (world frozen, timer stopped) |
| Pause | Resume or Pause again | Game |
| Pause | Quit to menu | Confirmation → Main menu (progress since last altar is lost) |
| Game | Map (View / M) | Map → Game |
| Game | Health reaches 0 | Respawn at last altar (+1 death) |
| Game | Touch the temple gate | Results |
| Results | Save score | Name entry → High scores |

Each input is consumed by one screen only, so a single press can never pass through two screens.

---

## 8. Development Roadmap

| Milestone | Phases | Result | Target |
| --- | --- | --- | --- |
| **Milestone 1: playable world** | 0 Setup and GDD · 1 Movement feel · 2 World | Tunjo runs and jumps through all 8 rooms, with procedural scenery and doors | Course weeks 13–14 |
| **Milestone 2: complete game loop** | 3 Combat and progression · 4 Screens and persistence | Enemies, Stone Condor, double jump, altars, menus, save, top-10 scores | Course weeks 15–16 |
| **Milestone 3: polish and delivery** | 5 Art and audio · 6 ROG Ally X build · 7 Delivery | Real sprites, sound, game feel, Ally X build, final GDD, video | Finals week |
| **Delivery date** | — | Source code, GDD (Word/PDF), video, organized folder | Finals week (exact date: *to be filled in*) |

At the end of each phase the game runs and can be shown. If time runs out, the last finished phase is delivered.

---

## 9. Appendix

### 9.1 Requirement mapping (completed in Phase 7)

| Course requirement / rubric criterion | How the game meets it | Where |
| --- | --- | --- |
| GDD and documentation | This document, README, code docstrings | `docs/`, `README.md` |
| Hand-written graphics algorithms | Bresenham, midpoint circle, Bézier, scanline, noise, used in the scenery and UI | `src/raster/` |
| Graphics primitives | Lines, circles, curves, polygons across terrain, map, HUD | `src/raster/`, `src/world/`, `src/ui/` |
| Animations | Sprite-sheet animation state machine, squash/stretch, particles | `src/entities/`, `src/fx/` |
| Memory management and structure | Asset cache with per-room unload, object pools, cached surfaces | `src/core/` |
| User interface and navigation | Full menu set, controller navigation | `src/ui/` |
| Scores / times | Top-10 table and save slot, written atomically | `src/persistence/` |
| Creativity | Andean-inspired original world, procedural living scenery | Whole game |
| Organized folder (`/src`, `/assets`, `/niveles`, `/data`) | As required | Project root |
| Video | Demo script | `docs/video_script.md` |

### 9.2 Open decisions
| Decision | How it will be resolved |
| --- | --- |
| Exact jump height, speeds, damage and HP values | Tune in Phase 1 and Phase 3 playtests; update this document |
| Whether 2 water gourds make the slice too easy | Playtest room 4 and the Stone Condor; adjust charges or heal amount |
| Score formula weights | Check after a few full runs that time, gold and deaths all matter |
| Whether the Lagoon Toad (optional) is included | **Decided (Phase 3):** included, in the Updraft Chasm and on the Ridge |
| Title/UI font | Moved to Phase 5. Phase 4 uses pygame's default font on a full-resolution UI layer; a pixel font is an option |
| Music source | Artlist AI generation (see 6.3). Before any commercial release, re-check Artlist's current license for AI output used in games |
| Delivery date | Fill in with the course calendar |

---

*Tools / AI assistance: GDD drafted with Claude Code (Claude Opus 5.5, Anthropic) from the author's decisions; to be reviewed and updated by the author as the project evolves.*
