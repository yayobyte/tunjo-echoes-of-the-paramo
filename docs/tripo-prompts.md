# Tripo AI prompts

Paste-ready prompts for making the game's characters in Tripo AI by hand. The exports go to `art_src/models/<name>.glb`, and then through `tools/render_sprites.py` and `tools/pack_sheets.py` (see the README's "Sprite pipeline").

**In the game, a character is small:** Tunjo is about 44 px tall on screen (the boss about 72 px), and the renderer flattens the colors into 2–3 toon bands with a dark outline. So the prompts ask for **bold shapes, a clear silhouette and flat colors**. Fine detail disappears at that size.

---

## 1. Tunjo (the hero)

### Text prompt (Tripo → Text to Model)

```
A small stylized golden votive figurine inspired by Muisca tunjos from Colombia, full body, standing in a wide A-pose: both arms raised about 45 degrees away from the body, with clear empty space between the arms and the torso. Flat, elongated, slab-like body with a rectangular torso, a large rectangular head with a simple carved face, and a crown of three flat triangular points on top. Thin straight arms ending in small blocky mitten-shaped hands. Thin straight legs slightly apart, small flat feet. A simple raised spiral emblem on the chest and a thin belt line at the waist. Smooth matte warm gold surface with darker bronze edges. Chunky, clean shapes with a strong readable silhouette. Stylized low-poly game character, single object, no base, no pedestal.
```

**Why the wide A-pose and the mitten hands:** a first model stood with its arms hanging straight down, ending in plain cylinders. Tripo's auto-rig then put the wrist and finger bones in the wrong places: inside the hips on one side, outside the arm on the other. The arm bent into the torso when animated. Arms clearly away from the body, with a recognizable hand at the end, let the rig find the wrists.

### Negative prompt (if Tripo shows the field)

```
pedestal, base, stand, multiple characters, cape, clothing, weapon, realistic human, detailed jewelry, filigree, thin wires, tiny details, shiny chrome, glossy reflections, background, scene
```

### Settings

| Setting | Choose |
| --- | --- |
| Mode | Text to Model (or Image to Model with a concept image; see the end of this section) |
| Style | Plain or none; if offered, "cartoon" or "stylized". Avoid "realistic" |
| Detail / face count | Low to medium (about 5k–15k faces). It ends up 44 px tall |
| Texture | On, standard quality. PBR is fine but not needed: the renderer uses the base color only |
| Pose | **A-pose**: arms away from the body, legs apart (needed for clean rigging) |

### Texture prompt (Tripo's texture step)

The renderer flattens colors into 2–3 toon bands and shrinks Tunjo to 44 px. So the texture needs **a vivid gold** and **strong contrast on the carved details**. Name the gold explicitly: a first try that asked for "bronze brown" details, "darker edges" and "no highlights" came out as dull brown clay.

```
Hand-painted stylized texture. The whole figure is bright, saturated golden yellow, like polished pre-Columbian gold (tumbaga), color #E8BA4A, warm and vivid. Only the carved details are dark: the eyes, the nose outline, the mouth, the chest spiral and the belt line in very dark brown #4A2E10, sharp high contrast. Soft lighter gold on the top faces of the crown, head and shoulders. Clean flat color areas, no texture noise, no scratches, no dirt.
```

Negative prompt, if the field exists:

```
brown, clay, wood, terracotta, dull, desaturated, grey, beige, muddy colors, photorealistic, chrome, dirt, rust, scratches, noise, fine patterns, text
```

If it still comes out dull: keep Tripo's original texture (its first gold was already good), or ask for a saturation and brightness option in `render_sprites.py`, which already rebuilds the materials.

If there's a PBR or material option, keep it **matte** (metalness low or off): the renderer uses only the base color, and metallic materials often export with a dark base color.

### Rig and animations

1. **Rig → Rigging type "Humanoide" (Humanoid), skeleton preset "Mixamo".** The Mixamo skeleton imports cleanly into Blender, and Mixamo's free animation library fits it if Tripo lacks a preset. Then check the skeleton before adding animations:
   - each **wrist joint** is at the end of its arm, and the finger bones are inside the hand;
   - the **elbows and knees** are at the middle of the limbs.

   If a hand's bones are inside the hips or outside the arm:
   1. move the joint markers by hand, if Tripo's rig step allows it; or
   2. regenerate the model with the wide A-pose prompt above; or
   3. export the model without a rig (FBX or OBJ) and rig it on **mixamo.com** (free with an Adobe account), placing the chin, wrist, elbow, knee and groin markers yourself. Mixamo's library also has "In Place" versions of run, jump and attacks.
