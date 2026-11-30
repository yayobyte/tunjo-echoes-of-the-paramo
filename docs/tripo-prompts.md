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

*To be written: one at a time, after Tunjo works in the game, by the art and audio upgrade plan (`docs/art-audio-upgrade-prompt.md`, Phase E). Tripo's auto-rig targets humanoids, so each creature also gets a fallback if it doesn't rig cleanly.*

---

*Tools / AI assistance: prompts written with Claude Code (Claude Opus 5.5, Anthropic) from the GDD's character descriptions.*
