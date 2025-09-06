#!/usr/bin/env python
"""
Depx Launcher - Choose between original and enhanced versions
"""

import sys
import os
from pathlib import Path
import subprocess
import argparse

def check_dependencies():
    """Check if required dependencies are installed"""
    required = ['torch', 'cv2', 'numpy', 'PIL', 'PyQt5']
    missing = []
    
    for module in required:
        try:
            __import__(module)
        except ImportError:
            missing.append(module)
    
    if missing:
        print(f"⚠️  Missing dependencies: {', '.join(missing)}")
        print("Installing dependencies...")
        
        # Install requirements
        requirements_file = Path(__file__).parent / "requirements.txt"
        if requirements_file.exists():
            subprocess.run([sys.executable, "-m", "pip", "install", "-r", str(requirements_file)])
        else:
            print("❌ requirements.txt not found!")
            return False
    
    return True

def run_gui(enhanced=True):
    """Run the GUI application"""
    if enhanced:
        gui_script = Path(__file__).parent / "gui" / "main_enhanced.py"
        print("🚀 Launching Enhanced Depx GUI...")
    else:
        gui_script = Path(__file__).parent / "gui" / "main.py"
        print("📀 Launching Original Depx GUI...")
    
    if not gui_script.exists():
        print(f"❌ GUI script not found: {gui_script}")
        return
    
    subprocess.run([sys.executable, str(gui_script)])

def run_cli(input_video, output_dir, algorithm="v2", enhanced=True, **kwargs):
    """Run command-line processing"""
    
    # Create output directory
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Select the appropriate script
    if enhanced:
        if algorithm == "v1":
            script = Path(__file__).parent / "de-pixelate_gaV-O6NPWrI" / "v1" / "demosaic_enhanced.py"
        else:
            script = Path(__file__).parent / "de-pixelate_gaV-O6NPWrI" / "v2" / "demosaic_enhanced.py"
        print(f"🚀 Running Enhanced {algorithm.upper()} algorithm...")
    else:
        if algorithm == "v1":
            script = Path(__file__).parent / "de-pixelate_gaV-O6NPWrI" / "v1" / "demosaic.py"
        else:
            script = Path(__file__).parent / "de-pixelate_gaV-O6NPWrI" / "v2" / "demosaic.py"
        print(f"📀 Running Original {algorithm.upper()} algorithm...")
    
    if not script.exists():
        print(f"❌ Script not found: {script}")
        return
    
    # Extract frames first
    print("🎬 Extracting frames...")
    from gui.main import resolve_bundled_ffmpeg
    
    ffmpeg = resolve_bundled_ffmpeg()
    if not ffmpeg:
        print("❌ FFmpeg not found! Please install FFmpeg or place it in ffmpeg_bin/")
        return
    
    frames_dir = output_path / "frames"
    frames_dir.mkdir(exist_ok=True)
    
    scene_threshold = kwargs.get('scene_threshold', '0.001')
    fps = kwargs.get('fps', 30)
    
    # Extract frames
    subprocess.run([
        ffmpeg, "-i", input_video,
        "-filter_complex", f"select=bitor(gt(scene\\,{scene_threshold})\\,eq(n\\,0))",
        "-vsync", "drop",
        str(frames_dir / "%04d.png")
    ])
    
    # Change to output directory for processing
    original_dir = os.getcwd()
    os.chdir(str(output_path))
    
    try:
        # Run the processing script
        print(f"🔍 Processing with {algorithm.upper()}...")
        result = subprocess.run([sys.executable, str(script)], capture_output=True, text=True)
        
        if result.returncode != 0:
            print(f"❌ Processing failed: {result.stderr}")
            return
        
        # Encode video
        print("🎥 Encoding output video...")
        accumulated_dir = output_path / "accumulated"
        output_video = output_path / "output.webm"
        
        subprocess.run([
            ffmpeg,
            "-framerate", str(fps),
            "-i", str(accumulated_dir / "%04d.png"),
            "-c:v", "libvpx-vp9",
            "-crf", "30",
            "-b:v", "0",
            "-an",
            str(output_video)
        ])
        
        print(f"✅ Processing complete! Output saved to: {output_video}")
        
    finally:
        os.chdir(original_dir)

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Depx Video De-Pixelation - Enhanced Edition",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Launch enhanced GUI
  python launcher.py --gui
  
  # Launch original GUI
  python launcher.py --gui --original
  
  # Process video with enhanced V2
  python launcher.py -i video.mp4 -o output_dir
  
  # Process video with original V1
  python launcher.py -i video.mp4 -o output_dir --algorithm v1 --original
  
  # Process with custom settings
  python launcher.py -i video.mp4 -o output_dir --fps 60 --scene-threshold 0.0005
        """
    )
    
    # Mode selection
    parser.add_argument('--gui', action='store_true', help='Launch GUI mode')
    
    # CLI arguments
    parser.add_argument('-i', '--input', help='Input video file for CLI mode')
    parser.add_argument('-o', '--output', help='Output directory for CLI mode')
    
    # Algorithm selection
    parser.add_argument('--algorithm', choices=['v1', 'v2'], default='v2',
                       help='Algorithm to use (default: v2)')
    parser.add_argument('--original', action='store_true',
                       help='Use original algorithm instead of enhanced')
    
    # Processing settings
    parser.add_argument('--fps', type=int, default=30,
                       help='Output video FPS (default: 30)')
    parser.add_argument('--scene-threshold', default='0.001',
                       help='Scene detection threshold (default: 0.001)')
    
    # Performance settings
    parser.add_argument('--no-gpu', action='store_true',
                       help='Disable GPU acceleration')
    parser.add_argument('--batch-size', type=int, default=4,
                       help='Batch size for GPU processing (default: 4)')
    
    args = parser.parse_args()
    
    # Check dependencies
    print("🔍 Checking dependencies...")
    if not check_dependencies():
        print("❌ Failed to install dependencies. Please install manually.")
        return
    
    print("✅ All dependencies satisfied")
    
    # Run appropriate mode
    if args.gui:
        run_gui(enhanced=not args.original)
    elif args.input and args.output:
        run_cli(
            args.input,
            args.output,
            algorithm=args.algorithm,
            enhanced=not args.original,
            fps=args.fps,
            scene_threshold=args.scene_threshold
        )
    else:
        # Default to enhanced GUI
        print("\n" + "="*60)
        print("🔓 DEPX VIDEO DE-PIXELATION - ENHANCED EDITION")
        print("="*60)
        print("\nNo arguments provided. Launching enhanced GUI...")
        print("\nFor help, run: python launcher.py --help")
        print("="*60 + "\n")
        run_gui(enhanced=True)

if __name__ == "__main__":
    main()
