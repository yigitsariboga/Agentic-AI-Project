@echo off
rem Shared setup for the demo files (called by 1_..4_). Not meant to be double-clicked.
rem Goes to the code folder (the folder above demo\), even if its path has spaces,
rem and picks the project's own Python if it exists.
cd /d "%~dp0.."
if errorlevel 1 (
    echo ERROR: could not open the code folder: "%~dp0.."
    exit /b 1
)
if exist ".venv\Scripts\python.exe" (
    set "PY=%CD%\.venv\Scripts\python.exe"
) else (
    set "PY=python"
)
"%PY%" --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python was not found.
    echo Install Python and the packages first, see "Quick start" in README.md.
    exit /b 1
)
set "PYTHONIOENCODING=utf-8"
exit /b 0
