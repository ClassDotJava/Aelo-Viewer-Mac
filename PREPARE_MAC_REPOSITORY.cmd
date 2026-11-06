@echo off
cd /d "%~dp0"
py -3 PREPARE_MAC_REPOSITORY.py %*
if errorlevel 1 echo Preparation stopped. Read the message above.
pause
