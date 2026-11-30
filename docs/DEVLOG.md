# Development log

Decisions, changes and fixes, phase by phase, plus what has and hasn't been verified. Update it at the end of every piece of work. Dates are 2026-11-29 unless noted: the work up to here happened in one long session.

"Verified headless" means it was run with `SDL_VIDEODRIVER=dummy` and scripted inputs from a scratch folder. It doesn't mean someone played it.

---

## Decisions

| Topic | Decision |
| --- | --- |
| Names | Game: **Tunjo: Echoes of the Páramo**. Hero: **Tunjo**. World: an original Andean/Muisca-inspired páramo; no real deities as enemies |
| Scope | A vertical slice: 8 rooms, 1 ability gate (the Condor Feather double jump), 3 enemy types, 1 mini-boss (the Stone Condor) |
| Language | Everything in English, including the GDD headings. This overrides the course repo's Spanish convention |
| Stack | Python plus pygame-ce 2.5.8 only. Own physics (not Pymunk), own Tiled loader (not pytmx) |
| Art | Characters: Tripo AI 3D → Blender → sprite sheets (Phase 5); code-drawn placeholders until then. Scenery: generated in code from Tiled collision layers |
| Music | Tracks generated with Artlist AI (the author's membership), credited in `assets/CREDITS.md`. Not Artlist's stock catalog. SFX from jsfxr / CC0 |
| Target hardware | ROG Ally X with Bazzite, through Steam as a non-Steam game. A goal, not a course requirement. Development on macOS |
| Resolution | World at 960×540, doubled. UI at full 1920×1080 (decided after Phase 4; see below) |
| Build process | Phase by phase (build prompt §7), stopping after each. The author commits and pushes |
| Repository | Moved from `utp-computacion-grafica/unidad-6/game` to its own public repo, **github.com/yayobyte/tunjo-echoes-of-the-paramo** (`main`), with its git history. The launch log (it held a home path) is excluded from the new history. Course documents are in `docs/course/`. The course repo copy is frozen |

### Gameplay rules decided along the way
- **Abilities:** the double jump is locked until the Stone Condor is beaten and its feather picked up. The feather and the nest altar appear only after the fight (`appears_after` in Tiled).
- **Deaths:**
  - a death wakes Tunjo at the last altar rested at, or at the start of the world;
  - the death counts against the score;
  - enemies come back, as they do after a rest;
  - collected gold is kept.
- **Spikes and falls:** cost one mask and return Tunjo to the last safe ground.
- **Saving:** the save slot is written when resting at an altar.
  - Continue restarts at that altar, not at an exact position.
  - New Game doesn't delete the save; it's replaced at the next rest, and the menu warns about this.
  - Reaching the temple gate deletes the save slot, so a finished run can't be continued.
- **High scores:** each finished run is stored exactly once (`RunRecord.submitted`).
- **Controls:** Start / Esc pause; they no longer quit. Quitting is through the menus (Quit asks for confirmation) or Steam's own menu.
- **Dev flags:**
  - `--room` skips the splash, title and menus and starts a run in that room;
  - `--debug` opens the F3 overlay at start (the Ally has no F3 key).

---

## Phase log

### Phase 0: setup and design
Folder structure, `requirements.txt`, the README skeleton, the full GDD (every template section, including a hypothetical monetization), and stubs for the video script and credits.

### Phase 1: movement
- **Built:**
  - fixed 120 Hz timestep with interpolated rendering;
  - input mapping for keyboard and gamepad (SDL GameController, with hot-plug and a dead zone);
  - AABB physics with one-way platforms;
  - player tuning: coyote time, jump buffer, variable jump height, drop-through;
  - camera with look-ahead and a dead zone.
- **Fixes found while verifying:** none in the game. A failed ledge test was my test script's mistake.

### Phase 2: world
- **Built:**
  - the Tiled loader and the door system with fade transitions, side and vertical links;
  - the 8 rooms;
  - procedural terrain: noise texture, depth shading, Bézier moss lips;
  - parallax backgrounds (scanline-filled ridges), swaying decor, fog, glows;
  - a particle pool and an asset cache with per-room unload.
- **Fixes:**
  - The drop-through timer carried into the next room, so Tunjo fell through a platform after a vertical door. It's now reset on arrival.
  - The fog had faint vertical seams from float truncation. The band shift is now rounded once.
  - Simplified the logic that decides which way spikes point. Removed a stray line in the fade code and an unused import.
- **Verified headless:** all 16 door crossings in both directions, room loads of 22–70 ms, and a frame cost of about 2.6 ms.

### Merge with the author's Ally commits
The author added the Steam Grid DB images, the title screen (`src/ui/title_scene.py`) and `tunjo.sh` from the Ally. This conflicted with `main.py`; I resolved it to the title screen followed by the play scene with the `--room`/`--door` flags.

### Phase 3: combat and progression
- **Built:**
  - the slash in three directions, with arcs drawn by the midpoint circle;
  - pogo off enemies, spit and spikes;
  - damage with knockback and invulnerability frames;
  - health masks, and healing by holding Heal;
  - Moss Beetle, Fog Moth and Lagoon Toad (the toad's spit follows a solved parabola);
  - the Stone Condor: Bézier swoop, feather volley, and in phase 2 a ground slam with shockwaves; the doors lock during the fight;
  - breakable walls, gold and drops, altars, the Golden Heart, the temple gate;
  - a projectile pool;
  - run progress that persists across rooms.
- **Fixes:**
  - The condor's left perch was searched from the top of the room. It's now searched at the right perch's height, so both perches are level.
  - The condor's defeat shake needed a base position.
  - The projectile pool was created per room; there's now one pool per run, cleared on room change.
- **Verified headless:** slash and drops, contact damage with i-frames, healing and cancelling it, resting, death and waking at the altar, spikes and safe ground, pogo timing (works when pressed within about 45 px of the target), the wall and the Golden Heart, the moth's dive, the toad's aim (3 px off its target), the gate, and the condor's states in both phases through defeat, feather and altar.

### Controller and Ally checks (reported by the author)
- The F3 overlay on the Ally showed:
  - `last=controller`;
  - the pad as **"ASUS ROG Ally Controller"**;
  - `steam: launched=yes`;
  - the A/B/X/Y/RB buttons triggering exactly their bound actions.

  So Steam Input hands the game an Xbox-layout controller, not keyboard keys.
- **Update screen:** `update_screen.py` shows "Updating…" while `tunjo.sh` pulls. The Ally's launch log showed the window opening 0.3 s after start; the pull took about 1 s and the whole update about 3 s.
- **Launch log** (`~/.local/state/tunjo/launch.log`):
  - Steam overlay noise (`gameoverlayrenderer.so`, "fork without exec") is filtered out;
  - the game logs when its window opens.
- **Double jump feedback:** F4 now shows "Dev: double jump ON/OFF".

### Phase 4: screens and persistence
- **Screens:**
  - splash (Universidad Tecnológica de Pereira · Computación Gráfica, wording set by the author), title, main menu;
  - options (volumes saved now, used in Phase 5), controls (read from `bindings.json`), credits, Yes/No confirmations;
  - pause;
  - the map screen (Bresenham links, midpoint-circle altars, visited and known rooms);
  - results with the score breakdown, controller name entry (letter grid, with keyboard typing too), and the top-10 table.
- **Persistence:** settings, save slot and high scores, written atomically and validated on load.
- **Fixes:**
  - The ◄► glyphs showed as boxes in the default font; they're now spelled "Left / Right".
  - "Sfx" is now "SFX".
  - The Controls screen's Move row now reads "A / D or Left / Right".
  - The pause panel was too short; the map panel is now opaque.
  - Typed letters were also treated as movement and pause keys (A, D, W, S, P) in the name entry. Typing now wins over grid navigation.
- **Verified headless:**
  - every screen, driven with real key events through the game loop;
  - the run timer freezes while paused;
  - save and Continue;
  - damaged files fall back to defaults with notices, keeping valid scores;
  - the gate, results (score 2100, matching the formula), controller name entry, and the run stored once.

### After Phase 4: sharp UI (1920×1080 layer)
- **Problem (the author's report):** text looked low resolution with jagged ("zipper") edges. Everything was drawn at 960×540 and doubled.
- **Change:**
  - two-layer rendering: the world stays at 960×540, doubled with nearest-neighbour scaling; the UI (text, HUD, menus, title art, update screen) is drawn at 1920×1080;
  - UI code is laid out in design units through `UiLayer`;
  - HUD masks, map lines and panel curves are rasterized at 2×;
  - the author's title screen was converted, with its structure kept.
- **Title art:** the author's new painting is 4128×1024 (enlarged only about 1.05× on screen). It's installed at `assets/ui/title_background.png`; the old 1920×620 one is kept as `art_src/steamgriddb/hero_1920x620.png`. Because it's wider, the title pan is faster; raise `PAN_PERIOD` if that's unwanted.
- **Mac Retina:** pygame-ce 2.5.8's `SCALED` window works in macOS points, so on a Retina MacBook the 1080p frame is shrunk to fit. The final fit now uses `SDL_RENDER_SCALE_QUALITY=linear`, so it's smooth instead of jagged. It has no effect at 1:1 on the Ally. True Retina sharpness on the Mac would need a different rendering path; not done.
- **Cost:** about 3.5 ms per frame in the busiest room on the Mac, against about 2.6 ms before. The title screen costs about 1.5 ms per frame.

### Repository move
- **New layout:**
  - `tunjo.sh` uses `.venv` inside the repo and creates it on the first launch of a fresh clone;
  - the update screen is skipped until pygame is installed;
  - README commands updated, `.gitignore` added.
- **Verified:** a fresh clone, launched twice: it created `.venv`, installed pygame-ce, started the game, then showed the update screen on the second launch.

### Steam install from the launcher alone
- **Goal (the author's request):** add only `tunjo.sh` to Steam; it installs the game and adds the Steam Grid DB art.
- **Install mode in `tunjo.sh`:** when there's no `main.py` next to it, the first launch clones the repo (`TUNJO_REPO_URL` overrides it). The launched path is exported as `TUNJO_LAUNCHER`.
  - **First version:** cloned into a `tunjo-echoes-of-the-paramo/` subfolder and `exec`'d the clone's `tunjo.sh` on every launch.
    - **The author's report:** on the Ally, the game no longer worked from Steam after that install. The exact error wasn't captured. The same flow worked headless on the Mac, downloaded from and cloned from GitHub.
  - **Now:** it clones **into its own folder**.
    - It clones into a temporary `.tunjo-clone.*` folder, then moves everything up. The repo's `tunjo.sh` replaces the downloaded one. `mv` is a rename, so the running copy is safe.
    - Steam's shortcut then points straight at the repo's launcher, with no second copy.
    - It refuses (with a log message) if the folder holds anything besides `tunjo.sh`, so a shared folder like `~/Games` is never turned into the game.
    - Leftovers of an interrupted install are removed first.
- **`steam_art.py`** (new, standard library only):
  - finds this shortcut in `userdata/<user>/config/shortcuts.vdf` (hand-written binary VDF reader) by matching its target against `TUNJO_LAUNCHER` or the repo's `tunjo.sh`. Falls back to `SteamGameId >> 32` if it's one of that user's shortcut ids, and to Steam's old CRC32 id when an entry has no `appid`;
  - copies capsule, wide capsule, hero and logo to `grid/<id>p.png`, `<id>.png`, `<id>_hero.png`, `<id>_logo.png`;
  - never writes `shortcuts.vdf` (Steam rewrites it while running), so the shortcut's name and icon are set by hand;
  - never overwrites art picked in Steam: it only replaces files whose hash matches its own last copy (`~/.local/state/tunjo/steam_art.json`);
  - `TUNJO_NO_STEAM_ART=1` turns it off.
- **Fix:** the log-size check printed "No such file or directory" on the very first launch (its `2>/dev/null` came after the `<` redirect).
- **Docs:** new [STEAM_INSTALL.md](STEAM_INSTALL.md) (end-user steps); README and CLAUDE.md updated.
- **Verified headless on the Mac** (fake home folder, fake `shortcuts.vdf`):
  - a lone `tunjo.sh` in an empty folder installed in place (clean working tree, tracking `origin/main`, stale `.tunjo-clone.*` removed), created `.venv`, installed pygame-ce, copied the 4 art files and started the game; the second launch showed the update screen and copied nothing;
  - in a folder holding another file, it refused with the message and changed nothing;
  - art: rerun does nothing, hand-picked art is kept, an outdated own copy is replaced, missing `appid` uses the CRC id, `SteamGameId` fallback, a corrupt `shortcuts.vdf` gives a message (no crash), no Steam installed does nothing.

### Ally fixes after the first Steam install
Reported by the author: the title showed SPACE instead of the A button, and the library art didn't appear.
- **Prompt (cause: Steam's controller layout for the shortcut; no game bug):**
  - Steam's log shows InputPlumber presenting the Ally to Steam as "ROG Xbox Ally Controller" (`28de:12fd`, a Steam-style controller that SDL is told to ignore). Steam's layout for the shortcut `tunjo.sh` (key `tunjosh` in `Steam Controller Configs/<user>/config/configset_28de-12fd-53d7f8c.vdf`) is `controller_switch_pro_wasd.vdf`, the Keyboard (WASD) and Mouse template, saved at 17:35. So Steam creates no virtual gamepad for the game (`mapping uses xinput : false`), the game logs `pads: none`, and the buttons arrive as keys. The title then correctly shows SPACE.
  - Fix: in Steam, set the shortcut's controller layout to the Gamepad template. Not yet confirmed by the author.
  - Read from the game's process when launched by Steam (23:48): Steam already sets `SDL_GAMECONTROLLER_ALLOW_STEAM_VIRTUAL_GAMEPAD=1`, plus a long `SDL_GAMECONTROLLER_IGNORE_DEVICES` list that includes the Ally's own ids.
  - The commit `dda6306 fixed controller` sets that same hint by default in `src/core/input.py` and logs `[game] pads: ...`. It doesn't change anything under Steam. It does make Steam's desktop virtual pad visible when the game is started from a terminal on Bazzite. Verified headless: 0 pads without it, "Steam Virtual Gamepad (controller)" with it. The `pads:` log line is what showed the cause.
- **Art (no code change):** the log shows the 4 files were copied for the current shortcut id (`3972698610`), and Steam restarted at 23:37 after the copy at 23:36. Confirmed by the author: the art appears after a Steam restart. Each time the shortcut was removed and re-added, Steam gave it a new id, so `grid/` also holds copies for three old ids (`3601799338`, `3481095150`, `4201112426`). Those are harmless but unused.

---

## Not verified yet (needs a person, a real screen or the Ally)
- How it feels to play: jump tuning, combat, the fairness of the Stone Condor and the enemy placement with 5 masks.
- The full route in one continuous run, from the lagoon to the temple gate.
- The menus driven with the Ally's controller. They use the same actions confirmed on the Ally, but haven't been tried there.
- The Fullscreen toggle in Options, on the Ally.
- The Mac window fitting to a small desktop (`fit_window_to_desktop`), and how the linear fit looks on the author's screen.
- The update screen's visibility in Steam Game Mode. The log shows its window opening; the author hasn't yet confirmed seeing it.
- Frame cost on the Ally X.
- The Steam install on the Ally: that the real `shortcuts.vdf` matches the format and paths tested, and how long the black first launch lasts in Game Mode.

## Next
- **Phase 5: art and audio:**
  - Blender `render_sprites.py` and `pack_sheets.py`;
  - an animation system driven by the sheet JSON, keeping the placeholders as fallback;
  - juice: hit-stop, screen shake (respecting the Options setting), squash and stretch, dust;
  - music and SFX through the mixer, using the saved volumes;
  - `assets/CREDITS.md`;
  - the font choice: a pixel font for the UI was discussed.
- **Phase 6:** Ally X build (PyInstaller in a distrobox, Steam Input checklist).
- **Phase 7:** delivery (final GDD, video script, rubric mapping).

---

*Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic) from the work done with the author.*
