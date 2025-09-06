#!/usr/bin/env python3
"""
Depx Auto-Installer and Dependency Manager
Automatically handles missing dependencies, FFmpeg downloads, and first-run setup
"""

import sys
import os
import subprocess
import urllib.request
import zipfile
import shutil
import json
from pathlib import Path
from typing import Dict, List, Tuple, Optional

class DepxAutoInstaller:
    """Handles automatic installation and setup of Depx dependencies"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.ffmpeg_bin_dir = self.project_root / "ffmpeg_bin"
        self.models_dir = self.project_root / "models"
        self.dist_dir = self.project_root / "dist"
        
        # Dependency requirements
        self.core_requirements = [
            "PyQt5>=5.15.0",
            "pillow>=10.0.0",
            "opencv-python>=4.5.0",
            "numpy>=1.20.0"
        ]
        
        self.ai_requirements = [
            "torch>=2.0.0",
            "torchvision>=0.15.0",
            "scipy>=1.9.0",
            "scikit-image>=0.19.0"
        ]
        
        self.ffmpeg_urls = {
            "windows": "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip",
            "fallback": "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
        }
    
    def check_python_version(self) -> bool:
        """Check if Python version is compatible"""
        version = sys.version_info
        if version.major != 3 or version.minor < 10:
            print(f"❌ Python 3.10+ required. Current: {version.major}.{version.minor}")
            return False
        print(f"✅ Python {version.major}.{version.minor}.{version.micro} - Compatible")
        return True
    
    def check_dependencies(self) -> Dict[str, bool]:
        """Check which dependencies are available"""
        status = {}
        
        # Check core dependencies
        for req in ["PyQt5", "PIL", "cv2", "numpy"]:
            try:
                __import__(req)
                status[req] = True
                print(f"✅ {req} - Available")
            except ImportError:
                status[req] = False
                print(f"❌ {req} - Missing")
        
        # Check AI dependencies
        for req in ["torch", "torchvision", "scipy", "skimage"]:
            try:
                __import__(req)
                status[req] = True
                print(f"✅ {req} - Available")
            except ImportError:
                status[req] = False
                print(f"⚠️ {req} - Missing (AI features will be limited)")
        
        return status
    
    def install_core_dependencies(self) -> bool:
        """Install core dependencies required for basic functionality"""
        print("\n🔧 Installing core dependencies...")
        
        try:
            # Upgrade pip first
            subprocess.run([
                sys.executable, "-m", "pip", "install", "--upgrade", "pip"
            ], check=True, capture_output=True)
            
            # Install core requirements
            subprocess.run([
                sys.executable, "-m", "pip", "install"
            ] + self.core_requirements, check=True, capture_output=True)
            
            print("✅ Core dependencies installed successfully")
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to install core dependencies: {e}")
            return False
    
    def install_ai_dependencies(self) -> bool:
        """Install AI dependencies for neural features"""
        print("\n🧠 Installing AI dependencies...")
        
        try:
            # Install PyTorch CPU version for compatibility
            subprocess.run([
                sys.executable, "-m", "pip", "install", "torch", "torchvision", 
                "--index-url", "https://download.pytorch.org/whl/cpu"
            ], check=True, capture_output=True, timeout=600)
            
            # Install other AI packages
            subprocess.run([
                sys.executable, "-m", "pip", "install", "scipy", "scikit-image"
            ], check=True, capture_output=True)
            
            print("✅ AI dependencies installed successfully")
            return True
            
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
            print(f"⚠️ AI dependencies installation failed: {e}")
            print("   → AI features will be limited, but core functionality available")
            return False
    
    def download_ffmpeg(self) -> bool:
        """Download and extract FFmpeg if not available"""
        print("\n🎬 Setting up FFmpeg...")
        
        ffmpeg_exe = self.ffmpeg_bin_dir / "ffmpeg.exe"
        if ffmpeg_exe.exists():
            print("✅ FFmpeg already available")
            return True
        
        # Create ffmpeg_bin directory
        self.ffmpeg_bin_dir.mkdir(exist_ok=True)
        
        # Try downloading FFmpeg
        for name, url in self.ffmpeg_urls.items():
            try:
                print(f"📥 Downloading FFmpeg from {name}...")
                
                zip_path = self.ffmpeg_bin_dir / "ffmpeg_download.zip"
                urllib.request.urlretrieve(url, zip_path)
                
                print("📦 Extracting FFmpeg...")
                with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                    # Find ffmpeg.exe in the archive
                    for file_info in zip_ref.filelist:
                        if file_info.filename.endswith('ffmpeg.exe'):
                            # Extract just the exe
                            zip_ref.extract(file_info, self.ffmpeg_bin_dir)
                            # Move to expected location
                            extracted_path = self.ffmpeg_bin_dir / file_info.filename
                            extracted_path.rename(ffmpeg_exe)
                            break
                
                # Clean up
                zip_path.unlink(missing_ok=True)
                
                if ffmpeg_exe.exists():
                    print("✅ FFmpeg installed successfully")
                    return True
                    
            except Exception as e:
                print(f"⚠️ Failed to download from {name}: {e}")
                continue
        
        print("❌ FFmpeg download failed - video processing will be limited")
        return False
    
    def setup_directories(self):
        """Create necessary directories"""
        print("\n📁 Setting up project directories...")
        
        directories = [
            self.ffmpeg_bin_dir,
            self.models_dir,
            self.dist_dir,
            self.project_root / "output"
        ]
        
        for directory in directories:
            directory.mkdir(exist_ok=True)
            print(f"✅ Created: {directory.name}/")
    
    def copy_ffmpeg_to_dist(self) -> bool:
        """Copy FFmpeg to dist directory for distribution"""
        ffmpeg_source = self.ffmpeg_bin_dir / "ffmpeg.exe"
        ffmpeg_dist = self.dist_dir / "ffmpeg.exe"
        
        if ffmpeg_source.exists():
            shutil.copy2(ffmpeg_source, ffmpeg_dist)
            print(f"✅ FFmpeg copied to dist/")
            return True
        
        return False
    
    def create_launcher_scripts(self):
        """Create convenient launcher scripts"""
        print("\n🚀 Creating launcher scripts...")
        
        # Windows batch launcher
        launcher_content = """@echo off
