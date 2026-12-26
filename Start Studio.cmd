@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv || goto fail
)
if not exist ".venv\studio-2.ready" (
  .venv\Scripts\python.exe -m pip install -r requirements.txt || goto fail
  echo ready > .venv\studio-2.ready
)
echo InkFolio at http://127.0.0.1:8765. Keep this window open for automatic updates. Close it to stop.
.venv\Scripts\python.exe launch.py
if errorlevel 1 goto fail
exit /b
:fail
echo Check that Python 3.12 or newer and an internet connection are available.
pause
