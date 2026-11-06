@echo off
cd /d "%~dp0"
py -3-64 aurexa_startup_check.py --trace
pause
