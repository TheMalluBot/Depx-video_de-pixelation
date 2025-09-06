@echo off
REM Depx Video De-pixelation Tool - Windows Launcher
REM This script automatically launches Depx with all dependencies

title Depx - Video De-pixelation Tool

echo =====================================
echo    DEPX - Video De-pixelation Tool
echo =====================================
echo.
echo Starting application...
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo.
    echo Please install Python 3.10+ from: https://python.org
    echo Make sure to check "Add Python to PATH" during installation
    echo.
    pause
    exit /b 1
)

REM Check if we're in the correct directory
if not exist "gui\main.py" (
    echo ERROR: Please run this script from the Depx project directory
    echo Looking for gui\main.py...
    echo.
    pause
    exit /b 1
)

REM Check and install dependencies if needed
echo Checking dependencies...
pip show PyQt5 >nul 2>&1
if errorlevel 1 (
    echo Installing required dependencies...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo ERROR: Failed to install dependencies
        echo Please check your internet connection and Python installation
        pause
        exit /b 1
    )
)

REM Launch the application
echo Launching Depx GUI...
python gui/main.py

REM Keep window open if there was an error
if errorlevel 1 (
    echo.
    echo Application closed with an error.
    pause
)
