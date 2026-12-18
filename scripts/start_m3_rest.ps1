# Starts all remaining M3 work in parallel PowerShell windows (Yigit, 2026-12-14).
# Safe to run again at any time: finished runs are skipped, unfinished ones
# continue from their last saved step, and a window that is already running is
# not started twice.
#
#   Window 1: repeat 2 of every agent              -> results\m3_run2.log
#   Window 2: repeat 3 of every agent              -> results\m3_run3.log
#   Window 3: (a) redo repeat 1 of llm_nosens with the fixed code (old results
#                 moved to results\m3_old_nosens, nothing deleted)
#             (b) llm_2pass, repeats 1, 2, 3       -> results\m3_fix_2pass.log
#   Window 4: llm_anon (names hidden), repeats 1-3 -> results\m3_anon.log
#
# Usage (in the code folder):
#   powershell -ExecutionPolicy Bypass -File scripts\start_m3_rest.ps1
#   ... -AutoResume     also start this script by itself after every sign-in
#                       (e.g. after a Windows Update restart)
#   ... -RemoveAutoResume   remove that again (when everything is finished)

param([switch]$AutoResume, [switch]$RemoveAutoResume)

$ErrorActionPreference = "Stop"
$code = Split-Path -Parent $PSScriptRoot
Set-Location $code
$py = Join-Path $code ".venv\Scripts\python.exe"
# Auto-resume = a small file in the user's Startup folder (needs no admin rights).
$startup = Join-Path ([Environment]::GetFolderPath("Startup")) "AgenticAI-M3-resume.cmd"

if ($RemoveAutoResume) {
    Remove-Item $startup -ErrorAction SilentlyContinue
    Write-Host "Auto-resume removed."
    return
}
if (-not (Test-Path $py)) { throw "Python of the project not found: $py" }

# `ant auth login` run inside the Claude app stores the sign-in in the app's
# private copy of %APPDATA% (Packages\Claude_...\LocalCache\Roaming\Anthropic).
# Windows started outside Claude (Startup folder, scheduled task) do not see it
# there, and llm_* agents then fail with "Could not resolve authentication method".
# Point the SDK at that folder when the normal one holds no sign-in.
if (-not $env:ANTHROPIC_CONFIG_DIR -and -not $env:ANTHROPIC_API_KEY -and
    -not (Test-Path (Join-Path $env:APPDATA "Anthropic\credentials\default.json"))) {
    $pkgCfg = Get-ChildItem (Join-Path $env:LOCALAPPDATA "Packages") -Directory -Filter "Claude_*" -ErrorAction SilentlyContinue |
              ForEach-Object { Join-Path $_.FullName "LocalCache\Roaming\Anthropic" } |
              Where-Object { Test-Path (Join-Path $_ "credentials\default.json") } | Select-Object -First 1
    if ($pkgCfg) { $env:ANTHROPIC_CONFIG_DIR = $pkgCfg; Write-Host "Using Claude sign-in from $pkgCfg" }
}

if ($AutoResume) {
    Set-Content -Path $startup -Encoding ASCII -Value `
        "powershell -ExecutionPolicy Bypass -File `"$PSCommandPath`""
    Write-Host "Auto-resume on: after a restart, signing in starts the remaining work again."
}

# Command lines of python processes already running (to avoid double starts).
$running = @(Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
             ForEach-Object { $_.CommandLine })

function Start-Job-Window($tags, $cmd, $log) {
    foreach ($tag in @($tags)) {
        if ($running | Where-Object { $_ -like "*$tag*" }) {
            Write-Host "already running, not started again: $tag"
            return
        }
    }
    $full = "Set-Location '$code'; $cmd 2>&1 | Tee-Object -Append -FilePath $log"
    Start-Process powershell -ArgumentList '-NoExit', '-ExecutionPolicy', 'Bypass', '-Command', $full
    Write-Host "started: $(@($tags)[0])  (log: $log)"
}

$m3 = "run.py --config configs/m3.yaml --quiet"
Start-Job-Window "--quiet --run-index 2" "& '$py' -u $m3 --run-index 2" "results\m3_run2.log"
Start-Job-Window "--quiet --run-index 3" "& '$py' -u $m3 --run-index 3" "results\m3_run3.log"
$w3 = "& '$py' scripts/archive_old_nosens.py results/m3; " +
      "& '$py' -u $m3 --agents llm_nosens --run-index 1; " +
      "& '$py' -u $m3 --agents llm_2pass --run-index 1 2 3"
# either command of window 3 running means window 3 is running
Start-Job-Window @("--agents llm_nosens", "--agents llm_2pass") $w3 "results\m3_fix_2pass.log"
# Window 4 (Yigit 2026-12-14): names-hidden memorisation check, own lessons,
# 3 repeats, both stopping rules
Start-Job-Window "--agents llm_anon" "& '$py' -u $m3 --agents llm_anon --run-index 1 2 3" "results\m3_anon.log"
