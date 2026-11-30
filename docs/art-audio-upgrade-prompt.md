# Prompt: art and audio upgrade for "Tunjo: Echoes of the Páramo"

> Paste everything below the line into Claude Code, opened at the repository root, **in plan mode**. Work goes one phase at a time; after each phase, review and reply "next phase" or ask for changes.

---

You are improving the art and audio of *Tunjo: Echoes of the Páramo*, my finished 2D Metroidvania vertical slice (Python + pygame-ce), for the Computer Graphics course at Universidad Tecnológica de Pereira. The game works and has been played start to finish on macOS, the ROG Ally X and Windows. This is a **polish project**: the game must stay playable and deliverable at the end of every phase.

## 0. Read first

1. `CLAUDE.md`: the repository rules. All of them apply here (phase by phase, everything in English, no test code in the repo, headless verification from a scratch folder, honesty, AI disclosure in file headers, do only what is asked, I commit and push, my own files are respected).
2. `docs/GDD.md` (version 1.0) and `docs/DEVLOG.md`: what exists and every decision so far. Keep the DEVLOG updated at the end of each phase.
3. `README.md` → "Sprite pipeline" and "Music and sound"; `assets/CREDITS.md`.
4. `docs/course/requirement.txt`: the course rubric. **It still applies.**

## 1. Goals

1. **Music.** Six original tracks with Andean instrumentation (quena, charango, soft bombo, wind), plus short musical stingers.
2. **Sound effects** that sound like a current game, not an old console: impacts, slashes, footsteps, the condor, pickups, menus.
3. **Richer parallax and scenery:**
   - **better palms:** I'm thinking of the **Quindío wax palm** (*palma de cera*, Colombia's national tree, from the Pereira region) for the lower rooms, and richer **frailejones** for the páramo;
   - **old Spanish colonial houses** (whitewashed adobe and *tapia pisada* walls, clay-tile roofs, wooden balconies, in the style of Boyacá villages), ruined and half-swallowed by the fog;
   - **rivers and waterfalls.**
4. **A closer camera.** I find the game too zoomed out: there's too much scenery on screen and the characters' details are lost (Tunjo is about 44 px tall in a 960×540 world, doubled to 1080p, on a 7-inch handheld). Organize the view so the characters read, without breaking the levels.
5. **Real characters** instead of the code-drawn placeholders, as 3D models turned into sprite sheets. **Tunjo is already done** (made in Tripo, 10 animations, in `assets/sprites/tunjo/`). Still to do: the Moss Beetle, the Fog Moth, the Lagoon Toad and the Stone Condor; also optionally a better `attack_down` for Tunjo (the current one thrusts sideways, not down).

## 2. Tools and services

- **MCP servers.** At the start, list the MCP tools this session really has, instead of assuming. When this prompt was written, the session had:
  - **Artlist:** music generation, image generation, 3D generation, style kits, cost estimates, and catalog search for music and sound effects. **It has no sound-effect generation.**
  - **Meshy:** text or image to 3D, auto-rigging, an animation library, remeshing, downloads.

  There was **no Tripo MCP**. If a needed tool is missing, say so and propose the manual route.
- **Tripo AI (my membership) is the route for 3D characters, and I run it by hand:**
  - **You write ready-to-paste prompts**, one block per model, in `docs/tripo-prompts.md`.
  - **I paste them into Tripo**, generate, rig and animate there, and export **GLB with its animations** to `art_src/models/<name>.glb`.
  - **Then I tell you, and you continue** from my exports: inspect them with `render_sprites.py --list`, render, pack, integrate.
  - Don't spend Meshy or Artlist 3D credits on characters unless I ask.
  - Each prompt block holds:
    - the **text prompt** (or an image prompt, if a concept image helps; that image would be an Artlist generation, priced first);
    - the settings to choose in Tripo (style, detail or face count, texture);
    - the **pose** for rigging (T-pose or A-pose for humanoids);
    - which **rig** to pick;
    - the **animation presets** to add, each mapped to the game's animation name (the README's sprite table);
    - what to check before exporting.
  - Write prompts for what reads at the game's size: a character is about 44 px tall on screen (the boss about 72 px). That means bold shapes, clear silhouettes, few small details, and a flat, toon-friendly texture (the renderer adds 2–3 shading bands and an outline).
  - **Tripo's auto-rig is made mainly for humanoids.** Tunjo should work. The beetle, moth, toad and condor may not rig cleanly, so give each creature a fallback: a simpler rig in Tripo, a few bones added by a Blender script, frame-by-frame poses, or keeping its code-drawn placeholder. Say which you recommend.
  - I'll tell you the exact preset names Tripo shows me, if they differ from yours.
