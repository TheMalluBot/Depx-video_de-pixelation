import sys
import subprocess
from pathlib import Path
import argparse

# Reuse ffmpeg resolution logic similar to GUI
def resolve_bundled_ffmpeg():
    try:
        if getattr(sys, 'frozen', False):
            # When frozen by PyInstaller, binaries are placed next to the executable
            exe_dir = Path(sys.executable).parent
            candidates = [
                exe_dir / "ffmpeg.exe",
                exe_dir / "ffprobe.exe",  # optional
                exe_dir / "ffmpeg",       # *nix name
            ]
        else:
            # Source mode: prefer project_root/ffmpeg_bin/ffmpeg.exe
            project_root = Path(__file__).resolve().parent
            candidates = [
                project_root / "ffmpeg_bin" / "ffmpeg.exe",
                project_root / "ffmpeg_bin" / "ffmpeg",  # *nix
            ]
        for c in candidates:
            if c.exists():
                return str(c)
    except Exception:
        pass
    # Fallback to PATH
    from shutil import which
    return which("ffmpeg")

def run_cmd(args, cwd=None):
    subprocess.run(args, check=True, cwd=cwd)

def extract_frames(ffmpeg_path: str, input_video: Path, frames_dir: Path, scene_threshold: str = "0.001"):
    frames_dir.mkdir(parents=True, exist_ok=True)
    run_cmd([
        ffmpeg_path,
        "-i", str(input_video),
        "-filter_complex", f"select=bitor(gt(scene\\,{scene_threshold})\\,eq(n\\,0))",
        "-vsync", "drop",
        str(frames_dir / "%04d.png"),
    ])

def run_demosaic_v2(output_root: Path):
    # Run the existing processing script with cwd so it uses frames/windows/mosaics/accumulated under output_root
    project_root = Path(__file__).resolve().parent
    demosaic_script = project_root / "de-pixelate_gaV-O6NPWrI" / "v2" / "demosaic.py"
    if not demosaic_script.exists():
        print(f"Demosaic script not found at: {demosaic_script}", file=sys.stderr)
        sys.exit(4)
    run_cmd([sys.executable, str(demosaic_script)], cwd=str(output_root))

def encode_video(ffmpeg_path: str, accumulated_dir: Path, output_video: Path, fps: int):
    output_video.parent.mkdir(parents=True, exist_ok=True)
    run_cmd([
        ffmpeg_path,
        "-framerate", str(fps),
        "-i", str(accumulated_dir / "%04d.png"),
        "-c:v", "mpeg2video",
        "-q:v", "3",
        "-b:v", "8000k",
        "-an",
        "-f", "mpegts",
        str(output_video),
    ])

def main():
    parser = argparse.ArgumentParser(description="CLI pipeline for de-pixelate processing (headless).")
    parser.add_argument("-i", "--input", required=True, help="Path to input video file")
    parser.add_argument("-o", "--output", required=True, help="Path to output directory")
    parser.add_argument("--fps", type=int, default=30, help="Output video FPS (default: 30)")
    parser.add_argument("--scene-threshold", default="0.001", help="ffmpeg scene change threshold (default: 0.001)")
    args = parser.parse_args()

    input_video = Path(args.input).resolve()
    output_root = Path(args.output).resolve()
    frames_dir = output_root / "frames"
    accumulated_dir = output_root / "accumulated"
    output_video = output_root / "output.ts"

    if not input_video.exists():
        print(f"Input video not found: {input_video}", file=sys.stderr)
        sys.exit(2)

    ffmpeg_path = resolve_bundled_ffmpeg()
    if not ffmpeg_path:
        print("ffmpeg not found. Place ffmpeg.exe next to the executable or add ffmpeg to PATH.", file=sys.stderr)
        sys.exit(3)

    # Extract frames
    extract_frames(ffmpeg_path, input_video, frames_dir, scene_threshold=args.scene_threshold)

    # Run demosaic (v2)
    run_demosaic_v2(output_root)

    # Encode output video
    fps = args.fps if args.fps and args.fps > 0 and args.fps <= 240 else 30
    encode_video(ffmpeg_path, accumulated_dir, output_video, fps)

    print(f"Done. Output saved to: {output_video}")

if __name__ == "__main__":
    main()