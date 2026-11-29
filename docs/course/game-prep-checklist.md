# Before you start: what you need for the game

Working title: **Tunjo: Echoes of the Páramo**. It's a placeholder, so rename it freely.
Scope: a **vertical slice** Metroidvania (one zone, about 8 rooms, one ability that unlocks a path, 2–3 enemy types, 1 mini-boss).
Build plan: develop on the Mac; test on the ROG Ally X (Bazzite) as a goal, not a requirement.

---

## 1. Software (all free unless marked)

| Tool | What it's for | Status |
| --- | --- | --- |
| Python 3.12+ and the repo `.venv` (pygame-ce 2.5.8 is already installed) | Running the game | ✅ have |
| **Tiled** (mapeditor.org) | Drawing each room's collision tiles, doors, enemies and spawn points | ⬜ install |
| **Blender** | Turning Tripo 3D models into 2D sprite sheets (Claude writes the script; you only run it) | ✅ have |
| **Tripo AI** | 3D models and auto-rig for the hero, enemies and mini-boss | ✅ have |
| **Mixamo** (free Adobe account) | Extra animations if Tripo's presets lack one (attack, hurt, wall slide) | ⬜ optional |
| **Audacity** | Trimming and normalizing sounds to `.ogg` | ⬜ install |
| **jsfxr** (sfxr.me, web) | Quick retro sound effects (jump, hit, pickup) | — |
| A font from **Google Fonts** (OFL license), e.g. *Cinzel* or *Cormorant* for titles | Menus and HUD; it ships with the game | ⬜ pick one |

**On the Ally (Bazzite), only when you reach the last phase:** Desktop Mode, **distrobox** (preinstalled on Bazzite) to build the Linux executable, and Steam's *Add a Non-Steam Game*.

### Music and sound: no extra spending
Nothing paid is needed: art, code and levels are covered by Tripo, Blender, Tiled and the code itself. The gap was **music**: the world is Andean-inspired (quena, charango, bombo, wind), and good free tracks in that style are hard to find. Your existing **Artlist** membership covers it, so the old USD 5–10 music budget isn't needed:
- **Music:** generate original tracks with Artlist's AI music generator. AI output on standard plans can be used commercially as part of a larger project.
- **Don't use Artlist's stock catalog** (human-made music and sound effects) in the game: its license requires an Enterprise plan for games.
- **Sound effects:** Artlist has no SFX generator, so use jsfxr and CC0 sounds from Freesound/OpenGameArt.
- List every track in `CREDITS.md` as "generated with Artlist AI", and re-check Artlist's license before any commercial release.

---

## 2. Assets you will produce (Claude gives you placeholders until then)

The code never waits for art: every character starts as a placeholder and is swapped in when its sheet is ready.

| Asset | How | Animations needed |
| --- | --- | --- |
| **Hero**: a small golden *tunjo* figure brought to life | Tripo: text/image → 3D → auto-rig → presets. Export **FBX or GLB with animations** | idle, run, jump-up, fall, land, attack (×2), hurt, death, double-jump, heal |
| **Enemy 1**: crawler (moss/stone beetle) | Tripo | walk, hurt, death |
| **Enemy 2**: flyer (corrupted moth or bat-spirit) | Tripo | fly, dive, hurt, death |
| **Enemy 3** (optional): spitter (frog-like lagoon creature) | Tripo | idle, spit, hurt, death |
| **Mini-boss**: the corrupted stone condor guarding its nest | Tripo | idle, swoop, ground slam, hurt, defeat |
| **NPC/altar** (save point) | Tripo, static model | 1–2 frame glow (done in code) |

**Tripo tips:**
- Ask for a *stylized, chunky silhouette, readable from the side, T-pose or A-pose, single character, no base*.
- Small details vanish at game size, so prefer big shapes and strong contrast.
- Keep every model's orientation consistent (facing +X or −X); the Blender script assumes one direction.

**Your part in Blender** (basic level is enough):
1. Import the FBX/GLB.
2. Check that the animations play in the Action Editor and rename each action (e.g. `run`, `attack1`).
3. Save as `.blend` in `game/art_src/`.
4. Run the command Claude gives you: `blender -b hero.blend -P tools/render_sprites.py -- ...`.
   It sets up the side camera, the toon shading and outline, the transparent background and the frame export by itself.

---

## 3. Rooms (the part you weren't sure about)

You **don't paint backgrounds**:
- In Tiled you draw **where the ground is** (one tile layer) and place objects: doors, enemies, the altar, the ability, spikes, breakable walls.
- The game **draws the art in code** from that data:
  - textured rock with moss edges along the terrain,
  - parallax mountains,
  - frailejones,
  - fog,
  - light from the lagoon,
  - particles (drifting spores and gold dust).

So designing a room means sketching gameplay with boxes. Claude sets up the Tiled template and the first rooms; you tweak layouts by dragging tiles.

### Suggested 8-room slice (the classic "lock and key" loop)

```
                 [7 Ridge] ─── [8 Sunken Temple Gate: END]
                     │ (needs double jump)
[1 Lagoon Shore] ─ [2 Frailejón Slopes] ─ [3 Altar: save] ─ [4 Fog Caves]
   start/tutorial      tall shaft ↑ locked                         │
                                                          [5 Condor Nest: mini-boss]
                                                                   │ reward: Condor Feather
                                                          [6 Updraft Chasm] → back to 2
```

1. You start at the lagoon and learn to move and jump.
2. The slopes have a shaft you **can't** climb yet.
3. The altar is the save point.
4. The fog caves bring hazards and platforming.
5. You beat the stone condor; freed, it gives you its **feather (double jump)**.
6. A shortcut leads back to room 2.
7. The shaft is now reachable and leads up to the ridge.
8. The temple gate ends the slice and shows your time and score.

---

## 4. Cultural note

The world is *inspired by* Andean and Muisca imagery: páramo, frailejones, lagoons, gold votive figures. Keep it original and respectful:
- Invent your own creatures and story.
- Don't make real deities into enemies.
- Credit the inspiration in the GDD.

---

## 5. Decisions still open (fine to settle with Claude in phase 0)

- Final game name and hero name.
- Whether the dev window is windowed or fullscreen on the Mac (the Ally always runs fullscreen).
- How long the slice should take a first-time player (target: 15–25 minutes).

## 6. Reality check on time

The course budgets 24 h. A polished slice with a Tripo pipeline realistically takes **40–60 h solo**. The prompt is split into phases so that each phase leaves a working, presentable game. If time runs out, you hand in the last completed phase.
