@echo off
cd /d "%~dp0"
echo Close the viewer and stop all running builds before continuing.
pause
if exist "build-work\python-env\Scripts\python.exe" (
 "build-work\python-env\Scripts\python.exe" "repair_aelo_081.py"
) else (
 py -3 "repair_aelo_081.py"
)
echo.
pause
