# FFmpeg Setup for Depx

Depx requires FFmpeg for video processing. Since FFmpeg binaries are too large for GitHub (>100MB), you need to download them separately.

## Automatic Setup (Recommended)

Run the launcher script, which will automatically download FFmpeg:

```batch
Launch_Depx.bat
```

The launcher will:
1. Check for existing FFmpeg installation
2. Download FFmpeg if not found (≈180MB)
3. Extract it to the correct location
4. Launch the Depx GUI

## Manual Setup

If you prefer to set up FFmpeg manually:

1. **Download FFmpeg:**
   - Visit: https://www.gyan.dev/ffmpeg/builds/
   - Download: `ffmpeg-master-latest-win64-gpl.zip`

2. **Extract and Copy:**
   ```batch
   # Extract the downloaded ZIP
   # Copy ffmpeg.exe to: Depx/ffmpeg_bin/ffmpeg.exe
   ```

3. **Verify Installation:**
   ```batch
   ffmpeg_bin\ffmpeg.exe -version
   ```

## Using System FFmpeg

If you have FFmpeg installed system-wide:

1. Edit `cli.py` and `gui/main.py`
2. Change `ffmpeg_bin/ffmpeg.exe` to just `ffmpeg`

## Troubleshooting

- **Permission Denied**: Run as administrator
- **Download Fails**: Check internet connection, try manual download
- **Path Issues**: Ensure FFmpeg is in `ffmpeg_bin/ffmpeg.exe`

## Why FFmpeg is Excluded

FFmpeg binaries (~164MB) exceed GitHub's file size limits (100MB). The launcher automatically handles download and setup for the best user experience.
