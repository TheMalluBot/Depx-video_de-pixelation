#!/usr/bin/env python
"""
Depx Professional - Windows Launcher
Advanced launcher with auto-update, crash reporting, and system checks
"""

import sys
import os
import json
import subprocess
import threading
import time
import hashlib
import tempfile
import zipfile
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any
import urllib.request
import urllib.error

# Try importing Windows-specific modules
try:
    import winreg
    import ctypes
    from ctypes import wintypes
    import win32api
    import win32con
    import win32gui
    import win32process
    WINDOWS_FEATURES = True
except ImportError:
    WINDOWS_FEATURES = False

# Application constants
APP_NAME = "Depx Professional"
APP_VERSION = "2.0.0"
UPDATE_URL = "https://api.depx.io/updates/check"
DOWNLOAD_URL = "https://depx.io/downloads/latest"
CRASH_REPORT_URL = "https://api.depx.io/crash-reports"

class WindowsSystemCheck:
    """Check Windows system requirements"""
    
    @staticmethod
    def get_windows_version():
        """Get Windows version information"""
        try:
            import platform
            version = platform.version()
            release = platform.release()
            build = platform.win32_ver()[1]
            return f"Windows {release} (Build {build})"
        except:
            return "Unknown Windows version"
    
    @staticmethod
    def check_requirements() -> Dict[str, bool]:
        """Check system requirements"""
        requirements = {
            'windows_version': False,
            'python_version': False,
            'memory': False,
            'disk_space': False,
            'gpu': False,
            'ffmpeg': False,
            'vcredist': False,
            'dotnet': False
        }
        
        # Check Windows version (Windows 10 or later)
        try:
            import platform
            version = platform.win32_ver()[1]
            build = int(version.split('.')[2]) if '.' in version else 0
            requirements['windows_version'] = build >= 10240  # Windows 10 minimum
        except:
            pass
        
        # Check Python version
        requirements['python_version'] = sys.version_info >= (3, 10)
        
        # Check memory (8GB minimum)
        try:
            import psutil
            memory_gb = psutil.virtual_memory().total / (1024**3)
            requirements['memory'] = memory_gb >= 8
        except:
            pass
        
        # Check disk space (2GB minimum)
        try:
            import shutil
            stat = shutil.disk_usage(Path.home())
            free_gb = stat.free / (1024**3)
            requirements['disk_space'] = free_gb >= 2
        except:
            pass
        
        # Check GPU
        try:
            import torch
            requirements['gpu'] = torch.cuda.is_available()
        except:
            requirements['gpu'] = False
        
        # Check FFmpeg
        requirements['ffmpeg'] = shutil.which('ffmpeg') is not None or \
                                 Path('ffmpeg_bin/ffmpeg.exe').exists()
        
        # Check Visual C++ Redistributables
        if WINDOWS_FEATURES:
            try:
                key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                   r"SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64")
                winreg.CloseKey(key)
                requirements['vcredist'] = True
            except:
                requirements['vcredist'] = False
        
        # Check .NET Framework
        if WINDOWS_FEATURES:
            try:
                key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                   r"SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full")
                winreg.CloseKey(key)
                requirements['dotnet'] = True
            except:
                requirements['dotnet'] = False
        
        return requirements