- **Cost (strict).** Every generation spends my credits. Before **each** paid call:
  1. get its price with the service's cost tool (Artlist `get_generation_cost`; Meshy's price table);
  2. show me the model, the settings and the price;
  3. wait for my yes.

  Batch requests where possible, and give a total estimate per phase in its plan. Never retry a failed paid call before checking whether it was created and charged.
- **Licenses:**
  - **Allowed:** Artlist **AI-generated** output (music, images, 3D).
  - **Not used:** Artlist's **stock catalog** (music, and catalog sound effects unless their license is confirmed for games on my plan). The GDD records that the stock music license requires an Enterprise plan for games. If in doubt, ask.
  - **Sound effects** therefore come from CC0 libraries (e.g. Kenney.nl audio packs), from short Artlist-generated musical stingers, or from the improved synthesizer. Freesound only with CC0, or CC-BY with attribution.
  - Every asset goes into `assets/CREDITS.md`: source, tool, license, author.
- **Blender 5.x** is installed (`/Applications/Blender.app/Contents/MacOS/Blender`). The character pipeline already exists: `tools/render_sprites.py` → `tools/pack_sheets.py` → `assets/sprites/<name>/`. Reuse it, don't rebuild it.

## 3. Constraints that must hold

- **The hand-written graphics algorithms are graded** (rubric: graphics algorithms and use of primitives, RAA2). Today all scenery is drawn by `src/raster/` (Bresenham, midpoint circle, cubic Bézier, scanline fill, value noise).
  - **Don't replace them with painted images wholesale.** Design a **hybrid**, for example: painted or generated far-background layers; procedural terrain, rivers, fog and foreground; algorithmic effects on top of the new art (Bézier fronds on the palms, noise-animated water, scanline-filled silhouettes).
  - **Before doing anything, show me what stays algorithmic and what becomes art, and how the GDD's algorithm table changes.** If a proposal weakens a graded item, say so.