2. **Add these animation presets.** Pick the **"in place"** version whenever Tripo offers one, so the character doesn't walk out of the frame. Use the closest name Tripo has:

   | Game name | Tripo preset to look for | Needed? |
   | --- | --- | --- |
   | `idle` | Idle, Breathing Idle | **Yes** |
   | `run` | Run, Jog (in place) | **Yes** |
   | `jump` | Jump (rising part) | Recommended |
   | `fall` | Fall, Falling Idle | Optional (falls back to `jump`) |
   | `attack_side` | Slash, Sword Attack, Punch, Attack | Recommended |
   | `attack_up` | Upward attack, Uppercut | Optional (falls back to `attack_side`) |
   | `attack_down` | Downward attack, Stomp | Optional (falls back to `attack_side`) |
   | `hurt` | Hit Reaction, Get Hit, Damage | Recommended |
   | `dead` | Death, Dying, Fall Down | Optional (falls back to `hurt`) |
   | `heal` | Drink, Pray, Kneel, Cheer, Power Up | Optional (falls back to `idle`) |

   With only **idle** and **run**, the game already works: the rest fall back. Write down the exact names Tripo uses; they're needed in step 4 below.

   **Tripo's AI animation box** ("Crea tu propia animación", 20 credits per move, with a duration slider) makes moves the presets don't have. Search the presets first (*respirar, de pie, correr, saltar, caer, ataque, espada, golpe, herido, morir, beber*), then use these prompts for what's missing.

   **How these prompts are written.** A first jump prompt ("a slight floating bob… looping") came out as a dance: motion generators read rhythm words as a dance to repeat. So every prompt:
   1. describes **one physical action** with clear phases, for a platform-game character;
   2. avoids rhythm words (loop, bob, sway, bounce, groove);
   3. says **"not dancing"** outright;
   4. describes Tunjo as a **stiff carved figure** (simple, mostly straight-limbed moves that suit a golden statue);
   5. stays **in place**: no travelling, which would make huge frames and a tiny Tunjo;
   6. uses the **shortest duration that fits** (the game samples 12 frames per second).

   | Game name | Duration | AI prompt |
   | --- | --- | --- |
   | `idle` | 2 s | A small stiff carved golden figure stands still in a relaxed stance. Only subtle breathing: the chest rises and falls slightly. Arms hang at the sides, feet stay planted. No swaying, no stepping, not dancing. Ends in exactly the pose it starts in. |
   | `run` | shortest | A small stiff carved golden figure sprints in place like an athlete: knees drive up, each arm swings forward with the opposite leg, body leans slightly forward. A steady running stride, not dancing, no hip sway, no turning. Runs in place without moving forward. Ends in exactly the pose it starts in. |
   | `jump` (gives `jump` and `fall`) | about 1.5 s | A small stiff carved golden figure does one athletic vertical jump for a platform game: a quick crouch, pushes off hard with both legs, rises straight up with the arms raised, tucks the knees at the highest point, falls back down with the legs stretching toward the ground, lands on both feet in a crouch and stands up. One jump only, not dancing, no spinning. Stays in place horizontally. |
   | `fall` (only if the jump above can't be split) | shortest | A small stiff carved golden figure falls straight down from a height: legs stretched below, arms raised above the head for balance, a small flail of the arms. The feet never touch the ground. Not dancing, no spinning. |
   | `attack_side` | shortest | A small stiff carved golden figure makes one fast sword slash: from a ready stance, the right arm whips forward and across in a wide horizontal arc while the torso twists into the strike. The arm reaches full extension almost instantly, within 0.2 seconds, holds for a moment, then returns to the ready stance. One strike only, feet planted, no stepping, not dancing. |
   | `attack_up` | shortest | A small stiff carved golden figure makes one fast upward slash: the right arm sweeps from the side to straight above the head almost instantly, within 0.2 seconds, and holds there. One strike only, feet planted, not dancing. |
   | `attack_down` | shortest | A small stiff carved golden figure in mid-air makes one fast downward stab: both arms thrust straight down below the feet almost instantly, within 0.2 seconds, and hold there. The feet stay off the ground. One strike only, not dancing. |
   | `hurt` | shortest | A small stiff carved golden figure is struck hard in the chest: the body jolts backward, the head snaps back and the arms fly out to the sides, it staggers slightly, then regains its balance in a standing pose. One reaction only, feet roughly in place, not dancing. |
   | `dead` | 2 s | A small stiff carved golden figure is hit hard and collapses: the knees buckle, it falls backward onto the ground and lies flat and still on its back. Stays in place. Ends lying motionless. |
   | `heal` | 2 s | A small stiff carved golden figure stands still and slowly raises both hands to its mouth as if drinking from a small gourd, holds there for a moment, then lowers the hands. Calm and slow, no stepping, not dancing. |

   - **If a move still dances or travels:** add *"one single movement, then stillness"* and lower the duration. Don't regenerate the same prompt unchanged.
   - **The jump is one full jump on purpose.** Its rising half becomes `jump` and its falling half becomes `fall` (cut by frame range at render time), so both match the same motion.
   - **Credits:** all ten as AI moves cost 200 credits. A good set is idle, run, jump, attack_side and hurt (the rest fall back).
   - **Attacks:** the game currently shows the attack pose only while the slash arc is visible (0.16 s, about 2 frames), so the strike must land in the first fifth of a second. Making the game play the attack animation to its end is a small code change, if wanted.

### Before exporting, check

- Hit play on each animation: the feet stay on the ground, and the figure stays in place.
- The arms don't sink into the body during the run (if they do, the A-pose wasn't wide enough: regenerate).
- The texture shows gold with darker edges.

