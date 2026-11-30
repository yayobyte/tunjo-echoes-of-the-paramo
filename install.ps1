# Windows installer for Tunjo: Echoes of the Paramo.
#
# Run it from PowerShell (no admin window needed) with this one line:
#
#   [Net.ServicePointManager]::SecurityProtocol = 'Tls12'; irm https://raw.githubusercontent.com/yayobyte/tunjo-echoes-of-the-paramo/main/install.ps1 | iex
#
# What it does:
#   1. Installs Git and Python 3.13 with winget, only if they're missing
#      (Git's installer may show a Windows permission prompt).
#   2. Clones the game into %LOCALAPPDATA%\Programs\Tunjo (or $env:TUNJO_INSTALL_DIR).
#      Run it again on an existing install to repair it: it updates the
#      game, rebuilds what's missing and recreates the shortcuts.
#   3. Creates the Python environment (.venv) and installs requirements.txt.
#   4. Adds Start menu and desktop shortcuts. They run tunjo.ps1, which
#      updates the game from GitHub on every launch (see that file).
#
# Saves and settings live in %APPDATA%\Tunjo; the launch log in
# %LOCALAPPDATA%\Tunjo\launch.log. See docs/WINDOWS_INSTALL.md.
#
# This file is ASCII only, on purpose: it runs from a downloaded string
# (irm | iex) in Windows PowerShell 5.1, so it avoids anything newer, and
# it never calls `exit` (that would close the user's PowerShell window).
#
# Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).

