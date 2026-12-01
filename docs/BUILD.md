# Building and running: ROG Ally X, Steam and macOS

There are two ways to run the game. Pick by who will play it.

| | From source, with `tunjo.sh` | Packaged build (`tools/build.sh`) |
| --- | --- | --- |
| Needs | git and Python 3.12+ on the machine | Nothing: Python and pygame-ce are inside |
| Updates | Every launch pulls from GitHub | Build again to update |
| Best for | The author's Ally (see [STEAM_INSTALL.md](STEAM_INSTALL.md)) | Handing the game to someone, or a fixed version for grading |

Both read the same data and write saves to the same user folder (`~/.local/share/tunjo` on Linux, `~/Library/Application Support/Tunjo` on macOS), so you can switch between them.

## 1. The packaged build on the ROG Ally X (Bazzite)

A PyInstaller build has to be made on the same kind of system it runs on. Bazzite's base system is read-only, so the build runs inside a **distrobox**: a Fedora container that shares your home folder. Distrobox comes with Bazzite. The container uses the **same Fedora version as the Ally** (`rpm -E %fedora` prints it). A build made on a newer Fedora could fail to start on the Ally.

In Desktop Mode, open a terminal (Konsole). The commands assume the game is cloned in `~/Games/Tunjo`; change the path if yours is elsewhere.

```bash
# Once: create the build container and its tools (Python, binutils for PyInstaller)
distrobox create --name tunjo-build --image registry.fedoraproject.org/fedora-toolbox:$(rpm -E %fedora)
distrobox enter tunjo-build -- sudo dnf install -y python3 python3-pip binutils git

# Every build (a minute or two; the first one also downloads pygame-ce and PyInstaller)
distrobox enter tunjo-build -- ~/Games/Tunjo/tools/build.sh

# Try it
~/Games/Tunjo/dist/Tunjo/Tunjo --windowed
```

The result is the folder `~/Games/Tunjo/dist/Tunjo/`, with the `Tunjo` program and an `_internal` folder. Copy the whole folder to share it. git ignores `build/` and `dist/`, so `tunjo.sh`'s updates never touch them.

If the build stops installing pygame-ce (on a Fedora whose Python is too new for its wheels), install an older Python in the container and point the script at it:
```bash
distrobox enter tunjo-build -- sudo dnf install -y python3.13
distrobox enter tunjo-build -- env PYTHON=python3.13 ~/Games/Tunjo/tools/build.sh
```

To remove the container later: `distrobox rm tunjo-build`.

## 2. Adding the packaged build to Steam

1. Desktop Mode → Steam → **Games → Add a Non-Steam Game to My Library… → Browse…**. Set the filter to **All Files** and pick `~/Games/Tunjo/dist/Tunjo/Tunjo`.
2. Right-click it → **Properties**: rename it to **Tunjo: Echoes of the Páramo** (or "Tunjo (build)", to tell it apart from the `tunjo.sh` shortcut). Add `--debug` to **Launch Options** if you want the F3 overlay at start (the Ally has no F3 key).
3. Library art, optional. `steam_art.py` normally runs from `tunjo.sh`; for this shortcut, run it once yourself, pointing it at the program, then restart Steam:
   ```bash
   TUNJO_LAUNCHER=~/Games/Tunjo/dist/Tunjo/Tunjo python3 ~/Games/Tunjo/steam_art.py
   ```
4. Follow the Steam Input checklist below. It applies to **each** shortcut separately: Steam keeps the controller layout per shortcut.

## 3. Steam Input checklist (ROG Ally X)

On Bazzite, InputPlumber hands the Ally's controls to Steam. Steam then gives the game a virtual Xbox-style gamepad, but **only if the shortcut uses a gamepad layout**. With a keyboard layout the game sees no controller: the buttons arrive as keys, and the title shows SPACE instead of the A button. This happened on the first install.

- [ ] **Controller layout = Gamepad.** In the game's page, press the controller icon (or Steam button → Controller Settings) → **Browse Configs → Templates → Gamepad** → Apply. Not "Keyboard (WASD) and Mouse".
- [ ] **Steam Input is on** for the game (Properties → Controller → "Use default settings" or "Enable Steam Input").
- [ ] **The game sees the pad.** Launch with `--debug` (or press F3 on a keyboard). The overlay should show `last=controller` and a pad name. The launch log (`~/.local/state/tunjo/launch.log`, `tunjo.sh` only) has a `[game] pads: …` line; `pads: none` means the layout is wrong.
- [ ] **Buttons:** A jump/select, B back, X attack, Y heal, Menu (Start) pause, View map, D-pad and left stick move. Every menu works with these alone, including the name entry.
- [ ] **Title prompt** shows the A button, not SPACE (the same check as the pad line).
- [ ] **Performance:** in the overlay's first line, the frame time should stay well under 16.7 ms (60 FPS). The game uses vsync at the display's refresh (the Ally X runs at 120 Hz); physics runs at a fixed 120 Hz, so a 60 FPS limit in the Quick Access menu only saves battery and changes nothing in play.
- [ ] **Fullscreen:** the game starts fullscreen, 1920×1080 at 1:1 on the Ally. The Options → Fullscreen toggle switches to a window and back.
- [ ] **Leaving the game:** Main menu → Quit (with a confirmation), or Steam button → Exit game. Start/Menu pauses, it doesn't quit.

