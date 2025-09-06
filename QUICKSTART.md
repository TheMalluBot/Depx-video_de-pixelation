# Quick Start Guide - Depixelate

Get started with video depixelation in minutes! This guide covers the essential steps to process your first pixelated video.

## 🚀 **For End Users (Recommended)**

### Step 1: Download & Setup
1. **Get the Application**: Download the `Depixelate.exe` distribution folder
2. **Verify Files**: Ensure both files are in the same directory:
   - `Depixelate.exe` (~200-500MB)
   - `ffmpeg.exe` (video processing engine)
3. **Launch**: Double-click `Depixelate.exe`

### Step 2: Choose Your Method
**New users**: Start with **V2 - Neural Auto-Detection** (default)
- ✅ Fully automatic - no configuration needed
- ✅ Works for most pixelated videos
- ✅ Fast processing

**Advanced users**: Try **V1 - Multi-Region Manual Selection** for:
- ✅ Multiple pixelated areas in one video
- ✅ Complex scenarios requiring precision control
- ✅ Maximum quality potential

### Step 3: Process Your Video

#### V2 Auto-Detection (Beginner-Friendly):
1. **Input Video**: Click "📁 SELECT VIDEO" → choose your pixelated video
2. **Output Directory**: Click "📂 OUTPUT DIR" → choose where to save results
3. **Frame Rate**: Leave default 30fps (adjust if needed: 1-240 range)
4. **Process**: Click "🔓 INITIATE DECRYPTION"
5. **Wait**: Processing takes 2-15 minutes depending on video length
6. **Results**: Find `output.webm` in your chosen directory

#### V1 Multi-Region (Advanced):
1. **Switch Method**: Select "V1 - Multi-Region Manual Selection" from dropdown
2. **Region Selection**: Click "🎯 SELECT REGIONS"
   - Load a representative frame from your video
   - Click and drag to draw rectangles around pixelated areas
   - Configure each region (optional)
   - Save preset for reuse (optional)
3. **Process**: Return to main GUI and follow V2 steps above
4. **Results**: Individual results per region + combined visualization

## 🛠️ **For Developers**

### Prerequisites
- Python 3.10+ (64-bit)
- Git (for cloning repository)

### Quick Setup
```bash
# Clone repository
git clone [repository-url]
cd Depx

# Install dependencies
pip install -r requirements.txt

# Download FFmpeg
# Visit: https://www.gyan.dev/ffmpeg/builds/
# Extract ffmpeg.exe to: ffmpeg_bin/ffmpeg.exe

# Run from source
python gui/main.py
```

### Command Line Usage
```bash
# Basic processing
python cli.py -i video.webm -o output_folder

# Custom settings
python cli.py -i video.webv -o output_folder --fps 60 --scene-threshold 0.0005
```

## 📋 **Troubleshooting Quick Fixes**

### Problem: "FFmpeg not found"
**Solution**: 
- For EXE: Ensure `ffmpeg.exe` is next to `Depixelate.exe`
- For source: Place `ffmpeg.exe` in `ffmpeg_bin/` folder

### Problem: Poor/empty output
**Solutions**:
- Try lower scene threshold: `--scene-threshold 0.0005`
- Verify video has sufficient pixelated window movement
- Check input video quality (higher resolution = better results)

### Problem: Application crashes
**Solutions**:
- Ensure both `Depixelate.exe` and `ffmpeg.exe` are present
- Check available RAM (8GB+ recommended for large videos)
- Try smaller video files first

### Problem: Slow processing
**Solutions**:
- **GPU**: NVIDIA CUDA automatically used if available
- **Testing**: Use higher scene threshold (0.01) for quick tests
- **Final**: Lower threshold (0.001) for final high-quality runs

## 🎯 **Expected Results**

### What to expect:
- **Processing Time**: 2-15 minutes for typical videos
- **Output Format**: WebM video file with VP9 compression
- **Quality**: Depends on input video movement and resolution
- **Debug Files**: Comprehensive processing visualization in subfolders

### File Structure After Processing:
```
your_output_folder/
├── output.webm          # Final reconstructed video
├── frames/              # Extracted key frames
├── frames_detected/     # Window detection visualization  
├── mosaics/            # Mosaic grid analysis
├── accumulated/        # Pixel accumulation results
└── (V1 only) Region_X_final.png  # Per-region results
```

## 🚀 **Next Steps**

### After your first successful run:
1. **Experiment**: Try different scene thresholds for quality vs speed
2. **V1 Advanced**: Explore multi-region selection for complex videos
3. **Batch Processing**: Process multiple similar videos with same settings
4. **Documentation**: Read detailed guides:
   - [V1 Multi-Region Workflow](V1_MULTI_REGION_WORKFLOW.md)
   - [Advanced Features Roadmap](V1_ADVANCED_FEATURES_ROADMAP.md)
   - [Technical Algorithm Details](ALGORITHM_DESCRIPTION.md)

### Need Help?
- **Build Issues**: See [BUILD.md](BUILD.md) for detailed instructions
- **UI Guide**: See [UI_IMPROVEMENTS.md](UI_IMPROVEMENTS.md) for interface details
- **Advanced Features**: See [V1_IMPLEMENTATION_SUMMARY.md](V1_IMPLEMENTATION_SUMMARY.md)

---

**🎉 Congratulations!** You've successfully depixelated your first video. The algorithm works by analyzing pixel movement across video frames to reconstruct the original content behind pixelated regions.