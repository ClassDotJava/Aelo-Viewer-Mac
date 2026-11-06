@echo off
setlocal
cd /d "C:\Users\ethan\Desktop\Aurexa_Viewer_Native_Alpha_0_1\build-work\viewer\indra\newview"
if errorlevel 1 (
  echo Viewer working folder is missing. Build Aelo first.
  pause
  exit /b 1
)
if not exist "C:\Users\ethan\Desktop\Aurexa_Viewer_Native_Alpha_0_1\build-work\viewer\build-vc170-64\newview\Release\secondlife-bin.exe" (
  echo Viewer executable is missing. Build Aelo first.
  pause
  exit /b 1
)
start "" /wait "C:\Users\ethan\Desktop\Aurexa_Viewer_Native_Alpha_0_1\build-work\viewer\build-vc170-64\newview\Release\secondlife-bin.exe" --channel "Aelo Viewer" --settings settings_aurexa_alpha.xml > "%~dp0aurexa-launch-output.txt" 2>&1
set "aurexa_exit=%errorlevel%"
if not "%aurexa_exit%"=="0" (
  echo Aelo exited with code %aurexa_exit%.
  type "%~dp0aurexa-launch-output.txt"
  echo Output saved beside this launcher as aurexa-launch-output.txt.
  pause
)
exit /b %aurexa_exit%