### Export

- **Format: GLB, with animations included.**
- Save it as **`art_src/models/tunjo.glb`**.
- If Tripo exports **one animation per file**, save each as `art_src/models/tunjo_<game name>.glb` (e.g. `tunjo_run.glb`) and say so: they get merged in Blender.

### Then (in this repository)

1. Import the GLB into Blender (File → Import → glTF 2.0), save it as `art_src/tunjo.blend`, then list its animations:
   ```bash
   /Applications/Blender.app/Contents/MacOS/Blender -b art_src/tunjo.blend -P tools/render_sprites.py -- --list
   ```
2. Render, mapping each game name to the real animation name from that list. Tunjo is flat, so a pure side view would show a thin sliver: render him at a **three-quarter angle**. Tested with the rigged Tripo model: `--turn -35` shows the face and the spiral while he faces right (positive turns show his back):
   ```bash
   /Applications/Blender.app/Contents/MacOS/Blender -b art_src/tunjo.blend -P tools/render_sprites.py -- \
       --out art_src/renders/tunjo --size 256 --fps 12 --turn -35 \
       --actions "idle=<Tripo idle>,run=<Tripo run>,jump=<Tripo jump>,attack_side=<Tripo attack>,hurt=<Tripo hit>"
   ```
3. Pack it, and the game uses it on the next launch. The weathered texture renders too dark at game size (muddy brown), so it's brightened: `--brightness 1.75` measured closest to the game's gold (lit gold 236, 179, 67 against GOLD 232, 186, 74):
   ```bash
   .venv/bin/python tools/pack_sheets.py --in art_src/renders/tunjo --out assets/sprites/tunjo --height 44 --brightness 1.75
   ```
4. In the game, the F3 overlay's `sprites:` line should say `sheets tunjo`.

### Optional: a concept image for more control (Image to Model)

Text to Model may come out too round, too detailed, or in the wrong pose. If so, a front-view concept image gives Tripo a clearer target. Generate it in Tripo's **Generate image** step (or any image tool), then use **Image to Model**:

```
Front view of a single stylized golden figurine character, a reference image for a 3D model. Centered, full body visible with space around it, straight-on orthographic front view, no perspective, plain light grey background, no shadow. A flat slab-like Muisca tunjo votive figure standing in a wide A-pose: both arms raised about 45 degrees away from the body, with clear empty space between the arms and the torso, ending in small blocky mitten-shaped hands. Rectangular torso, a large rectangular head with a simple carved face, a crown of three flat triangular points, thin straight legs slightly apart, small flat feet. A simple spiral on the chest, a thin belt line. Matte warm gold with darker bronze edges. Clean, chunky, low-detail shapes, no other objects.
```

