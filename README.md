# Depx - Advanced Video De-pixelation Tool

An AI-powered video enhancement tool that removes pixelation and improves video quality using advanced algorithms.

## Features

- Advanced video de-pixelation using AI algorithms
- Support for multiple video formats
- Real-time processing with progress tracking
- User-friendly interface
- FFmpeg integration for video processing

## Requirements

### FFmpeg Binaries

Place Windows ffmpeg binaries here for bundling with the EXE:

Required:
- `ffmpeg.exe` - Main ffmpeg binary for video processing

Optional:
- `ffprobe.exe` - For video information (not currently used but can be bundled)

## Download Instructions

1. Download ffmpeg Windows build from: https://www.gyan.dev/ffmpeg/builds/
2. Extract the archive
3. Copy `ffmpeg.exe` (and optionally `ffprobe.exe`) from the `bin/` folder to this directory
4. The build process will automatically bundle these with the EXE

## Note

The ffmpeg binaries will be placed next to `Depixelate.exe` when the application is built and distributed.
