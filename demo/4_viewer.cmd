@echo off
setlocal
title 4 - Agent viewer (English)
call "%~dp0_setup.cmd" || goto :end
echo ====================================================================
echo  4) VIEWER: watch the agent step by step, in English
echo     A browser tab opens at http://localhost:8501
echo     Keep this window open while you use the viewer.
echo     To stop: close this window (or press Ctrl+C here).
echo ====================================================================
echo Code folder: %CD%
echo.
set "AFR_VIEWER_LANG=en"
"%PY%" -m streamlit run viewer.py --browser.gatherUsageStats false
:end
echo.
echo Done. Press any key to close this window.
pause >nul