class AutoUpdater:
    """Handle automatic updates"""
    
    def __init__(self):
        self.update_dir = Path.home() / ".depx" / "updates"
        self.update_dir.mkdir(parents=True, exist_ok=True)
    
    def check_for_updates(self) -> Optional[Dict[str, Any]]:
        """Check if updates are available"""
        try:
            # Create request with version info
            data = json.dumps({
                'current_version': APP_VERSION,
                'platform': 'windows',
                'arch': 'x64'
            }).encode('utf-8')
            
            req = urllib.request.Request(
                UPDATE_URL,
                data=data,
                headers={'Content-Type': 'application/json'}
            )
            
            # Send request
            with urllib.request.urlopen(req, timeout=10) as response:
                update_info = json.loads(response.read().decode())
                
                if update_info.get('update_available'):
                    return update_info
        except:
            pass
        
        return None
    
    def download_update(self, update_info: Dict[str, Any], progress_callback=None) -> Optional[Path]:
        """Download update package"""
        try:
            download_url = update_info.get('download_url', DOWNLOAD_URL)
            file_size = update_info.get('file_size', 0)
            checksum = update_info.get('checksum')
            
            # Download to temp file
            temp_file = self.update_dir / f"update_{update_info['version']}.zip"
            
            # Download with progress
            def download_hook(block_num, block_size, total_size):
                if progress_callback:
                    downloaded = block_num * block_size
                    progress = min(100, int(downloaded * 100 / total_size))
                    progress_callback(progress)
            
            urllib.request.urlretrieve(download_url, temp_file, download_hook)
            
            # Verify checksum
            if checksum and not self.verify_checksum(temp_file, checksum):
                temp_file.unlink()
                return None
            
            return temp_file
        except:
            return None
    
    def verify_checksum(self, file_path: Path, expected_checksum: str) -> bool:
        """Verify file checksum"""
        sha256 = hashlib.sha256()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b''):
                sha256.update(chunk)
        return sha256.hexdigest() == expected_checksum
    
    def install_update(self, update_file: Path) -> bool:
        """Install downloaded update"""
        try:
            # Extract update
            extract_dir = self.update_dir / "extract"
            extract_dir.mkdir(exist_ok=True)
            
            with zipfile.ZipFile(update_file, 'r') as zip_ref:
                zip_ref.extractall(extract_dir)
            
            # Create update script
            update_script = self.update_dir / "update.bat"
            with open(update_script, 'w') as f:
                f.write(f"""@echo off
                timeout /t 2 /nobreak > nul
                xcopy /Y /E /I "{extract_dir}\\*" "{Path.cwd()}"
                rmdir /S /Q "{extract_dir}"
                del "{update_file}"
                start "" "{Path.cwd() / 'Depx.exe'}"
                del "%~f0"
                """)
            
            # Run update script
            subprocess.Popen(str(update_script), shell=True)
            return True
        except:
            return False

class CrashReporter:
    """Handle crash reporting"""
    
    @staticmethod
    def send_crash_report(exception: Exception, traceback_str: str):
        """Send crash report to server"""
        try:
            report = {
                'timestamp': datetime.now().isoformat(),
                'version': APP_VERSION,
                'platform': WindowsSystemCheck.get_windows_version(),
                'exception': str(exception),
                'traceback': traceback_str,
                'system_info': WindowsSystemCheck.check_requirements()
            }
            
            data = json.dumps(report).encode('utf-8')
            req = urllib.request.Request(
                CRASH_REPORT_URL,
                data=data,
                headers={'Content-Type': 'application/json'}
            )
            
            urllib.request.urlopen(req, timeout=5)
        except:
            pass

class SplashScreen:
    """Windows native splash screen"""
    
    def __init__(self):
        self.hwnd = None
        self.thread = None
        
    def show(self):
        """Show splash screen"""
        if not WINDOWS_FEATURES:
            return
        
        def create_window():
            # Window class
            wc = win32gui.WNDCLASS()
            wc.lpfnWndProc = self.wnd_proc
            wc.lpszClassName = 'DepxSplash'
            wc.hbrBackground = win32gui.GetStockObject(win32con.WHITE_BRUSH)
            
            # Register class
            win32gui.RegisterClass(wc)
            
            # Create window
            self.hwnd = win32gui.CreateWindow(
                'DepxSplash',
                'Depx Professional',
                win32con.WS_POPUP | win32con.WS_VISIBLE,
                0, 0, 600, 400,
                0, 0, 0, None
            )
            
            # Center window
            self.center_window()
            
            # Message loop
            win32gui.PumpMessages()
        
        self.thread = threading.Thread(target=create_window)
        self.thread.daemon = True
        self.thread.start()
    
    def wnd_proc(self, hwnd, msg, wparam, lparam):
        """Window procedure"""
        if msg == win32con.WM_PAINT:
            hdc, ps = win32gui.BeginPaint(hwnd)
            
            # Draw logo and text
            rect = win32gui.GetClientRect(hwnd)
            win32gui.DrawText(
                hdc,
                'Depx Professional\n\nLoading...',
                -1,
                rect,
                win32con.DT_CENTER | win32con.DT_VCENTER
            )
            
            win32gui.EndPaint(hwnd, ps)
        
        elif msg == win32con.WM_DESTROY:
            win32gui.PostQuitMessage(0)
        
        return win32gui.DefWindowProc(hwnd, msg, wparam, lparam)
    
    def center_window(self):
        """Center window on screen"""
        if self.hwnd:
            # Get screen dimensions
            screen_width = win32api.GetSystemMetrics(0)
            screen_height = win32api.GetSystemMetrics(1)
            
            # Get window dimensions
            rect = win32gui.GetWindowRect(self.hwnd)
            width = rect[2] - rect[0]
            height = rect[3] - rect[1]
            
            # Calculate position
            x = (screen_width - width) // 2
            y = (screen_height - height) // 2
            
            # Move window
            win32gui.SetWindowPos(
                self.hwnd, 0, x, y, 0, 0,
                win32con.SWP_NOSIZE | win32con.SWP_NOZORDER
            )
    
    def close(self):
        """Close splash screen"""
        if self.hwnd:
            win32gui.PostMessage(self.hwnd, win32con.WM_CLOSE, 0, 0)

