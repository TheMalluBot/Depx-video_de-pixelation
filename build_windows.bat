EM Build executable
echo Building Depx Professional executable...
pyinstaller --clean --noconfirm depx_pro.spec

REM Check if build was successful
if not exist "dist\Depx.exe" (
    echo.
    echo ERROR: Build failed!
    echo Please check the error messages above.
    pause
    exit /b 1
)

REM Copy additional files
echo Copying additional files...
if not exist "dist\assets" mkdir "dist\assets"
if not exist "dist\models" mkdir "dist\models"

REM Copy FFmpeg
if exist "ffmpeg_bin\ffmpeg.exe" (
    copy "ffmpeg_bin\ffmpeg.exe" "dist\" >nul
    echo FFmpeg copied successfully
) else (
    echo WARNING: ffmpeg.exe not found in ffmpeg_bin\
    echo Please download FFmpeg and place it in ffmpeg_bin\
)

REM Create assets if they don't exist
if not exist "assets\icon.ico" (
    echo Creating placeholder icon...
    python -c "
from PIL import Image, ImageDraw
img = Image.new('RGBA', (256, 256), (0, 120, 212, 255))
draw = ImageDraw.Draw(img)
draw.rectangle([50, 50, 206, 206], fill=(255, 255, 255, 128))
img.save('assets/icon.ico', 'ICO')
print('Placeholder icon created')
"
)

REM Copy documentation
copy "README_ENHANCED.md" "dist\" >nul
echo "CC0 Public Domain" > "dist\LICENSE.txt"

REM Create batch launcher
echo Creating launcher script...
echo @echo off > "dist\Depx_Launcher.bat"
echo title Depx Professional >> "dist\Depx_Launcher.bat"
echo cd /d "%%~dp0" >> "dist\Depx_Launcher.bat"
echo start "" Depx.exe %%* >> "dist\Depx_Launcher.bat"

REM Calculate build size
echo.
echo Calculating build size...
for /f "tokens=3" %%a in ('dir dist\Depx.exe ^| find "Depx.exe"') do set size=%%a
echo Executable size: %size% bytes

REM Success message
echo.
echo ====================================
echo Build completed successfully!
echo ====================================
echo.
echo Output location: dist\Depx.exe
echo.
echo Next steps:
echo 1. Test the executable: dist\Depx.exe
echo 2. Create installer: Run Inno Setup with installer.iss
echo 3. Distribute to users
echo.

REM Option to test
set /p test="Do you want to test the application now? (Y/N): "
if /i "%test%"=="Y" (
    echo Launching Depx Professional...
    start "" "dist\Depx.exe"
)

pause
