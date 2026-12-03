# Art and audio bible: *Tunjo: Echoes of the Páramo*

The art direction and plan for the art and audio upgrade (`docs/art-audio-upgrade-prompt.md`). Written in Phase A, before any generation. Items marked **Decision** waited for the author.

**The author's decisions** (30 November 2026):
- **Camera:** option B, 640×360 ×3 (§3). **Done in Phase B**; see the DEVLOG for the final values. The boss camera frames both axes, the toad's range is 300×170 and the condor's wake distance is 280.
- **Colonial ruins:** option 1, the emptied village, with the cultural note of §5.
- **Scenery:** wax palms, richer frailejones, water, and painted far layers (§4, §6).
- **Audio:**
  - six tracks with Lyria 3 Pro;
  - three stingers;
  - footsteps, a small code change (§7, §8).
- **Every paid generation** is still quoted and approved one at a time.

**Credits spent:** Phase C (music) used 2,250, as estimated: 7 Lyria 3 Pro tracks at 300 (one test, then five) and 3 Lyria 3 clips at 150. The balance went from 15,820 to 13,570. Then 150 more replaced the `pickup` cue, which the author found too much like salsa: 13,420 left. Phase D (sound effects) used no credits: Kenney's CC0 packs, which the author downloaded (kenney.nl refuses scripted downloads). The painted ground, spikes and gold (after the upgrade, December 2026) used 2,080: 350 for the páramo pilot (10,230 → 9,880) 1,730 for the other biomes, the spikes and the gold (9,880 → 8,150), 900 for the props, the relics and a new cliff plank (8,150 → 7,250), 1,650 for the side faces and the foreground objects (7,250 → 5,600), and 330 for the cracked walls' three stages (5,600 → 5,270); see `art_src/terrain/*/SOURCE.txt` and `art_src/items/SOURCE.txt`.

## 1. Services available (checked on 30 November 2026)

| Service | Status | Used for |
| --- | --- | --- |
| **Artlist** (MCP) | Connected. AI Suite plan, 15,820 of 16,500 credits left, renews 30 December 2026 | Music (Lyria 3 / Lyria 3 Pro), images (backgrounds, concept art) |
| **Meshy** (MCP) | **Not usable:** the API key is rejected (401). Not needed: characters go through Tripo | — |
| **Tripo AI** | No MCP; the author runs it by hand | 3D creatures (Phase F) |
| **Blender 5.3** | Installed | `tools/render_sprites.py` |

**Prices quoted by Artlist** (quotes only; nothing generated):

| Generation | Model | Credits |
| --- | --- | --- |
| Music track, 1–1.5 min, instrumental | Lyria 3 Pro | 300 |
| Music clip, 30 s (for stingers) | Lyria 3 | 150 |
| Image 2K, medium quality (16:9, or 2:3 with a transparent background) | GPT Image 2.6 | 90 |
| Image 2K, high quality | GPT Image 2.6 | 130 |

## 2. Palette

The palette doesn't change; generated art is brought into it (§6).

- **Cold base:**
  - night sky `#12 1C 34` → `#46 68 78`;
  - ridges in blue-greys `#54 68 7C` … `#22 32 36`;
  - rock `#2E 3A 42`;
  - moss `#58 74 56`;
  - grass `#84 98 66`;
  - mist `#BE CD D2`.
- **Per biome:**
  - lagoon: lighter;
  - cave: near-black blues;
  - cliff: pale stone;
  - temple: grey-violet.

  The exact values are in `src/world/biomes.py`.
- **Gold is the only warm accent:**
  - gold `#E8 BA 4A` and dark gold `#96 68 26`;
  - only on Tunjo, gold dust, altars, relics, the condor's cracks and the gate.
- **New elements and their colors:**
  - **whitewash** on the colonial walls: a greyed off-white, never brighter than the mist;
  - **clay-tile roofs:** a desaturated brown-grey. Not orange: orange would compete with the gold;
  - **water:** the sky's colors reflected, plus a cold cyan glint.

## 3. The camera (Phase B)

### 3.1 Measured today (960×540 ×2)
- **Tunjo:** 45 px of 540, so **8.3 % of the screen height** (90 physical pixels on the 1080p screen).
- **Enemies:** the beetle is 18 px tall, the moth 20, the toad 24, so 3.3–4.4 % of the height. The condor is 46 px (8.5 %).
- **Rooms:**
  - one screen: 40×23 tiles (altar, temple);
  - wide: 60–120 tiles (nest, lagoon, ridge);
  - tall: 45 tiles (caves, slopes), 68 tiles (chasm).
- **The 23-tile rooms** are 552 px tall, 12 px more than the view, so today they almost don't scroll vertically.

