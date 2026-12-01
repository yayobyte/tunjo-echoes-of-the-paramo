# Credits

Every external asset used by the game is listed here, with its author, source and license. Assets made for this project (code-drawn graphics, Tripo/Blender sprites) are listed too, along with the tool used to make them.

## In the game now

| Asset | Type | Made by | How | License |
| --- | --- | --- | --- | --- |
| Scenery, parallax, fog, glows, particles | Graphics | This project | Generated in code with the hand-written algorithms in `src/raster/` | Part of this project |
| Tunjo (`assets/sprites/tunjo/`) | Sprite sheet | Cristian (Yayo) Gutierrez | 3D model, rig (Mixamo skeleton) and animations made in **Tripo AI** (from a concept image generated in Tripo; Tripo's animation presets and AI animation); rendered and packed with `tools/render_sprites.py` and `tools/pack_sheets.py`. Source: `art_src/trippo/*.glb`, `art_src/tunjo.blend` | The author's Tripo AI membership |
| Moss Beetle (`assets/sprites/moss_beetle/`) | Sprite sheet | Cristian (Yayo) Gutierrez | Concept sheet generated with GPT Image 2.5 in Tripo; 3D model (multi-view Image to Model, Smart Mesh), and rig (Tripo's octopod rig) made in **Tripo AI**; the walk keyed by this project's `tools/leg_walk.py` (Tripo's preset left three legs still); rendered and packed with `tools/render_sprites.py` and `tools/pack_sheets.py`. Source: `art_src/models/moss_beetle.glb`, `art_src/moss_beetle.blend` (with the new walk), `art_src/models/moss_beetle_walk.glb` | The author's Tripo AI membership |
| Fog Moth (`assets/sprites/fog_moth/`) | Sprite sheet | Cristian (Yayo) Gutierrez | Concept sheet generated in Tripo; 3D model (multi-view Image to Model, Smart Mesh) and non-humanoid rig made in **Tripo AI**; the flap and dive keyed by this project's `tools/wing_flap.py`; rendered and packed with `tools/render_sprites.py` and `tools/pack_sheets.py`. Source: `art_src/models/fog_moth.glb`, `art_src/fog_moth.blend`, `art_src/models/fog_moth_anim.glb` | The author's Tripo AI membership |
| Lagoon Toad (`assets/sprites/lagoon_toad/`) | Sprite sheet | Cristian (Yayo) Gutierrez | Concept sheet, 3D model (multi-view Image to Model, Smart Mesh) and non-humanoid rig made in **Tripo AI**; the moves (`sit`, `spit` used as `puff`, `hop`) keyed by this project's `tools/toad_moves.py`; rendered and packed with `tools/render_sprites.py` and `tools/pack_sheets.py`. Source: `art_src/models/lagoon_toad_tripo.glb` (rigged), `art_src/models/lagoon_toad.glb` (unrigged), `art_src/lagoon_toad.blend`, `art_src/models/lagoon_toad_anim.glb` | The author's Tripo AI membership |
| Enemy and Stone Condor placeholders (and Tunjo's fallback) | Sprites | This project | Drawn in code (`src/entities/sprites.py`, `src/entities/tunjo_art.py`) | Part of this project |
| Recorded sound effects (23: steps, land, jump, double jump, slash, pogo, hurt, death, hits, breaks, the seal, slam, parry, spit, volley, gold, menu ticks) | SFX | **Kenney** (kenney.nl): *Impact Sounds*, *RPG Audio*, *Interface Sounds* | Cut, layered, pitched and leveled by `tools/prep_sfx.py` from `art_src/sfx/sfx_map.json`. Sources: `art_src/sfx/kenney_*/` | **CC0** (public domain), see each pack's `License.txt` |
| The Stone Condor's cry (`condor_cry`) | SFX | **"Bald Eagle Screams" by pla1554alaska** (submitted by qubodup), opengameart.org/content/bald-eagle-screams | One scream, pitched down to 0.75, bit-crushed and echoed, layered with a Kenney CC0 stone rumble, by `tools/prep_sfx.py`. Source and notes: `art_src/sfx/opengameart_bald-eagle-screams/` | **CC-BY 3.0** (creativecommons.org/licenses/by/3.0/): modified; credit required |
| The other sound effects (3: heal, rest, door), and the fallback for every effect | SFX | This project | Synthesized at start-up from the recipes in `src/audio/sfx.py` (jsfxr-style, `src/audio/synth.py`) | Part of this project |
| Title painting, title logo | Images | Cristian (Yayo) Gutierrez | Artlist AI image generation | The author's Artlist membership |
| Steam library art (`art_src/steamgriddb/`) | Images | Cristian (Yayo) Gutierrez | Artlist AI image generation | The author's Artlist membership |
| Painted parallax backgrounds: lagoon, páramo, cliff, cave, temple (`assets/backgrounds/<biome>/*.png`) | Images | Cristian (Yayo) Gutierrez | Generated with **Artlist AI image generation (GPT Image 2.6)** from written descriptions of Colombian landscapes; scaled and made tileable with `tools/prep_background.py`. Sources, prompts and commands: `art_src/backgrounds/<biome>/` and its `SOURCE.txt` | The author's Artlist membership (AI-generated output) |
| Music: `menu`, `exploration`, `caves`, `altar`, `boss`, `temple` (`assets/audio/music/*.ogg`) | Music | Cristian (Yayo) Gutierrez | Generated with **Artlist AI music (Lyria 3 Pro, instrumental)**, from the briefs in `docs/ART_AUDIO_BIBLE.md`; cut into seamless loops and leveled with `tools/make_loop.py`. Sources: `art_src/music/*.mp3` | The author's Artlist membership (AI-generated output, not the stock catalog) |
| Stingers: `pickup`, `boss_defeated`, `finish` (`assets/audio/sfx/*.ogg`) | SFX | Cristian (Yayo) Gutierrez | Generated with **Artlist AI music (Lyria 3)**, 30 s clips cut to 4–5 s with `tools/make_loop.py --stinger`. Sources: `art_src/music/stinger_*.mp3` (`pickup` regenerated once: the first version sounded like a dance track) | The author's Artlist membership (AI-generated output) |
| UI text (menus, HUD, cards, hints, splash) | Font | **Fira Sans Condensed SemiBold**, by the Mozilla Foundation and Telefónica S.A. (Carrois Apostrophe) | `assets/fonts/FiraSansCondensed-SemiBold.ttf`, from Google Fonts (github.com/google/fonts) | **SIL Open Font License 1.1**, `assets/fonts/FiraSansCondensed-OFL.txt` |
| In-world hint text | Font | **Alegreya Sans Regular**, by Juan Pablo del Peral (Huerta Tipográfica) | `assets/fonts/AlegreyaSans-Regular.ttf`, from Google Fonts (github.com/google/fonts) | **SIL Open Font License 1.1**, `assets/fonts/AlegreyaSans-OFL.txt` |
| The title screen's text, the debug overlay | Font | GNU FreeFont (FreeSansBold) | pygame-ce's built-in default font | GPL with the font exception, bundled with pygame-ce |
| Button glyphs (Xbox-colored face buttons, keycaps, stick arrows) | Graphics | This project | Drawn in code with the hand-written algorithms (`src/ui/glyphs.py`); the colors follow the Xbox convention, no logos or trademarks | Part of this project |

## Planned (not in the game yet)

| Asset | Type | Plan | Where it goes |
| --- | --- | --- | --- |
| Stone Condor | Sprites | Tripo AI model, rig and animations in Blender, rendered with `tools/render_sprites.py` (Tunjo and the three enemies are done) | `assets/sprites/<name>/` |

When a planned asset arrives, move it to the first table with its exact source and license.
