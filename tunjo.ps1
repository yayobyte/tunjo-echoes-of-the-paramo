# Windows launcher for Tunjo: Echoes of the Paramo (the twin of tunjo.sh).
# install.ps1 creates the Start menu and desktop shortcuts that run it:
#   powershell -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File tunjo.ps1
# Extra arguments are passed to the game, e.g. tunjo.ps1 --windowed
#
# Before launching it, like tunjo.sh:
#   1. Pulls the latest changes from GitHub (fast-forward only, 30 s at
#      most). With no network it plays the version already installed.
#   2. Reinstalls the Python packages, only when requirements.txt changed
#      (the same .venv\.tunjo-requirements.sha256 stamp as tunjo.sh).
# Meanwhile update_screen.py shows the "Updating..." window, fed through a
# status file ("status|message" / "done|message" lines). Set
# $env:TUNJO_NO_UPDATE = '1' to skip both steps. An update to this file
# itself takes effect on the next launch (PowerShell has already read it).
#
# The shortcut's window is hidden, so everything is written to a launch log:
#   %LOCALAPPDATA%\Tunjo\launch.log   (reset past 200 KB)
# and a message box appears if the game can't start or closes with an error.
#
# ASCII only and Windows PowerShell 5.1 syntax, so it runs on any Windows 10/11.
#
# Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).

param([Parameter(ValueFromRemainingArguments = $true)] [string[]] $GameArgs = @())

$ErrorActionPreference = 'Continue'
$GameDir = $PSScriptRoot
$Python = Join-Path $GameDir '.venv\Scripts\python.exe'
$PythonW = Join-Path $GameDir '.venv\Scripts\pythonw.exe'
$Reqs = Join-Path $GameDir 'requirements.txt'
$Stamp = Join-Path $GameDir '.venv\.tunjo-requirements.sha256'
$StateDir = Join-Path $env:LOCALAPPDATA 'Tunjo'
$Log = Join-Path $StateDir 'launch.log'
$env:PYTHONUTF8 = '1'

New-Item -ItemType Directory -Force $StateDir | Out-Null
if ((Test-Path $Log) -and ((Get-Item $Log).Length -gt 200KB)) { Clear-Content $Log }

function Write-Log($message) {
    $line = "[tunjo $(Get-Date -Format 'HH:mm:ss')] $message"
    Write-Host $line
    Add-Content -Path $Log -Value $line -Encoding UTF8
}

function Show-Problem($message) {
    Write-Log $message
    Add-Type -AssemblyName PresentationFramework
    [System.Windows.MessageBox]::Show("$message`n`nDetails are in the launch log:`n$Log", 'Tunjo') | Out-Null
}

function Quote($text) { return '"' + $text + '"' }

function Invoke-Logged($exe, $arguments, $timeoutMs) {
    # Run a program in this (hidden) console, wait for it, and copy its
    # output into the log. Returns its exit code, or $null after a timeout.
    $out = [IO.Path]::GetTempFileName()
    $err = [IO.Path]::GetTempFileName()
    $process = Start-Process -FilePath $exe -ArgumentList $arguments -NoNewWindow -PassThru `
        -RedirectStandardOutput $out -RedirectStandardError $err
    $null = $process.Handle               # keeps ExitCode readable after it ends
    if ($timeoutMs -gt 0) {
        if (-not $process.WaitForExit($timeoutMs)) {
            $process.Kill()
            $code = $null
        } else { $code = $process.ExitCode }
    } else {
        $process.WaitForExit()
        $code = $process.ExitCode
    }
    Get-Content $out, $err -ErrorAction SilentlyContinue | Add-Content -Path $Log -Encoding UTF8
    Remove-Item $out, $err -ErrorAction SilentlyContinue
    return $code
}

function Find-Git {
    $cmd = Get-Command git -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $path = "$env:ProgramFiles\Git\cmd\git.exe"
    if (Test-Path $path) { return $path }
    return $null
}

Add-Content -Path $Log -Encoding UTF8 -Value ("===== launch $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') args: " + ($GameArgs -join ' ') + ' =====')
if (-not (Test-Path $Python)) {
    Show-Problem 'The game is not set up yet (its .venv folder is missing). Run the installer command again.'
    return
}
Set-Location $GameDir

if (-not $env:TUNJO_NO_UPDATE) {
    # The update screen (skipped if pygame isn't importable yet).
    $Status = [IO.Path]::GetTempFileName()
    $screen = $null
    & $Python -c 'import pygame' *> $null
    if ($LASTEXITCODE -eq 0 -and (Test-Path $PythonW)) {
        $screenArgs = @((Quote (Join-Path $GameDir 'update_screen.py')), (Quote $Status)) + $GameArgs
        $screen = Start-Process -FilePath $PythonW -ArgumentList ($screenArgs -join ' ') -PassThru
    }
    function Say($kind, $message) {
        Write-Log $message
        Add-Content -Path $Status -Value "$kind|$message" -Encoding ASCII
    }

    # 1. Latest code from GitHub
    Say 'status' 'Checking GitHub for the latest version...'
    $git = Find-Git
    if (-not $git) {
        $result = 'Git was not found. Playing the version on this computer.'
    } else {
        $before = (& $git -C $GameDir rev-parse --short HEAD 2>$null)
        $code = Invoke-Logged $git ('-C ' + (Quote $GameDir) + ' pull --ff-only --quiet') 30000
        if ($code -eq 0) {
            $after = (& $git -C $GameDir rev-parse --short HEAD 2>$null)
            if ($before -ne $after) { $result = "Updated to the latest version ($after)." }
            else { $result = 'Already up to date.' }
        } else {
            $result = 'Could not reach GitHub. Playing the version on this computer.'
        }
    }

    # 2. New packages (only when requirements.txt changed)
    if (Test-Path $Reqs) {
        $current = (Get-FileHash $Reqs -Algorithm SHA256).Hash.ToLower()
        $installed = ''
        if (Test-Path $Stamp) { $installed = (Get-Content $Stamp -Raw).Trim() }
        if ($current -ne $installed) {
            Say 'status' 'Installing Python packages...'
            $code = Invoke-Logged $Python ('-m pip install --quiet --disable-pip-version-check -r ' + (Quote $Reqs)) 600000
            if ($code -eq 0) { [IO.File]::WriteAllText($Stamp, "$current`n") }
            else { $result = "$result Package install failed; it will retry next launch." }
        }
    }

    # Final message; wait for the screen to close before the game opens.
    Say 'done' $result
    if ($screen) { $screen.WaitForExit() }
    Remove-Item $Status -ErrorAction SilentlyContinue
}

Write-Log ('Starting the game: main.py ' + ($GameArgs -join ' '))
$code = Invoke-Logged $Python ((@('main.py') + $GameArgs) -join ' ') 0
if ($code -ne 0) {
    Show-Problem "The game closed with an error (code $code)."
}
