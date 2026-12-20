@echo off
setlocal
title 2 - Live LLM agent (Claude Haiku 5.5, about $0.01)
call "%~dp0_setup.cmd" || goto :end
echo ====================================================================
echo  2) LIVE LLM AGENT: planner, executor, reflector on model m159
echo     Calls the Claude API (Claude Haiku 5.5), costs about $0.01.
echo     Needs the Claude sign-in: ant.exe auth login (README, step 7).
echo ====================================================================
echo Code folder: %CD%
rem "ant auth login" run inside the Claude app saves the sign-in in the app's
rem private folder; use it when the normal folder has no sign-in.
if not defined ANTHROPIC_API_KEY if not defined ANTHROPIC_CONFIG_DIR if not exist "%APPDATA%\Anthropic\credentials\default.json" (
    for /d %%D in ("%LOCALAPPDATA%\Packages\Claude_*") do (
        if exist "%%~D\LocalCache\Roaming\Anthropic\credentials\default.json" set "ANTHROPIC_CONFIG_DIR=%%~D\LocalCache\Roaming\Anthropic"
    )
)
if defined ANTHROPIC_CONFIG_DIR echo Using the Claude sign-in from: %ANTHROPIC_CONFIG_DIR%
echo.
rem start fresh: remove only the previous run and lessons of this demo
if exist "results\m3_demo\m159\llm" rmdir /s /q "results\m3_demo\m159\llm"
if exist "results\m3_demo\strategy" rmdir /s /q "results\m3_demo\strategy"
"%PY%" run.py --config configs/m3.yaml --models m159 --agents llm --runs 1 --stopping stable --tag demo
if errorlevel 1 (
    echo.
    echo It stopped with an error. If it says "authentication", sign in again:
    echo   open PowerShell in the code folder and run:  .\ant.exe auth login
)
echo.
echo Saved in results\m3_demo. Open 4_viewer.cmd and pick the folder "m3_demo"
echo to see the agent's reasons, plan and lessons step by step.
:end
echo.
echo Done. Press any key to close this window.
pause >nul