title Depx Professional
cd /d "%~dp0"

REM Check if dependencies are installed
python -c "import PyQt5, PIL, cv2, numpy" 2>nul
if %errorlevel% neq 0 (
    echo Installing required dependencies...
    python auto_installer.py --install-core
)

REM Launch application
if exist "Depx.exe" (
    start "" "Depx.exe" %*
) else (
    python gui/main.py %*
)
"""
        
        launcher_path = self.project_root / "launch_depx.bat"
        with open(launcher_path, 'w') as f:
            f.write(launcher_content)
        
        print("✅ Created launch_depx.bat")
        
        # Python launcher
        python_launcher = """#!/usr/bin/env python3
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Auto-install if needed
try:
    import PyQt5, PIL, cv2, numpy
except ImportError:
    print("Installing missing dependencies...")
    from auto_installer import DepxAutoInstaller
    installer = DepxAutoInstaller()
    installer.install_core_dependencies()

# Launch GUI
from gui.main import main
if __name__ == "__main__":
    main()
"""
        
        python_launcher_path = self.project_root / "launch_depx.py"
        with open(python_launcher_path, 'w') as f:
            f.write(python_launcher)
        
        print("✅ Created launch_depx.py")
    
    def run_full_setup(self) -> bool:
        """Run complete setup process"""
        print("🎯 Depx Auto-Installer Starting...\n")
        
        # Check Python version
        if not self.check_python_version():
            return False
        
        # Setup directories
        self.setup_directories()
        
        # Check current dependencies
        status = self.check_dependencies()
        
        # Install missing core dependencies
        core_missing = any(not status.get(dep, False) for dep in ["PyQt5", "PIL", "cv2", "numpy"])
        if core_missing:
            if not self.install_core_dependencies():
                return False
        
        # Try to install AI dependencies
        ai_missing = any(not status.get(dep, False) for dep in ["torch", "torchvision"])
        if ai_missing:
            self.install_ai_dependencies()
        
        # Setup FFmpeg
        self.download_ffmpeg()
        
        # Copy FFmpeg to dist if building
        if self.dist_dir.exists():
            self.copy_ffmpeg_to_dist()
        
        # Create launchers
        self.create_launcher_scripts()
        
        print("\n🎉 Depx setup completed successfully!")
        print("\nYou can now:")
        print("  • Run: python launch_depx.py")
        print("  • Or:  launch_depx.bat")
        print("  • Build: python -m PyInstaller --clean --noconfirm depx_pro.spec")
        
        return True

def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Depx Auto-Installer")
    parser.add_argument("--install-core", action="store_true", help="Install only core dependencies")
    parser.add_argument("--install-ai", action="store_true", help="Install AI dependencies")
    parser.add_argument("--setup-ffmpeg", action="store_true", help="Download and setup FFmpeg")
    parser.add_argument("--full-setup", action="store_true", default=True, help="Run full setup (default)")
    
    args = parser.parse_args()
    
    installer = DepxAutoInstaller()
    
    if args.install_core:
        installer.install_core_dependencies()
    elif args.install_ai:
        installer.install_ai_dependencies()
    elif args.setup_ffmpeg:
        installer.download_ffmpeg()
    else:
        installer.run_full_setup()

if __name__ == "__main__":
    main()