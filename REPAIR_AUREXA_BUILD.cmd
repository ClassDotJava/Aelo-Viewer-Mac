@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Python is missing. Install Python 3.11 or 3.12 with the Python launcher enabled.
  pause
  exit /b 1
)
echo Close all Aelo viewer windows before continuing.
echo This repair recompiles the viewer using low-memory settings.
echo Downloaded dependencies and your viewer settings are retained.
py -3 build_aurexa.py --clean-rebuild --jobs 1
if errorlevel 1 (
  echo.
  echo Repair build stopped. Do not launch until a build completes successfully.
  echo Copy the error above so we can fix it.
)
pause
