# Installing Tunjo on Windows

There are two ways. **To just play it, use the download**: nothing to install.

## Option A: download and play (recommended)

1. Open **https://github.com/yayobyte/tunjo-echoes-of-the-paramo/releases/latest** and download `Tunjo-windows-….zip`.
2. Right-click the zip → **Extract All…**.
3. Open the `Tunjo` folder and double-click **Tunjo.exe**. If Windows says *"Windows protected your PC"*, click **More info → Run anyway**: the game isn't signed by a publisher.

A `README.txt` in the folder lists the controls. Saves go to `%APPDATA%\Tunjo`. This copy doesn't update itself; download the newest release for a new version.

## Option B: install from source with one command (auto-updates)

This one installs Git and Python if needed, keeps a clone of the repository, and updates the game from GitHub on every launch. You don't need Git Bash.

### Install

1. Open **PowerShell**: press the Windows key, type `PowerShell`, and press Enter. A normal window is enough; you don't need *Run as administrator*.
2. Paste this line and press Enter:

   ```powershell
   [Net.ServicePointManager]::SecurityProtocol = 'Tls12'; irm https://raw.githubusercontent.com/yayobyte/tunjo-echoes-of-the-paramo/main/install.ps1 | iex
   ```

3. Wait. The first install takes a few minutes. The installer:
   - installs **Git** and **Python 3.13** with `winget`, only if they're missing. Git's installer may ask for permission (a Windows prompt): accept it;
   - downloads the game into `%LOCALAPPDATA%\Programs\Tunjo`;
   - creates its Python environment and installs `pygame-ce`;
   - adds **Tunjo - Echoes of the Páramo** shortcuts to the Start menu and the desktop.
4. Answer **Y** to play now, or start it later from a shortcut.

### Playing and updating

- Start the game from the **desktop or Start menu shortcut**.
- Every launch shows "Updating…" while it checks GitHub. New versions download by themselves, and new Python packages install when needed. With no internet, the installed version starts.
- Controllers work (Xbox layout). Every screen can be used with the controller alone.

#### In Steam (optional)

Steam → **Games → Add a Non-Steam Game to My Library…** → pick **Tunjo - Echoes of the Páramo** from the list (it reads the Start menu), then **Add Selected Programs**. Unlike on Linux, the library art isn't added by itself yet; set it by hand from `art_src\steamgriddb\` (right-click the game → Manage → Set custom artwork).

### Where things are

| What | Where |
| --- | --- |
| The game | `%LOCALAPPDATA%\Programs\Tunjo` (a clone of the GitHub repository) |
| Saves, settings, high scores | `%APPDATA%\Tunjo` |
| Launch log and the shortcut icon | `%LOCALAPPDATA%\Tunjo` (`launch.log`) |

To install somewhere else, set the folder before running the command: `$env:TUNJO_INSTALL_DIR = 'D:\Games\Tunjo'`.

### Problems

| Problem | What to do |
| --- | --- |
| `winget isn't available` | Install Git from git-scm.com and Python 3.12+ from python.org (tick **Add python.exe to PATH**), then run the command again. |
| `Git/Python was installed but is not found yet` | Close PowerShell, open a new window, and run the command again. |
| `... exists and is not empty` | A non-game folder is in the way: remove it or choose another `TUNJO_INSTALL_DIR`. |
| The red text mentions `irm` or a TLS/SSL error | Check the internet connection; the command already asks for TLS 1.2. |
| A message box says the game closed with an error | Open `%LOCALAPPDATA%\Tunjo\launch.log`; the end of it says why. |
| Anything else in the installer | Run the same command again: it continues from what is already done, and repairs a broken install. |

### Uninstall

Delete the folder `%LOCALAPPDATA%\Programs\Tunjo` and the two shortcuts. Delete `%APPDATA%\Tunjo` too to remove saves and scores, and `%LOCALAPPDATA%\Tunjo` for the log. Git and Python stay installed; remove them from **Settings → Apps** if you don't need them.

## How it works (for developers)

- **The download** is built by `.github/workflows/windows-build.yml` on GitHub's Windows machines. A version tag (`git tag v0.6.0 && git push origin v0.6.0`) builds `Tunjo.exe` with PyInstaller, starts it twice headless to check that it runs, zips it with a README, and attaches the zip to the release. See [BUILD.md](BUILD.md).

- `install.ps1` runs from the downloaded text (`irm | iex`), so it never calls `exit` (that would close the PowerShell window). It sticks to Windows PowerShell 5.1 and plain ASCII. Run again, it updates and repairs.
- `tunjo.ps1` is the launcher the shortcuts run: the Windows twin of `tunjo.sh`. It runs `git pull --ff-only` (30 s at most), installs packages when `requirements.txt` changes (the same stamp file), shows `update_screen.py`, then runs `main.py`.
  - The shortcut hides PowerShell's console, so the game's output goes to the launch log, and a crash shows a message box.
  - `$env:TUNJO_NO_UPDATE = '1'` skips the update.
- The shortcut icon is the Steam art's 256 px PNG, wrapped in an `.ico` (an ICO file can hold a PNG directly).

---

*Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).*
