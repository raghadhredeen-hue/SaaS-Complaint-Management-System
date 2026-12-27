@echo off
rem Every live check on fresh demo data (see README.md). It finds the project from its own folder.
chcp 65001 > nul
setlocal
set "LIVE_CHECKS=%~dp0"
cd /d "%LIVE_CHECKS%..\.."
if not exist "local_env.bat" (
  echo local_env.bat was not found in %CD%
  endlocal & exit /b 2
)
call local_env.bat
set "PYTHONIOENCODING=utf-8"
set "PYTHONUTF8=1"
set "PYTHON=python"
if exist ".venv\Scripts\python.exe" set "PYTHON=.venv\Scripts\python.exe"
"%PYTHON%" "%LIVE_CHECKS%run_live_checks.py" %*
set "RESULT=%ERRORLEVEL%"
endlocal & exit /b %RESULT%
