#!/usr/bin/env python3
"""
Depx Git Repository Preparation Script

This script prepares the Depx project for Git/GitHub upload by:
- Cleaning up unnecessary files
- Organizing the repository structure
- Creating GitHub-specific files
- Providing upload instructions
"""

import os
import shutil
from pathlib import Path

def prepare_repository():
    """Prepare repository for Git upload"""
    
    project_root = Path(__file__).parent
    print("🚀 Preparing Depx for Git/GitHub upload...")
    
    # Files to remove from repository (but keep in local development)
    cleanup_items = [
        # Build artifacts
        'build/',
        'dist/', 
        '*.egg-info/',
        
        # Temporary files
        'ffmpeg_temp/',
        '__pycache__/',
        '*.pyc',
        '*.pyo',
        
        # Distribution packages (too large for git)
        'Depx-v1.0.0-Windows-Portable/',
        'Depx-v1.0.0-Windows-Portable.zip',
        
        # PyInstaller artifacts
        'main_clean.spec',
        'depx.spec',
        'depx_pro.spec',
        
        # Test outputs
        'test_output/',
        
        # Other temporary
        '.claude/',
    ]
    
    print("🧹 Cleaning up repository...")
    for item in cleanup_items:
        path = project_root / item
        if path.exists():
            if path.is_dir():
                print(f"   🗂️  Removing directory: {item}")
                shutil.rmtree(path)
            else:
                print(f"   📄 Removing file: {item}")
                path.unlink()
    
    # Create GitHub-specific files
    create_github_files(project_root)
    
    # Create example scripts
    create_examples(project_root)
    
    print("✅ Repository prepared for Git!")
    print_git_instructions()

def create_github_files(project_root):
    """Create GitHub-specific files"""
    
    print("📝 Creating GitHub files...")
    
    # Issue templates
    github_dir = project_root / ".github"
    issue_templates_dir = github_dir / "ISSUE_TEMPLATE"
    issue_templates_dir.mkdir(parents=True, exist_ok=True)
    
    # Bug report template
    bug_template = """---
name: Bug report
about: Create a report to help us improve Depx
title: '[BUG] '
labels: bug
assignees: ''
---

**Describe the bug**
A clear and concise description of what the bug is.

**To Reproduce**
Steps to reproduce the behavior:
1. Go to '...'
2. Click on '....'
3. See error

**Expected behavior**
A clear and concise description of what you expected to happen.

**Screenshots/Video**
If applicable, add screenshots or video to help explain your problem.

**System Information:**
 - OS: [e.g. Windows 10]
 - Python Version: [e.g. 3.11]
 - Depx Version: [e.g. 1.0.0]
 - GPU: [e.g. NVIDIA RTX 3070]

**Input File Details:**
 - File format: [e.g. MP4]
 - Resolution: [e.g. 1920x1080] 
 - Duration: [e.g. 2 minutes]
 - File size: [e.g. 100MB]

**Additional context**
Add any other context about the problem here.
"""
    
    with open(issue_templates_dir / "bug_report.md", "w") as f:
        f.write(bug_template)
    
    # Feature request template
    feature_template = """---
name: Feature request
about: Suggest an idea for Depx
title: '[FEATURE] '
labels: enhancement
assignees: ''
---

**Is your feature request related to a problem? Please describe.**
A clear and concise description of what the problem is.

**Describe the solution you'd like**
A clear and concise description of what you want to happen.

**Describe alternatives you've considered**
A clear and concise description of any alternative solutions.

**Additional context**
Add any other context or screenshots about the feature request here.
"""
    
    with open(issue_templates_dir / "feature_request.md", "w") as f:
        f.write(feature_template)
    
    # Contributing guidelines
    contributing = """# Contributing to Depx

Thank you for your interest in contributing to Depx! 🎉

## How to Contribute

### Reporting Bugs
1. Check existing issues first
2. Use the bug report template
3. Include system information and sample files if possible

### Requesting Features  
1. Check if the feature already exists or is planned
2. Use the feature request template
3. Describe your use case clearly

### Code Contributions
1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## Development Setup

```bash
git clone https://github.com/yourusername/depx.git
cd depx
pip install -r requirements.txt
python gui/main.py  # Test the application
```

## Coding Standards

- Follow PEP 8 for Python code
- Add comments for complex algorithms
- Include docstrings for functions
- Test your changes with different video formats

## Testing

- Run existing tests: `python -m pytest tests/`
- Test with different video formats and sizes
- Verify both V1 and V2 algorithms work

## Areas for Contribution

- 🐛 Bug fixes
- ⚡ Performance improvements  
- 🎨 UI/UX enhancements
- 📚 Documentation improvements
- 🧪 Additional test cases
- 🌐 Internationalization

## Questions?

Feel free to open an issue for any questions about contributing!
"""
    
    with open(project_root / "CONTRIBUTING.md", "w") as f:
        f.write(contributing)

