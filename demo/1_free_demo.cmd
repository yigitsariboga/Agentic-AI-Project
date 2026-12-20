@echo off
setlocal
title 1 - Free demo (A-optimal design, no LLM)
call "%~dp0_setup.cmd" || goto :end
echo ====================================================================
echo  1) FREE DEMO: A-optimal experiment design on model m159 (no LLM)
echo ====================================================================
echo Code folder: %CD%
echo The agent buys experiments from the virtual lab and refits the model.
echo At the end look for: "param error 0.xx -> 0.0xx" (smaller is better).
echo.
rem start fresh: remove only the previous run of this demo
if exist "results\m3_demo\m159\a_optimal" rmdir /s /q "results\m3_demo\m159\a_optimal"
"%PY%" run.py --config configs/m3.yaml --models m159 --agents a_optimal --runs 1 --stopping stable --tag demo
echo.
echo Saved in results\m3_demo (the real results are not touched).
:end
echo.
echo Done. Press any key to close this window.
pause >nul
