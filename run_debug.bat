@echo off
REM RealitySync Debugger - Quick Start Script (Windows)
REM Usage: run_debug.bat [URL] [DURATION]

setlocal enabledelayedexpansion

REM Default values
set URL=%1
set DURATION=%2

if "%URL%"=="" set URL=http://localhost:5173
if "%DURATION%"=="" set DURATION=300

echo.
echo ========================================
echo   RealitySync Debugger - Quick Start
echo ========================================
echo.
echo Target URL: %URL%
echo Max Duration: %DURATION% seconds
echo.
echo Press ESC in the browser to stop recording.
echo.

REM Change to script directory
cd /d "%~dp0"

REM Run the debugger
python -m realitysync capture %URL% --duration %DURATION%

echo.
echo Done! Check the .debug_sessions folder for results.
pause
