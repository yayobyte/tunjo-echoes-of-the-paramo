# Installing Tunjo in Steam (ROG Ally X, Steam Deck, any Linux)

The game is added to Steam as a **non-Steam game** that points at one file, `tunjo.sh`. That file is the whole installer. On the first launch it downloads the game, sets up Python and puts the game's art in the Steam library. After that, every launch updates the game from GitHub before starting it.

You need `git`, `python3` (3.12 or newer) and a network connection for the first launch. Bazzite and SteamOS include both.

## 1. Download the launcher (Desktop Mode)

Open a terminal (Konsole) and run:

```bash
mkdir -p ~/Games
curl -fsSL https://raw.githubusercontent.com/yayobyte/tunjo-echoes-of-the-paramo/main/tunjo.sh -o ~/Games/tunjo.sh
chmod +x ~/Games/tunjo.sh
```

The game will be installed next to it, in `~/Games/tunjo-echoes-of-the-paramo/`. To install it somewhere else, put `tunjo.sh` in that folder instead.

## 2. Add it to Steam

1. In Steam: **Games → Add a Non-Steam Game to My Library… → Browse…**
2. Change the file type filter to **All Files**, pick `~/Games/tunjo.sh`, then **Add Selected Programs**.
3. Right-click the new `tunjo.sh` entry → **Properties**:
   - rename it to **Tunjo: Echoes of the Páramo**;
   - click the icon square and choose `~/Games/tunjo-echoes-of-the-paramo/art_src/steamgriddb/icon_256x256.png` (this file exists after the first launch).

## 3. First launch

Press **Play** (Desktop Mode or Game Mode). The first launch:

1. clones the repository into `~/Games/tunjo-echoes-of-the-paramo/`;
2. creates the Python environment (`.venv`) and installs `pygame-ce`, which takes a minute or two;
3. copies the library art into Steam (see below);
4. starts the game.

During steps 1 and 2 the screen stays **black**: the "Updating…" screen needs pygame, which isn't installed yet. On later launches the "Updating…" screen appears while it checks GitHub.

To watch the first install, run `~/Games/tunjo.sh` once from the terminal instead.

## 4. Library art

After the first launch, **restart Steam** (or switch between Game Mode and Desktop Mode). The library then shows the game's capsule, wide capsule, hero banner and logo.

| Steam art | File in `art_src/steamgriddb/` |
| --- | --- |
| Library capsule | `grid_600x900.png` |
| Wide capsule | `grid_horizontal_920x430.png` |
| Hero banner | `hero_1920x620.png` |
| Logo | `logo.png` |

How it works: `steam_art.py` finds the shortcut that points at `tunjo.sh` in Steam's `userdata/<user>/config/shortcuts.vdf` and copies the files into `userdata/<user>/config/grid/`, named after the shortcut's id.
- It only **reads** `shortcuts.vdf`, never writes it, because Steam rewrites that file while it runs. That's why the name and icon are set by hand in step 2.
- Art you pick yourself in Steam is never replaced. Updated art in the repository replaces only the copies the script wrote itself.
- Set `TUNJO_NO_STEAM_ART=1` to turn it off.

## Updates

Every launch runs `git pull --ff-only`, then installs Python packages again only if `requirements.txt` changed. With no network, the version already installed starts. Set `TUNJO_NO_UPDATE=1` to skip updating.

Steam keeps pointing at `~/Games/tunjo.sh`. That small file only hands over to the repository's own `tunjo.sh`, which is the one that updates.

## Options (environment variables)

Set these in the shortcut's **Launch Options**, e.g. `TUNJO_NO_UPDATE=1 %command%`.

| Variable | Effect |
| --- | --- |
| `TUNJO_INSTALL_DIR` | Where the first launch clones the game (default: `tunjo-echoes-of-the-paramo/` next to `tunjo.sh`) |
| `TUNJO_REPO_URL` | Repository to clone (default: the GitHub repository; useful for a fork) |
| `TUNJO_NO_UPDATE=1` | Skip the GitHub update and the dependency check |
| `TUNJO_NO_STEAM_ART=1` | Don't copy library art |

Game arguments go after `%command%`, e.g. `%command% --windowed`.

## Troubleshooting

Everything the launcher and the game print goes to `~/.local/state/tunjo/launch.log`.

| Symptom | Look for in the log |
| --- | --- |
| Black screen, then back to Steam on the first launch | `Could not clone …`: no network, launch again when online. `git is not installed`. `python3 -m venv failed` |
| No art after restarting Steam | `No Steam shortcut points at this launcher yet`: the shortcut targets another file. Re-add `~/Games/tunjo.sh`. |
| Old art still shown | `Kept … art file(s) chosen in Steam`: art was picked by hand. Remove it in Steam (right-click the art → Manage) to get the game's art back. |

To start over, delete `~/Games/tunjo-echoes-of-the-paramo/`. The next launch clones it again. Saves and settings are elsewhere (`~/.local/share/tunjo/`) and are kept.

---

*Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).*
