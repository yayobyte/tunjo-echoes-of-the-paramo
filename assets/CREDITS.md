# Credits

Every external asset used by the game is listed here, with its author, source and license. Assets made for this project (code-drawn graphics, Tripo/Blender sprites) are listed too, along with the tool used to make them.

## In the game now

| Asset | Type | Made by | How | License |
| --- | --- | --- | --- | --- |
| Scenery, parallax, fog, glows, particles | Graphics | This project | Generated in code with the hand-written algorithms in `src/raster/` | Part of this project |
| Tunjo (`assets/sprites/tunjo/`) | Sprite sheet | Cristian (Yayo) Gutierrez | 3D model, rig (Mixamo skeleton) and animations made in **Tripo AI** (from a concept image generated in Tripo; Tripo's animation presets and AI animation); rendered and packed with `tools/render_sprites.py` and `tools/pack_sheets.py`. Source: `art_src/trippo/*.glb`, `art_src/tunjo.blend` | The author's Tripo AI membership |
| Enemy and Stone Condor placeholders (and Tunjo's fallback) | Sprites | This project | Drawn in code (`src/entities/sprites.py`, `src/entities/tunjo_art.py`) | Part of this project |
| Every sound effect | SFX | This project | Synthesized at start-up from the recipes in `src/audio/sfx.py` (jsfxr-style, `src/audio/synth.py`) | Part of this project |
| Title painting, title logo | Images | Cristian (Yayo) Gutierrez | Artlist AI image generation | The author's Artlist membership |
| Steam library art (`art_src/steamgriddb/`) | Images | Cristian (Yayo) Gutierrez | Artlist AI image generation | The author's Artlist membership |
| UI text | Font | GNU FreeFont (FreeSansBold) | pygame-ce's built-in default font | GPL with the font exception, bundled with pygame-ce |

## Planned (not in the game yet)

| Asset | Type | Plan | Where it goes |
| --- | --- | --- | --- |
| Music: `menu`, `exploration`, `caves`, `altar`, `boss`, `temple` | Music | Generated with Artlist AI (the author's membership); not Artlist's stock catalog | `assets/audio/music/<name>.ogg` |
| Moss Beetle, Fog Moth, Lagoon Toad, Stone Condor | Sprites | Tripo AI model + rig + animations, rendered with `tools/render_sprites.py` (Tunjo is done) | `assets/sprites/<name>/` |
| Recorded sound effects (optional) | SFX | jsfxr or CC0 libraries, replacing synthesized ones by name | `assets/audio/sfx/<name>.wav` |
| A UI font (optional) | Font | A pixel font from Google Fonts was discussed | `assets/fonts/` (SIL OFL 1.1) |

When a planned asset arrives, move it to the first table with its exact source and license.
