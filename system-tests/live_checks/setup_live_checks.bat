@echo off
rem Run once: installs what the live checks need into the project's Python (.venv if present):
rem Playwright, its Chromium browser, and mongomock. It downloads packages and a browser.
chcp 65001 > nul
setlocal
cd /d "%~dp0..\.."
set "PYTHON=python"
if exist ".venv\Scripts\python.exe" set "PYTHON=.venv\Scripts\python.exe"
"%PYTHON%" -m pip install "playwright>=1.40" "mongomock>=4.1"
if errorlevel 1 (endlocal & exit /b 1)
"%PYTHON%" -m playwright install chromium
set "RESULT=%ERRORLEVEL%"
endlocal & exit /b %RESULT%