### 3.2 Options (mock-ups and timings: §3.3)

| Option | View | Scale | Tunjo on screen | Crisp? | Frame cost* |
| --- | --- | --- | --- | --- | --- |
| **A. Today** | 960×540 | ×2 | 90 px (8.3 %) | Yes | 3.15 ms |
| **B. Closer (recommended)** | 640×360 | ×3 | 135 px (12.5 %) | **Yes**, every pixel a 3×3 block | **1.73 ms** |
| C. In between | 768×432 | ×2.5 | 112 px (10.4 %) | **No:** pixels alternate between 2 and 3 px wide, which shimmers when the camera moves | 2.25 ms |
| D. Bigger sprites | 960×540 | ×2, characters ×1.5 | 135 px | Yes | ≈ A |

\* World draw, scale and UI, averaged over 600 frames in the Ridge of Frailejones, headless on the Mac. These are relative numbers; the Ally needs its own measurement.

**Why not D:** the tiles (24 px), grass, moss and rocks stay small while the characters grow. A character 1.5× the world's pixel grid looks pasted on, with pixels of two sizes side by side. The collision boxes would also no longer match the art.

### 3.3 What B changes (Phase B work)
- **View size and UI:**
  - Split the constant: a world `VIEW_W/H` (640×360, scale 3), and the UI's design units, which stay at 960×540 so the HUD and menus don't move.
  - The UI files read `INTERNAL_W/H` as design units today; only `game.py`, `play_scene.py`, `background.py` and `fog.py` switch to the world view.
- **Camera** (`src/core/camera.py`):
  - look-ahead 90 → about 70;
  - dead zone 80×110 → about 56×74;
  - vertical bias −40 → about −30;
  - tuned with screenshots.
- **Every room now scrolls in both directions.** No room is smaller than the view.
- **Parallax and fog:**
  - ridge heights and fog bands are set in pixels of a 540-px view;
  - they become fractions of the view height, so the mountains sit where they do today.
- **Seeing ahead:** the view shrinks from 480 to 320 px each side of the center.
  - **Lagoon Toad:** it fires from up to 430 px away, which would be off screen. Proposal: fire only when on screen (a rule kept to the toad), or a range of 300 px.
  - **Stone Condor:**
    - it wakes when Tunjo is within 560 px. That already happens just off screen today; with B it happens well off screen. Proposal: wake at 300 px.
    - The swoop crosses the whole arena (1,440 px), so the camera loses it. Proposal: a "boss camera" in the nest during the fight, which centers between Tunjo and the condor, or locks to the arena's middle. The arena is 336 px tall from the flight height to the floor, so it fits in 360 px.
  - **Ledges and planks below:** in the mock-ups the planks below the cave ledge are out of view. The camera's look-down (holding down) may need a small vertical look-ahead. The F3 dev keys stay as they are.
- **Characters:**
  - Tunjo's sheet can be re-rendered at `--height 44` as today. The 3× scale already enlarges it, and his boxes don't change.
  - Proposal: keep the current sizes. A future 640×360 sheet doesn't need more resolution.
- **Unaffected:** the map screen (UI layer), the door fades, physics, jump heights, room layouts.

**Mock-ups** (made headless with a scratch script, outside the repo):
- views A, B and C in six rooms, plus a condor swoop;
- 1:1 crops of Tunjo in each.

They show framing only: the fog bands and ridge heights weren't retuned for B and C.

## 4. Scenery per biome

| Biome (rooms) | Wax palm | Frailejones | Colonial ruins | Water |
| --- | --- | --- | --- | --- |
| **Lagoon shore** (1) | Far: a valley of palms below the páramo | A few, as today | **Decision** (§5) | **The drained lagoon:** a thin, still strip of water with reflections, and a dry mud basin |
| **Páramo** (slopes 2, altar 3, ridge 7) | No (too high, see the note) | **Richer:** near frailejones with Bézier leaf rosettes and silver-white hairs, mid-distance clusters, dry skirts of old leaves | **Decision** (§5) | Thin streams falling from the slopes, in the background |
| **Caves** (4) | No | No | No | Drips and a dark pool (optional) |
| **Cliff** (nest 5, chasm 6) | Far, in the valley below | Few | No | **A waterfall** down the chasm's back wall; mist at its foot |
| **Temple** (8) | No | No | No (the temple is pre-Hispanic) | Still, dark water at the gate's foot (optional) |

**A note on the wax palm.** *Ceroxylon quindiuense* grows in the Andean cloud forest, at about 2,000–3,100 m, below the páramo (as in the Cocora Valley, Quindío). So it fits best **seen below**, in the far layers of the lagoon and cliff rooms, rather than growing next to frailejones.

