@echo off
setlocal

cd /d "%~dp0"

echo Building CourseTracker.exe (dark modern version) ...
py -3 -m PyInstaller --noconfirm --clean --onefile --windowed --name CourseTracker main.py
if errorlevel 1 (
  echo.
  echo Build failed. Make sure PyInstaller is installed:
  echo   py -3 -m pip install -r requirements.txt
  exit /b 1
)

echo.
echo Build complete: "%~dp0dist\CourseTracker.exe"
echo Note: config.json is created next to the EXE when you run it.
exit /b 0
