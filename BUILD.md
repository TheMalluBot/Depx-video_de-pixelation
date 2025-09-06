# Build Instructions for Depixelate.exe

Comprehensive guide for building the Windows executable with all features including V1 multi-region support, temporal tracking, and neural enhancement capabilities.

## Prerequisites

1. **Python 3.10+ (64-bit)** - Required for building (3.11+ recommended)
2. **ffmpeg binaries** - Place in `ffmpeg_bin/ffmpeg.exe`
3. **Core Dependencies** - Install via requirements.txt
4. **Advanced Dependencies** - OpenCV, enhanced PyTorch features for V1 capabilities
5. **Hardware** - NVIDIA GPU recommended for neural enhancement features

## Step-by-Step Build Process

### 1. Setup Environment

#### Core Dependencies Installation:
```bash
# Install core dependencies
pip install -r requirements.txt

# Install build tool
pip install pyinstaller
```

#### Enhanced V1 Dependencies (Required for Advanced Features):
```bash
# OpenCV for temporal tracking and advanced image processing
pip install opencv-python>=4.5.0

# Enhanced PyTorch features for neural enhancement
pip install torchvision>=0.13.0
pip install torch>=1.12.0

# Additional ML dependencies for neural enhancement
pip install scikit-image>=0.19.0
pip install matplotlib>=3.5.0  # For visualization
```

#### Optional Performance Dependencies:
```bash
# NVIDIA CUDA support (if NVIDIA GPU available)
# Visit: https://pytorch.org/get-started/locally/
# Install CUDA-enabled PyTorch for significant speedup

# For development and testing
pip install pytest>=7.0.0
pip install pillow>=9.0.0  # Enhanced image processing
```

#### Verify Installation:
```bash
# Test core functionality
python -c "import PyQt5, torch, PIL; print('Core dependencies OK')"

# Test V1 advanced features
python -c "import cv2, torchvision; print('V1 advanced dependencies OK')"

# Test GPU acceleration (optional)
python -c "import torch; print(f'CUDA available: {torch.cuda.is_available()}')"
```

### 2. Prepare FFmpeg
```bash
# Download Windows ffmpeg from: https://www.gyan.dev/ffmpeg/builds/
# Extract and copy ffmpeg.exe to:
ffmpeg_bin/ffmpeg.exe
```

### 3. Build the EXE
```bash
# Run PyInstaller with the spec file
pyinstaller --noconfirm --onefile main.spec

# Output will be: dist/Depixelate.exe
```

### 4. Package for Distribution
The build creates:
- `dist/Depixelate.exe` - Main application
- `dist/ffmpeg.exe` - Bundled next to the EXE (automatic)

## Build Verification

### Expected Build Output:
- **EXE Size**: ~200-700MB (includes PyQt5, PyTorch, OpenCV, all dependencies)
- **Files Created**:
  - `dist/Depixelate.exe` - Main application 
  - `dist/ffmpeg.exe` - Bundled video processing engine
  - Both files must be distributed together

### Feature Testing:
```bash
# Launch GUI and verify core functionality
dist/Depixelate.exe

# Test V2 algorithm (should work immediately)
# Test V1 multi-region selection (requires "🎯 SELECT REGIONS" button)
# Verify cyberpunk theme and modern interface
```

### Performance Verification:
- **V2 Algorithm**: Should process automatically without user configuration
- **V1 Multi-Region**: Interactive region selector should launch properly
- **GPU Acceleration**: Check CUDA utilization during processing (if NVIDIA GPU present)
- **Memory Usage**: ~2-4GB RAM during processing (normal)

## Advanced Build Configuration

### Main.spec Modifications for V1 Features:
```python
# Add to hiddenimports in main.spec:
hiddenimports=[
    # Core dependencies
    'PIL', 'PIL._tkinter_finder', 'PIL._imaging',
    'torch', 'torchvision', 'PyQt5',
    
    # V1 Multi-region dependencies  
    'cv2', 'opencv-python',
    'numpy', 'scipy',
    
    # Neural enhancement dependencies
    'torch.nn', 'torchvision.transforms',
    'torch.cuda', 'torch.backends.cudnn',
    
    # Additional ML modules
    'skimage', 'matplotlib'
]
```

### Size Optimization Options:
```bash
# Reduce build size (removes some V1 advanced features)
pyinstaller --noconfirm --onefile main.spec --exclude-module matplotlib --exclude-module scipy

# Full build with all features (recommended)
pyinstaller --noconfirm --onefile main.spec
```

## Troubleshooting

### Build Issues:
- **Import Errors**: Check `main.spec` hiddenimports section for missing modules
- **OpenCV Issues**: Ensure `opencv-python` installed, not `opencv-contrib-python`
- **PyTorch CUDA**: CUDA build may increase size significantly (~1GB+)
- **Memory Issues**: Ensure 8GB+ RAM available during build process

### Runtime Issues:
- **FFmpeg Not Found**: Ensure `ffmpeg.exe` next to `Depixelate.exe`
- **V1 Features Missing**: Verify OpenCV and advanced dependencies installed before build
- **GPU Not Detected**: Install CUDA-enabled PyTorch for GPU acceleration
- **Slow Performance**: Check if CUDA is properly detected and utilized

### Dependency Conflicts:
```bash
# If experiencing conflicts, create clean environment:
python -m venv depx_build
depx_build\Scripts\activate
pip install -r requirements.txt
# ... follow build steps
```

### Testing Different Configurations:

#### Minimal Build (V2 Only):
```bash
# Skip V1 dependencies for smaller EXE
pip install PyQt5 torch torchvision pillow
pyinstaller --noconfirm --onefile main_minimal.spec
```

#### Full Build (All Features):
```bash
# Complete installation with all V1 advanced features
pip install -r requirements.txt
pip install opencv-python torchvision scikit-image matplotlib
pyinstaller --noconfirm --onefile main.spec
```

## Distribution Package

### Contents for End Users:
```
Depixelate_Distribution/
├── Depixelate.exe      # Main application (~200-700MB)
├── ffmpeg.exe          # Video processing engine (~50MB)
├── README.txt          # Quick start instructions
└── QUICKSTART.md       # Detailed user guide
```

### Testing Checklist:
- ✅ Launch GUI successfully
- ✅ V2 algorithm processes test video
- ✅ V1 region selector opens and functions
- ✅ Cyberpunk theme displays correctly
- ✅ Output WebM files created properly
- ✅ GPU acceleration works (if available)
- ✅ All advanced features accessible

**Build Time**: Expect 5-15 minutes for complete build with all dependencies.