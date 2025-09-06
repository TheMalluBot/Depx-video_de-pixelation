import sys
import shutil
import tempfile
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw

# This smoke test:
# 1) Creates a temporary project workspace with minimal synthetic input video generated from a few PNG frames.
# 2) Uses ffmpeg to build a tiny input.webm from the synthetic frames.
# 3) Runs the CLI pipeline to ensure output.webm is produced.
#
# Requirements:
# - ffmpeg available (bundled or on PATH). For source mode, place project_root/ffmpeg_bin/ffmpeg.exe.
# - Python deps installed (per requirements.txt).

PROJECT_ROOT = Path(__file__).resolve().parents[1]

def resolve_ffmpeg():
    # Prefer bundled
    cand = [
        PROJECT_ROOT / "ffmpeg_bin" / "ffmpeg.exe",
        PROJECT_ROOT / "ffmpeg_bin" / "ffmpeg",  # *nix
    ]
    for c in cand:
        if c.exists():
            return str(c)
    # PATH fallback
    from shutil import which
    return which("ffmpeg")

def run(cmd, cwd=None):
    subprocess.run(cmd, check=True, cwd=cwd)

def create_synthetic_frames(frames_dir: Path, count: int = 5, size=(160, 90)):
    frames_dir.mkdir(parents=True, exist_ok=True)
    w, h = size
    for i in range(count):
        img = Image.new("RGBA", size, (0, 0, 0, 255))
        draw = ImageDraw.Draw(img)
        # Draw a moving red window border and a moving green grid dot to simulate motion
        border = 5
        off = i * 5
        draw.rectangle([border + off, border, w - border, h - border], outline=(255, 0, 0, 255), width=2)
        draw.ellipse([w//2 + off//2, h//2, w//2 + off//2 + 4, h//2 + 4], fill=(0, 255, 0, 255))
        img.save(frames_dir / f"{i+1:04d}.png")

def build_input_video(ffmpeg: str, frames_dir: Path, output_video: Path, fps: int = 5):
    run([
        ffmpeg,
        "-y",
        "-framerate", str(fps),
        "-i", str(frames_dir / "%04d.png"),
        "-c:v", "libvpx-vp9",
        "-crf", "40",
        "-b:v", "0",
        str(output_video)
    ])

def main():
    ffmpeg = resolve_ffmpeg()
    if not ffmpeg:
        print("ffmpeg not found. Place ffmpeg in ffmpeg_bin or ensure it's on PATH.", file=sys.stderr)
        sys.exit(3)

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        # 1) create synthetic frames and then encode tiny input video
        synth_frames = td_path / "synth_frames"
        create_synthetic_frames(synth_frames, count=6)
        input_video = td_path / "input.webm"
        build_input_video(ffmpeg, synth_frames, input_video, fps=6)

        # 2) prepare output directory
        out_dir = td_path / "out"
        out_dir.mkdir(parents=True, exist_ok=True)

        # 3) run CLI
        cli = PROJECT_ROOT / "cli.py"
        if not cli.exists():
            print(f"CLI not found at {cli}", file=sys.stderr)
            sys.exit(4)

        # Choose a low FPS for quick encode; keep default scene threshold
        cmd = [sys.executable, str(cli), "-i", str(input_video), "-o", str(out_dir), "--fps", "6"]
        print("Running:", " ".join(cmd))
        run(cmd)

        # 4) verify output
        output_video = out_dir / "output.webm"
        if not output_video.exists() or output_video.stat().st_size == 0:
            print("Smoke test failed: output.webm not produced or empty.", file=sys.stderr)
            sys.exit(5)

        print("Smoke test passed. Output:", output_video)

if __name__ == "__main__":
    main()