def create_examples(project_root):
    """Create example usage scripts"""
    
    print("📝 Creating example scripts...")
    
    examples_dir = project_root / "examples"
    examples_dir.mkdir(exist_ok=True)
    
    # CLI usage example
    cli_example = """#!/usr/bin/env python3
\"\"\"
Example: Command-line batch processing with Depx

This script demonstrates how to use Depx for batch processing
multiple video files using the command-line interface.
\"\"\"

import os
import sys
from pathlib import Path
import subprocess

def batch_process_videos(input_dir, output_dir):
    \"\"\"Process all videos in a directory\"\"\"
    
    input_path = Path(input_dir)
    output_path = Path(output_dir)
    
    # Supported video formats
    video_extensions = ['.mp4', '.avi', '.mov', '.mkv', '.webm']
    
    # Find all video files
    video_files = []
    for ext in video_extensions:
        video_files.extend(input_path.glob(f'*{ext}'))
    
    if not video_files:
        print(f\"No video files found in {input_dir}\")
        return
    
    print(f\"Found {len(video_files)} video files to process...\")
    
    for i, video_file in enumerate(video_files, 1):
        print(f\"\\n[{i}/{len(video_files)}] Processing: {video_file.name}\")
        
        # Create output directory for this video
        video_output = output_path / video_file.stem
        video_output.mkdir(parents=True, exist_ok=True)
        
        # Run Depx CLI
        cmd = [
            sys.executable,
            'cli.py',
            '-i', str(video_file),
            '-o', str(video_output),
            '--fps', '30'
        ]
        
        try:
            subprocess.run(cmd, check=True)
            print(f\"✅ Completed: {video_file.name}\")
        except subprocess.CalledProcessError as e:
            print(f\"❌ Failed: {video_file.name} - {e}\")

if __name__ == \"__main__\":
    if len(sys.argv) != 3:
        print(\"Usage: python batch_example.py <input_dir> <output_dir>\")
        print(\"Example: python batch_example.py ./videos ./processed\")
        sys.exit(1)
    
    input_directory = sys.argv[1]
    output_directory = sys.argv[2]
    
    batch_process_videos(input_directory, output_directory)
\"\"\"
    
    with open(examples_dir / "batch_processing_example.py", "w") as f:
        f.write(cli_example)

def print_git_instructions():
    """Print Git upload instructions"""
    
    print("\nNext Steps - Git/GitHub Upload Instructions:")
    print("="*50)
    print("1. Initialize Git Repository:")
    print("   git init")
    print("   git add .")
    print('   git commit -m "Initial commit: Depx v1.0.0 - Advanced Video De-pixelation Tool"')
    print("")
    print("2. Create GitHub Repository:")
    print("   - Go to https://github.com/new")
    print('   - Repository name: "depx"')
    print('   - Description: "Advanced Video De-pixelation Tool with AI Enhancement"')
    print("   - Make it Public")
    print("   - Don't initialize with README (we have one)")
    print("")
    print("3. Connect and Push:")
    print("   git branch -M main")
    print("   git remote add origin https://github.com/yourusername/depx.git")
    print("   git push -u origin main")
    print("")
    print("4. Create First Release:")
    print("   - Go to your GitHub repository")
    print('   - Click "Releases" -> "Create a new release"')
    print('   - Tag: "v1.0.0"')
    print('   - Title: "Depx v1.0.0 - Initial Release"')
    print("   - Upload ZIP: Depx-v1.0.0-Windows-Portable.zip")
    print("   - Copy-paste content from CHANGELOG.md as release notes")
    print("")
    print("Distribution Files Ready:")
    print("- Source code: Ready for Git")
    print("- Windows Package: Depx-v1.0.0-Windows-Portable.zip (387.7 MB)")
    print("- Documentation: Complete")
    print("")
    print("Your project is ready for the world!")

if __name__ == "__main__":
    prepare_repository()