& {
    $ErrorActionPreference = 'Stop'
    $RepoUrl = 'https://github.com/yayobyte/tunjo-echoes-of-the-paramo.git'
    $GameName = 'Tunjo - Echoes of the P' + [char]0x00E1 + 'ramo'
    $InstallDir = $env:TUNJO_INSTALL_DIR
    if (-not $InstallDir) { $InstallDir = Join-Path $env:LOCALAPPDATA 'Programs\Tunjo' }
    $StateDir = Join-Path $env:LOCALAPPDATA 'Tunjo'

    function Say($message) { Write-Host "[tunjo] $message" -ForegroundColor Cyan }
    function Fail($message) { throw $message }

    function Update-PathFromRegistry {
        # winget installs add to PATH in the registry; this session must reload it.
        $machine = [Environment]::GetEnvironmentVariable('Path', 'Machine')
        $user = [Environment]::GetEnvironmentVariable('Path', 'User')
        $env:Path = "$machine;$user"
    }

    function Install-WithWinget($id, $what, $scopeArgs) {
        if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
            Fail "$what is missing and winget isn't available to install it. Install $what by hand, then run this again."
        }
        Say "Installing $what with winget..."
        $wingetArgs = @('install', '--id', $id, '-e', '--source', 'winget',
                        '--accept-package-agreements', '--accept-source-agreements') + $scopeArgs
        & winget @wingetArgs
        if ($LASTEXITCODE -ne 0) { Fail "winget couldn't install $what (code $LASTEXITCODE)." }
        Update-PathFromRegistry
    }

    function Find-Git {
        $cmd = Get-Command git -ErrorAction SilentlyContinue
        if ($cmd) { return $cmd.Source }
        foreach ($path in @("$env:ProgramFiles\Git\cmd\git.exe", "$env:LOCALAPPDATA\Programs\Git\cmd\git.exe")) {
            if (Test-Path $path) { return $path }
        }
        return $null
    }

    function Find-Python {
        # A real Python 3.12+, as the full path of python.exe. The "python"
        # in WindowsApps is the Microsoft Store shortcut, not Python: skipped.
        $candidates = @()
        if (Get-Command py -ErrorAction SilentlyContinue) { $candidates += , @('py', '-3') }
        foreach ($name in @('python', 'python3')) {
            $cmd = Get-Command $name -ErrorAction SilentlyContinue
            if ($cmd -and $cmd.Source -notlike '*WindowsApps*') { $candidates += , @($cmd.Source) }
        }
        foreach ($exe in Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe" -ErrorAction SilentlyContinue) {
            $candidates += , @($exe.FullName)
        }
        foreach ($candidate in $candidates) {
            $program = $candidate[0]
            $rest = @($candidate | Select-Object -Skip 1)
            try {
                $found = & $program @rest -c "import sys; print('%d.%d|%s' % (sys.version_info[0], sys.version_info[1], sys.executable))" 2>$null
            } catch { continue }
            if ($LASTEXITCODE -ne 0 -or -not $found) { continue }
            $version, $path = "$found".Trim().Split('|', 2)
            if ([version]$version -ge [version]'3.12') { return $path }
        }
        return $null
    }

    function New-IconFromPng($png, $ico) {
        # An .ico file may hold a PNG image directly: a 6-byte header, one
        # 16-byte directory entry (0 = 256 px), then the PNG bytes.
        $bytes = [IO.File]::ReadAllBytes($png)
        $stream = New-Object IO.MemoryStream
        $writer = New-Object IO.BinaryWriter($stream)
        $writer.Write([uint16]0); $writer.Write([uint16]1); $writer.Write([uint16]1)
        $writer.Write([byte]0); $writer.Write([byte]0); $writer.Write([byte]0); $writer.Write([byte]0)
        $writer.Write([uint16]1); $writer.Write([uint16]32)
        $writer.Write([uint32]$bytes.Length); $writer.Write([uint32]22)
        $writer.Write($bytes)
        $writer.Flush()
        [IO.File]::WriteAllBytes($ico, $stream.ToArray())
    }

    function New-Shortcut($path, $launcher, $icon, $workDir) {
        $shell = New-Object -ComObject WScript.Shell
        $link = $shell.CreateShortcut($path)
        $link.TargetPath = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
        $link.Arguments = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$launcher`""
        $link.WorkingDirectory = $workDir
        $link.IconLocation = $icon
        $link.Description = $GameName
        $link.Save()
    }

    try {
        Say "Installing $GameName into $InstallDir"

        # 1. Git and Python
        $git = Find-Git
        if (-not $git) {
            Install-WithWinget 'Git.Git' 'Git' @()
            $git = Find-Git
            if (-not $git) { Fail 'Git was installed but is not found yet. Open a new PowerShell window and run the installer again.' }
        }
        Say "Git: $git"
        $python = Find-Python
        if (-not $python) {
            Install-WithWinget 'Python.Python.3.13' 'Python 3.13' @('--scope', 'user')
            $python = Find-Python
            if (-not $python) { Fail 'Python was installed but is not found yet. Open a new PowerShell window and run the installer again.' }
        }
        Say "Python: $python"

        # 2. The game itself
        if (Test-Path (Join-Path $InstallDir '.git')) {
            Say 'Already installed: updating it...'
            & $git -C $InstallDir pull --ff-only
            if ($LASTEXITCODE -ne 0) { Say 'Could not update (offline, or local changes); keeping the installed version.' }
        } else {
            if ((Test-Path $InstallDir) -and (Get-ChildItem $InstallDir -Force | Select-Object -First 1)) {
                Fail "$InstallDir exists and is not empty. Remove it, or set `$env:TUNJO_INSTALL_DIR to another folder."
            }
            Say 'Downloading the game from GitHub...'
            & $git clone $RepoUrl $InstallDir
            if ($LASTEXITCODE -ne 0) { Fail "git clone failed (code $LASTEXITCODE). Check the network." }
        }

        # 3. Python environment and packages
        $venvPython = Join-Path $InstallDir '.venv\Scripts\python.exe'
        if (-not (Test-Path $venvPython)) {
            Say 'Creating the Python environment (.venv)...'
            & $python -m venv (Join-Path $InstallDir '.venv')
            if ($LASTEXITCODE -ne 0) { Fail 'python -m venv failed.' }
        }
        Say 'Installing the Python packages (pygame-ce)...'
        $requirements = Join-Path $InstallDir 'requirements.txt'
        & $venvPython -m pip install --disable-pip-version-check -r $requirements
        if ($LASTEXITCODE -ne 0) { Fail 'pip install failed. Check the network and run the installer again.' }
        # The same stamp tunjo.ps1 and tunjo.sh use: packages match this requirements.txt.
        $hash = (Get-FileHash $requirements -Algorithm SHA256).Hash.ToLower()
        [IO.File]::WriteAllText((Join-Path $InstallDir '.venv\.tunjo-requirements.sha256'), "$hash`n")

        # 4. Shortcuts (the icon is made from the Steam art, outside the repo)
        New-Item -ItemType Directory -Force $StateDir | Out-Null
        $icon = Join-Path $StateDir 'tunjo.ico'
        New-IconFromPng (Join-Path $InstallDir 'art_src\steamgriddb\icon_256x256.png') $icon
        $launcher = Join-Path $InstallDir 'tunjo.ps1'
        $startMenu = Join-Path ([Environment]::GetFolderPath('Programs')) "$GameName.lnk"
        $desktop = Join-Path ([Environment]::GetFolderPath('Desktop')) "$GameName.lnk"
        New-Shortcut $startMenu $launcher $icon $InstallDir
        New-Shortcut $desktop $launcher $icon $InstallDir
        Say 'Shortcuts added to the Start menu and the desktop.'

        Write-Host ''
        Write-Host "  $GameName is installed." -ForegroundColor Green
        Write-Host '  Start it from the desktop or Start menu shortcut. Each launch checks GitHub for updates.'
        Write-Host "  Launch log: $StateDir\launch.log"
        Write-Host ''
        $answer = Read-Host 'Play now? [Y/n]'
        if ($answer -notmatch '^[nN]') { Start-Process $desktop }
    } catch {
        Write-Host ''
        Write-Host "[tunjo] Install stopped: $($_.Exception.Message)" -ForegroundColor Red
        Write-Host '[tunjo] Fix the problem above and run the same command again: it continues from what is already done.'
    }
}