## 4. The Windows build (GitHub Actions)

A Windows build must be made on Windows, so GitHub makes it: `.github/workflows/windows-build.yml` runs on GitHub's Windows machines.

- **Release it:** push a version tag. The zip appears on the release page, a public link for anyone:
  ```bash
  git tag v0.6.0
  git push origin v0.6.0
  # -> https://github.com/yayobyte/tunjo-echoes-of-the-paramo/releases/latest
  ```
- **Try a build without releasing:** GitHub → **Actions → Windows build → Run workflow**. The zip is kept on that run's page (you must be signed in to download it).

What it does:
1. Python 3.13, pygame-ce and PyInstaller 6.22.3.
2. `Tunjo.exe` with `--onedir --windowed` (no console window), the same data folders as `tools/build.sh`, and the Steam art's icon.
3. **A start test:** runs `Tunjo.exe`, then `Tunjo.exe --room condor_nest --debug`, with SDL's dummy drivers. Each must still be running after 15 s, or the build fails. This is the only place the game is checked on Windows before a person tries it.
4. Zips the folder with a `README.txt` (how to start it, the SmartScreen warning, the controls).

The player's steps are in [WINDOWS_INSTALL.md](WINDOWS_INSTALL.md) (option A).

## 5. Running on macOS

### From source (development)

```bash
# Python 3.12+ from python.org or Homebrew (brew install python)
git clone https://github.com/yayobyte/tunjo-echoes-of-the-paramo.git
cd tunjo-echoes-of-the-paramo
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python main.py --windowed     # or without --windowed for fullscreen
```

- **Controllers:** an Xbox or PlayStation pad over Bluetooth or USB works (SDL's game controller support); the keyboard always works too.
- **Retina screens:** in a window, macOS shrinks the 1920×1080 frame to fit, with smooth (linear) filtering. Fullscreen fills the screen.

### The packaged app

```bash
tools/build.sh          # makes dist/Tunjo.app (about 40 MB)
open dist/Tunjo.app
```

The app isn't signed by an Apple developer account. The first time, macOS blocks it: **right-click the app → Open → Open**, or allow it in System Settings → Privacy & Security. Later launches open normally. Like the Linux build, it only runs on the type of Mac it was built on (Apple Silicon or Intel).

## 6. Performance notes

### Phase G pass (after the art and audio upgrade)

The world is now drawn at full 1080p, over five painted layers per biome, with 3D-rendered sheets for every character. Measured headless on the development Mac (Apple Silicon):
- **Frame cost:** the world draws in 4.3–5.0 ms in every room (of 16.7 ms at 60 FPS, or 8.3 ms at the Ally's 120 Hz); the painted backgrounds are about 4 ms of it.
- **Room loads:** 0.13–0.44 s (the first, 1.15 s, also builds the shared art).
- **Memory:**
  - each room's art is 113–212 MB (terrain, painted layers and their fillers, the sky, vines, fog), unloaded on every room change;
  - the creature sheets in the global cache total 48 MB (Tunjo and the condor about 22 MB each, with their mirrored frames);
  - over two laps of all eight rooms, the process held at 840–1,010 MB and didn't grow on the second lap (the allocator keeps freed memory for reuse).
- **On the Ally X**, the author reported 120 FPS steady, with Steam's overlay showing about 8 % CPU and 5 % GPU, after the first high-resolution step. The later backgrounds and sprites look right there by the author's account; the F3 frame time with the final art is still to be read.
- **The packaged build** (`tools/build.sh`) is 99 MB, most of it `assets/backgrounds/` (47 MB).

### Phase 6 pass

Measured headless on the development Mac (Apple Silicon), every room:
- **Frame cost:** 2.9–3.3 ms of the 16.7 ms budget.
- **Where the time goes:** almost all of it is inside pygame. About 90–110 blits per frame (parallax layers, terrain, fog, entities) take about 2.6 ms; the 2× scale of the world layer about 0.65 ms; the rest is the display flip. The game's own Python (physics, AI, particles) is under 0.3 ms per frame.
- **No per-frame work at the wrong time:** the rasterizers run only when a room loads, never while drawing frames.
- **No memory growth:** over 1,200 frames, tracemalloc showed a few hundred bytes, all one-time fills of the squash-and-stretch cache.

The Ally X's numbers are not measured yet. Its CPU is slower per core than the Mac's, and the work is the same blits, so the F3 frame time on the Ally is the number to check (see the checklist).

---

*Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).*
