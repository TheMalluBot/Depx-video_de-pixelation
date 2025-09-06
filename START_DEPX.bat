@echo off
title Depx Professional - Smart Launcher
color 0A

echo.
echo  ########################################
echo  #        Depx Professional            #
echo  #      Video De-pixelation Tool       #
echo  ########################################
echo.

REM Change to script directory
cd /d "%~dp0"

REM Check if Python is available
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.10+ from https://python.org
    echo.
    pause
    exit /b 1
)

echo Checking Python version...
python -c "import sys; exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python 3.10 or higher is required
    echo Current version:
    python --version
    echo.
    pause
    exit /b 1
)

echo Python version OK!
echo.

REM Launch the smart launcher
echo Starting Depx Professional...
python launch_depx.py

REM Keep window open if there was an error
if %errorlevel% neq 0 (
    echo.
    echo An error occurred. Please check the messages above.
    pause
)