**Which image model** (Tripo's list: GPT Image 2 and 2.5, Nano Banana, Nano Banana 2 and Pro, Midjourney): pose and layout accuracy matter most here.
- Try the free **Nano Banana** first.
- If the arms or hands come out wrong, use **GPT Image 2.5** (Tripo calls it the most precise) or **Nano Banana Pro**.
- Avoid **Midjourney** for references: it's artistic and loose with exact poses.

**Check the image before making 3D:** both arms clearly away from the body, a block hand on each, the whole figure visible. Image retries cost far less than 3D ones.

### Done: how Tunjo's sheet was made (to rebuild it)

- **Source:** `art_src/trippo/tripo_convert_e1a6515c-….glb`: one GLB with 13 animations. Imported into Blender and saved as `art_src/tunjo.blend`. Tripo named the AI moves after the start of their prompts.
- **Choices** (from tracking the hand and hips frame by frame, at Blender's 24 fps):

  | Game animation | From | Frames | Why |
  | --- | --- | --- | --- |
  | `idle` | "…stands still in a relaxed st" | all | |
  | `run` | `run` (preset) | all, `--in-place` | The preset runs forward |
  | `jump` / `fall` | "…does one athletic vertical j" | 15–23 / 23–30 | Rising to the peak (frame 23), then falling to standing height |
  | `attack_side` | "…one fast sword slash: " | 22–34 | The arm is fully out by frame 24 (the game shows the attack pose only 0.16 s) |
  | `attack_up` | "…one fast upward slash:" | 2–14 | The hand peaks at frame 6 |
  | `attack_down` | "…in mid-air makes one fast do" | 8–20 | It thrusts sideways rather than down: a better pogo pose than idle, and a candidate to regenerate |
  | `heal` | "…stands still and slowly rais" | all | |
  | `hurt` | `hit_to_head` | 2–30, `--in-place` | A bigger, clearer recoil than `hit_to_stomach` |
  | `dead` | `defeat_03` | 44–84, `--in-place`, played 1.5× | The fall, sped up to end on the ground within the game's 1.2 s before the fade |

  Not used: `box_01`, the 0.96 s slash (weak reach), the first jump (it danced).

- **Commands:**
  ```bash
  /Applications/Blender.app/Contents/MacOS/Blender -b art_src/tunjo.blend -P tools/render_sprites.py -- \
      --out art_src/renders/tunjo --size 256 --fps 12 --turn -35 --in-place "run,hurt,dead" \
      --actions "idle=relaxed st,run=run,jump=athletic vertical@15-23,fall=athletic vertical@23-30,attack_side=sword slash: @22-34,attack_up=upward slash@2-14,attack_down=fast do@8-20,heal=slowly rais,hurt=hit_to_head@2-30,dead=defeat_03@44-84"
  .venv/bin/python tools/pack_sheets.py --in art_src/renders/tunjo --out assets/sprites/tunjo \
      --height 44 --brightness 1.75 --once "attack_side,attack_up,attack_down,hurt,dead,jump,fall" --speed "dead=1.5" \
      --resolution 3
  ```
  The render takes about 2 minutes. `art_src/renders/` only feeds the packer and can be deleted afterwards.
  `--resolution 3` came after the closer camera (640×360 ×3). At 45 px, each sprite pixel became a 3×3 block, and the face, crown, spiral and arms were lost even as clean pixel art (`--colors 14 --outline 3a220c` was tried). A 132-px sheet drawn on the full-resolution screen keeps them, with smooth edges. The sheet wraps at 2048 px: 1984×1507, about 12 MB in memory plus 11 MB of mirrored frames.

---

## 2. Enemies and the Stone Condor

Written one at a time (`docs/art-audio-upgrade-prompt.md`, Phase F): each block is tried in Tripo and checked in the game before the next one. These creatures aren't humanoid, so each block names the rig type to try first and a fallback if it doesn't rig cleanly.

### 2.1 Moss Beetle (`moss_beetle`)

**In the game:** a crawler that patrols its platform at 45 px/s and turns at walls, ledges and spikes; 2 HP. Its collision box is 28×18 world px; the sheet is packed **22 px tall** (66 px at `--resolution 3`), so it's half Tunjo's height. It needs **one animation, `walk`**. The game handles being hit (a white flash and a knockback) and defeat (it disappears with a sound and drops gold nuggets), so it needs no hurt or death animation. It faces **right** (the packer can flip it with `--facing left`).

**What must read at 66 px:** a dark grey stone dome with a cap of green moss on top, short dark legs underneath, and **one gold eye** on the front of the head (gold is the game's colour for Tunjo, relics and treasure, so here it says: this creature carries gold, it drops 3 nuggets). Everything else is noise at that size.

#### Text prompt (Tripo → Text to Model)

```
A small stylized beetle creature carved from dark grey stone, side-scrolling game enemy. A high rounded dome-shaped shell like a smooth river stone, covering most of the body, with a thick cushion of bright green moss growing on the top of the dome and a few small tufts hanging over its rim. A short blocky stone head at the front with one single large round glowing gold eye on the side of the head, no other eyes. Six short, thick, clearly separated legs underneath, each with two segments, spread out to the sides in a wide stance with clear empty space between the legs and the shell. Chunky, clean shapes with a strong readable silhouette. Stylized low-poly game creature, single object, standing on its legs, no base, no pedestal.
```

**Why "clearly separated legs… empty space":** the same lesson as Tunjo's A-pose. Legs merged into the shell can't be rigged.

Negative prompt (if Tripo shows the field):

```
pedestal, base, ground, multiple creatures, wings, horns, mandibles, pincers, antennae, two eyes, many eyes, realistic insect, hairy, spikes, thin wires, tiny details, shiny, glossy, background, scene
```

#### Settings

| Setting | Choose |
| --- | --- |
| Mode | Text to Model (or Image to Model with the concept image below) |
| Style | Plain or "cartoon"/"stylized"; avoid "realistic" |
| Detail / face count | Low (about 5k–10k faces): it ends up 66 px tall |
| Texture | On, standard quality; matte |

#### Texture prompt (Tripo's texture step)

```
Hand-painted stylized texture. The shell and legs are dark cool grey stone, color #4E5558, with slightly lighter grey #737B7C on the upper curves and very dark grey #2A2E30 underneath and on the legs. A thick cap of bright mossy green #5E8A4E on top of the dome with lighter green #8AB06A highlights. The single eye is bright saturated gold #E8BA4A with a small dark pupil. Clean flat colour areas, strong contrast between the green moss and the grey stone, no texture noise, no scratches, no dirt.
```

Negative prompt, if the field exists: `brown, rust, beige, desaturated moss, photorealistic, chrome, glossy, noise, fine patterns, text`.

#### Rig

1. **Try a multi-legged rig type first**, not "Humanoide": in Tripo's rig step pick the type for six-legged or insect creatures if the list has one (some versions call it *hexapod*), otherwise **"Otro"** (Other). Check that there are bones in the legs before adding the animation.
2. **If the legs don't get their own bones,** or the preset leaves some legs still, don't spend more credits on animations. Fallbacks, in order:
   1. **`tools/leg_walk.py` keys the walk in Blender** on the rig Tripo made (used for the beetle: see "Done" below). If a leg has no bones at all, its bones would have to be added first, by a script, from the exported model.
   2. **A two-pose sheet**: the static model rendered twice with the shell tilted a few degrees back and forth, like the current placeholder's two frames. No rig needed.
   3. Keep the code-drawn placeholder.

#### Animation

Search the presets first (*caminar, andar, walk, crawl, insect*). If there's none, use Tripo's AI animation box:

| Game name | Duration | AI prompt |
| --- | --- | --- |
| `walk` | shortest | A small stone beetle walks steadily in place: its six short legs step in two alternating groups of three, the shell stays level and only rocks very slightly with each step, the head stays still and looks forward. A plain walking gait, not dancing, no bouncing, no turning. Walks in place without moving forward. Ends in exactly the pose it starts in. |

The game plays it while the beetle patrols; at 45 px/s a full step cycle of about 0.5 s looks right (`--speed walk=…` at packing time adjusts it without regenerating).

#### Optional: a concept sheet (Image to Model, multi-view)

```
A character model sheet of one stylized stone beetle creature, reference images for a 3D model: the same creature shown in four separate orthographic views in a row (front, right side, back, left side), each full body with space around it, no perspective, plain dark grey background, no shadow. A high rounded dome-shaped shell of dark grey stone with a thick cushion of bright green moss on top, one single large round gold eye on the front of the dome, six short thick legs clearly separated from the shell and spread out underneath. Clean, chunky, low-detail shapes. Crop the four views and use them in Image to Model's multi-view mode.
```

**What worked (1 December 2026): a model sheet, split into Tripo's multi-view input.** The concept image came back as a model sheet (`art_src/models/image_0.png`): a big three-quarter beetle, then front, right, back and left views, plus a wireframe, close-ups and captions. The author cropped the front and three side views and gave them to **Image to Model's multi-view mode** (one main image and three extra views). Tripo then sees the creature from four sides, so the back and the legs come out consistent. So for the other creatures, a sheet with labelled front, right, back and left views is welcome: crop the four views, leave out the wireframe, close-ups and text.
- **Choose "Malla Smart" (Smart Mesh), not "Modelo HD".** The HD model came out at about 4.9 million faces: too heavy to auto-rig and wasted at 66 px tall. Smart Mesh makes a clean low-poly mesh for games and rigging. Aim for about 10k–20k faces, or run Tripo's **Topología** (retopology) step on an HD model to that target before rigging.
- `art_src/models/moss_beetle_concept.png` (the big beetle cut out of the sheet onto a plain background) is a single-image alternative, not needed when the four views work.

#### Export and then (in this repository)

- **Export:** GLB with the animation, saved as **`art_src/models/moss_beetle.glb`** (or wherever is convenient: say the path).
- From the export I:
  1. read the GLB's own JSON to check that the animation is really in it;
  2. import it into Blender (`art_src/moss_beetle.blend`) and list the animations;
  3. render a side view (a small `--turn`, about −20, may show the moss on top better; to be measured), for example:
     ```bash
     /Applications/Blender.app/Contents/MacOS/Blender -b art_src/moss_beetle.blend -P tools/render_sprites.py -- \
         --out art_src/renders/moss_beetle --size 256 --fps 12 --turn -20 --in-place walk \
         --actions "walk=<Tripo walk>"
     .venv/bin/python tools/pack_sheets.py --in art_src/renders/moss_beetle --out assets/sprites/moss_beetle \
         --height 26 --resolution 3
     ```
  4. check it in the game: its size against the 28×18 box, the feet on the ground, the facing as it turns, and the colour at game size (`--brightness` if it renders dark, measured as for Tunjo); with screenshots.

#### Done: how the beetle's sheet was made (to rebuild it)

- **Source:** `art_src/models/moss_beetle.glb`. A concept sheet was made in Tripo (GPT Image 2.5); its front, right, back and left views went into multi-view Image to Model with **Malla Smart**, which gave about 19,600 triangles. The GLB was imported into Blender, its textures packed, and saved as `art_src/moss_beetle.blend`.
- **The rig, and why the walk is made in Blender.** The beetle has **seven legs**: three per side plus one under the eye. Tripo's auto-rig chose its *octopod* (eight-legged) template, with 32 bones. The mesh was weighted correctly (each foot belongs to one bone chain), but the chains were uneven: the rear legs got 2 bones, others 3 or 4, and 8 bones hold almost nothing. Tripo's walk preset (`preset:octopod:walk`) moved only four legs. **Both rear legs and the middle-right leg stood still**, which the author noticed in the game.

  Uploading the model back to Tripo would most likely re-run the same auto-rig. So the skeleton is kept and **`tools/leg_walk.py`** keys a new walk, `walk_all_legs`:
  - it finds the feet from the mesh and the hip bone of each leg;
  - it swings every rigid stone leg at its hip, in two alternating groups, as insects walk: front-left, rear-left, middle-right and the front leg; then middle-left, front-right, rear-right;
  - stance is 60 % of the cycle and the step 40 %, at ±22° swing and 20° lift, on a 16-frame cycle;
  - each foot slides back along the ground and lifts as it steps forward;
  - the front leg points straight ahead, so it only lifts.

  Measured: all seven feet move 0.15–0.17 units front to back and lift 0.06–0.10 units.
- **Angle:** `--turn -35`, as for Tunjo. At 0 the forward-facing eye doesn't show; at −35 the eye and the moss cap both read.
- **Size and colour:**
  - packed **26 px tall**: the shell fills the 28-px collision box, and the spread legs reach about 8 px past each side, which is forgiving (a touch on a leg tip doesn't count);
  - the stone measured (83, 81, 72) against the placeholder's (112, 116, 122), so `--brightness 1.4`.
- **Checked in the game** (headless, the Fog Caves beetle): it walks left with the eye leading, stops at the spikes, turns and walks right with the eye leading; its feet stay on the ground; all seven legs step.
- **Commands:**
  ```bash
  # once: the walk with all legs (saved into the .blend)
  /Applications/Blender.app/Contents/MacOS/Blender -b art_src/moss_beetle.blend -P tools/leg_walk.py -- \
      --name walk_all_legs --frames 16 --swing 22 --lift 20 --save
  /Applications/Blender.app/Contents/MacOS/Blender -b art_src/moss_beetle.blend -P tools/render_sprites.py -- \
      --out art_src/renders/moss_beetle --size 256 --fps 12 --turn -35 \
      --actions "walk=walk_all_legs@0-14"
  .venv/bin/python tools/pack_sheets.py --in art_src/renders/moss_beetle --out assets/sprites/moss_beetle \
      --height 26 --resolution 3 --brightness 1.4
  ```
  Frames 0–14 of the 16-frame cycle at 12 fps give 8 frames, one cycle with no duplicate. The sheet is 1048×79 px. `art_src/models/moss_beetle_walk.glb` is the same model exported with both walks, Tripo's and `walk_all_legs`, to view in any glTF viewer.

### 2.2 Fog Moth (`fog_moth`)

**In the game:** a flyer that hovers near its spot; when Tunjo comes within 200 px it glows for 0.5 s (the warning: the glow is drawn by the game), then dives at him in a straight line at 330 px/s for 0.8 s and flies back; 2 HP. Its collision box is 26×20 world px. It needs **two animations**:
- **`fly`**: hovering, a steady wing beat. Shown while it hovers, during the warning glow and while it flies back;
- **`dive`**: wings swept back, the body pointed forward like an arrow. Shown only during the dive. Without it, the game shows `fly` faster.

Being hit and defeat are handled by the game, as for the beetle.

**What must read at game size** (about 24–28 px tall): pale grey wings spread wide (the wings *are* the silhouette), a small dark furry body, and **two pale glowing eyes**, the cold, ghostly look of the Hollow Fog. No gold: it isn't a treasure creature (it still drops 3 nuggets, as every enemy does).

**Seen from the front, not the side:** a moth in profile is one thin wing edge. The placeholder shows it facing the camera with both wings spread, and the sheet should too (see Render, below).

#### Concept sheet (Image to Model, multi-view)

The route that worked for the beetle: a sheet with four views, cropped, into multi-view Image to Model.

```
A character model sheet of one stylized fog moth creature for a 2D game, reference images for a 3D model: the same creature shown in four separate orthographic views in a row (front, right side, back, left side), each full body with space around it, no perspective, plain dark grey background, no shadow. A moth with its four wings spread wide and flat to the sides in a T-pose, the forewing and hindwing on each side overlapping into one broad solid wing shape with clear empty space between the wings and the body. Wings pale ash grey with soft darker grey bands and a faint misty pattern, slightly ragged edges like torn fog. A small, dark charcoal, fuzzy body with a thick furry collar, two short feathery antennae, and two large round pale glowing eyes, ice white with a faint blue tint. Six thin legs tucked under the body. Clean, chunky, low-detail shapes, a strong readable silhouette.
```

Crop the four views (leave out any close-ups, wireframes or text) and use them as the main image plus the three extra views.

**Why "each side… one broad solid wing shape":** a bird-type rig has one wing per side. Four separate wings would need bones the template doesn't have; a fore and hind wing that read as one shape per side rig like a bird's wing.

#### Settings

| Setting | Choose |
| --- | --- |
| Mode | Image to Model, multi-view (the four cropped views) |
| Mesh | **Malla Smart** (Smart Mesh), not "Modelo HD": about 10k–20k faces |
| Texture | On, standard quality; matte |

#### Texture prompt (if Tripo offers a texture step)

```
Hand-painted stylized texture. Wings pale ash grey #A9AEB2 with softer darker grey bands #6E7478 near the body and along the edges, a faint misty pattern, no bright colours. The body and antennae dark charcoal grey #34363C, soft and fuzzy. The two eyes pale ice white #D2E6F0, as if glowing. Clean flat colour areas, no texture noise, no gold, no yellow, no brown.
```

#### Rig

1. **Try Tripo's bird or winged rig type first** (*ave*, *avian*, *bird*), otherwise "Otro" (Other). Check before adding animations that **each wing has its own bone** at its root (by the body) and that the body has one.
2. **If Tripo's animations don't fit the rig** (for the moth they came out humanoid only), export the rigged model without animations: `tools/wing_flap.py` keys `fly` and `dive` in Blender on Tripo's skeleton (see "Done" below). A moth's wing is a stiff plate, so turning it at the root is a natural flap.

#### Animations

Search the presets first (*volar, aletear, fly, flap, hover, bird*). Otherwise, the AI animation box:

| Game name | Duration | AI prompt |
| --- | --- | --- |
| `fly` | shortest | A moth hovers in one place in the air: its wings beat steadily, sweeping up high above the body and down below it, the body stays level and still with the legs tucked, the antennae point forward. A plain hovering flight, not dancing, no turning, no travelling. Ends in exactly the pose it starts in. |
| `dive` | shortest | A moth in mid-air folds its wings back tight along its body like an arrow and holds that pose, the body tilted forward and slightly down, the antennae swept back. One quick motion into the folded pose, then it holds still. Not dancing, no flapping, no turning, stays in place. |

If Tripo's flap is too slow, `--speed fly=…` at packing time speeds it up without regenerating (the placeholder beats about 4.5 times a second).

#### Export and then (in this repository)

- **Export:** GLB with the animations, saved as **`art_src/models/fog_moth.glb`**.
- From the export I:
  1. read the GLB's JSON (meshes, skin, animations), check every wing moves, and track the motion to pick frame ranges;
  2. import it into Blender (`art_src/fog_moth.blend`) and render it **facing the camera**: `--turn 90` or `-90` shows the front, and a partial turn (about −60) keeps both wings spread while the head leans toward the screen's right, so the left/right flip in the game still means something. Measured, as for Tunjo and the beetle;
  3. pack it so the body and wings roughly cover the 26×20 box (likely `--height 24`–`28`, set from the render), `--resolution 3`, `--brightness` measured against the placeholder's grey;
  4. check it in the game: hovering, the warning glow centred on it, the dive and the return, facing as it turns, with screenshots.

#### Done: how the moth's sheet was made (to rebuild it)

- **Source:** `art_src/models/fog_moth.glb`. The concept sheet `art_src/models/image_3.png` (front, right, back, left) went into multi-view Image to Model with Malla Smart, giving about 19,600 faces. The moth is built upright, facing the camera (−Y), wings spread along X. Tripo rigged it with a non-humanoid skeleton of 56 bones, and each of the four wings got its own chain: upper-left `bone_7`, lower-left `bone_25`, upper-right `bone_12`, lower-right `tripo::Spine_1`.
- **Tripo's animations didn't work for it:** its presets and AI moves came out humanoid only, so the author exported the rigged model without animations.
- **`tools/wing_flap.py`** finds the wing chains from the skeleton (chains starting near the middle line, pointing mainly sideways and reaching far out) and keys two actions:
  - **`fly_wings`:** a 12-frame beat; every wing turns at its root about the front-back axis, ±32°, the lower wings slightly smaller and later, and the body bobs opposite the stroke;
  - **`dive_wings`:** the wings sweep back 65° (and down 12°), easing in over the first 40 %, then held.

  `art_src/models/fog_moth_anim.glb` is the model exported with both.
- **Angle:** `--turn -90`, straight to the camera, like the placeholder. −60 was tried; its lean made the dive pose read less clearly.
- **Size, colour, timing:**
  - packed **24 px tall** (about 37 px wide with the wings, the placeholder's 36): the body fills the 26×20 box and the wings reach past it;
  - the wings measured (94, 93, 92) against the placeholder's (150, 154, 162), so `--brightness 1.6`;
  - `--speed fly=1.75` gives about 3.5 beats a second;
  - `--once dive` holds the folded pose for the rest of the 0.8 s dive.
- **Checked in the game** (headless, the Fog Caves moth near (1164, 624)): it hovers flapping; the warning glow is centred on it; it dives with its wings folded and hits Tunjo (white flash); it flies back facing home.
- **Commands:**
  ```bash
  # once: the two actions (saved into the .blend)
  /Applications/Blender.app/Contents/MacOS/Blender -b art_src/fog_moth.blend -P tools/wing_flap.py -- --save
  /Applications/Blender.app/Contents/MacOS/Blender -b art_src/fog_moth.blend -P tools/render_sprites.py -- \
      --out art_src/renders/fog_moth --size 256 --fps 12 --turn -90 \
      --actions "fly=fly_wings@0-10,dive=dive_wings"
  .venv/bin/python tools/pack_sheets.py --in art_src/renders/fog_moth --out assets/sprites/fog_moth \
      --height 24 --resolution 3 --brightness 1.6 --speed "fly=1.75" --once dive
  ```
  `fly_wings@0-10` at 12 fps gives 6 frames, one beat with no duplicate; the dive gives 7. The sheet is 1443×73 px.

*The Lagoon Toad and the Stone Condor follow, one at a time.*

---

*Tools / AI assistance: prompts written with Claude Code (Claude Opus 5.5, Anthropic) from the GDD's character descriptions.*