**The palm's design:**
- a very tall, thin, pale-grey trunk with darker rings;
- a small crown of 8–12 arching fronds high above the canopy;
- in the far layers, a palm is a silhouette 40–90 px tall.

## 5. Colonial ruins and the story (**Decision**)

The real Lake Guatavita was partly drained by Spanish expeditions looking for gold, and this game's "drained sacred lagoon" already echoes that. Colonial ruins would make the echo more visible. Three ways to do it, all with no people, no violence, no religious symbols and no glorifying:

1. **The emptied village (recommended):**
   - The ruins of a small colonial-era hamlet on the lower slopes:
     - tapia pisada walls;
     - fallen clay-tile roofs;
     - a wooden balcony hanging loose.
   - Long abandoned, they're being taken back by moss, frailejones and the fog.
   - The environment tells that the gold-seekers who emptied the lagoon left long ago, and the páramo outlasted them. Tunjo walks past; nothing is said.
   - It appears in the far and mid layers of the lagoon and slopes, plus one mid-layer ruin in the ridge.
2. **A distant living village:**
   - Small whitewashed houses on the valley floor, seen only far below in the lagoon and cliff backgrounds, lights dim in the fog.
   - It adds the Boyacá landscape without a story claim. It's the lightest option.
3. **No colonial elements:** keep the world pre-Hispanic and natural (palms, frailejones, water only).

**Proposed cultural note** (GDD 5.2, for option 1):

> The world is *inspired by* Andean and Muisca imagery: the páramo, frailejones, sacred lagoons, golden votive figures. The creatures and story are original. The drained lagoon echoes the real history of lakes such as Guatavita, partly drained by colonial-era expeditions searching for gold; the game shows that history only as empty ruins reclaimed by the páramo, without people or violence. No real deity or sacred figure is portrayed as an enemy, and the inspiration is acknowledged here and in the credits.

## 6. Hybrid parallax: what stays algorithmic

**Proposal:** only the **farthest layer** of each biome becomes art. Everything nearer stays drawn by `src/raster/`, and the new elements are drawn by code too.

| Layer (back → front) | Today | Proposed |
| --- | --- | --- |
| Sky | Gradient, one fill per row | Same |
| **Farthest layer** | Noise ridge, scanline fill | **Painted image** per biome (distant peaks, the palm valley, the village or ruins far off), post-processed into the palette, tiled horizontally |
| Mid layers | Noise ridges, scanline fill | Same, plus **wax palm silhouettes** (scanline trunk, Bézier fronds) and **ruins** (scanline polygons: walls, roof outline, gaps) |
| Nearest layer | Ridge with frailejón silhouettes (rectangle + disc) | **Richer frailejones:** Bézier leaf rosettes and dry skirts |
| Fog bands | Tileable value noise | Same, positions as fractions of the view |
| **Water (new)** | — | Surface: a scanline-filled body, edge ripples drawn with Bresenham segments moved by value noise; reflections: the sky colors, flipped and offset; waterfall: scanline-filled sheets with noise-scrolled streaks, plus mist particles from the existing pool |
| Terrain, decor, particles | Code | Same |

**The post-processing tool** (Phase E, `tools/prep_background.py`), from `art_src/backgrounds/` to `assets/backgrounds/`:
1. Downscale to the view's pixel grid: a layer 360 px tall for option B.
2. Quantize to the biome's palette: nearest color, with an optional ordered dither.
3. Make the left and right edges join for horizontal tiling: cross-fade the ends.
4. Export a PNG with alpha, loaded through `AssetCache` in the "room" scope and `convert_alpha()`ed.

**Data, not code:**
- a biome names its far art, e.g. `far_art: "lagoon_far"`;
- new Tiled object types: `water` (rectangle), `waterfall` (rectangle), `ruin`, `palm` (points, for mid-layer props);
- a missing image falls back to today's noise ridge.

### 6.1 GDD algorithm table: before → after

| Algorithm | Today | Added uses | Lost uses |
| --- | --- | --- | --- |
| Bresenham line | Map, cracks, carvings, frames, Tunjo's belt | Water ripple lines; roof tile lines and cracks on the ruins | None |
| Midpoint circle | Slash, HUD, halos, particles, eyes | Waterfall mist puffs | None |
| Cubic Bézier | Vines, moss, frailejón leaves, condor swoop, ornaments | **Palm fronds**, richer frailejón rosettes, waterfall edges | None |
| Scanline fill | Ridges, terrain, bodies, diamond | **Palm trunks, ruin walls and roofs, water bodies** | The farthest ridge per biome (the other 2–3 ridges stay) |
| Value noise | Rock, fog, ridges, shake | **Water surface and waterfall streaks** | The farthest ridge's profile |
| 2D transformations | Camera, parallax, mirroring, squash, 2× scale | Water reflection (a vertical flip); **3× scale** | None |

