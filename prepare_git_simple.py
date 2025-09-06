#!/usr/bin/env python3
"""Simple Git preparation script"""

import os
import shutil
from pathlib import Path

def cleanup_for_git():
    """Clean up files for Git upload"""
    project_root = Path(__file__).parent
    print("Cleaning up repository for Git...")
    
    # Remove build artifacts
    cleanup_items = [
        'Depx-v1.0.0-Windows-Portable/',
        'Depx-v1.0.0-Windows-Portable.zip', 
        '__pycache__/',
        'build/',
        'dist/',
        '.claude/',
    ]
    
    for item in cleanup_items:
        path = project_root / item
        if path.exists():
            if path.is_dir():
                shutil.rmtree(path)
                print(f"Removed: {item}")
            else:
                path.unlink()
                print(f"Removed: {item}")
    
    print("Repository cleaned for Git upload!")
    print()
    print("Next steps:")
    print("1. git init")
    print("2. git add .")
    print('3. git commit -m "Initial commit"')
    print("4. Create GitHub repo and push")
    print("5. Create release with Windows ZIP package")

if __name__ == "__main__":
    cleanup_for_git()
