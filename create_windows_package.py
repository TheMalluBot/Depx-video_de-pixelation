#!/usr/bin/env python3
"""
Depx Windows Distribution Package Creator

This script creates a portable Windows package for Depx that includes:
- All source code
- FFmpeg binary
- Python requirements
- Easy launcher script
- Documentation
"""

import os
import shutil
import zipfile
from pathlib import Path
import subprocess
import sys

def create_distribution():
    """Create a portable Windows distribution package"""
    
    # Configuration
    project_root = Path(__file__).parent
    package_name = "Depx-v1.0.0-Windows-Portable"
    package_dir = project_root / package_name
    
    print("🎯 Creating Depx Windows Distribution Package...")
    print(f"📦 Package: {package_name}")
    
    # Clean up previous build
    if package_dir.exists():
        print("🧹 Cleaning up previous build...")
        shutil.rmtree(package_dir)
    
    # Create package directory
    package_dir.mkdir()
    
    # Files and directories to include
    include_items = [
        # Core application
        'gui/',
        'ai/',
        'de-pixelate_gaV-O6NPWrI/',
        'ffmpeg_bin/',
        'tests/',
        
        # Python files
        'cli.py',
        'auto_installer.py',
        'requirements.txt',
        
        # Launchers
        'Launch_Depx.bat',
        
        # Documentation
        'README.md',
        'LICENSE',
        'CHANGELOG.md',
        'VERSION',
    ]
    
    print("📁 Copying files...")
    for item in include_items:
        src = project_root / item
        dst = package_dir / item
        
        if src.exists():
            if src.is_dir():
                print(f"   📂 {item}/")
                shutil.copytree(src, dst, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
            else:
                print(f"   📄 {item}")
                shutil.copy2(src, dst)
        else:
            print(f"   ⚠️ Missing: {item}")
    
    # Create installation guide
    create_install_guide(package_dir)
    
    # Create quick start guide
    create_quick_start(package_dir)
    
    # Create system check script
    create_system_check(package_dir)
    
    print("📝 Creating distribution info...")
    
    # Create ZIP package
    zip_path = project_root / f"{package_name}.zip"
    print(f"🗜️ Creating ZIP archive: {zip_path.name}")
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(package_dir):
            for file in files:
                file_path = Path(root) / file
                arc_path = file_path.relative_to(project_root)
                zipf.write(file_path, arc_path)
    
    # Calculate sizes
    zip_size_mb = zip_path.stat().st_size / (1024 * 1024)
    dir_size_mb = sum(f.stat().st_size for f in package_dir.rglob('*') if f.is_file()) / (1024 * 1024)
    
    print("✅ Distribution package created successfully!")
    print(f"📦 Folder: {package_dir} ({dir_size_mb:.1f} MB)")
    print(f"🗜️ ZIP: {zip_path} ({zip_size_mb:.1f} MB)")
    
    return package_dir, zip_path

def create_install_guide(package_dir):
    """Create installation guide for end users"""
    
    content = """# 🎯 Depx Installation Guide

## Quick Installation (Recommended)

1. **Extract this package** to any folder on your computer
2. **Double-click `Launch_Depx.bat`** - that's it!

The launcher will automatically:
- Check if Python is installed
- Install required dependencies
- Launch the Depx application

## Manual Installation

If the automatic launcher doesn't work, follow these steps:

### 1. Install Python
- Download Python 3.10+ from: https://www.python.org/downloads/
- ⚠️ **Important**: Check "Add Python to PATH" during installation

### 2. Install Dependencies
Open Command Prompt in this folder and run:
```cmd
pip install -r requirements.txt
```

### 3. Launch Depx
```cmd
python gui/main.py
```

## System Requirements

- **Windows 10/11** (64-bit)
- **Python 3.10+** 
- **4GB+ RAM** (8GB+ recommended)
- **2GB+ free disk space**
- **Internet connection** (for initial setup)

## Troubleshooting

### "Python not found"
- Install Python from python.org
- Make sure "Add to PATH" was checked during installation
- Restart Command Prompt/Terminal

### "pip not recognized"
- Python installation issue - reinstall Python with "Add to PATH"

### "Permission denied" 
- Run Command Prompt as Administrator
- Or install Python with administrator privileges

### Still having issues?
- Check the README.md file for detailed troubleshooting
- Visit: https://github.com/yourusername/depx/issues

## What's Included

- ✅ Complete Depx application
- ✅ FFmpeg video processing engine
- ✅ All required algorithms (V1 & V2)
- ✅ Comprehensive documentation
- ✅ Example files and tests

## Getting Started

After installation, see `QUICK_START.md` for usage instructions.

---
**Depx v1.0.0** - Advanced Video De-pixelation Tool
"""
    
    with open(package_dir / "INSTALLATION.md", "w", encoding="utf-8") as f:
        f.write(content)

def create_quick_start(package_dir):
    """Create quick start guide"""
    
    content = """# 🚀 Depx Quick Start Guide

## First Launch

1. **Run Depx**: Double-click `Launch_Depx.bat`
2. **Wait for startup**: First launch may take a minute to install dependencies
3. **GUI Opens**: You'll see the Depx interface

## Basic Usage

### V2 Automatic (Recommended for beginners)

1. **Select Input Video**
   - Click "📁 SELECT VIDEO"
   - Choose your pixelated video file

2. **Choose Output Location**
   - Click "📂 OUTPUT FOLDER"
   - Select where to save the result

3. **Start Processing**
   - Click "🚀 START PROCESSING"
   - Wait for completion (progress shown)

### V1 Multi-Region (Advanced users)

1. **Load video** as above
2. **Click "🎯 SELECT REGIONS"**
3. **Mark regions** that need de-pixelation
4. **Configure settings** as needed
5. **Start processing**

## Tips for Best Results

✅ **Use high-quality source videos**
✅ **Close other applications** during processing
✅ **Have patience** - processing can take time
✅ **Try different algorithms** if results aren't perfect

## File Formats Supported

### Input Formats
- MP4, AVI, MOV, MKV, WebM

### Output Formats  
- MP4 (default), WebM, TS

## Performance Tips

🚀 **For faster processing:**
- Use a computer with NVIDIA GPU
- Install CUDA drivers for GPU acceleration
- Close unnecessary programs
- Use SSD storage for temp files

## Common Issues

**Slow processing?**
- Normal for CPU-only processing
- Consider GPU acceleration
- Try smaller videos first

**Poor quality results?**
- Try the other algorithm (V1 vs V2)
- Check source video quality
- Experiment with different settings

**Application won't start?**
- Run `Launch_Depx.bat` as Administrator
- Check Python installation
- See INSTALLATION.md for detailed help

## Example Workflow

1. Start with a **short test video** (30 seconds)
2. Use **V2 Automatic** first
3. Check the **output quality**
4. Try **V1 Multi-Region** for problematic areas
5. Process your **full video** once satisfied

## Getting Help

- 📖 Read `README.md` for complete documentation
- 🐛 Report issues: https://github.com/yourusername/depx/issues
- 💡 See `TROUBLESHOOTING.md` for common solutions

---

**Happy de-pixelating!** 🎬✨
"""
    
    with open(package_dir / "QUICK_START.md", "w", encoding="utf-8") as f:
        f.write(content)

def create_system_check(package_dir):
    """Create system compatibility check script"""
    
    content = """@echo off
REM Depx System Compatibility Check
REM This script checks if your system can run Depx

title Depx - System Check

echo =====================================
echo    DEPX - System Compatibility Check
echo =====================================
echo.

echo Checking system requirements...
echo.

REM Check Python
echo [1/5] Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python NOT found
    echo    Please install Python 3.10+ from https://python.org
    echo    Make sure to check 'Add Python to PATH' during installation
    set /a errors+=1
) else (
    for /f "tokens=2" %%i in ('python --version 2^>nul') do set PYTHON_VERSION=%%i
    echo ✅ Python found: %PYTHON_VERSION%
)

REM Check pip
echo [2/5] Checking pip...
pip --version >nul 2>&1
if errorlevel 1 (
    echo ❌ pip NOT found
    echo    pip should come with Python - try reinstalling Python
    set /a errors+=1
) else (
    echo ✅ pip is available
)

REM Check FFmpeg
echo [3/5] Checking FFmpeg...
if exist "ffmpeg_bin\\ffmpeg.exe" (
    echo ✅ FFmpeg found in package
) else (
    echo ❌ FFmpeg missing from package
    set /a errors+=1
)

REM Check disk space
echo [4/5] Checking disk space...
for /f "tokens=3" %%i in ('dir /-c ^| find "bytes free"') do set FREE_BYTES=%%i
if %FREE_BYTES% GEQ 2000000000 (
    echo ✅ Sufficient disk space available
) else (
    echo ⚠️ Low disk space - may cause issues
)

REM Check memory (approximate)
echo [5/5] Checking system memory...
for /f "tokens=2 delims=," %%i in ('wmic OS get TotalVisibleMemorySize /format:csv ^| find /v "Node"') do set TOTAL_MEM=%%i
if %TOTAL_MEM% GEQ 4000000 (
    echo ✅ Sufficient RAM available
) else (
    echo ⚠️ Low RAM - processing may be slow
)

echo.
echo =====================================
if defined errors (
    echo ❌ SYSTEM CHECK FAILED
    echo    Please fix the issues above before using Depx
    echo    See INSTALLATION.md for detailed instructions
) else (
    echo ✅ SYSTEM CHECK PASSED
    echo    Your system appears compatible with Depx
    echo    Run Launch_Depx.bat to start the application
)
echo =====================================
echo.
pause
"""
    
    with open(package_dir / "System_Check.bat", "w", encoding="utf-8") as f:
        f.write(content)

if __name__ == "__main__":
    try:
        package_dir, zip_path = create_distribution()
        print(f"\n🎉 Ready for distribution!")
        print(f"📂 Share the folder: {package_dir.name}")
        print(f"📎 Or share the ZIP: {zip_path.name}")
    except Exception as e:
        print(f"❌ Error creating distribution: {e}")
        sys.exit(1)