No graded algorithm loses a use it can't spare: each farthest ridge that becomes art is one of 3–4 ridge layers per room, and new uses are added.

## 7. Music brief (Phase C)

All instrumental, Andean (quena, charango, soft bombo, wind), slow and misty, with gold-warm moments only at altars. **Length 60–90 s, made to loop** (the loop point is cut and cross-faded by hand), about 10–15 MB decoded each. Proposed model: **Lyria 3 Pro, instrumental, 300 credits a track.**

| Track | Rooms | Mood and brief | Tempo |
| --- | --- | --- | --- |
| `menu` | Title, menus | Wind over the páramo, a lone quena phrase, a sense of a long wait | Slow, no beat |
| `exploration` | Lagoon, slopes, chasm, ridge | Walking music: charango ostinato, a soft bombo, a hopeful quena melody, fog between phrases | ~85–95 BPM |
| `caves` | Fog Caves | Dark and close: low drone, sparse drips (tuned percussion), breathy flute far away | Slow, sparse |
| `altar` | Altar of the Mist | Rest and warmth: a slow charango arpeggio, a soft pad, the only warm-sounding track | Slow |
| `boss` | Condor Nest | Tension: driving bombo, low quena calls, wind gusts | ~120 BPM |
| `temple` | Temple Gate | Ancient and heavy: low drones, stone percussion, a distant processional flute | Slow |

**Stingers** (optional, 30 s clips, 150 credits each, trimmed to 2–4 s):
- `pickup` (ability gained);
- `boss_defeated` (the condor freed);
- `finish` (the end).

They replace synthesized sounds of the same names (`src/audio/sfx.py`), so they need no code.

## 8. Sound effects (Phase D)

27 names in `src/audio/sfx.py`. A file of the same name in `assets/audio/sfx/` replaces the synthesized one. **Sources:** CC0 packs (Kenney.nl: *Impact Sounds*, *RPG Audio*, *Interface Sounds*) and the improved synthesizer. Freesound only as CC0, or CC-BY with credit.

| Sound | Proposed source |
| --- | --- |
| `jump`, `double_jump` | CC0 (cloth/whoosh) + a short synth sparkle for the double jump |
| `land` | CC0 (soft foot on grass and stone) |
| `slash` | CC0 (blade whoosh) |
| `pogo` | CC0 (metal tap) + synth pitch rise |
| `hurt`, `death` | CC0 (impact) layered with synth |
| `heal`, `rest` | Improved synth (bell-like), the gourd's light |
| `hit`, `boss_hit`, `wall_hit` | CC0 (stone and metal impacts) |
| `enemy_die`, `wall_break` | CC0 (rock crumble) |
| `parry` | CC0 (metal clink) |
| `spit`, `volley`, `slam` | CC0 (wet pop; feather whoosh; heavy stone impact) |
| `condor_cry` | Improved synth (a falling, airy cry); CC0 bird recordings rarely fit a stone condor |
| `gold` | Improved synth (soft chime) |
| `pickup`, `boss_defeated`, `finish` | Artlist stingers (§7) or improved synth |
| `door` | CC0 (fog whoosh) |
| `ui_move`, `ui_confirm`, `ui_back` | CC0 (Kenney *Interface Sounds*) |

**Footsteps** are new: there is no step cue today. Adding one is a small code change (a cue on the run animation's contact frames), so **it needs approval** (**Decision**). Each file is loudness-normalized, mono, under 1 s except stingers.

## 9. Credit plan

| Phase | What | Count | Credits |
| --- | --- | --- | --- |
| B. Camera | No generation | — | 0 |
| C. Music | 6 tracks, Lyria 3 Pro, 300 each, plus one retry budgeted for half of them | 6–9 | **1,800–2,700** |
| C. Stingers | 3 clips, Lyria 3, 150 each (optional) | 0–3 | 0–450 |
| D. SFX | CC0 and synthesis | — | 0 |
| E. Backgrounds | 5 far layers, medium quality (90), about 2 tries each; 2–3 high-quality (130) where needed | 10–13 | **900–1,300** |
| F. Creatures | Artlist: optional concept images for Tripo, 90 each | 0–8 | 0–720 |
| | **Artlist total** | | **2,700–5,170** of 15,820 |
| F. Creatures | **Tripo** (the author's plan): model, rig and about 3 AI moves × 4 creatures at 20 credits per move (from Tunjo) | ~12 moves | ~240 for moves, plus model and rig costs at Tripo's prices |

Every paid call is quoted and approved one by one before it runs; these are upper bounds.

---

*Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic); prices quoted by the Artlist service on 30 November 2026.*
