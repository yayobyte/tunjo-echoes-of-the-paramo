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
| Windows | For the teacher: it must install and run right away from one PowerShell command. Ease beats features (no Steam art on Windows; decided by the author) |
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

### Phase 5: art and audio
- **Animation system** (`src/core/animation.py`):
  - every creature is an `AnimationSet`: named animations with per-frame durations and loop or play-once;
  - the set comes from `assets/sprites/<name>/<name>.json` (format `tunjo-sheet/1`) when it exists, else from the code-drawn placeholder. A damaged file falls back with a terminal message. Swapping in real art needs no code change (checked, see below);
  - mirrored and white hit-flash frames are built once at load;
  - missing animations fall back by name (`fall` → `jump` → `idle`, `dive` → `fly`…);
  - names: `tunjo`, `moss_beetle`, `fog_moth`, `lagoon_toad`, `stone_condor`.
- **Placeholders:**
  - Tunjo is now an animated golden figure (`tunjo_art.py`): idle, run, jump, fall, heal, hurt, dead and three attacks, drawn with the raster algorithms (limbs are scanline-filled quads);
  - the enemy and condor drawings are unchanged, wrapped as AnimationSets.
- **Tools** (both run on this Mac with Blender 5.3):
  - `tools/render_sprites.py` (Blender): finds the armature and actions, frames one ortho side camera on the union of all actions' deformed bounds, applies the toon look (Shader to RGB → constant ramp bands × base color, plus a Solidify inverted-hull outline), renders with EEVEE on a transparent background, and writes `meta.json` with the feet anchor;
  - `tools/pack_sheets.py`: crops to the union of opaque pixels, scales to `--height`, packs one row per animation and writes the JSON (durations, loop flags, anchor, default hitbox);
  - the README walks a Blender beginner through it, with a troubleshooting table.
- **Game feel** (`src/world/feedback.py`): Tunjo, the enemies, the room and the scene report cue names; one table maps each to a sound, shake trauma and hit-stop.
  - **Hit-stop:** freezes the world for 30–90 ms on hits, 250 ms when the condor falls.
  - **Screen shake** (`src/fx/shake.py`): trauma², sampled from the hand-written value noise, kept inside the room. The Options setting turns it off.
  - **Squash and stretch:** 4 fixed levels each way, each scaled frame built once.
  - **White flash** on Tunjo when hurt.
  - **Dust** (a new particle kind) on jumps, landings (more when harder) and while running.
- **Audio** (`src/audio/`):
  - `AudioManager` is the only code that touches `pygame.mixer`;
  - 16 reserved channels: outcome sounds on channel 0 (they silence the rest), Tunjo's on 1, 12 shared channels where action sounds may take over detail sounds, and 2 for music;
  - limits: at most 2 copies of one sound, 40 ms between restarts;
  - volumes from Options apply at once;
  - with no device it runs muted;
  - 27 placeholder SFX are synthesized at start-up by a jsfxr-style synth (`synth.py`, no files, no numpy), each replaceable by a file of the same name in `assets/audio/sfx/`;
  - menus tick on move, select and back.
- **Decision: music crossfade.** The course guide (ch. 9) streams one track with `mixer.music` and switches without a fade; the build spec asks for a crossfade. `mixer.music` can't overlap two tracks, so music plays as `Sound`s on two reserved channels: one fades in while the other fades out over 1.6 s.
  - The cost is memory: about 10.6 MB per minute of music, at most 2 tracks held. The F3 overlay shows it.
  - Tracks: `assets/audio/music/<room music>.ogg`; missing = silence.
- **Fixes found while verifying:**
  - `AnimationSet.resolve()` failed the second time a name was asked for (an unbound variable on the cached path).
  - Cues from the room were lost: `hurt` and `pogo` happen inside the room's update, after I had copied Tunjo's events. They are now collected after it.
  - Screen shake was too subtle (max 4 px in a sample): `MAX_OFFSET` raised from 7 to 10 px.
  - The F3 `sprites:` line ran off the screen: shortened.
  - `render_sprites.py`: reading `Material.use_nodes` triggers a Blender 5 deprecation warning; it's now set only when a material has no node tree.
- **Verified headless** (scratch folder, scripted steps):
  - cues and sounds: jump, land, slash; hit → kill with hit-stop 45 ms and shake; gold drops; hurt (flash 80 ms, hit-stop 90 ms); death; the condor's cry, 3 volleys and a slam in phase 2, `boss_hit` ×N then `boss_defeated`;
  - music: menu → exploration on New Game; a crossfade exploration → caves held 2 tracks, then 1 after the fade; music volume applied at once;
  - the menus through the real loop (main menu → Options → master volume +2 → back): ticks played, effects volume changed at once, `settings.json` saved;
  - shake off in Options → no offset;
  - `main.py` normal start, `--room --debug`, and with no audio device (logs `muted`, runs);
  - the pipeline end to end on a test character (a rigged box figure with 2 actions, built in Blender): `--list`, a wrong action name gives the listed names, 24 frames rendered at 128 px in about 12 s, packed to 30×44, loaded by a copy of the game as Tunjo with no code change; a damaged JSON fell back to the placeholder.
- **Measured on the Mac:** SFX synthesis 221–235 ms at start-up; frame cost 2.9–3.3 ms in every room (Phase 4: about 3.5 ms in the busiest).