class DepxLauncher:
    """Main launcher class"""
    
    def __init__(self):
        self.splash = None
        self.settings_file = Path.home() / ".depx" / "launcher_settings.json"
        self.settings = self.load_settings()
    
    def load_settings(self) -> dict:
        """Load launcher settings"""
        if self.settings_file.exists():
            try:
                with open(self.settings_file) as f:
                    return json.load(f)
            except:
                pass
        
        return {
            'check_updates': True,
            'auto_install_updates': False,
            'send_crash_reports': True,
            'show_splash': True,
            'gpu_acceleration': True
        }
    
    def save_settings(self):
        """Save launcher settings"""
        self.settings_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.settings_file, 'w') as f:
            json.dump(self.settings, f, indent=2)
    
    def run(self):
        """Run the launcher"""
        try:
            # Show splash screen
            if self.settings.get('show_splash') and WINDOWS_FEATURES:
                self.splash = SplashScreen()
                self.splash.show()
                time.sleep(2)  # Show for 2 seconds
            
            # Check system requirements
            print("Checking system requirements...")
            requirements = WindowsSystemCheck.check_requirements()
            
            missing = [k for k, v in requirements.items() if not v and k != 'gpu']
            if missing:
                self.show_requirements_dialog(requirements)
            
            # Check for updates
            if self.settings.get('check_updates'):
                print("Checking for updates...")
                updater = AutoUpdater()
                update_info = updater.check_for_updates()
                
                if update_info:
                    if self.show_update_dialog(update_info):
                        print(f"Downloading update {update_info['version']}...")
                        update_file = updater.download_update(update_info)
                        
                        if update_file:
                            print("Installing update...")
                            if updater.install_update(update_file):
                                print("Update will be installed after restart")
                                sys.exit(0)
            
            # Close splash screen
            if self.splash:
                self.splash.close()
            
            # Launch main application
            self.launch_main_app()
            
        except Exception as e:
            # Handle crash
            if self.settings.get('send_crash_reports'):
                import traceback
                CrashReporter.send_crash_report(e, traceback.format_exc())
            
            # Show error dialog
            self.show_error_dialog(str(e))
            sys.exit(1)
    
    def launch_main_app(self):
        """Launch the main application"""
        # Determine which GUI to launch
        if Path('gui/main_windows_pro.py').exists():
            # Launch professional Windows GUI
            print("Launching Depx Professional...")
            subprocess.run([sys.executable, 'gui/main_windows_pro.py'])
        elif Path('Depx.exe').exists():
            # Launch compiled executable
            print("Launching Depx Professional...")
            subprocess.run(['Depx.exe'])
        else:
            # Fallback to enhanced GUI
            print("Launching Depx Enhanced...")
            subprocess.run([sys.executable, 'gui/main_enhanced.py'])
    
    def show_requirements_dialog(self, requirements: dict):
        """Show system requirements dialog"""
        try:
            import tkinter as tk
            from tkinter import messagebox
            
            root = tk.Tk()
            root.withdraw()
            
            message = "System Requirements Check:\n\n"
            for req, passed in requirements.items():
                status = "✓" if passed else "✗"
                message += f"{status} {req.replace('_', ' ').title()}\n"
            
            message += "\nSome requirements are not met. Continue anyway?"
            
            result = messagebox.askyesno("System Requirements", message)
            root.destroy()
            
            if not result:
                sys.exit(0)
        except:
            pass
    
    def show_update_dialog(self, update_info: dict) -> bool:
        """Show update available dialog"""
        try:
            import tkinter as tk
            from tkinter import messagebox
            
            root = tk.Tk()
            root.withdraw()
            
            message = f"Update Available!\n\n"
            message += f"Current version: {APP_VERSION}\n"
            message += f"New version: {update_info['version']}\n\n"
            message += f"Changes:\n{update_info.get('changelog', 'Bug fixes and improvements')}\n\n"
            message += "Do you want to download and install the update?"
            
            result = messagebox.askyesno("Update Available", message)
            root.destroy()
            
            return result
        except:
            return False
    
    def show_error_dialog(self, error_message: str):
        """Show error dialog"""
        try:
            import tkinter as tk
            from tkinter import messagebox
            
            root = tk.Tk()
            root.withdraw()
            
            messagebox.showerror("Depx Professional - Error", error_message)
            root.destroy()
        except:
            print(f"Error: {error_message}")

def main():
    """Main entry point"""
    launcher = DepxLauncher()
    launcher.run()

if __name__ == "__main__":
    main()
