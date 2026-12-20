@echo off
setlocal
title 3 - Rebuild all tables and figures (no LLM)
call "%~dp0_setup.cmd" || goto :end
echo ====================================================================
echo  3) TABLES: rebuild every table and figure of the paper from the
echo     561 saved runs in results\m3 (a few seconds, no LLM)
echo ====================================================================
echo Code folder: %CD%
echo.
"%PY%" scripts/make_tables.py results/m3 --config configs/m3.yaml --out results/m3_final
echo.
echo Tables and figures are in results\m3_final (open README.md there).
if exist "results\m3_final" start "" explorer "results\m3_final"
:end
echo.
echo Done. Press any key to close this window.
pause >nul
