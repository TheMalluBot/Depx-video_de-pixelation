#!/usr/bin/env python3
"""
Depx Smart Launcher
Automatically detects and installs missing dependencies, then launches the application
"""

import sys
import os
import subprocess
from pathlib import Path

def check_and_install_dependencies():
    """Check for missing dependencies and install them"""
    print("🔍 Checking Depx dependencies...")
    
    missing_core = []
    missing_ai = []
    
    # Check core dependencies
    core_deps = {
        'PyQt5': 'PyQt5',
        'PIL': 'pillow', 
        'cv2': 'opencv-python',
        'numpy': 'numpy'
    }
    
    for module, package in core_deps.items():
        try:
            __import__(module)
            print(f"✅ {module} - Available")
        except ImportError:
            print(f"❌ {module} - Missing")
            missing_core.append(package)
    
    # Check AI dependencies
    ai_deps = {
        'torch': 'torch',
        'torchvision': 'torchvision'
    }
    
    for module, package in ai_deps.items():
        try:
            __import__(module)
            print(f"✅ {module} - Available")
        except ImportError:
            print(f"⚠️ {module} - Missing (AI features limited)")
            missing_ai.append(package)
    
    # Install missing core dependencies
    if missing_core:
        print(f"\n🔧 Installing missing core dependencies: {', '.join(missing_core)}")
        try:
            subprocess.run([
                sys.executable, "-m", "pip", "install"
            ] + missing_core, check=True)
            print("✅ Core dependencies installed successfully")
        except subprocess.CalledProcessError:
            print("❌ Failed to install core dependencies")
            return False
    
    # Try to install AI dependencies
    if missing_ai:
        print(f"\n🧠 Installing AI dependencies: {', '.join(missing_ai)}")
        try:
            if 'torch' in missing_ai:
                # Install PyTorch CPU version for compatibility
                subprocess.run([
                    sys.executable, "-m", "pip", "install", 
                    "torch", "torchvision", "--index-url", 
                    "https://download.pytorch.org/whl/cpu"
                ], check=True, timeout=300)
            else:
                subprocess.run([
                    sys.executable, "-m", "pip", "install"
                ] + missing_ai, check=True)
            print("✅ AI dependencies installed successfully")
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            print("⚠️ AI dependencies installation failed - continuing with limited features")
    
    return True

def setup_ffmpeg():
    """Setup FFmpeg if not available"""
    print("\n🎬 Checking FFmpeg...")
    
    # Check if FFmpeg is available
    import shutil
    if shutil.which('ffmpeg'):
        print("✅ FFmpeg found in PATH")
        return True
    
    # Check bundled FFmpeg
    project_root = Path(__file__).parent
    ffmpeg_exe = project_root / "ffmpeg_bin" / "ffmpeg.exe"
    
    if ffmpeg_exe.exists():
        print("✅ Bundled FFmpeg available")
        return True
    
    # Try to run auto-installer for FFmpeg
    auto_installer = project_root / "auto_installer.py"
    if auto_installer.exists():
        print("📥 Setting up FFmpeg automatically...")
        try:
            subprocess.run([
                sys.executable, str(auto_installer), "--setup-ffmpeg"
            ], check=True, timeout=600)
            return True
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            print("⚠️ FFmpeg auto-setup failed - video processing will be limited")
    
    return False

def launch_application():
    """Launch the main application"""
    print("\n🚀 Launching Depx Professional...")
    
    project_root = Path(__file__).parent
    
    # Try to launch executable first
    exe_path = project_root / "dist" / "Depx.exe"
    if exe_path.exists():
        print("   → Launching built executable")
        subprocess.run([str(exe_path)], check=False)
        return
    
    # Fallback to Python GUI
    gui_main = project_root / "gui" / "main.py"
    if gui_main.exists():
        print("   → Launching from source")
        subprocess.run([sys.executable, str(gui_main)], check=False)
        return
    
    # Try enhanced GUI
    gui_enhanced = project_root / "gui" / "main_enhanced.py"
    if gui_enhanced.exists():
        print("   → Launching enhanced GUI from source")
        subprocess.run([sys.executable, str(gui_enhanced)], check=False)
        return
    
    print("❌ Could not find application to launch")

def main():
    """Main launcher function"""
    print("🎯 Depx Professional Launcher")
    print("=" * 40)
    
    # Check Python version
    if sys.version_info < (3, 10):
        print(f"❌ Python 3.10+ required. Current: {sys.version_info.major}.{sys.version_info.minor}")
        input("Press Enter to exit...")
        return
    
    try:
        # Step 1: Check and install dependencies
        if not check_and_install_dependencies():
            print("❌ Failed to install required dependencies")
            input("Press Enter to exit...")
            return
        
        # Step 2: Setup FFmpeg
        setup_ffmpeg()
        
        # Step 3: Launch application
        launch_application()
        
    except KeyboardInterrupt:
        print("\n⚠️ Setup interrupted by user")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        input("Press Enter to exit...")

if __name__ == "__main__":
    main()