### Windows installer (after Phase 5)
- **Goal (the author's request):** a PowerShell one-liner that installs the game on Windows.
- **`install.ps1`** (run as `irm …/install.ps1 | iex`):
  - installs Git (`Git.Git`) and Python 3.13 (`Python.Python.3.13`, user scope) with winget only if missing, skipping the Microsoft Store `python` alias;
  - clones into `%LOCALAPPDATA%\Programs\Tunjo`, builds `.venv`, installs `requirements.txt` and writes the same stamp `tunjo.sh` uses;
  - makes Start menu and desktop shortcuts with an icon (the Steam PNG wrapped in an `.ico`);
  - run again, it updates and repairs. It never calls `exit`, because it runs inside the user's PowerShell.
- **`tunjo.ps1`:** the Windows twin of `tunjo.sh`. Update with a 30 s cap, packages when `requirements.txt` changes, the update screen, then the game. Output goes to `%LOCALAPPDATA%\Tunjo\launch.log`, and a message box appears on a crash (the console is hidden).
- **Both files are ASCII-only and Windows PowerShell 5.1 syntax:** 5.1 reads files without a byte-order mark as ANSI.
- **Verified by the author on Windows:** the one-liner installs the game and the shortcut appears on the desktop. (Before that, the scripts had only been reviewed by reading: there's no Windows here, and parse-checking them with a portable PowerShell was blocked by the session's safety check.)
- **Not reported yet:** starting the game from the shortcut, its update step and the launch log.
- **Not needed:** Steam library art on Windows. The author decided the Windows install is for the teacher, so it only has to install and run right away.

### Phase 6: Ally X build
- **Performance pass** (cProfile and tracemalloc, headless on the Mac):
  - frame cost 2.9–3.3 ms in every room; almost all of it inside pygame (about 90–110 blits per frame ≈ 2.6 ms, the 2× scale ≈ 0.65 ms, the flip); the game's own Python is under 0.3 ms;
  - the rasterizers ran during the profiled frames only because the scripted walk crossed doors (room loads, confirmed by tracking `enter_room`), never while drawing;
  - over 1,200 frames, memory grew only by the squash cache's one-time fills;
  - the caches and pools were already bounded (the global cache grows only with the five biomes' fog textures, about 0.9 MB each).

  Nothing needed changing. Fullscreen (`SCALED | FULLSCREEN`) with vsync was already in place since Phase 1.
- **Packaged build:** `tools/build.sh` runs PyInstaller 6.22.3 (`--onedir`) from its own `build/venv`. It adds `assets/`, `niveles/` and `data/` as data, found through `GAME_ROOT` as in the repository. Output: `dist/Tunjo/Tunjo` (Linux, macOS) and `dist/Tunjo.app` (macOS). `build/` and `dist/` were added to `.gitignore`.
  - **On the Ally:** a distrobox of the same Fedora version as the host (`fedora-toolbox:$(rpm -E %fedora)`) with `python3`, `python3-pip`, `binutils` and `git`. Bazzite's base is read-only, and a build on a newer Fedora could need a newer glibc than the host has.
  - **Library art** for the packaged shortcut: `steam_art.py` run once with `TUNJO_LAUNCHER` set to the program (no code change).
- **Docs:** `docs/BUILD.md` covers the Ally build, adding it to Steam, a Steam Input checklist built on the Ally findings (the Gamepad layout, the `pads:` log line, the overlay with `--debug`), the macOS guide (source, the app, the Gatekeeper first open) and the performance notes. The README section is filled in.
- **Verified on the Mac:** `tools/build.sh` built a 40 MB bundle in 72 s from a copy of the repo. Started from another folder (`/tmp`) with the dummy drivers, it opened its window and found its rooms and audio folders: the plain start, `--room condor_nest --debug`, and the `.app`'s program. The first plain start took more than 8 s to show anything (macOS checking a new unsigned program); the following ones were immediate.
- **Not verified:** the Linux build itself (made only on the Ally, in the distrobox), the packaged build under Steam, and the checklist items on the Ally.
- **Windows download (the author's request, for the teacher):** `.github/workflows/windows-build.yml`.
  - On a `v*` tag (or by hand), GitHub's Windows machine builds `Tunjo.exe` (`--onedir --windowed`, the Steam icon, the same data folders), starts it twice headless (it must still run after 15 s), and zips it with a player `README.txt`.
  - On tags, it attaches the zip to the GitHub Release; `docs/WINDOWS_INSTALL.md` now leads with that download.
  - **First run (tag `v0.6.0`, 2026-11-30):** succeeded in 1 min 26 s. Tunjo.exe was built, ran headless for 15 s in both starts, and `Tunjo-windows-v0.6.0.zip` is attached to the release. Nobody has played it on Windows yet. A PowerShell string mistake (`"$zip:"` read as a drive-qualified variable) had been caught by reading, before the run.

### Phase 7: delivery
- **GDD version 1.0** (`docs/GDD.md`), updated from the Phase 0 draft to the finished game. Every number was checked against the code and the Tiled rooms:
  - room 2 is 2.5 screens wide, not 3;
  - enemy counts per room;
  - 115 gold in piles + 43 from one pass of enemies;
  - the HUD has no run timer (the draft's mockup had one);
  - hit-stop is 45–250 ms by event, not about 50;
  - the condor's real attacks and phase changes;
  - the results → name entry (only for a top-10 score) → high scores flow.

  Also new: the algorithm table now lists where each algorithm really appears, a platforms table (macOS, Ally, Windows), phase statuses, the current-state notes (placeholders, music pending), the open decisions, and a requirement mapping. The *(initial)* markers are gone: the values are the code's, still open to playtest tuning (9.2).
- **`docs/RUBRIC.md`:** each rubric row, weighted criterion, deliverable and learning outcome (RAA1–6) with its evidence and how to see it; a blank self-assessment column for the author; the known gaps at delivery.
- **`docs/video_script.md`:** about 4:30 in 7 timed sections (show / say), the dev shortcuts for each shot, and a table of which section shows each rubric item.
- **Checks while writing:**
  - the documentation claim was tested with an AST scan. Every module and class had a docstring, but 6 top-level functions in `steam_art.py` didn't (now added, plus 3 nested helpers);
  - the claim "no `pygame.draw`" is precise now: only the author's title screen uses it;
  - two statements were corrected before delivery: the footer said "reviewed by the author" (it's to be reviewed), and the values were described as playtest-tuned (they aren't);
  - the video script wrongly showed Continue after finishing a run (the save is deleted at the gate).
- **Still to do by the author:** export the GDD to Word/PDF (the Mermaid flowchart in 7.2 needs a renderer; the table below it carries the same flow), record the video, fill in the delivery date, and optionally the self-assessment.

### Author's playtest and Windows check (after Phase 7)
Reported by the author:
- **Full playthrough:** done, and it works. The Stone Condor feels a bit hard; **the author keeps it as it is.**
- **Windows:** the `v0.6.0` download was installed on a Windows PC and works. An Xbox controller is detected.
- **Not intuitive:** after the condor, climbing back up leads to a wall, so the player has to go back down. **Cause found** (Frailejón Slopes collision map):
  - the shaft's left wall (x 66–67) stops 6 tiles above the floor, but the right wall (x 82–83) reaches the floor;
  - so the strip with the east door to the Altar of the Mist connects to the shaft only over the top;
  - so before the feather, the Altar and the Fog Caves can't be reached from the slopes, and the real first route is the hatch → Updraft Chasm → Condor Nest (the GDD describes slopes → Altar → Caves → Condor);
  - after the condor, the way up through the caves and the Altar ends on that walled-off strip.

  Phase 2's door check crossed every door but didn't test that each door can be walked to.
- **Fix (the author's choice: the passage opens once the condor is freed):**
  - **The Fog Seal:** a new Tiled object class, `sealed_wall`, with `opens_after` = a boss kind. It's placed over the bottom of the right shaft wall (x 82–83, rows 34–39).
  - **Behavior:** it is carved and drawn like a breakable wall, but slashes don't break it: it only shakes, plays the stone-hit sound, and says "The Hollow Fog seals this stone" once. When the room loads after the boss is beaten, it's simply absent.
  - **Code:** `BreakableWall(sealed_by=...)`, `room_entities.py`; the README's Tiled table is updated.
  - **The route** is now as described in GDD 4.1 and 4.4 (rewritten): down the hatch to the chasm and the nest; after the condor, back up the chasm, or through the caves and the Altar and the opened seal.
  - **Verified headless:** the door check passes. Arriving from the Altar's door and walking west: stopped at tile 84 before the condor (a slash gave the sound and the message), and walked into the shaft after it. Screenshots of both states. Also, from the nest's west door, single jumps up the left platforms reach the Fog Caves with the condor still dormant, so the caves and the Altar can be visited before the fight.
  - **Not verified:** the author's own play through the new passage.

### Tunjo's Tripo AI sprite
- **Made by the author in Tripo AI:**
  - a model from a concept image, rigged Humanoid with the Mixamo skeleton;
  - a first model hung its arms straight down with plain cylinder ends, and the auto-rig put the wrist bones in the hips; regenerated in a wide A-pose with block hands;
  - animations from presets and Tripo's AI box (paste-ready prompts in `docs/tripo-prompts.md`; a first jump prompt with "bob… looping" came out as a dance, and was rewritten as one physical action, "not dancing");
  - exported as one GLB with 13 animations. A first export had no animation at all (checked in the file's own data).
- **Pipeline fixes found with the real model:**
  - **`render_sprites.py`:** `--turn` did nothing on glTF imports, which use quaternion rotation (fixed). Stray scene objects such as the importer's bone-display "Icosphere" are hidden from the render. New `@start-end` frame ranges per game animation. New `--in-place` pins the hips over the origin, because the run preset travelled 168 px of a 256 px frame and made the camera zoom out.
  - **`pack_sheets.py`:** `--height` now measures the standing (idle) height, so jumps and raised arms don't shrink the character. New `--brightness`/`--warmth`: the weathered texture rendered at about half brightness and read as muddy brown. `--brightness 1.75` measured closest to the game's `GOLD`. New `--speed name=factor`; a bug in it (it overwrote the sheet's name, giving `dead.png`) was fixed before use.
- **Choices:**
  - a three-quarter view (`--turn -35`): a flat figure in profile is a sliver, and positive turns show his back;
  - frame ranges that cut each attack's wind-up, since the game shows the attack pose only 0.16 s;
  - the jump split into a rise and a fall;
  - the death sped up to land within the 1.2 s before the fade;
  - the full recipe is in `docs/tripo-prompts.md`.
- **Game change:** Tunjo no longer blinks while dead. The invulnerability blink hid the new death animation on alternate frames; the old placeholder blinked too.
- **Verified headless** (a copy of the game, then the repo): the sheet loads (`sprites: sheets tunjo` in F3), 166 frames of 41×45 (273 KB). Idle, run, jump, fall, attack (aligned with the slash arc), hurt (the white flash) and the full death were captured during scripted play; `main.py` starts.
- **Not verified:** how it looks and feels in motion on a real screen (frame timing against the run speed, the attack's readability), the down-attack pose, and on the Ally.

---

## Art and audio upgrade, Phase A: audit, art direction, cost plan

The first phase of `docs/art-audio-upgrade-prompt.md`. No code changed and no credits were spent.

- **New:** `docs/ART_AUDIO_BIBLE.md`. It covers:
  - the services and real prices;
  - the camera options;
  - scenery per biome;
  - the colonial-ruins options and a cultural note;
  - the hybrid parallax design, with the algorithm table before and after;
  - the music briefs and the sound-effect sources;
  - the credit plan.
- **Services:**
  - **Artlist** works: 15,820 credits left. Its quotes:
    - a Lyria 3 Pro track costs 300;
    - a 30 s Lyria 3 clip, 150;
    - a GPT Image 2.6 image at 2K, 90 (medium quality) or 130 (high).
  - **Meshy's** API key is rejected (401). Not needed: characters go through Tripo.
- **Camera mock-ups** (a scratch script, headless):
  - **Views:** 960×540 ×2, 640×360 ×3 and 768×432 ×2.5, in six rooms and during a condor swoop. The scratch script patched the world modules' view size only.
  - **Draw, scale and UI cost** in the ridge: 3.15, 1.73 and 2.25 ms per frame.
  - **×2.5 makes uneven pixel widths** (2 and 3 px).
  - **Things found for Phase B:**
    - the toad's range (430 px) and the condor's wake distance (560 px) reach past a 640-wide view; the condor already wakes just off screen today;
    - the swoop crosses more than one 640-px screen;
    - fog bands and ridge heights are in pixels of a 540-px view.
- **Environment note:** the repo's `.venv` folder was missing during this session, so the checks used a scratch virtual environment with pygame-ce 2.5.8 (Python 3.14). Recreate it with `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt` to run `main.py` as the README says.
- **The author's decisions:**
  - the camera: 640×360 ×3;
  - the colonial ruins: the emptied village, with the extended cultural note;
  - all four scenery items (wax palms, richer frailejones, water, painted far layers);
  - six Lyria 3 Pro tracks, three stingers, footsteps.

  Each paid generation is still quoted and approved one at a time.

---

## Art and audio upgrade, Phase B: a closer camera (640×360 ×3)

The world view went from 960×540 ×2 to **640×360 ×3**, which the author chose in Phase A. Tunjo is now 135 px tall on a 1080p screen (12.5 % of its height) instead of 90 px. The scale is an integer, so every pixel is the same 3×3 block. Physics, jump heights and room layouts are unchanged.

- **The world and the UI are split:**
  - `config.py` has `VIEW_W/H` (640×360), `WORLD_SCALE` and `WORLD_TO_UI` (1.5);
  - `INTERNAL_W/H` stays 960×540 as the UI's design units, so the HUD, menus and map are unchanged;
  - world code (`game.py`, `play_scene.py`, `background.py`, `fog.py`) uses `VIEW_W/H`;
  - the altar's "Up: rest" hint maps world points to design units with `WORLD_TO_UI`.
- **Camera** (`camera.py`): look-ahead 90 → 70, dead zone 80×110 → 56×74, vertical bias −40 → −30.
- **Boss camera** (`play_scene.boss_framing`):
  - during the fight, the camera aims halfway between Tunjo and the condor, on both axes;
  - Tunjo always stays at least 110×70 px inside the view's edge;
  - the look-ahead is off.
  - The vertical part matters: the condor flies 336 px above the floor, and following Tunjo alone left it above the screen.
- **Fog and parallax:**
  - the fog bands' positions and height are now fractions of the view height;
  - their drift speeds are scaled by ⅔, so they move at the same speed on screen;
  - the parallax ridges were already fractions of the view.
- **Screen shake:** `MAX_OFFSET` 10 → 7 world px (about 21 px on screen, as before).
- **Enemy ranges fit the view:**
  - the toad spits from up to 300×170 px (was 430×260);
  - the condor wakes within 280 px (was 560, which woke it off screen even before this change).
- **Verified headless** (a scratch script and a scratch venv; the repo's `.venv` is still missing):
  - every room loads with Tunjo on screen;
  - **toad:** 8 spits from 200 px, none from 340 px, all from a toad on screen;
  - **condor:**
    - it wakes on screen;
    - shots of each attack in phases 1 and 2 (aim, swoop, track, slam);
    - its center is on screen in 52 % of fight frames;
    - **every time it is within 260×200 px of Tunjo, it is on screen** (130 of 130 frames). The far end of each swoop happens off screen, but its floor shadow and the feathers stay visible.
  - the pause and map overlays and the main menu draw correctly;
  - `main.py --room condor_nest` starts;
  - **draw time** in the ridge: 1.8 ms per frame (was 3.15 ms at 960×540).
- **Not verified:**
  - how the closer camera *feels* in motion (look-ahead, dead zone, the boss camera's swings);
  - whether the shorter warning before platforms and gaps below hurts the caves and the slopes;
  - the frame time on the Ally.

---

## A better splash screen

The author found the course card plain: one line of text, a thin curve, two grey lines on black. It's now its own module, `src/ui/splash.py` (moved out of `menus.py`; `main.py` imports it from there).

- **Background:** a night-sky gradient, faint stars (midpoint-circle discs), two páramo ridges (fractal value noise, scanline-filled) and a band of the game's noise fog drifting slowly. All of it is built once when the splash opens.
- **Card:** the menus' gold-framed panel. It holds:
  - a small, letter-spaced gold kicker: "UNIVERSIDAD TECNOLÓGICA DE PEREIRA";
  - the large title "Computación Gráfica";
  - an ornament: a scanline-filled diamond, Bézier curls and Bresenham rules;
  - "Final project · Unit 6".

  "Made with Python and pygame-ce" sits at the bottom of the screen.
- **Motion:**
  - the card and each line fade in and rise into place one after another (cubic ease-out);
  - the ornament's rules grow outward from the center;
  - the whole screen still fades in and out.
  - It lasts 3.4 s (was 2.6), and any button still skips it.
- **Accented capitals:** the default font squashes capitals like "Ó" to fit its line height, so they looked lowercase in the letter-spaced kicker. They're drawn as the plain capital plus an acute accent stroke (Bresenham).
- **Verified headless:** screenshots at 0.3, 0.6, 0.9 and 2.4 s show the staged appearance and the final layout; pyflakes is clean on `menus.py`, `splash.py` and `main.py`.
- **Not verified:** how the timing feels on a real screen and on the Ally.

---

## Tunjo's sprite as clean pixel art

After the closer camera, the author found Tunjo "pixeled".

- **The cause** wasn't the GLB export. The 256-px renders are shrunk about 6× to 45 px with averaging, and each sprite pixel is now a 3×3 block (it was 2×2). Averaged in-between colors, blown up into hard blocks, looked muddy.
- **The author chose clean pixel art** over high-resolution characters drawn on a separate layer.
- **`tools/pack_sheets.py` has two new options:**
  - `--colors N`: one palette for the whole sheet by median cut, and every opaque pixel snapped to its nearest color (a weighted RGB distance);
  - `--outline RRGGBB`: a 1-px outline; frames grow by 1 px on each side, and the anchor and hitbox move with them.
- **Re-rendered and re-packed** from `art_src/tunjo.blend`, with the commands recorded in `docs/tripo-prompts.md`:
  - the renders went to a scratch folder, not `art_src/renders/`;
  - re-packing without the new options gave a sheet byte-identical to the previous one;
  - the new sheet adds `--colors 14 --outline 3a220c`: 166 frames of 43×47, 121 KB (was 273 KB).
- **Compared in the game** (idle, run, attack, at ×3): the original, and 10, 14 and 20 colors with the outline.
  - 10 colors flattened the face;
  - 20 looked like 14;
  - the outline made the biggest difference.
- **Verified headless:** the game loads the sheet (`sprites: sheets tunjo: sheet (166 frames)`), and idle and the death animation draw.
- **Not verified:** the look in motion on a real screen and the Ally.
- **Superseded:** the author still couldn't tell the face from the body, and saw "zipper" edges (the 1-px outline stepping along the sides, at 3×). See the next entry.

---

## High-resolution Tunjo over the pixel-art world

**Why:** at 45 px, Tunjo's face is about 8 px tall, and the crown, ears, chest spiral and arms are 1–2 px each. No palette or outline can bring them back, because the pixels aren't there. A mock-up compared today's sprite, a 66-px pixel sprite at 2×, and a 132-px sprite drawn at full resolution. The author chose the 132-px sprite.

- **Sheets can be high-resolution.**
  - `pack_sheets.py --resolution 3` makes the frames 3× the game's pixels, keeps their soft edges (no 50 % alpha cut) and writes `"resolution": 3` in the JSON.
  - `--height` stays in game pixels.
- **Drawing** (`src/core/animation.py`):
  - an `AnimationSet` with a resolution doesn't draw into the 640×360 world canvas. `draw()` queues the frame in `HIRES` at `(foot − camera) × WORLD_SCALE − anchor`, in window pixels;
  - `Game.run` draws the queue right after scaling the world up (`flush_hires`), before the UI;
  - pause and map, which draw the world behind them, get it for free;
  - sub-pixel positions now show, since one world pixel is three screen pixels;
  - squash and stretch use smooth scaling for these sets;
  - a sheet made for another scale is resized to `WORLD_SCALE` once, at load.
- **Layering:** Tunjo is drawn above the world's front fog band and particles. That matches GDD 6.1, where the fog greys the scenery but never Tunjo. The slash arc, glow and dust stay pixel art in the world.
- **Memory:**
  - the packer now wraps frames at 2048 px instead of one row per animation. Tunjo's sheet is 1984×1507, about 12 MB decoded (one row per animation would have been 7440×1370, 41 MB);
  - the mirrored frames add 11 MB;
  - hit-flash frames are now built the first time a frame flashes, then kept, instead of all at load (that saves up to 22 MB).
  - **About 23 MB in total, against about 1 MB for the 45-px sheet.** The PNG is 2.1 MB.
- **Verified headless:**
  - F3 shows `sheet (166 frames, x3)`;
  - idle, run, attack, the hit flash, a squashed landing and the death pose drawn at full resolution;
  - the queue is empty after each frame;
  - Tunjo shows behind the pause menu;
  - draw time 1.88 ms per frame in the ridge (was 1.8);
  - `main.py --room condor_nest` runs with the repo's new `.venv`.
- **Not verified:** how a smooth character over pixel scenery looks in motion and on the Ally.
- **The repo's `.venv` was recreated** (Python 3.14, pygame-ce 2.5.8 from `requirements.txt`).

---

## Art and audio upgrade, Phase C: music

**What happened:**
- `exploration` was generated first as a test and approved by the author.
- Then the other five tracks and three stingers were made.
- **Credits:** 2,250 of the 2,250 estimated (Artlist balance 15,820 → 13,570).
- **Sources:** the generated MP3s (about 192 kbps) are in `art_src/music/`. All were saved in the author's Artlist folder "Tunjo music".

**The tracks:**
- **Model:** Lyria 3 Pro, instrumental, prompts as in the bible.
- **Despite "no fade" in every prompt,** the tracks came with soft intros and fade-outs.
- **`caves` came back at 120 s** (60 s was asked for).

**New tool: `tools/make_loop.py`** (standard library plus `ffmpeg`, and `oggenc` for `.ogg`). It:
- finds the beat by autocorrelating the onset envelope, taking the highest peak between 0.45 and 1.5 s; plain autocorrelation had picked eighth notes;
- cuts a whole number of bars past the intro and before the fade;
- nudges the end ±60 ms to match the envelope before the start;
- cross-fades the seam (0.5 s, equal-power);
- levels the loop to −18 LUFS, with the gain capped so the peak stays at or below −1.5 dBFS.

| Track | Loop | Beat | Size |
| --- | --- | --- | --- |
| `menu` | 46.0 s | 120 BPM | 1.0 MB |
| `exploration` | 74.5 s | 90 BPM (found as 45) | 1.6 MB |
| `caves` | 111.8 s | | 2.7 MB |
| `altar` | 48.7 s | | 1.0 MB |
| `boss` | 81.0 s | 133 BPM, confirmed by the 0.90, 1.35 and 1.80 s peaks | 2.1 MB |
| `temple` | 48.0 s | | 1.1 MB |

9.0 MB in total.

**The seam, measured with the game's own decoder** (`pygame.mixer.Sound`), as the jump between the file's last and first samples:
- **ffmpeg's built-in Vorbis encoder (the only one in this ffmpeg)** damaged the last block: jumps of 1,700–5,200, a click. The WAV and FLAC of the same graph wrapped with a jump of 93.
- **`alimiter`** first delayed the audio by its look-ahead; with `latency=1` it tapered the end instead. It was removed: every gain is negative, so the peak cap is enough.
- **Opus** came out 0.06 s short: the game's decoder ignores its pre-skip.
- **FLAC** was seamless but 62 MB.
- **Fix:** with the author's go-ahead, `vorbis-tools` was installed (Homebrew), and loops are encoded by `oggenc -q 7` from a WAV.
- **Result:** every wrap jump is 4–392, against median sample steps of 109–197. That's about −38 dBFS at most, no click.

**Stingers:**
- The clips weren't short hits but steady 20–30 s pieces.
- `--stinger` keeps the opening up to the quietest 100 ms near the target length and fades out the last 1.2 s, at −16 LUFS: `pickup` 4.1 s, `boss_defeated` 4.8 s, `finish` 4.5 s, in `assets/audio/sfx/`.
- They replace the synthesized sounds of the same names (3 files plus 24 synthesized).

**Ducking (`src/audio/mixer.py`):**
- an effect longer than 1.5 s (the stingers) lowers the music to 35 % while it plays, easing at 3 per second;
- SDL's fade-in drives the channel volume itself, so the music volume is only set after the crossfade ends, and is then corrected each frame if it differs;
- measured in real time:
  - over steady music, 0.56 → 0.20 within 0.5 s, back after the stinger;
  - over a crossfade, the fade-in finishes and then the music ducks.

**Verified headless:**
- every track loads in the game: switching takes 55–149 ms, during a room's fade;
- memory peaks at 32.9 MB, while `caves` and `exploration` crossfade;
- the menu music is found at start-up;
- the splash → title flow runs.

**Not verified** (it needs ears):
- whether the tracks sound Andean and fit their rooms;
- the seams by ear (clips in the scratch folder);
- the temple loop's step from fuller to quieter at each repeat;
- the boss loop's jump from the climax back to the start;
- the stinger cuts and the ducking depth;
- the load time on the Ally.

**Caveats:**
- `pickup` plays on Tunjo's own channel, so a `hurt` or `heal` right after it cuts the stinger short.
- The `boss` music keeps playing after the condor is freed. That was already true before; the room's track doesn't change.

**After the author listened:** the `pickup` cue (the feather) sounded like salsa, "a sudden party after the peaceful music". It was regenerated (Lyria 3, 150 credits) with "slow, solemn, sacred, no percussion, no Latin or dance rhythm" and cut to 3.8 s. Balance: 13,420.

---

## Guidance and message UI

**Why:** the author found that a first-time player doesn't know the condor opens the Fog Seal in the slopes, and that the messages ("The wall crumbles"…) looked like a console. It wasn't written down anywhere; the author asked for it before Phase D.

**Message cards** (`src/ui/cards.py`) replace the text banner. `Hud.show(title, line, icon, kind)` keeps one entry point.
- **The three styles:**
  - **card** (items): a panel that slides down at the top, with a drawn icon, a gold title and one line;
  - **toast** (*Game saved*, *The wall crumbles*): quiet, bottom-right;
  - **reward** (the condor freed, the Fog Seal broken, the temple gate): an additive gold glow, a large title, and the splash's ornament growing from the center.
- **Drawn with the game's algorithms:**
  - the panels' rules are Bresenham lines that fade toward their ends;
  - the icons are Bresenham, Bézier, midpoint circle and scanline drawings: a feather, a heart, the seal, an altar.
- **Memory:**
  - each card is built once;
  - the glow's fade rescales a pre-built working copy in place;
  - cards queue, while toasts are independent.
- **Key names:** `{jump}`-style tokens become "[Space]" or "[A]" for the device in use (`hints.with_buttons`).

**In-world hints** (`src/world/hints.py`, a new Tiled object type `hint`, documented in the README's Tiled table):
- **How they look:**
  - while Tunjo is inside a hint's area, a small pixel-art rune pulses at its anchor (a Bresenham diamond around a dot);
  - a pale line, wrapped at 300 design units, fades in just above it;
  - it fades out again when he leaves, or for good once its `until` condition holds;
  - hints step back while a reward card shows.
- **Conditions:** `boss:`, `ability:`, `wall:` and `used:<action>`. `PlayScene.learned` records jump, attack and heal for the session.
- **Seven hints,** chosen by the author from an audit of the route:
  - "[Space] Jump" at the lagoon's first ledge;
  - "[J] Strike" before the first beetle;
  - the Fog Seal: "The Hollow Fog binds this stone. Its guardian nests below the caves.", on both sides of the seal, until the condor is freed;
  - the caves' drop, a one-way floor: "A cold wind rises from below. Hold [S], press [Space].";
  - the heart wall: "The stone here is cracked.";
  - the chasm, after the feather: "Leap, and leap again on the rising air.";
  - the ridge wall: "Cracked stone. It may yield to the blade."

**The seal-breaking moment:**
- **When the condor is freed:** a reward card says *Far away, the Fog Seal in the Frailejón Slopes breaks*.
- **In the slopes:** a sealed wall whose boss is beaten is now loaded as `crumbles` instead of vanishing.
  - When Tunjo is within 260×170 px, it trembles every 0.28 s for 1.1 s, with ash and a crack sound.
  - Then it bursts into mist, ash and gold glints, with the new `seal_break` cue (a strong shake and hit-stop) and the reward card *The Fog Seal is broken / The way up is open*.
  - It's saved in `progress.broken`, so it happens once. Slashing it during the tremble breaks it the same way.
- **Older saves:** where the condor is already freed, the moment plays on the next visit.
- **The map** marks seals: a grey diamond while sealed, gold once broken (`world.map_info["seals"]`).

**Removed:**
- the "The Hollow Fog seals this stone" line on slashing the seal; its hint replaces it;
- the long "Tunjo rests… game saved" banner; a toast replaces it.

**Verified headless:**
- **Each hint** fades in inside its area and stays hidden elsewhere. The jump hint disappears after a jump; the climb hint waits for the feather.
- **Through the real flows:**
  - freeing the condor (the reward card);
  - taking the feather (the card shows "Press [Space] again in mid-air");
  - resting (the toast);
  - the temple gate (the reward, then the results screen).
- **The seal:**
  - after the condor, it loads as crumbling and breaks near Tunjo;
  - its tile becomes empty and its key is saved;
  - it isn't there on re-entry, and the map shows it gold.
- **Frame cost** with a hint and a card on screen: 1.92 ms per frame.

**Not verified:**
- how the timings feel (fades, the tremble, the card durations);
- whether a first-time player now finds the way: this needs a real person, ideally the teacher;
- on the Ally.

---

## Bigger hints, a UI font, and button glyphs

**Asked by the author:**
- hint text 2–3 times bigger;
- a better, condensed free font;
- on a controller, the colored Xbox button instead of the letter.

**Font:**
- **Compared** (rendered side by side): Fira Sans Condensed, Barlow Condensed and Saira Condensed, SemiBold, all SIL OFL 1.1 from Google Fonts. The author chose **Fira Sans Condensed**.
- **Installed:** `assets/fonts/FiraSansCondensed-SemiBold.ttf` and its license `FiraSansCondensed-OFL.txt`. `assets/` is already bundled by `tools/build.sh` and the Windows build.
- **How it's used:** `widgets.font()` loads it at `FONT_SCALE` 0.75. Fira's capitals are 1.37× pygame's default at the same size, so every screen keeps its layout; the text is about 11 % narrower. If the file is missing, it falls back to the default font.
- **The splash's accent workaround** (the plain capital plus a stroke for "Ó") now only applies with that fallback: Fira draws Ó properly.
- **Untouched:** the author's title screen and the debug overlays keep their own fonts.

**Glyphs** (`src/ui/glyphs.py`, drawn with the game's algorithms):
- **On a controller:** the Xbox face buttons are colored discs with a rim, a highlight and a white letter: A green, B red, X blue, Y yellow. "Left stick up/down" is a dark disc with a scanline arrow. Other buttons are dark pills with their names.
- **On a keyboard:** keys are keycaps (a dark box with a light Bresenham frame and the key's name).
- **Rich text:** `rich_text()` renders `{action}` tokens as these glyphs inline. It wraps by words (a token and its punctuation stay together) and honors `\n`. It's cached per string, size, device and wrap.
- **Labels inside the glyphs** are sized from the font's measured capital height.

**Hints:**
- size 36 (was 18), wrapped at 560 design units;
- the text's bottom sits 58 room px above the anchor, clearing Tunjo;
- the text is kept inside the screen;
- the seal and drop hints are split into two lines at the full stop;
- the seal's anchor moved down onto its stones.

**Cards:** the line's `{jump}` becomes the same glyph ("Press [A] again in mid-air" with a green A). `Hud.show` and `MessageCards.show` take the input mapper for that. `hints.with_buttons` (the bracketed names) was removed.

**Verified headless:**
- the jump, strike and drop hints and the feather card, on the keyboard and with `last_device = "controller"`;
- the seal hint;
- splash, main menu, Options, Controls, Credits, pause, map and results in the new font: nothing overflows.

**Not verified:**
- with a real controller connected (the switch follows `InputMapper.last_device`, which changes with the device last used);
- the size on the Ally's screen.

---

## Art and audio upgrade, Phase D: sound effects

**Sources:**
- kenney.nl refuses scripted downloads (403), so the author downloaded *Impact Sounds*, *RPG Audio* and *Interface Sounds* into `art_src/sfx/`. All three are CC0 (checked in each `License.txt`).
- Only the 27 source files the mapping uses were kept, plus the license files (320 KB); 262 unused files, previews and shortcuts were removed, at the author's request.

**New tool: `tools/prep_sfx.py`.** It builds `assets/audio/sfx/<name>.ogg` from `art_src/sfx/sfx_map.json`. Per sound it:
- cuts the source and trims leading silence (below −50 dBFS);
- layers the files;
- changes the pitch by sample rate;
- adds a 15 ms end fade;
- sets the peak to −3 dBFS plus the entry's `gain` (the mix);
- encodes with `oggenc`.

**The 22 recordings:**

| Sound | Source |
| --- | --- |
| `step`, `step_alt` | grass footsteps, cut to 0.22 s |
| `land` | soft impact |
| `jump` | cloth |
| `slash` | knife slice |
| `pogo` | light plate, pitched up |
| `hurt` | punch + light metal: Tunjo is gold |
| `death` | heavy metal + soft heavy |
| `hit`, `boss_hit`, `wall_hit` | the mining impact (pickaxe on stone), lower for the boss and the wall: the enemies are stone |
| `enemy_die`, `wall_break` | mining + soft heavy, lower |
| `seal_break` | soft heavy + heavy bell |
| `slam` | soft heavy + mining, at 0.6 |
| `parry` | light metal, pitched up |
| `spit` | the "drop" bloop |
| `volley` | cloth, pitched up |
| `gold` | coins |
| `ui_move`, `ui_confirm`, `ui_back` | click, confirmation, back |

- **Kept synthesized:** the "magic" sounds `double_jump`, `heal`, `rest`, `condor_cry` and `door`.
- **Unchanged:** `pickup`, `boss_defeated` and `finish` (the Artlist stingers).
- **Result:** 25 files + 5 synthesized; sound start-up 109 ms (was 224 ms, all synthesized).

**New in code:**
- **Footsteps** (`step`, `step_alt`):
  - they're cued from the run animation's clock;
  - its 16-frame sheet holds two strides, with the feet widest apart at frames 2.5, 6, 10 and 14 (measured from the sprite), so `STEPS_PER_RUN_CYCLE` is 4 and the phase is 2.5/16;
  - this gives a step every 0.33 s, measured headless;
  - only on the ground and above 60 px/s.
- **`seal_break`** is its own sound, an outcome sound longer than 1.5 s, so it ducks the music. It was `wall_break` before.
- Both have synthesized fallbacks.

**Verified headless:**
- the game loads 25 files and synthesizes 5;
- the ducking set is `pickup`, `boss_defeated`, `finish` and `seal_break`;
- the footstep timing;
- the condor, feather, rest and gate flows.

**Not verified** (it needs ears): every choice above, and the mix (the `gain` values are first guesses matched to the synthesized levels). **Credits:** 0.

**After the author listened:**
- **Footsteps:** too quiet against the music, so they went 6 dB louder (gain −16 → −10, peak −13 dBFS).
- **The control hints:** the author hadn't seen the strike hint, because it vanished once Attack had been pressed anywhere.
  - The jump and strike hints no longer have an `until`: they float whenever Tunjo is in their area and fade when he walks away.
  - The strike area now covers the whole approach to the first beetle (x 4–21).
- **The hint font:** the author wanted the help more condensed than the rest. Hints now use **Fira Sans Extra Condensed SemiBold** (SIL OFL 1.1, `assets/fonts/`):
  - `widgets.font(size, family)` has two families, `"ui"` and `"hint"`, each with its file and scale;
  - `text()` and `rich_text()` take the family.
  - There are now two fonts in the game, plus pygame's default on the author's title screen.
- **Verified headless:** the jump hint is still shown after jumping and attacking, and gone when far away; the strike hint shows after attacking; the hint lines render in the new font with glyphs.

**Second round with the author:**
- **Footsteps:** the author set their gain to −7 in `sfx_map.json`; rebuilt (peak −10 dBFS).
- **The hint font:** the author found Extra Condensed SemiBold too bold.
  - Compared, rendered with the glyphs on a game background: Fira Sans Extra Condensed Regular and Light, Barlow Condensed and Semi Condensed, Alegreya Sans.
  - The author chose **Alegreya Sans Regular** (SIL OFL 1.1), at scale 0.78 (its capitals are 41 px at size 64, against 32 for the default font).
  - The unused Fira Sans Extra Condensed files were removed.
- **Hint text fixed in the world:** the "keep on screen" clamp made a wall's text slide with Tunjo when the anchor neared a screen edge. It was removed: the text is placed from its anchor only, and fades with distance like the rest. Measured headless: the seal's text moves on screen exactly as the camera does.
- **A new hint at the top of the slopes' shaft:** "Leap, then {jump} again in mid-air.", shown once Tunjo has the feather.
  - The shaft's platforms are 4 tiles apart and a single jump reaches 4.2, so the climb to the ridge door is tight without the double jump, and nothing said so.
  - The chasm's hint now names the button too: "Leap, and {jump} again on the rising air."
- **The condor's wake-up cry:** the author doesn't like the synthesized one. The author chose to fetch a CC0 bird-of-prey call. freesound.org didn't respond for the author (and refuses scripts), so the author took **"Bald Eagle Screams" by pla1554alaska** from OpenGameArt. The page says **CC-BY 3.0** (also GPL): credit required, modifying is allowed.
  - **Previews:** four stony versions were rendered (pitch 0.75, a light bit-crush, an echo, over the Kenney stone rumble at 0.6), and the author picked **cry 2**.
  - **`prep_sfx.py` gained per-file `pitch` and `filters`** (a layer may be `{"file", "pitch", "filters"}`) and a mix-wide `filters`, so the chosen preview is reproduced exactly from `sfx_map.json`.
  - **Files:** `eagle2.flac` is kept in `art_src/sfx/opengameart_bald-eagle-screams/` with a `SOURCE.txt` (author, link, license, the changes); the other three were removed.
  - **Result:** `condor_cry` is 1.14 s, peak −7 dBFS. The game now loads 26 files and synthesizes 4.
  - **Credits:** a CC-BY row in `assets/CREDITS.md`, which the in-game Credits screen points to and the builds include.

**Third round with the author:**
- **Double-jump hints** where the climbs need it, shown once the condor is freed (`after: ability:double_jump`):
  - the Fog Caves' climb back west (x 30–42, platforms every 4 rows above the spikes);
  - the bottom of the slopes' shaft (the top already had one).
- **Double jump sound:** the synthesized "retro" one is replaced by a recording: Kenney's cloth whoosh pitched to 1.15, with the heavy bell at 2.0 and 22 % volume as a soft gold chime, cut to 0.4 s.
- **Messages without boxes** (the author isn't a fan of cards):
  - item messages are floating text (icon, gold title, one line) over `soft_band()`, a dark backdrop whose alpha fades out at every edge (computed per 2×2 block, built once);
  - the toast uses the same band;
  - the frame rules and the panel fill are gone;
  - rewards were already boxless.
- **Map on LB:** `data/bindings.json` maps the map to `leftshoulder` as well as `back` (raw button 4 as well as 6); RB stays reserved for the dash. The Controls screen reads the bindings, so it shows "LB / View".
- **A map hint** in the Altar of Mist, on the walk from the west door to the altar: "{map}  Open the map", which shows an LB pill on a controller and "[Tab]" on a keyboard.
- **Verified headless:** the three new hints show where expected after the condor; `action_names("map")` gives "LB / View"; the item message and the toast render without boxes; the condor, feather, rest and gate flows pass.

**Fourth round:**
- **A hint at the slopes' drop plank** (the one-way floor over the chasm, x 50–53), on two lines: "Hold {down}, press {jump} to drop." and "{map}  Open the map".
- **The map screen** has no panel any more:
  - the paused game, dimmed, shows behind;
  - the map floats over a large dark backdrop that fades out toward its edges (`cards.soft_band` built at 1/8 size and smooth-scaled, cached globally), with the splash's ornament under the title, like the reward moments;
  - it opens in 9 ms;
  - the close hint reads "LB / B" on a controller.

---

## Art and audio upgrade, Phase E: parallax and scenery (code part)

The part drawn by code is done. The painted far layers (paid) are waiting for the author's approval. (This work was split across two sessions; the first ran out of context before the check and the docs.)

**New:**
- **`src/world/scenery.py`**, drawn once into the parallax layers when a room loads:
  - **wax palms**: a scanline trunk with Bresenham rings and 8–12 Bézier fronds. They're in the far valleys of the lagoon and the cliff, as a biome density (`palms`), not Tiled points;
  - **the emptied village** (ART_AUDIO_BIBLE §5): `house`, `wall` and `balcony` ruins:
    - tapia walls with broken tops, courses and moss;
    - fallen tile roofs;
    - doorways in deep shadow;
    - placed by Tiled `ruin` points (`kind`, `depth`), drawn where they're seen with the camera centered on their x;
  - **richer frailejones**: trunk, dry skirt, Bézier rosette with silver tips and a midpoint-circle heart. They're on the nearest ridge, with small clusters on the next one in the páramo. They replace the old rectangle-and-disc silhouettes;
  - **streams**: pale Bézier lines down the páramo's peaks.
- **`src/fx/water.py`**, from Tiled `water` and `waterfall` rectangles (visual only):
  - **still water**: a translucent body. Its reflection copies the screen rows above the surface, flipped, into one reused buffer, wobbling with value noise; Bresenham ripples drift on it;
  - **waterfall**: a sheet with Bézier edges, value-noise streaks scrolling down (4 alpha steps) and mist puffs at its foot. The play scene spawns `mist` particles there from the existing pool.
- **Painted far layer, optional:** `biomes.py` names each biome's `far_art` (`<biome>_far`). `background.py` tiles `assets/backgrounds/<name>.png` in place of the farthest noise ridge; without the file, the ridge stays (as now: no art yet).
- **`tools/prep_background.py`**, from `art_src/backgrounds/` to `assets/backgrounds/`. It:
  - scales the image to 360 px tall;
  - keys out the sky (`--key-sky`) and/or fades the top (`--fade-top`);
  - makes it tile;
  - quantizes it to the biome's palette, with an optional 4×4 Bayer dither.
- **Rooms:**
  - lagoon shore: a still pool at x 96–528, a mid ruin and a far wall;
  - frailejón slopes: a mid house, a near balcony and a far wall;
  - ridge: a mid house;
  - updraft chasm: a waterfall down the back wall (x 720, the full height).
  - Saving the slopes' `.tmj` also wrote its title's "ó" as the letter instead of `ó`; the same text.
- **Builds:** nothing to add; `assets/` is already shipped whole by `tools/build.sh` and the Windows workflow.
- **Docs:** README (the `water`, `waterfall` and `ruin` classes; painted far layers); GDD:
  - the cultural note with the colonial-ruins sentence the author chose in Phase A;
  - the environments, the algorithm table and the layer order.

**Fixed this session: the prep tool's seam.** Tested on a synthetic image: the cross-fade ran before the sky key, so blended sky and ridge pixels came out opaque, a pale ghost band. Now the sky is keyed first, and with `--key-sky` the seam morphs the skyline: the ridge's top in both ends is interpolated per column and both columns are shifted to it before their colors blend. Checked by tiling the output twice: no seam, no ghost.

**Verified headless** (a scratch script, `TUNJO_DATA_DIR` in scratch):
- all 8 rooms load and draw;
- screenshots of the lagoon (pool, palms, ruins), the slopes (house, balcony, far wall), the ridge, the chasm's waterfall, the altar, caves, nest and temple;
- a painted far layer (the synthetic test image, from a scratch folder) loads in the altar, tiles and sits behind the fog;
- **draw cost** (world layer, 300 frames, Mac): 1.1–1.3 ms per frame in every room (the background alone: 0.9–1.1 ms); 1.0 ms in the chasm with the waterfall. Phase B measured 1.8 ms in the ridge, but that included the UI, so the numbers aren't directly comparable. The scenery costs nothing per frame (it's baked into the layers); the water is drawn every frame.

**Not verified:**
- how it looks in motion on a real screen (the reflection's wobble, the streak speed, the mist);
- whether the chasm's waterfall is too bright or too wide behind the climb: it's 40 px wide and the full room tall;
- the frame cost on the Ally;
- real painted art through the prep tool: only a synthetic test image was used.

**Credits:** 0 so far. Quoted today: GPT Image 2.6 at 2K, medium quality, 90 credits per image, with an opaque or a transparent background (13,420 credits left).

**The first painted layer: the lagoon** (approved by the author: one image, then decide):
- **Generated** with GPT Image 2.6 at 2K, medium quality, with a transparent background: 90 credits. The prompt and the command are in `art_src/backgrounds/SOURCE.txt`.
- **The image:**
  - layered ridges, wax palms rising from valley mist, the hamlet's ruins on a far slope;
  - it also painted a foreground meadow with rocks, which ends up hidden;
  - its alpha is clean: 0 in the sky and 252 on the land.
- **`prep_background.py`:** an image that comes with a transparent sky (top row transparent) now gets the skyline morph at the seam too, without `--key-sky`. Output: 563×360, 11 colors, 51 KB.
- **The first look in the game hid it:** the painting's detail is in its lower half, which the mid noise ridge covered. Now, only when a biome has painted art:
  - the painting is lifted by 10 % of the view height (`ART_LIFT`), with its bottom row stretched into the gap;
  - the ridge right in front of it is lower and flatter (`LOW_RIDGE`: base 12 %, amplitude 14 % of the view).

  Biomes without art are unchanged.
- **Verified headless:** lagoon screenshots at x 300, 1100 and 1700; the tile repeated twice shows no seam; the draw cost is unchanged (1.1–1.2 ms).
- **Not verified:** the dither pattern and the layer's motion on a real screen.
- **Credits spent:** 90 (13,330 left).

---

## High-resolution world, step 1: the renderer at 1920×1080

**The author's decision** after seeing the painted lagoon: no pixel-art look. They want a detailed high-resolution game with layered painted parallax (deep, fogged layers in front of and behind the character). The plan, approved one step at a time:
1. this renderer, with the code-drawn art (no credits);
2. the lagoon as the template, with 5–6 painted layers;
3. the other biomes;
4. the docs.

The author reports the game running at 120 fps on the Ally, and asked whether the packaged build is faster than running from source. It isn't: PyInstaller bundles the same CPython interpreter and the same bytecode, so only start-up differs.

**What changed:**
- **The world is drawn straight onto the 1920×1080 window** (`game.py`); the 640×360 canvas and its ×3 nearest-neighbour scale-up are gone.
  - The world is still laid out in world pixels (a 640×360 view, 24-px tiles), so physics, the camera, the room layouts and Tiled are unchanged.
  - `WORLD_SCALE` (3) is now "screen pixels per world pixel": every piece of world art is built at that scale, and a position on screen is `(world − camera) × 3`.
- **The camera offset is snapped to screen pixels** (thirds of a world pixel), and so is the screen shake. The view scrolls 3× more smoothly, and every layer moves by whole screen pixels together.
- **New `src/raster/hires.py`:** polygon, disc, ring, line, polyline, curve, rect and pixel take world-pixel geometry and rasterize it at 3× with the hand-written algorithms. Line widths are in world pixels and may be fractional (0.67 is a 2-px stroke, finer than the pixel art could draw).
- **Converted to it:**
  - the terrain: rock and noise texture, depth shading, moss lips, grass (thinner and denser), planks, spikes, stalactites;
  - the swaying decor, the background scenery (palms, ruins, frailejones, streams) and the parallax ridges (samples every 3 world px instead of 6, for smooth ridges);
  - water, fog, glows, particles, the slash arcs, the hint rune;
  - every code-drawn creature, prop and pickup (`sprites.py`), and Tunjo's placeholder (`tunjo_art.py`).
- **Placement code:** items, projectiles, walls, the gate, the condor's shadow, the debug markers, the terrain blit.
- **`AnimationSet`:** every frame is at screen scale. A sheet's `resolution` is resized to 3 (a sheet without one counts as 1). Sheet characters are queued above the fog, as before; placeholders draw in place.
- **The scanline fill now uses an edge table and an active edge list** (`src/raster/scanline.py`). A 1080p ridge has hundreds of edges and about 3,000 rows, and testing every edge on every row was too slow at load. Its spans are exactly the old ones: checked on 3,000 random polygons (integer and float vertices) and on a 1080p ridge; it's 3× faster on the ridge.
- **Glows** take a `scale` argument (world glows ×3; the UI's own glows on the cards and the map pass 1).
- **Painted far layers** are now 1080 px tall. `prep_background.py` defaults to `VIEW_H × WORLD_SCALE`, and quantizing to the biome's palette is opt-in (`--palette`), since it posterizes a painting at this resolution. The lagoon layer was reprocessed: 1690×1080, in its own colors.
- **Speed fixes**, found by timing each part of the frame:
  - **Fog bands:** a Surface with both per-pixel and whole-surface alpha takes SDL's slow blit path, 1.7 ms for two band copies. The opacity is now multiplied into the band's pixels once: 0.27 ms.
  - **The fog's colour wash** (a full-screen tint, 1.9 ms) is baked into the sky and the parallax layers at load (`Fog.wash_into`). It's the same image, because the tint is linear and distributes over alpha compositing: tint(a·L + (1−a)·B) = a·tint(L) + (1−a)·tint(B).
  - **Parallax layers** blit only their opaque bounding box, found once.

**Verified headless** (scratch scripts, `TUNJO_DATA_DIR` in scratch):
- all 8 rooms load and draw, with screenshots;
- the condor fight: it wakes, swoops and throws feathers, with its floor shadow and the boss bar;
- the slash, the lit altar's glow, the breakable wall, the golden heart, the F3 markers, the pause and map screens over the world;
- `main.py` runs through the splash and menus, and with `--room condor_nest --debug`.

**Draw cost** (world layer, the Mac, 300 frames):

| | Before (pixel art) | First at 1080p | After the fixes |
| --- | --- | --- | --- |
| World draw | 1.1–1.3 ms, plus 0.64 ms for the ×3 scale | 9–12 ms | **3.2–5.2 ms** |

Of the 3.2–5.2 ms, the background (sky and 4 layers) takes 2.6 ms, the terrain 0.9 ms and the fog 1.0 ms.

**Load and memory:**
- **Room load:** 0.1–0.5 s. The first room takes 1.1 s, because it also builds the shared rock texture (288 px, 5 octaves of noise, 0.6 s, once per run).
- **Memory per room** (the "room" scope, freed on every room change):
  - frailejón slopes: 217 MB (terrain 93, parallax 92);
  - fog caves: 199 MB;
  - ridge: 166 MB;
  - chasm: 146 MB;
  - lagoon: 119 MB.

  That's about 9× the pixel-art version.

**Not verified:**
- **The frame time on the Ally.** 3–5 ms on the Mac; a 120-Hz frame has 8.3 ms.
- Load hitches at doors on the Ally.
- The look in motion: the smoother scrolling, and the grass and fronds at their new thickness.

**Credits:** 0.

**The author's check on the Ally (Steam overlay):** 120 fps stable, CPU 8 %, GPU 5 %. The author likes the high-resolution look, and wants painted, high-definition landscapes in every biome (only the lagoon has one).

**Next, the author's direction:**
- every layer of a background painted, 4 per biome, plus a fifth of close objects passing in front;
- each biome inspired by a Colombian landscape: Salento and the Cocora valley for the lagoon, páramos, Chicamocha canyon with Barichara for the cliff and chasm, Cueva del Esplendor for the caves, Lake Guatavita for the temple;
- unused code to be cleaned up later.

## High-resolution world, step 2: painted parallax, the lagoon as the template

- **New: `src/world/painted.py`.**
  - A biome whose folder `assets/backgrounds/<biome>/` has a `layers.json` is drawn from a stack of painted layers instead of the code-drawn ridges.
  - Per layer: `image`, `speed` (parallax), `vspeed` (default speed/2), `lift` (where the image's bottom sits, as a fraction of the view, with the camera at the room's bottom), `align: "top"`, `front`.
  - Each layer is tiled across the screen: 2–3 blits of its opaque bounding box.
  - A missing or damaged `layers.json` falls back to the ridges, with a message.
- **The foreground:**
  - Front layers are drawn after everything in the world.
  - The play scene now flushes the queued sprite-sheet characters itself before drawing them, so plants pass in front of Tunjo too.
  - The fog's wash is baked into the back layers only.
- **Removed:** the single painted far layer (`far_art`, `ART_LIFT`, the lowered ridge in front of it), replaced by the stack.
- **`prep_background.py`:**
  - Names are now `<biome>/<layer>`, and `--biome` is only needed for `--palette`.
  - New `--seam-mode auto|morph|fade`. Compared on each layer, tiled twice:
    - the skyline morph is right for hard silhouettes: a cross-fade doubled the far ridge and ghosted a tree in the near layer;
    - a cross-fade is right for the soft foreground: the morph made a blocky shape.
- **The lagoon** (Cocora valley and Salento), five layers, back to front:

  | Layer | Content | Speed | Lift |
  | --- | --- | --- | --- |
  | sky | clouds and a few stars | 0.02 | 0.42 (its pale horizon behind the peaks) |
  | far | the Central Andes and a snowy volcano | 0.07 | 0.20 |
  | mid | the misty valley of palms (the earlier painting) | 0.16 | 0.16 |
  | near | three wax palms, a fence, an abandoned Salento house | 0.38 | 0.10 |
  | front | dark grass and frailejón rosettes | 1.35 | −0.02 |

  - The four new layers are GPT Image 2.6 image-to-image with the earlier painting as the style reference, so they match: sky 130 credits (opaque), the others 110 each.
  - Prompts and commands are in `art_src/backgrounds/lagoon/SOURCE.txt`.
- **A first placement was fixed after a screenshot:** the far range sat high against the dark top of the sky and cut it with a hard pale line. The far layer went lower (lift 0.30 → 0.20), and the sky is now placed by its bottom (lift 0.42), so its pale band is behind the peaks.
- **Verified headless:** lagoon screenshots at x 300, 1100 and 1700 (the five layers, Tunjo, the pool and the foreground in front); the seams of every layer.
- **Background cost:** 3.8–4.0 ms on the Mac (five full-screen layers), the world 4.5–4.7 ms.
- **Not verified:** the motion on the Ally (the foreground passing at 1.35×), and whether the foreground is too dark or too faint there.
- **Noticed:** the code-drawn frailejones on sticks along the ground look flat against the paintings. Proposed, not done: painted props, or leaving them out in painted biomes.
- **Credits:** 460 (12,870 left).

**The author's first look:** they loved it, with two comments.
- **The near layer looked like pixel art.**
  - The cause was the source, not the processing. The first painting (now `mid.png`) had been generated for a "pixel-art game", and as the style reference it passed that look on.
  - An image-to-image repaint "with no pixel art" kept the look (110 credits, unused).
  - A text-to-image layer with no reference and the composition described in words worked (90 credits): a high-resolution painting with fine plaster, tiles and fronds.
  - Its seam is a cross-fade (`--seam-mode fade`): its tall palms at both ends made the skyline morph smear vertical streaks.
  - Lesson: no "pixel art" in prompts; prefer a detailed text prompt to a reference image whose style isn't wanted.
- **A pale line at the bottom of the screen when jumping high.**
  - The cause: when the camera rises, the terrain drops out of the view faster than a slow layer, so the strip between the layer's bottom edge and the ground showed the sky gradient.
  - The fix: each back layer continues downward with a filler, its bottom row made opaque and stretched once at load, drawn only where on screen. The fog's wash is baked into the fillers too.
  - Verified headless with Tunjo held at several heights.
- **Noticed:** the image is 1690 px wide and the screen 1920, so a distinctive object (the house) can show twice at once. Not changed.
- **Credits:** 200 more (12,670 left). `mid.png` still has the pixel-art look, but it's farther away and less visible.

**Third round, at the author's request:**
- **The valley layer (`mid.png`) repainted:** text-to-image with no reference (90 credits). A high-resolution painting of the misty Cocora valley, wax palms at several distances, and the hamlet on a far hill.
- **The near layer is two panels wide.**
  - The image model's widest shape is 16:9, so the second panel (`near_b.png`) is an image-to-image "continuation to the right" from the near layer (110 credits): the fence ending in a broken gate, a dirt path, a leaning palm, no house.
  - `prep_background.py --append` joins panels with a 6 % cross-fade (`--join`): 3278 × 1080, so the house shows once in about 1.7 screens of the near layer's travel.
  - The join, the wrap-around seam and the valley's seam were checked as tiled previews.
- **Verified headless:** lagoon screenshots at x 300, 1100, 1700 and at jump height; background 4.5 ms, world 5.2 ms on the Mac.
- **Still from the first round:** the sky and the far range. They looked smooth in the game; the sky's clouds have a light brushed texture.
- **Credits:** 200 (12,470 left).

## High-resolution world, step 3: the páramo

- **The author's note:** the new images are "fantastic". The author would love a scene with Salento's colonial houses in full colour, with the mountains and palms. Proposed for the cliff biome (the nest and the chasm, the next one). Wax palms grow at Salento's altitude, not in the páramo, and falling past a town far below was the author's earlier idea.
- **Five layers, all text-to-image with no reference** (the lesson from the lagoon), inspired by Chingaza and Sumapaz:
  - a streaked cold sky;
  - jagged peaks with streams and snow patches;
  - a frailejón plateau with glacial lagoons and the hamlet's ruins;
  - big frailejones, puyas, boulders and a stream close behind the play;
  - dark rosettes in front.

  The mid and near layers have continuation panels (`--append`), so the ruins don't show twice on screen. All five came back with clean transparency, without the glow halos of the lagoon's layers.
- **Used by** the frailejón slopes, the Altar of Mist and the ridge, through `assets/backgrounds/paramo/layers.json`.
- **New `opacity` per layer** (`painted.py`), multiplied into the image's alpha once at load. The páramo's foreground first covered the ridge's spike pit, a hazard. It's now lower (lift −0.12) and at 80 % opacity, and the spikes read clearly.
- **Verified headless:** screenshots of the altar, the slopes (two spots) and the ridge; background 3.9–4.5 ms, world 4.5–6.2 ms on the Mac.
- **Noticed:**
  - over a pit (nothing in front), the filler under the near layer shows as faint vertical streaks;
  - the code-drawn frailejones on sticks clash more than ever with the painted ones.

  Neither was changed.
- **Credits:** 670 (5 × 90 + 2 × 110), about 11,800 left.

**The altar's rest prompt:** it was plain text ("Up: rest"). Now it's `rich_text("{up}  Rest")`, so it shows the Up button for the device in use, like the hints. The play scene passes the input to `RoomEntities.draw_ui`. Verified headless: the controller shows the D-pad Up glyph and the keyboard shows "W".


## High-resolution world, step 4: the cliff, a colonial town in the valley

- **The author's request:** a scene with Salento's small Spanish colonial houses in full colour, with the mountains and palms behind. Used by the cliff biome: the Stone Condor Nest and the Updraft Chasm. In the chasm, Tunjo falls past the palms with the town far below.
- **Five layers, text-to-image with no reference,** inspired by Salento and the Cocora valley (Quindío):
  - a late-afternoon sky with tall cumulus;
  - the Central Cordillera's green ridges with clouds in the valleys and wax palms on the crests;
  - the town: whitewashed houses with red clay tile roofs, doors and balconies in red, blue, green and yellow, a white church with a bell tower, coffee and banana plants;
  - a steep slope with very tall wax palms;
  - dark ferns and leaves in front.

  Continuation panels (`--append`) for the town (the edge of town, farmhouses, a road, a bridge and a stream) and the palm slope, so the church never shows twice on screen.
- **The generator's halos:** these transparent layers came back with a faint coloured halo around their shapes, about 12 % of the palm layer's pixels at low alpha. New in `tools/prep_background.py`:
  - **`--alpha-clip A,B`** remaps alpha: below A it becomes 0, above B 255, with a ramp between. The halo goes and the soft edges stay;
  - **premultiplied cross-fades:** the seam and the panel joins now weight colours by alpha (`mix`). Before, a fully transparent pixel's leftover colour leaked into the blend and left hard-edged, half-transparent boxes. The earlier biomes' assets weren't reprocessed.
- **The foreground's hanging frond** floated mid-screen with a hard top edge once the layer was lowered, so the layer is cut to its bottom band (`--fade-top 0.62,0.70`).
- **The town layer's seam:** the skyline morph turned the palms at the seam into tall opaque blocks, so this layer uses the cross-fade (`--seam-mode fade --seam 0.06`).
- **The stick frailejones are off in painted biomes** (the author agreed). `place_decor(..., frailejones=False)` is chosen in `room_view.py` when the background is painted. The vines stay, and the code-drawn biomes (caves, temple) are unchanged.
- **Verified headless:** screenshots of the nest (two spots) and the chasm (top, middle, bottom), and of the slopes without the stick frailejones; background 3.7–4.7 ms, world 4.1–5.4 ms on the Mac.
- **Noticed, not changed:** the code-drawn terrain (flat green top, dark rock) and the placeholder creatures look plainer than ever next to the paintings.
- **Credits:** 670 (5 × 90 + 2 × 110), 11,130 left.

## High-resolution world, step 5: the caves and the temple

Every biome now has painted parallax; the code-drawn ridges are no longer used by any room.

- **Caves (the Fog Caves),** inspired by the Cueva del Esplendor (Jardín, Antioquia):
  - the cavern's back wall with a shaft of daylight through a hole in the roof;
  - a far waterfall into a pool;
  - stalagmites and turquoise rimstone pools;
  - mossy boulders with a trickle of water;
  - dark rocks in front.

  The backdrop is opaque and **top-aligned** (`"align": "top"`), so it fills the screen like a wall rather than sitting behind a horizon.
- **Temple (the Sunken Temple Gate),** in the crater of Lake Guatavita:
  - an overcast dusk sky;
  - the round forested crater rim in mist;
  - the dark lake with a half-sunken stepped temple, a faint glow in its doorway;
  - fallen carved stones, a stele and reeds;
  - dark reeds in front.

  The temple is invented, with generic carvings (spirals, nested squares), not copies of real Muisca pieces. That is now said in the GDD's cultural note and in `art_src/backgrounds/temple/SOURCE.txt`.
- **Ten text-to-image layers, no continuation panels:** the rooms are short or the layers have no landmark that would show twice. All ten came back with clean transparency, so no `--alpha-clip` was needed. The transparent layers use the premultiplied cross-fade seam (`--seam-mode fade --seam 0.06`).
- **One placement fix:** in the temple, a carved stele in the near layer stood in front of the temple's doorway and the lake was hidden behind the ground. The temple layer is raised (lift 0.20) and the stones lowered (lift −0.02).
- **`assets/CREDITS.md`:** it didn't list the painted backgrounds (lagoon and páramo included); there is now one row for all five biomes.
- **Verified headless:** screenshots of the caves (two spots, one deep in the room) and the temple gate (two spots); background 3.7–4.1 ms, world 4.2–4.6 ms on the Mac.
- **Credits:** 900 (10 × 90), 10,230 left.

## Cleanup: the code the paintings replaced (agreed with the author)

Every biome has painted backgrounds, so the code that drew the old ones was removed (about 700 lines):
- `src/world/scenery.py` (wax palms, frailejón rows, streams and colonial ruins rasterized into the ridges);
- the code-drawn ridges in `background.py`, which is now the sky gradient plus the painted stack;
- the swaying frailejones in `decor.py` (the vines stay);
- the biome fields only they used (`layers`, `palms`, `streams`, `frailejones`). `layer_style` stays: `terrain.py` uses it for the caves;
- the six Tiled `ruin` points (lagoon shore, slopes, ridge), removed as text so Tiled's formatting of the files is untouched, and the `ruin` row of the README's Tiled table;
- `--palette`, `--dither` and `--biome` in `tools/prep_background.py` (the pixel-art quantization; it read the ridges' colours).

**The graded algorithms are all still used:**
- noise: the rock texture, fog, shake, water and the splash screen's ridge;
- scanline: every hi-res filled shape;
- Bézier: vines, moss edges and the creatures;
- midpoint circle: glows, particles and creature discs;
- Bresenham: everywhere lines are drawn.

Their "Used in" docstrings and the GDD's algorithm table now list only what's still there. The GDD no longer says all the scenery is drawn by code: the terrain is, the backgrounds are painted.

**A missing or damaged `layers.json`** now leaves the sky gradient alone, with a notice ("Showing the sky only"), never a crash.

**Verified headless:**
- all eight rooms load and draw, with the background at 4.0–5.3 ms;
- the boss, slash and props screenshots;
- a deliberately broken `layers.json` (from a scratch folder) gives the notice and the sky;
- the prep tool reproduces a layer byte for byte;
- `main.py --room temple_gate` runs;
- pyflakes is clean.

## Phase F: the creatures through Tripo, started

The Moss Beetle's paste-ready block is in `docs/tripo-prompts.md` §2.1:
- a text prompt, with six separated legs so they can be rigged;
- the texture: grey stone, a green moss cap and one gold eye;
- the rig type to try first (a six-legged type, or "Otro") and the fallbacks: leg bones added by a Blender script, a two-pose sheet, or keeping the placeholder;
- one `walk` AI prompt;
- a concept-image prompt;
- the render and pack commands (22 px tall, `--resolution 3`).

Waiting for the author's export before the Fog Moth's block.

### The Moss Beetle is in the game

- **Two false starts:**
  - I took the concept *sheet* the author made (four views plus close-ups) for a single image Tripo had modelled whole. In fact the author had cropped its four views into Tripo's **multi-view** input, which is the better route, and the doc now recommends it;
  - the first export was the wrong project (a gorilla jar from the author's Tripo list).
- **The real export,** `art_src/models/moss_beetle.glb`, made with **Malla Smart** (about 19,600 triangles instead of the HD mode's 4.9 million). Tripo's auto-rig handled it, choosing its *octopod* rig, with the preset walk. No manual rig was needed.
- **Rendered and packed** at −35°, 26 px tall (the width of its 28-px box) and `--brightness 1.4` (measured against the placeholder's stone). One step cycle of 10 frames, frames 0–18 of a 62-frame action that repeats every 20 frames. The details and commands are in `docs/tripo-prompts.md` §2.1 "Done".
- **Verified headless:**
  - the Fog Caves beetle patrols, turns at the spikes and faces the way it walks;
  - its feet stay on the ground and the drawn body fills its box;
  - screenshots in the slopes and the caves.

  How it reads in motion on a real screen, and against the darker cave background, needs the author's eyes.

### The beetle's rear legs didn't move (the author's report)

- **The cause:** the beetle has seven legs, and Tripo's eight-legged (octopod) template fitted them unevenly. The rear chains got 2 bones and others 3–4, and 8 bones hold almost nothing. The walk preset moved only four legs: both rear legs and the middle-right leg stood still (rear-right was even fixed at a 50° bend). The mesh weights were fine: each foot belongs to one chain.
- **Not fixed through Tripo:** uploading the model back would most likely re-run the same auto-rig.
- **New tool, `tools/leg_walk.py`** (inside Blender): it finds the feet from the mesh and their hip bones, and keys a walk in which every rigid stone leg swings at its hip, in two alternating groups:
  - stance is 60 % of the cycle, ±22° swing;
  - the step is 40 %, with 20° lift;
  - each pose is computed as a world rotation turned into the bone's local rotation, M⁻¹ R M.

  Saved into `art_src/moss_beetle.blend` as `walk_all_legs`, and exported with both walks to `art_src/models/moss_beetle_walk.glb`.
- **Measured:** all seven feet slide back along the ground and lift 0.06–0.10 units as they step.
- **Re-rendered** (8 frames, one 0.67 s cycle) and **re-packed** at 26 px. With the legs in their natural spread, the shell fills the 28-px box and the legs reach about 8 px past it, which is forgiving.
- **Verified headless:** the caves beetle patrols, turns at the spikes and faces its way, with all legs stepping. How it looks in motion needs the author's eyes.

The author approved the beetle. **The Fog Moth's block** is in `docs/tripo-prompts.md` §2.2:
- a four-view concept sheet for multi-view Image to Model, with the wings spread flat and each side's two wings forming one shape, so a bird rig has one wing per side;
- Malla Smart;
- grey wings, a charcoal body and pale ice-white eyes, with no gold;
- a bird or winged rig type first, with a Blender wing-flap fallback like `leg_walk.py`;
- `fly` and `dive` AI prompts;
- a front-facing render (a partial `--turn`, measured), since a moth in profile is one thin wing edge.

Waiting for the author's export.

### The Fog Moth is in the game

- **Tripo:**
  - the author's four-view sheet (`art_src/models/image_3.png`) went into multi-view Image to Model with Malla Smart: an upright moth facing the camera, about 19,600 faces;
  - Tripo rigged it with a non-humanoid skeleton of 56 bones, and each wing has its own chain;
  - **its animations came out humanoid only** (presets and AI moves, on a humanoid rig that couldn't be selected), so the author exported the rigged model without animations.
- **New tool, `tools/wing_flap.py`** (inside Blender), like `leg_walk.py`. It finds the wing chains from the skeleton (near the middle line, pointing mainly sideways, reaching far out): exactly the four wings. It keys:
  - `fly_wings`: ±32° about the front-back axis, hindwings smaller and later, the body bobbing;
  - `dive_wings`: swept back 65° and held.
- **A fix in both tools:** a new action nothing uses is dropped when Blender saves, and the flap was lost that way. Both tools now mark their actions to be kept, and replace an action of the same name on a rerun.
- **Rendered** straight to the camera (`--turn -90`; −60 was tried) and **packed** at 24 px:
  - `--brightness 1.6`, measured against the placeholder's grey;
  - `--speed fly=1.75`;
  - `--once dive`.

  Commands in `docs/tripo-prompts.md` §2.2 "Done".
- **Verified headless,** the Fog Caves moth:
  - hover with the flap;
  - the warning glow centred on it;
  - the dive with its wings folded, hitting Tunjo;
  - the return, facing home.

  The author confirmed on the Ally: "it looks great".

**The Lagoon Toad's block** is in `docs/tripo-prompts.md` §2.3:
- a four-view sheet with the right side view first in importance, a large pale throat sac, and front legs apart from the body;
- Malla Smart;
- a quadruped rig or "Otro", with a body and head bone being what matters;
- the model exported rigged, without animations, expecting Tripo's animations to be humanoid only. `sit` (breathing) and `puff` (body and throat swell, head up, 0.4 s) are keyed in Blender.

### The Lagoon Toad is in the game

- **Tripo:** a squat sitting toad, 18,900 triangles, exported **unrigged**: the toad needs no limb skeleton. Building it here avoided another ill-fitting template.
- **New tool, `tools/puff_rig.py`:**
  - four bones placed from the mesh's bounds: a fixed root (feet and low legs), body, head and throat;
  - the weights computed by the script (Blender's heat weighting can fail on AI meshes);
  - `sit`: a 2 s breath;
  - `puff`: 10 frames: the body swells 16 %, the throat 70 %, the head pitches up 14°, then holds.

  Checked against the rest outline: the toad swells upward and outward and its feet stay put.
- **Rendered** at `--turn -25` and **packed** at 28 px, `--brightness 1.45`, `--once puff`.
- **Verified headless,** the ridge toad with Tunjo in range on each side: it breathes, puffs before each spit, faces Tunjo both ways, and the glob leaves from its mouth.

How it looks in motion needs the author's eyes on the Ally.

### The toad's warning: a spit attack instead of the inflation

- **The author didn't like the inflation,** and wanted to try Tripo (a jump, an attack). They rigged the toad in Tripo, a non-humanoid skeleton: a root carrying the body, a head chain, leg chains, no jaw bone. Tripo's animations again came out humanoid only.
- **New tool, `tools/toad_moves.py`.** It moves the body (the root bone) about a pivot on the floor, the head chains about the neck, and keeps the legs planted or lets them follow in the air. It keys:
  - `sit`: breathing;
  - `spit`: rearing back 12° about the hind feet, the head up, then a snap into a lunge (forward 5°, the head down 16°), held;
  - `hop`: crouch, a hop a quarter of its height, a heavy landing.

  Measured: the feet stay on the floor in `sit` and `spit`; in `hop` the toad lifts 17 cm and settles exactly back to rest.
- **The spit is the game's `puff`,** so no code changed. Packed with `--speed puff=1.5` so the snap lands inside the 0.4 s warning: rearing back by 0.22 s, the lunge at 0.28–0.33 s, held as the glob leaves.
- **Verified headless,** the ridge toad with Tunjo on each side: it breathes, rears back, lunges as the glob leaves, and faces him both ways.
- **The hop is in the `.blend`, not the sheet.** Using it is a gameplay change, not made, proposed to the author:
  - a hop in place after each spit (only a code change to show it);
  - or a hop toward Tunjo, which would need the beetle's ledge check: in the chasm the toad sits above a long fall.
- `tools/puff_rig.py` (the inflation) is kept as the first take.
- **The author doesn't like this one either: to revisit later.** The spit version stays in the game for now (the code-drawn placeholder comes back by removing `assets/sprites/lagoon_toad/`).

**The Stone Condor's block** is in `docs/tripo-prompts.md` §2.4:
- a four-view sheet with the wings spread in a T-pose (so a rig finds them; they're folded for `perch` in Blender);
- Malla Smart;
- grey stone with gold in the cracks only;
- a bird or winged rig, exported without animations;
- `perch` and `fly` keyed in Blender;
- the phase-2 and freed variants made from the one texture by script, not from separate models.

### The Stone Condor is in the game

- **Tripo:**
  - an upright stone condor with its wings in a T-pose, 19,200 triangles;
  - a clean, symmetric non-humanoid rig, with each wing a shoulder–elbow–tip chain;
  - no animations.

  **The texture has almost no gold:** 0.17 % gold-coloured pixels.
- **`tools/wing_flap.py` extended:**
  - a `perch` action (the wings folded back and down, a breath, a head turn);
  - an elbow bend that trails the stroke, and a body lean in flight;
  - the dive made optional;
  - bones posed through world matrices, parents first, as in `toad_moves.py`.

  **Checked:** the moth's two actions rebuilt with the new version match the old ones exactly (largest vertex difference 0.00000).
- **New `tools/texture_variant.py`** (numpy, inside Blender only). It recolours the base-colour texture into a saved copy: `gold` (the freed condor) or `cracks` (phase 2, brightening only the gold texels; it warns when there are none, as here). The gold copy is rendered with the same actions and camera (the same anchor, checked) and merged into the sheet as `perch_free` and `fly_free`. **Phase 2 has no frames yet:** the game shows the plain condor.
- **Rendered** at `--turn -45` and 8 fps; **packed** at 68 px with `--brightness 1.8`. The sheet is 1799×1561 px, about 11 MB plus its mirrored frames (creature sheets live in the global cache all run; at 12 fps and 80 px it was 23 MB).
- **Verified headless** (a scripted fight with Tunjo kept alive):
  - every state of both phases, from the statue to the stun and return;
  - the defeat, then the gold condor flying off.

  How the beat and the fold look in motion needs the author's eyes.
- **Proposed, not done:**
  - moving the condor's sheet to the room cache (it's only needed in the nest; a code change);
  - re-texturing the condor in Tripo with gold cracks for phase 2.


## Phase G: integration and delivery

- **Performance** (headless on the Mac, the final art):
  - **frame cost:** the world draws in 4.3–5.0 ms in every room (16.7 ms at 60 FPS, 8.3 ms at the Ally's 120 Hz); the painted backgrounds are about 4 ms of it;
  - **room loads:** 0.13–0.44 s (the first, 1.15 s, also builds the shared art);
  - **room memory:** 113–212 MB per room (terrain, painted layers and fillers, the sky, vines, fog), unloaded on each room change;
  - **creature sheets** in the global cache: 48 MB (Tunjo 22, the condor 22, the toad 2.5, the moth 0.8, the beetle 0.6, with mirrored frames);
  - **no leak:** walking `enter_room` through all eight rooms twice, the process held at 840–1,010 MB and didn't grow on the second lap. A first count that built eight scenes without unloading the room cache showed 1,043 MB, but that isn't the game's path.

  On the Ally the author reported 120 FPS steady (about 8 % CPU, 5 % GPU in Steam's overlay) after the first high-resolution step. The F3 frame time with the final art is still to be read there.
- **Builds:**
  - `tools/build.sh` built the macOS app (99 MB, 47 MB of it the painted backgrounds) and it ran headless in the condor's nest and the caves without errors;
  - `tools/build.sh` and the Windows workflow already bundle the whole `assets/` folder, so the new art needs no new `--add-data` lines;
  - the Linux build (on the Ally) and the Windows build of this version haven't been run.
- **Docs brought up to date with the art and audio upgrade:**
  - **GDD:** the team table, the phase and milestone tables, the environments (each biome's painted landscape), the rendering layers, the character art, and the rubric and decision tables;
  - **rubric:** the primitives and animation rows, the measured performance, creativity, and the known gaps;
  - **README:** the status line;
  - **BUILD.md:** a Phase G performance section, with the Phase 6 pass kept below it;
  - **video script:** section 2 now shows the code-drawn ground in front of painted landscapes and the 3D-rendered characters; phase 2 is shown by its faster attacks (its brighter-cracks look waits for a texture); the sound line.
- **Version tag proposed:** **`v0.17.0`** for the Windows release with the new art. Proposed, not tagged; `v1.0.0` could wait for the delivery build, after the toad and the condor's phase-2 look.

---

## The way down to the condor: open holes and a down arrow

**Why:** players didn't find the way down to the Stone Condor. Both holes on the route were covered by a one-way plank, and they didn't know Down + Jump drops through it. The author asked to remove the planks and point the way with an arrow.

- **The planks are gone** (Tiled collision, row 40): the Frailejón Slopes hole to the Updraft Chasm (x 50–53) and the Fog Caves hole to the Condor Nest (x 64–67). The terrain is generated from the collision layer, so the planks vanished from the art without other changes. Walking over the hole now drops Tunjo in.
- **A down arrow in the hint system** (`src/world/hints.py`): a new `arrow: "down"` property on `hint` objects. The arrow is a scanline-filled shaft and head with a Bresenham outline on a dark rim (it reads over bright grass and dark rock), 18×24 room px, built once per room, bobbing toward the hole. It replaces the rune for that hint.
- **The hints** (the author's choice: the arrow goes once the condor is freed):
  - slopes: `hint_drop`, a wider area (x 960–1536) so it appears earlier, "The path drops into the dark below." plus the map line, with the arrow, until `boss:stone_condor`; `hint_map` keeps "{map}  Open the map" there after the condor;
  - caves: "A cold wind rises from below." with the arrow (the "Hold {down}, press {jump}" line is gone), until `boss:stone_condor`.
- **Coming back up through an open hole:** arriving from below used to land Tunjo on the plank; without it he would fall straight back down. `PlayScene.arrive` now checks whether the hole is open (`hole_is_open`) and `drift_to_ledge` gives him a sideways speed onto the ledge he was moving toward (else facing; the other side if there is no ground), sized from the rise and fall time. The player keeps that speed while `drift_timer` runs and no direction is held; any input takes over. The spawn point moves to the ledge too.
- **Kept:** the Controls screen tip "Down + Jump on a plank: drop through"; other planks remain (the chasm's).
- **Verified headless** (scratch folder, dummy drivers): in both rooms, walking right from the ledge shows the arrow and the line (alpha 1) and drops Tunjo into the chasm / the nest; with the condor freed the slopes' arrow is hidden and the map line shows; rising from below in both rooms with no input, facing either way, carrying speed either way, and holding left or right, Tunjo always ends on the ground beside the hole (never back in it). Screenshots of both arrows.
- **Not verified:** how the arrow reads and bobs on a real screen and on the Ally; the climb back up by hand with the controller; whether new players now find the drop (needs a playtester).

---

## Painted ground, phase T1: the páramo (pilot)

**Why:** the author found that everything has painted or rendered art except the ground the game is played on: flat grey blocks with a thin green line and 7-px brown planks, out of step with the paintings. The author left the service to Claude: **Artlist, GPT Image 2.6**, the model all the painted backgrounds came from. The plan: the páramo first, then the other biomes after the author's verdict.

- **Art** (Artlist, GPT Image 2.6, image-to-image, 2K medium; 350 credits, balance 10,230 → 9,880). The reference was a crop of the páramo's own `near.png` (its frailejones, rocks and grass), so the style and palette match:
  - `fill`: the inside of the ground, peaty soil packed with lichen-covered stones and roots (opaque, tiled both ways);
  - `top`: the ground's edge, moss cushions, tussock grass and small frailejón rosettes on a soil lip with hanging roots (transparent strip);
  - `plank`: a weathered log beam lashed with fibre rope (transparent strip).
  Sources and prompts: `art_src/terrain/paramo/` and `SOURCE.txt`; credited in `assets/CREDITS.md`.
- **`tools/prep_terrain.py`** (new; pygame and the standard library, like `prep_background.py`, whose `mix()` it reuses):
  - `fill`: scaled to 480 screen px and made seamless on both axes (the cross-fade formula of `prep_background.py`, on columns and then rows);
  - `top` and `plank`: halo removed (`--alpha-clip`), cropped to their opaque rows, scaled to a height (90 and 30 screen px), made seamless horizontally. Each strip's walkable line (the first row where 60 % of the columns are opaque) is measured and written to `terrain.json`. The plank's real cut end is kept as an end cap.
- **`src/world/terrain.py`:** a biome with `assets/terrain/<biome>/terrain.json` gets painted ground; the others keep the code-drawn ground unchanged. The shapes are still the hand-written algorithms':
  - body from tile runs, with the fill texture multiplied in;
  - the depth shading (BFS) times soft value-noise patches (`fractal_2d`, one value per tile) to hide the texture's repeat;
  - **erosion:** exposed sides and bottoms are cut 0.5–2.5 world px inward along cubic Bézier chains, and open top corners are rounded with a Bézier quarter (scanline polygons written with transparent pixels). Tops are never cut, so what looks walkable is walkable;
  - the grass strip along each exposed top, aligned to the room so neighbouring runs continue, its line on the tile top, its end rounded the same way at an open corner;
  - the plank strip along each one-way run, with the end cap at both ends (the right one mirrored);
  - spikes and stalactites unchanged.
  The pieces are loaded once per biome into the AssetCache's "global" scope (`convert()` / `convert_alpha()`); the room's terrain Surface is built once at load, as before. A missing or damaged `terrain.json` prints a notice and falls back to the code-drawn ground.
- **Collision is unchanged:** no `niveles/` file was touched and no physics code changed.
- **Verified headless** (scratch folder, dummy drivers):
  - screenshots of the slopes (three spots), the Altar of Mist and the ridge, before and after;
  - load time per room is unchanged (slopes 229 ms against 239 before, altar 143 against 174, ridge 172 against 209; the first room of a run includes start-up);
  - draw cost per frame is unchanged (5.3–6.1 ms against 5.6–6.7 before);
  - the lagoon, caves, nest and temple still load with the code-drawn ground;
  - a damaged `terrain.json`, one without `fill`, one naming a missing image, and an absent one: each gives a notice (or nothing, for the absent one) and the code-drawn ground, never a crash;
  - `tools/build.sh` and the Windows workflow bundle all of `assets/`, so `assets/terrain/` needs no new `--add-data` line (the builds themselves weren't run).
- **Not verified:** how it looks on a real screen and on the Ally; whether the fill's repeat shows on long floors; walking and landing on the new planks by hand (the collision code is unchanged, but nobody has played it); the spikes are still the light code-drawn thorns and may look out of place against the painted ground (left as they are for readability, to be decided).

---

## Painted ground, phase T2: every biome, the spikes and the gold

**Why:** the author approved the páramo pilot and asked for the other biomes, and also for painted spikes and painted coins ("the coins in monetization").

- **Art** (Artlist, GPT Image 2.6, image-to-image, one batch of 15 images, 1,730 credits, approved by the author; balance 9,880 → 8,150). Each biome's reference was a crop of its own painted `near.png`:
  - **lagoon:** damp earth with river pebbles; lush grass and clover; an old fence board with nails and rope;
  - **cliff** (chasm, nest): fractured grey-brown rock strata; mountain grass and ferns; a rope-bridge walkway of slats;
  - **cave:** dark wet stone with mineral veins; a cushion of cave moss with hanging strands; mossy old boards;
  - **temple:** carved stone blocks with worn Muisca spirals; capstones with moss and small bromeliads (no planks in the temple);
  - **spikes** for the two biomes that have them: the páramo (pale broken-rock and quartz shards, the ridge's pits) and the cave (pale crystal shards);
  - **gold:** Muisca *tejuelos*, the hammered gold discs the Muisca traded with, so the "coins" belong to the world: a pile for the rooms' gold points and a single coin for the nuggets enemies drop and the HUD's gold icon. The reference was a frame of Tunjo's own sheet, so the gold matches the hero.
  Sources and prompts: `art_src/terrain/<biome>/SOURCE.txt`, `art_src/items/SOURCE.txt`; credited in `assets/CREDITS.md`; the credits in `ART_AUDIO_BIBLE.md`.
- **`tools/prep_terrain.py`:** two new kinds:
  - `spikes`: a strip like `top`, with its bottom row as the base;
  - `sprite`: an item, cropped to its opaque box, scaled down to 4× its final height, halo removed, then scaled to `--height`; written to `assets/items/`.
- **`src/world/terrain.py`:** the spike strip is tiled along each run of spike tiles, its base on the tile's bottom (flipped and hung from the tile's top under a ceiling); without spike art the drawn thorns stay. Collision is unchanged.
- **Gold:**
  - `sprites.painted_item()` loads `assets/items/<name>.png` once (into the items set in the "global" cache), or returns None and the code-drawn gold is used;
  - the dropped coin is now drawn centred on its body and resting on its bottom (the 7×7 code nugget was drawn from the body's corner, which only worked because it was the same size);
  - the HUD's gold icon is the painted coin, scaled once to 12 design units.
- **Verified headless:**
  - screenshots of the lagoon, the chasm, the nest, the caves (floor, crystal spikes, mossy boards, dropped coins resting on the floor), the temple, the ridge (spike pit, gold piles) and the slopes;
  - load times unchanged (lagoon 141 ms, nest 184, caves 264, temple 175; the chasm 437 ms, the tallest room);
  - draw cost unchanged (4.8–5.7 ms);
  - every changed file compiles and runs; every room loads.
- **Not verified:** how it all looks on a real screen and on the Ally; whether the pale spikes read clearly as danger in play; the rope-bridge plank in the cliff rooms reads more like a mossy slat mat than a bridge (left as is, to be judged by the author); the HUD coin's spiral at 24 px on the Ally's screen.

---

## Painted props and relics, and a new cliff plank

**Why:** after T2 the author chose two of the open items: the cliff's plank (it read like a mossy mat) and the props still drawn in code.

- **Art** (Artlist, GPT Image 2.6, image-to-image; 900 credits, balance 8,150 → 7,250):
  - **cliff plank:** two thick hewn planks bound with rope coils, replacing the rope-bridge slats;
  - **altar**, unlit, and **lit** as an edit of the unlit one (image-to-image from it), so the two match pixel for pixel apart from the flame;
  - **wall stonework** (a tileable dry-laid wall) for the two breakable walls; the gold cracks of each hit are still drawn over it;
  - **Fog Seal:** a mist-bound monolith with a spiral seal glyph;
  - **temple gate:** a carved two-leaf door with a gold sun disc;
  - **Golden Heart** and **Condor Feather**, with Tunjo's gold as the reference.
  Sources and prompts: `art_src/items/SOURCE.txt`, `art_src/terrain/cliff/SOURCE.txt`.
  **The batch was charged without the approval I'd announced:** Artlist asks for confirmation only above a certain total, and 790 was below it. It was within what the author asked for (items 1 and 4), but I said nothing would be spent first; the author was told.
- **Tool:** `prep_terrain.py --kind sprite --pair items/<other>` crops two images of the same size with the union of their boxes and scales them alike, so the altar doesn't jump when it lights.
- **Code** (`src/entities/sprites.py`, every painted image optional, the code-drawn one as the fallback):
  - `make_items`: the relics;
  - `make_altar`: the painted pair, used only if both exist;
  - `make_gate`: the painting scaled to the gate's Tiled rectangle;
  - `make_wall`: the painted stonework (the drawn block lines are skipped), or for a seal the Fog Seal painting, scaled to cover its rectangle and centre-cropped, never stretched;
  - `BreakableWall.is_seal` tells a seal from a cracked wall (`items.py`), and the wall cache key includes it (`room_entities.py`).
- **Verified headless:** screenshots of the lit altar (Altar of Mist), the Fog Seal (slopes), the gate (temple), the heart wall with two cracks and the Golden Heart behind it (caves), the nest before the fight (the cold altar, the condor perched) and after (the lit altar, the feather), and the new plank in the chasm.
- **Not verified:** how they look on a real screen and on the Ally; the seal-breaking moment and the gate's end-of-run with the painted art (same code paths, not played); the altar's flame is still: the painting doesn't animate.

---

## The Updraft Chasm redesigned: an updraft descent

**Why:** the author found the room on the way to the condor too flat: an empty shaft with eight floating planks, where you fell to the floor and walked out. The author chose an "updraft descent" (a level redesign plus rising wind) over a plain switchback layout.

- **The mechanic, rising wind** (`src/world/updraft.py`, new; `Player.wind`):
  - a Tiled `updraft` rectangle with `rise` (px/s up while Jump is held, default 200) and `drift` (the slowest fall, default 90);
  - inside one, holding Jump brings vy to −rise at 2,600 px/s²; letting go, gravity works up to `drift` and a faster fall is braked to it. **Inside the wind this replaces gravity** (a first version added the brake on top of gravity: the 2,700 px/s² fall beat the 2,600 brake and never slowed down; caught reading the code, before running);
  - gusts: both speeds breathe ±15 % with `value_noise_1d`, a seed per updraft;
  - drawn as a pale haze with wind wisps flowing up: each wisp an S cubic Bézier drawn as Bresenham segments that brighten toward the head, built once per room and tiled and scrolled, clipped to the updraft. The first version used straight streaks: in a still frame they read as rain, and the haze was too faint to show the updraft's edges;
  - `gust` particles from the shared pool, at a fixed rate per on-screen area (capped); a synthesized `gust` whoosh when Tunjo enters the wind;
  - the Controls screen has a line for it.
- **The layout** (`niveles/updraft_chasm.tmj`, same doors and size):
  1. arrival on a shelf whose only way on is its left end (hint: "Rising wind. Fall into it, and hold Jump to climb.");
  2. a glide right over a 20-tile spike field to a shelf with a waterfall (the old waterfall, shortened to fall from under the arrival shelf);
  3. a shaft with spike nubs on alternate sides to weave between while gliding;
  4. a tunnel with the Lagoon Toad;
  5. the lift: a pocket of strong wind beside an 11-tile wall that a jump plus a double jump can't clear (hint: "Hold Jump and ride the wind up"); gold on the wall's top;
  6. a glide down the far side of the wall, a corridor under it, a spike floor with a gold alcove, the door to the nest.
  Moths over the glide and the far side. The cliff biome had no spike art: the páramo's rock-shard strip was copied in (no generation).
- **Fixes found while testing:**
  - the up door's area was one tile deeper than a jump from the arrival shelf could reach (the head stopped at y 49, the door ended at 48): the door is now 72 px tall, so the room can be left upward without the double jump;
  - **an older bug:** a door taken mid-jump kept the jump's "cut", so releasing Jump after arriving through a floor hole cut the launch to 45 %: Tunjo rose 30 px instead of 156 and fell straight back into the room below. `arrive()` now clears it, as it clears the drop-through timer.
- **Verified headless** with a scripted bot that steers by position (scratch folder, dummy drivers):
  - the descent with the wind reaches the Condor Nest without touching a spike (also with the enemies present, invulnerable);
  - the same descent without the wind lands on the first spike field (100 steps on spikes): the wind is needed;
  - the lift can't be skipped: without the wind, a jump plus a double jump puts the feet at y 823, the wall's top is at 720;
  - the climb from the nest's door back to the slopes works without and with the double jump, and Tunjo lands on the ledge beside the slopes' hole;
  - load time 440–470 ms (the room was ~440 before), drawing 5.2–5.5 ms, the particle pool at 55–74 of 256 during the descent;
  - screenshots of the glide, the shaft, the lift and the far side.
- **Not verified:** how the glide and the lift feel with a controller; the gust whoosh by ear; how the wisps read in motion on a real screen; whether the descent is too easy or too hard for a first-time player (the bot isn't a player); the toad in the tunnel and the moths during a real descent (the bot ran invulnerable).

---

## Painted side faces, and a foreground layer near the lens

**Why:** the author found the platforms' vertical faces too sharp (only the tops had painted edges), and asked for a parallax layer closest to the screen where a tree, other natural objects or a small house pass now and then in front of Tunjo.

- **Art** (Artlist, GPT Image 2.6, image-to-image from each biome's reference, 15 images, 1,650 credits approved by the author before generating; balance 7,250 → 5,600):
  - 5 **side strips**, one per biome: a right side face with moss, roots, ferns or worn carved stone on its edge, the rock fading out toward the inside;
  - 10 **foreground objects**, two per biome, dark and in soft focus (the author's choice): a giant frailejón and a puya with a boulder (páramo), a small farm hut and a coffee and banana thicket (lagoon), a wax palm and a banana plant (cliff), a stalagmite and a mossy boulder (caves), a broken carved stela and reeds with bromeliads (temple).
  Sources and prompts: the `SOURCE.txt` of each `art_src/terrain/<biome>/` and `art_src/backgrounds/<biome>/`.
- **Side faces** (`terrain.py`, step 3b `draw_art_sides`): the strip is tiled down every exposed left and right face (mirrored for left faces), its edge column (`side_edge`, measured by the tool) on the face, aligned to the room so faces continue each other, clipped to the face's run; drawn before the grass tops, which cover its upper end. `prep_terrain.py --kind side`.
- **Foreground layer** (`painted.py`, `PropLayer`; a `"props"` entry in `layers.json`, `front`): the layer's scroll line (speed 1.6, faster than the world) is cut into slots 1,800 world px wide; each slot holds one object, which one and where in the slot drawn from a generator seeded with the slot and the room (the room's seed now reaches `load_painted`). Placement is stable, differs per room, and only visible slots are touched. `prep_terrain.py --kind fore` crops, scales, softens (down and back up by --blur), darkens (×0.75) and makes it 90 % opaque.
  - A first setting (55 % chance per 1,100-px slot) gave streaks: the lagoon showed no object at all, the temple always one. With one object per wider slot, an object is in view at about 42–54 % of camera positions in the slopes, ridge, lagoon and caves.
- **Verified headless:** screenshots of every biome with the side faces (the slopes' and ridge's pillars, the chasm's walls, the temple's wall); the foreground objects drawn in front of Tunjo (the temple's stela); a camera sweep measuring how often an object is in view, per room (numbers above); load time unchanged; drawing 5.3–6.3 ms (was 4.8–5.7 ms).
- **Not verified, and known:**
  - how the side faces and the passing objects look in motion on a real screen and on the Ally, and whether a passing object ever hides a hazard at a bad moment;
  - narrow rooms (fixed in the next entry): the temple room is barely wider than the screen, so an object was in view almost all the time; the Updraft Chasm is one screen wide, so its objects never came into view;
  - the ~0.5–1 ms more per frame on the Ally.

---

## Foreground objects: per-room settings, and a fade over Tunjo

**Why:** the author asked for a per-room setting for the two narrow rooms where the foreground objects were always (temple) or never (chasm) on screen.

- **Per-room settings:** the Tiled map properties `fore_spacing` and `fore_chance` override the biome's `layers.json` for one room (`RoomView` → `ParallaxBackground` → `load_painted`). Measured over every reachable camera position (both axes), then set:
  - **Sunken Temple Gate:** spacing 2,400 → an object is in view at 48 % of camera positions (95 % before);
  - **Updraft Chasm:** spacing 900 → 20 %. That is the most this room can show: the layer is anchored to the room's bottom, so its objects only come into view while the camera is near the chasm's floor (higher up they'd be floating in the air). Any spacing up to 900 gives 20 %.
- **A fade over Tunjo** (`PropLayer`, all rooms): with spacing 700 the chasm's camera barely panned, so a banana plant stood still in front of Tunjo and nearly hid him. Now an object whose opaque box overlaps Tunjo's screen rect (plus a margin) steps down to 30 % opacity, one level per frame (1.0, 0.8, 0.6, 0.45, 0.3), and back up when he's clear. The faded copies are made once at load (alpha multiplied into the pixels). `play_scene` passes Tunjo's screen rect through `draw_foreground`.
- **Verified headless:** the live layers read the overrides (temple 2,400, chasm 900; the slopes keep the biome's 1,800); behind an object, its level reached 30 % within two frames; screenshots of the chasm's floor (the banana plants framing the screen, Tunjo clear) and of the fade.
- **Noticed, then fixed at the author's request (next entry):** at the very bottom of the Updraft Chasm, a band of stretched pixels showed just above the floor.
- **Not verified:** the fade's feel in motion; the other rooms' objects with Tunjo walking behind them on a real screen.

---

## The painted layers' filler: soft instead of streaked

**Why:** at the bottom of the Updraft Chasm a band of vertical streaks showed just above the floor. Each painted back layer continues below its bottom edge with a filler (so the pale sky never shows between a slow layer and the ground); the filler was the image's last row stretched straight down, so every leaf in that row became a streak. The author asked to fix it.

- **`painted.make_filler`** (built once per layer at load):
  - colour: the layer's bottom 48 px averaged and blurred sideways (smooth-scaled down to 1/64 of the width and back up): the painting's colours without its detail;
  - it darkens gently with depth (×1.0 down to ×0.7);
  - its top 48 px overlap the painting with alpha rising 0 → 255, so the detail melts into it instead of stopping on a line (drawn from `bottom − FILLER_FADE`).
  The fog's colour wash still bakes into it, as before.
- **Verified headless:** the chasm's floor view, before and after (crops of the same spot: streaks, then a soft fade); a first try with a 1/24 blur still showed steps in tone, so the blur was widened; every room rendered and loaded, drawing 4.8–6.3 ms.
- **Not verified:** a faint step in tone remains where a layer's image repeats (its tiling seam, at the left of the chasm shot); it reads as a soft shadow, but it's for the author to judge on a real screen.

---

## Foreground objects: fewer rooms, only whole objects, no fade

**Why (the author, after seeing them):** in the first room, the last one and the frailejón rooms the play happens right where the objects pass, so they can't stay there; some objects were cut by their image's edges and showed as a flat cut, not a thing (the caves' boulder, the lagoon's thicket, "etc."); and the fade when Tunjo crosses one didn't feel good.

- **Rooms:** the `props` layer was removed from the lagoon, páramo and temple biomes (Lagoon Shore, Frailejón Slopes, Altar of Mist, Ridge of Frailejones, Sunken Temple Gate). It stays in the cliff rooms (Updraft Chasm, Condor Nest) and the Fog Caves. The temple's `fore_spacing` / `fore_chance` were removed with it; the chasm keeps its own.
- **Whole objects only:** each source image was checked for opaque pixels on its left, right and top edges. Cut: the caves' boulder (29 % and 31 % of its side edges opaque) and the lagoon's thicket (60 % and 35 %). Whole: the wax palm, the banana plant, the stalagmite (and the frailejón, now unused). The cliff keeps the palm and the banana, the caves the stalagmite.
- **No fade:** the objects stay solid when Tunjo passes behind them; the fade code (faded copies, per-slot levels, Tunjo's rect passed down through `draw_foreground`) was removed.
- **Files:** the 7 processed images no longer used were deleted from `assets/backgrounds/` (they would only have added to the build); their sources stay in `art_src/backgrounds/`, each `SOURCE.txt` says why.
- **Verified headless:** each biome's loaded stack (props in the cliff and the caves only, 2 and 1 images); every room loads (draw 5.0–6.3 ms); screenshots of the caves (a stalagmite passing, whole) and the chasm's floor (banana plants, whole, solid).
- **Not verified:** with no fade, whether an object ever stands in front of Tunjo at a bad moment in the chasm or the caves (on a real screen).

---

## Foreground objects back in the Lagoon Shore, placed by hand

**Why:** the author missed the foreground objects in the first room, as long as they stay out of the play's way.

- **`fore_at`** (a Tiled map property, `painted.PropLayer`): places named objects by hand instead of the random slots, e.g. `"fore_palm.png@300, fore_banana.png@1560"`. Each object is centred on the screen when the camera's centre is at that room x, and moves at the layer's speed: screen x of its centre = view_w / 2 + (x − camera centre x) × speed × K.
- **What goes there:** the lagoon's own hut and thicket are cut by their image's edges, so the room borrows the cliff's wax palm and banana plant (copies of the processed images; the lagoon painting is the same Quindío coffee country). The biome's props layer has chance 0, so only rooms that place objects by hand get any.
- **Where:** the camera stops scrolling at a room's ends, so an object placed there stops moving and can sit on Tunjo (a first try put the banana by the door: it covered him there). Objects must pass where the camera is still moving. Placed at x 300 (the palm: early on, only its thin trunk near Tunjo) and x 1560 (the banana: after the high platform, settling left of the door).
- **Verified headless:** a scripted walk through the whole room, measuring with the objects' pixel masks how much of Tunjo is covered: the longest stretch with more than 25 % of him hidden is 0.62 s (the banana passing, around x 1480–1640), plus a moment at x 280 (the palm's trunk); clear at the spawn, the jump lesson, the platforms and the door. Screenshots at the spawn, the jump hint, after the platform and at the door. Every room loads.
- **Not verified:** how the two passes feel in motion on a real screen; the banana briefly passes in front of the gold pile at x 1692.

---

## Foreground objects placed by hand in the slopes, the ridge and the temple

**Why:** the author saw nothing in the Frailejón Slopes, the Ridge of Frailejones and the Sunken Temple Gate, and wanted the temple's object at the room's beginning.

- **Images:** each candidate checked for opaque pixels on its sides and top. The giant frailejón is whole; the puya with its boulder is cut (12–16 % of its side edges opaque) and stays unused; the stela and the reeds have opaque edge pixels only in their bottom 6 % and 11 %, below the screen (the layer's lift puts its bottom 86 px under the view). The frailejón and the stela were processed again; the páramo and temple props layers have chance 0, so only the rooms with `fore_at` get objects (the Altar of Mist gets none).
- **Spots** (an object covers Tunjo only while he is within about ±50 world px of its spot, as the camera carries it past; so each spot is kept away from enemies, spike pits, holes, walls and gold, and away from the room's ends where the camera stops):
  - **Frailejón Slopes:** frailejones at x 1560 (between the gold at 1452 and the shaft; 1450 was tried first and covered Tunjo right as he took that gold) and x 2200 (the east side, settled clear of the door);
  - **Ridge of Frailejones:** x 650 (166 px from the first spike pit) and x 2330 (between the breakable wall and the second moth; 2000 was tried first: 80 px from the second pit);
  - **Sunken Temple Gate:** the stela at x 430, on screen from the moment Tunjo enters, sliding off to the left as he walks to the gate. The reeds were left out: at the start they would stand on his first steps.
- **Verified headless:** each spot's distance to the nearest enemy, door, wall, gate or spike pit; screenshots of both objects in the slopes and the ridge and of the temple at its entrance; every room loads.
- **Measured:** drawing in the páramo rooms rose to 7–8 ms per frame when a frailejón is on screen (it was ~6 ms): a 476×900 image blitted with per-pixel alpha. Within the 16.7 ms of 60 FPS on the Mac; the Ally is not measured.
- **Not verified:** the passes in motion on a real screen; the frame cost on the Ally.

---

## A save before the condor, a palm in the nest, one more in the lagoon, painted cracked walls

**Why (the author):** the nest's altar only lit after the fight, and the fight can be hard, so a save should come before it; a palm in the middle of the nest; one more object at the end of the Lagoon Shore; better cracked walls, with new art.

- **Save before the fight:** a second altar, `nest_entrance`, on the nest's floor at x 420, near both entrances (the chasm's west door, the caves' drop) and 816 px from the condor (it wakes within 280). No `appears_after`, so it's lit from the start; a lost fight now restarts there. The altar beside the perch still lights after the fight. Verified headless: Tunjo reaches it with the condor still dormant, resting sets `last_altar` to (`condor_nest`, `nest_entrance`) and shows "Game saved".
- **Nest palm:** `fore_at "fore_palm.png@720"`, the middle of the room: it passes on the way to the fight. During the fight the camera frames further right, so it's off-screen there; the author chose to keep it that way rather than inside the fight view.
- **Lagoon:** a second palm at x 1671, settling between the banana and the door. The walk-through check: the longest stretch with more than a quarter of Tunjo hidden is still 0.62 s.
- **Cracked walls** (Artlist, GPT Image 2.6, 330 credits, approved before generating; 5,600 → 5,270): three stages of one wall, the second and third as edits of the first so the stones line up (hairline cracks with a faint gold glow → cracks spreading, gold leaking → about to collapse, gold pouring through). `make_wall` uses them as a set, scaled to cover each wall's rect (`sprites.cover`, shared with the Fog Seal), in place of the drawn crack lines; the stonework and the drawn cracks stay as the fallback. `prep_terrain.py --pair` now takes several images. Verified headless: both walls (the caves' heart wall, the ridge's wall) at each of their three stages.
- **Not verified:** the fight restarting at the new altar after a real defeat (the respawn path is the same as every altar's); the walls' break moment with the new art on a real screen.

---

## The save moved to the chasm, and a clearer double-jump hint

**Why (the author):** the save before the condor belongs at the end of the room before the fight, not in the nest; after the condor, the caves have spikes to pass with the double jump before the hint showed; and "Leap, then Jump again in mid-air" wasn't clear for Spanish speakers: name the move, and draw it.

- **Save:** the `nest_entrance` altar was removed; `chasm_altar` stands at the bottom of the Updraft Chasm (x 850), just before the door into the nest. Verified headless: resting there sets `last_altar` to (`updraft_chasm`, `chasm_altar`); a defeat in the nest wakes Tunjo in the chasm at x 890, by that door; the nest keeps only its post-fight altar; the scripted descent through the chasm still reaches the nest with no spike touched.
- **Caves hint:** a new `hint_caves_spikes` (x 1200–1536, after `ability:double_jump`) between the hole from the nest and the spike fields (x 912–1200). Verified headless: coming up from the nest and jumping the hole, the hint is visible from x 1463, about 260 px before the spikes.
- **Text:** every double-jump hint (the slopes' shaft top and bottom, the caves' climb and spikes) now reads "Double jump: {jump}, then {jump} again in the air" ({jump} is the A button or Space).
- **Drawing** (`hints.make_double_jump_diagram`, a `diagram: double_jump` hint property): above the line, two cubic Bézier arcs sampled into segments, every other one drawn with Bresenham (dashed); a midpoint-circle dot where the jump starts (1), a midpoint-circle ring with four short rays where Jump is pressed again in the air (2), a landing mark. Built once per room at UI resolution; it fades with its hint.
- **Noticed, not changed:** coming up from the nest, Tunjo lands on the one-tile ledge right of the caves' hole (between the hole and the heart wall) and has to jump the hole to go left; walking left drops him back into the nest. A player can jump it (the scripted check did), but it may surprise; moving the landing to the left ledge is possible if the author wants.
- **Not verified:** how readable the drawing is on the Ally's screen; the restart after a real defeat by hand.

---

## A full screen for the Condor Feather

**Why (the author):** replace the small card shown when the double jump is gained with a full screen like the map's, with the same dashed-line drawing and the same explanation, and an accept button (Space), so the player understands how to use it.

- **`src/ui/ability_screen.py`** (`AbilityScene`, new): an overlay built like the map screen (the paused game dimmed, the soft backdrop, the gold title "Condor Feather", the splash's ornament), then "New ability: Double jump", the painted feather on a gold glow, the double-jump drawing at 2.2× in a warmer colour, "Press {jump}, then press {jump} again in the air" (A or Space drawn as on the hints), "Reach higher ledges and cross wider gaps", and the button hint "A / Space: continue". Confirm (A, Space or Enter) returns to the game, but only after 0.5 s, so a press already under way can't skip it.
- **The drawing** (`hints.make_double_jump_diagram(scale, color)`): now scalable for both uses; the lines thicken with the scale (each Bresenham pixel a k×k square), and no dash is drawn inside the "2" ring (it read like a clock hand).
- **The trigger:** picking up the feather reports an `ability` event (`room_entities`); the play scene opens the screen instead of the card. The Golden Heart keeps its card.
- **Verified headless:** walking onto the feather after the condor opens `AbilityScene` and grants the double jump; a confirm at 0.1 s is ignored, one after 0.5 s returns to the play scene; screenshots with the keyboard (Space) and with a controller (the green A).
- **Not verified:** the screen with a real controller and on the Ally; the music during it (overlays keep the room's track).

## The intro video on the website and in the README

**Why (the author):** show the intro video on the website and link it from the README without keeping two copies of the file.

- **The video:** the 3.08 GB screen recording (2940×1912, 60 fps) re-encoded with ffmpeg to `intro_video.mp4` at the repository root: 41 MB, 1280×832, 30 fps, H.264 CRF 28 + AAC 128 kb/s, `+faststart` so it starts before it has downloaded. It stays at the root because the author pointed the teacher there.
- **The website** (`web/index.html`): an "Intro Video" section after the About panel, with a "Video" button in the hero's menu and Spanish strings in `app.js`. Vercel publishes only `web/`, so the `<video>` plays the single root copy from `raw.githubusercontent.com` (which answers range requests, so seeking works); `preload="metadata"` keeps the 41 MB from loading before play.
- **The README:** the Steam hero banner links to the site's `#video`, plus a link to the file in the repository (a README can't play a repository video inline).
- **Not verified:** playback on the deployed site (the video's raw URL only works once it's pushed); the new section's look (only the hero's new button was screenshotted locally).

---

## Not verified yet (needs a person, a real screen or the Ally)
- The menus driven with the Ally's controller. They use the same actions confirmed on the Ally, but haven't been tried there.
- The Fullscreen toggle in Options, on the Ally.
- The Mac window fitting to a small desktop (`fit_window_to_desktop`), and how the linear fit looks on the author's screen.
- The update screen's visibility in Steam Game Mode. The log shows its window opening; the author hasn't yet confirmed seeing it.
- Frame cost on the Ally X with the final art (the F3 frame time; the Mac measures 4.3–5.0 ms; 120 FPS was reported after the first high-resolution step), and its memory (about 1 GB on the Mac).
- The Linux packaged build: `tools/build.sh` inside the distrobox on the Ally, its start-up, and running it from Steam (only the macOS build was made and run). And the Windows build of this version (GitHub Actions).
- The Steam Input checklist (`docs/BUILD.md`), item by item on the Ally.
- The Steam install on the Ally: that the real `shortcuts.vdf` matches the format and paths tested, and how long the black first launch lasts in Game Mode.
- **Phase 5, by ear and eye:** how the synthesized sounds and their mix sound (nobody has listened to them); whether hit-stop, shake, squash and dust feel right on a real screen; the new Tunjo placeholder's look in motion.
- Audio on the Ally under Steam (the mixer opening, latency, the start-up cost of the synth on its CPU).
- Music with real tracks: decoding time when changing area, and memory with long tracks (only short test tones were used).
- The sprite pipeline on Blender 4.x (every sheet was rendered with Blender 5.3).

## Next
- **The art and audio upgrade** (`docs/art-audio-upgrade-prompt.md`):
  - done: A (audit), B (camera), C (music), the guidance UI, D (sound effects), E's code part, the lagoon's painted far layer, the high-resolution renderer (step 1);
  - painted parallax done for every biome (steps 2–5);
  - done too: F (every creature's sprite: the beetle, the moth, the toad and the condor) and G (integration: performance, builds, docs). The cleanup of the replaced background code is done.
  - open: the Lagoon Toad's moves (to revisit; the hop is a gameplay decision), the condor's phase-2 look (a texture with gold cracks), the condor's sheet in the room cache (proposed), the `v0.17.0` tag (proposed).
  - Still open: the font choice (a pixel font for the UI was discussed).
- **The author's part of the delivery:** the GDD's Word/PDF export, the video, the delivery date, the optional self-assessment.

---

*Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic) from the work done with the author.*
