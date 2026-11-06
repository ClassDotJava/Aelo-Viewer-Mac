@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python "%~dp0check_aelo_source.py"
) else (
  py -3 "%~dp0check_aelo_source.py"
)
echo.
echo Send AELO_SOURCE_REPORT.txt in the chat.
echo This checker does not build, delete, reset, or change viewer source.
pause