- **Story and culture.** The world is inspired by the páramo and the Muisca, with an original story and a cultural note in GDD 5.2.
  - Colonial houses bring in the Spanish conquest, which is a sensitive history. (The real Lake Guatavita was partly drained by the Spanish looking for gold; this game's "drained sacred lagoon" echoes that.)
  - **Propose how the houses fit the story, respectfully, before any art is made:** no real people or real violence shown, no glorifying of the conquest.
  - Update the cultural note.
  - **This is my decision; ask me.**
- **Look:** cold páramo blues and greens, mossy ochres, **gold as the only warm accent** (Tunjo, gold dust, altars). Generated art must be brought into this palette and the game's pixel scale: the world is 960×540, doubled to 1920×1080. Propose a post-processing tool (downscale, palette or quantization, seamless horizontal tiling for parallax) under `tools/`, and keep sources in `art_src/`.
- **Performance and memory** (graded, and the Ally X target):
  - a steady 60 FPS on the Ally X;
  - every image `convert()`ed and cached through `AssetCache` scopes (global / room);
  - nothing created per frame;
  - music held decoded costs about 10 MB per minute, so keep loops around 1–2 minutes;
  - measure the frame cost and memory before and after, headless, and report them.
- **Zero-code swaps stay zero-code.**
  - Music: `assets/audio/music/<name>.ogg` (names: `menu`, `exploration`, `caves`, `altar`, `boss`, `temple`).
  - Sound effects: `assets/audio/sfx/<name>.wav|ogg`, named after `src/audio/sfx.py`.
  - Sprites: `assets/sprites/<name>/` (`tunjo`, `moss_beetle`, `fog_moth`, `lagoon_toad`, `stone_condor`), with the animation names in the README table.
  - New systems (new parallax layers, water, props) should follow the same idea: data in Tiled or JSON, art in `assets/`.
- **Don't touch** my files (`src/ui/title_scene.py`, the title images, `art_src/steamgriddb/`) without asking.
- **Builds keep working:** `tools/build.sh` (Linux and macOS), the GitHub Actions Windows build, and `tunjo.sh` / `tunjo.ps1`. A new asset folder must be added to the builds' `--add-data` lines.

## 4. Phases (stop after each one and wait for me)

Each phase ends with:
- the game running;
- a short summary of what changed;
- headless screenshots and, for audio, the list of files and how they were checked;
- what I should try by hand;
- what couldn't be verified;
- **credits spent versus the estimate.**

1. **Phase A: audit, art direction and cost plan.** No paid generation yet.
   - List the available MCP tools.
   - Write a short art and audio bible in `docs/`: palette, references, the palm, frailejón, house and river designs per biome, the music brief per track, the sound-effect list.
   - Propose the hybrid parallax design (what stays algorithmic) and how the colonial houses fit the story.
   - Include the camera and zoom options of Phase B in the decisions to ask me about.
   - Estimate the credits for each later phase.
   - Then ask for my decisions.
2. **Phase B: camera and zoom.** Do this before any new art: the zoom decides the size every background and character is drawn at.
   - **How the view works now:**
     - the world is drawn at 960×540 (`INTERNAL_W/H` in `src/core/config.py`) and doubled with nearest-neighbour scaling to 1920×1080;
     - one tile is 24 px, so a screen shows 40 × 22.5 tiles;
     - the UI layer is separate: drawn at full resolution in 960×540 "design units" through `UI_SCALE`, so it must not change size with the world.
   - **Measure first:** what share of the screen Tunjo and each enemy cover, and what each room shows. Take screenshots of every room at the current zoom.
   - **Propose 2–3 options, with screenshots of each in several rooms** (the Ally's 1920×1080 matters most), and ask me. For example:
     - a smaller world view with an **integer** scale: 640×360 × 3 = 1920×1080 keeps the pixels crisp. Non-integer scales (e.g. 768×432 × 2.5) blur or shimmer the pixel art; say so if you propose one;
     - keeping 960×540 but drawing characters bigger, and why that would or wouldn't clash with the tile art;
     - anything better you find.
   - **What a closer camera touches** (check each one and fix what breaks):
     - the view size and the world/UI split (the UI must keep its full-resolution layout);
     - the camera's look-ahead, dead zone and vertical bias (`src/core/camera.py`), and room bounds: rooms narrower or shorter than the new view, and rooms that were one screen and now scroll;
     - the parallax layers, fog bands and sky, which are generated to the current view size;
     - how far ahead the player can see: the moth's dive and the toad's range, the condor arena (the swoop path and its floor shadow are read across the room), spikes and gaps below;
     - the door transitions, the map screen (unaffected or not), and the F3 overlay;
     - the character render sizes (`--height` in `pack_sheets.py`): decide if sprites should be re-rendered larger for the new zoom, and keep their collision boxes unchanged;
     - the frame cost: a smaller view should be cheaper; measure it.
   - **Physics, jump heights and room layouts stay as they are,** unless I agree to a change.
   - After my choice: implement it, check every room and the boss fight headless with screenshots, measure the frame cost, and update the GDD (resolution, art section).
3. **Phase C: music.**
   - Generate the six tracks with Artlist; for each, show the brief and the cost first, and keep only what I approve.
   - Make them loop seamlessly, export OGG, and check level and length.
   - Add stingers if approved (pickup, boss defeated, the end).
   - Wire nothing new unless needed; the music system exists.
   - Credits. Measure memory and track-change time.
4. **Phase D: sound effects.**
   - Map every sound name in `src/audio/sfx.py` to a source: CC0 file, generated stinger, or improved synthesis.
   - Normalize loudness, keep files short, and drop them in by name.
   - Keep the synthesizer as the fallback (it's part of the "algorithms" story).
   - Credits. Re-balance the volumes by ear with me.
5. **Phase E: parallax and scenery** (drawn for the view size chosen in Phase B).
   - Build the post-processing tool.
   - Generate the approved backgrounds and props: wax palms, frailejones, colonial ruins, river and waterfall layers.
   - Integrate them per biome (`src/world/background.py`, `decor.py`, `biomes.py`).
   - Add algorithmic water (rivers and waterfalls) and any new Tiled object types (documented in the README's Tiled table).
   - Update the GDD's art section and algorithm table.
   - Measure the frame cost on the busiest rooms.
6. **Phase F: the enemies and the condor (Tripo by hand).** Use the sprite sizes decided in Phase B. Tunjo is done; **read `docs/tripo-prompts.md` first**: his section is the worked example, and its "Done" part records every choice and the exact commands.
   1. **Add a paste-ready block per creature** to `docs/tripo-prompts.md` (section 2 there), following Tunjo's: a text prompt or concept-image prompt, the texture advice, the rig, and the animation prompts. Describe them as the GDD does: the Moss Beetle is a domed stone beetle with moss and one gold eye; the Fog Moth is grey with pale eyes; the Lagoon Toad is squat and fog-grey; the Stone Condor is cracked grey stone with gold glowing through the cracks, with phase-2 and freed (gold) variants. Their animation names are in the README's sprite table (`walk`; `fly`, `dive`; `sit`, `puff`; `perch`, `fly` and the `_p2` and `_free` variants).
   2. **Stop and give me one creature's block at a time.**
   3. **From my export:** inspect the GLB's animations, render, pack and check in the game (size against the creature's collision box, feet or anchor, facing, each animation and its fallbacks), with screenshots. Rewrite the prompt if the model needs another pass.

   **Lessons from making Tunjo** (apply them from the start):
   - **Rigging:** Tripo's Humanoid auto-rig, with the Mixamo skeleton, needed a wide A-pose and recognizable hands. Arms hanging straight down put the wrist bones in the hips. **These creatures aren't humanoid:** check Tripo's other rig type ("Otro") first, and propose a fallback per creature (a few bones added by a Blender script, frame-by-frame poses, or keeping its placeholder).
   - **Animation prompts:** describe one physical action with clear phases, say "not dancing", and avoid rhythm words (loop, bob, sway). Keep moves in place, and use the shortest duration. Tripo names AI moves after the start of their prompt, so `--actions` can match a few words of it.
   - **Exports:** one GLB can hold every animation. Check that it really has them (read the GLB's own JSON) before rendering; a first export had none.
   - **Rendering:** a flat or symmetric creature may need a three-quarter `--turn` (Tunjo uses −35; positive showed his back). Use `@start-end` frame ranges to cut wind-ups (the game shows attack poses only briefly) or to split one motion into two animations. Use `--in-place` for presets that travel.
   - **Packing:** check the color against the game's palette at game size. Tunjo's weathered texture needed `--brightness 1.75`; measure, don't guess. Use `--speed` when an animation must fit a game timer. Pack with `--resolution 3`, as Tunjo was (high-resolution characters drawn on the 1080p screen over the pixel-art world), so every creature matches; watch the memory per sheet (Tunjo: about 23 MB).
   - **Before rendering, track the motion** (a bone's position frame by frame in Blender) to choose frame ranges from data rather than by eye.

   Each character must keep the game's collision boxes and read well at the view chosen in Phase B. Phase E can use the same route for 3D props (e.g. a colonial house rendered to a sprite) if that looks better than a 2D generation; propose it.
7. **Phase G: integration and delivery.**
   - A performance pass on the Ally X numbers.
   - All builds working.
   - The GDD (art, music, sound, credits, algorithm table), README, RUBRIC and video script updated.
   - A DEVLOG entry.
   - Propose a new version tag for the Windows release.

## 5. Working style

- Ask before anything that costs credits, changes the story, or replaces a graded algorithmic system.
- Prefer the smallest change that gets the improvement; propose extras rather than doing them.
- Never invent playtest results, timings or costs. Say what was verified headless and what needs my ears, eyes, a controller or the Ally.
- Everything stays in English, except names from the world or the university (páramo, frailejón, *palma de cera*, *tapia pisada*, Universidad Tecnológica de Pereira), written with correct accents.
