# Depixelate - Technical Algorithm Description

## Core Concept
The Windows application restores pixelated content by analyzing multiple frames of a video where a pixelated window moves across the screen. As the window moves, different parts of the original content become visible through the pixelation pattern, similar to looking through a fence with small holes that reveals different portions of what's behind.

## Technical Process

### 1. Frame Extraction
- Uses bundled FFmpeg (Windows) to extract key frames from video based on scene detection
- Scene threshold of 0.001 (configurable via CLI) determines frame selection sensitivity
- Only extracts frames where significant changes occur to reduce processing time
- Command: `ffmpeg -i input.video -filter_complex "select=bitor(gt(scene\,0.001)\,eq(n\,0))" -vsync drop frames/%04d.png`
- Saves frames as PNG files in the project's `frames/` folder

### 2. Window Detection Algorithms

**V1 (Legacy Algorithm)**
- Automatic detection using hardcoded mosaic parameters
- Uses same computer vision approach as V2 but with different constants
- Processes frames sequentially without user interaction
- Located in `de-pixelate_gaV-O6NPWrI/v1/demosaic.py`

**V2 (Current Algorithm)**
- **Automatic detection only** - no manual user interaction
- Uses PyTorch-based computer vision techniques to detect pixelated windows:
  - Applies threshold filter (`< 45/255`) to isolate dark pixelated regions
  - Uses convolution kernels to detect horizontal and vertical edges
  - Pattern matching with predefined templates to identify mosaic boundaries
  - Calculates mosaic grid offset positions automatically
- Places red marker pixels at detected window positions for debugging
- Saves detection results to `frames_detected/` folder

### 3. Content Accumulation
- For each detected frame, samples pixels from the center of each pixelated cell
- Uses hardcoded mosaic cell size: `(730/29, 1763/70)` pixels
- Maps sampled pixels to their corresponding positions in the original content space
- Accumulates all sampled pixels using additive blending: `gframe = gframe + f32 * mask`
- Progressive accumulation - more frames reveal more of the original content

### 4. Content Reconstruction
- **Gap Filling**: Uses PyTorch's `F.avg_pool2d()` with 3x3 kernel for simple interpolation
- **Iterative Growth**: Repeatedly fills empty pixels using average of neighboring pixels
- **Process**: `grow = grow + empty_mask * F.avg_pool2d(grow, 3, 1, 1)`
- **Normalization**: Divides by alpha channel to handle transparency
- **Output**: Saves reconstructed frames to `accumulated/` folder as PNG files

### 5. Video Export
- **Format**: WebM only (VP9 codec) - no MP4 support
- **FFmpeg Command**: `ffmpeg -framerate [fps] -i accumulated/%04d.png -c:v libvpx-vp9 -crf 30 -b:v 0 -an output.webm`
- **Quality**: CRF 30 (constant rate factor) for good compression
- **Frame Rate**: User configurable (default 30fps), validated range 1-240fps
- Uses bundled Windows ffmpeg.exe for encoding

## V1 vs V2 Differences
- **V1**: Legacy algorithm with different mosaic detection constants
- **V2**: Current algorithm with improved edge detection
- **Both are automatic** - neither requires manual user input
- V2 is the default used by the Windows GUI and CLI

## GPU Acceleration (Limited)
- **PyTorch CUDA**: If NVIDIA GPU available, uses CUDA for tensor operations only
- **Precision**: float16 on GPU, float32 on CPU for numerical stability  
- **Video Processing**: FFmpeg uses CPU encoding/decoding (no NVENC/NVDEC)
- **Benefit**: Faster tensor math during window detection and accumulation phases
- **Fallback**: Automatically uses CPU if CUDA unavailable

## Key Algorithms

### Scene Detection
- FFmpeg's built-in scene detection with configurable threshold
- `select=bitor(gt(scene\,0.001)\,eq(n\,0))` filter
- Balances between capturing sufficient frames and avoiding redundancy

### Edge Detection (V2)
- Threshold-based binary conversion: `frame < (45/255)`
- Convolution with predefined 3x3 kernels for horizontal/vertical patterns
- Pattern templates: `(0,0,0,1,1,1,0,0,0)` and `(0,1,0,0,1,0,0,1,0)`
- Calculates pattern differences to identify mosaic grid boundaries

### Pixel Accumulation  
- Samples from mosaic cell centers using hardcoded grid spacing
- Additive accumulation in floating-point precision
- Maintains running sum across all processed frames
- Creates binary mask for valid pixel positions

### Gap Reconstruction
- Single-method approach using average pooling
- Iterative process until no empty pixels remain
- Simple but effective for regular mosaic patterns

## Windows Deployment
- **Executable**: `Depixelate.exe` (PyInstaller-built)
- **Dependencies**: Bundled PyQt5, PyTorch, Pillow, FFmpeg
- **FFmpeg**: Included as `ffmpeg.exe` alongside main executable
- **Size**: ~200-500MB (includes all dependencies)
- **Requirements**: Windows 10/11 64-bit, no additional installs needed

## Performance Considerations
- **GPU**: CUDA acceleration for tensor operations when available
- **Memory**: Float16 on GPU, float32 on CPU to balance speed/accuracy
- **Processing Time**: Depends on video length, frame count, and resolution
- **Scene Threshold**: Lower values = more frames = better quality + longer processing

## Quality Factors
1. **Number of frames processed** (more frames = better reconstruction)
2. **Consistency of automatic window detection** 
3. **Quality and resolution of input video**
4. **Amount of movement in the pixelated window**
5. **Mosaic cell size relative to content detail**

This algorithm effectively reverses pixelation by leveraging temporal movement across multiple video frames, gradually reconstructing the original hidden content through pixel accumulation and simple interpolation techniques.