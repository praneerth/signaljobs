@echo off
setlocal
cd /d "%~dp0"

echo.
echo ==========================================
echo       SignalJobs - Acdyon Part 1
echo ==========================================
echo.

where python >nul 2>nul
if errorlevel 1 (
  echo Python was not found. Install Python 3.10 or newer.
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo Creating virtual environment...
  python -m venv .venv
  if errorlevel 1 goto :fail
)

call ".venv\Scripts\activate.bat"
if errorlevel 1 goto :fail

echo Installing required packages...
python -m pip install -r requirements.txt
if errorlevel 1 goto :fail

echo.
echo Starting SignalJobs...
echo Open http://127.0.0.1:5000
echo Press Ctrl+C to stop.
echo.
python app.py
exit /b 0

:fail
echo.
echo Setup or startup failed.
pause
exit /b 1
