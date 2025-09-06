import sys
import os
import shutil
import subprocess
from pathlib import Path

# Lazy-import PyQt5 after ensuring requirements; we will provide auto-install if missing.
try:
    from PyQt5.QtWidgets import (QApplication, QMainWindow, QPushButton, QLabel, QFileDialog, 
                                QProgressBar, QVBoxLayout, QWidget, QMessageBox, QHBoxLayout, 
                                QLineEdit, QFrame, QGridLayout, QSpacerItem, QSizePolicy, QComboBox)
    from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
    from PyQt5.QtGui import QFont, QIcon, QPalette, QColor, QPixmap
except Exception as _pyqt_err:
    # Attempt auto-install of requirements and retry import
    def _auto_install_requirements():
        project_root = Path(__file__).resolve().parents[1] if (Path(__file__).resolve().parent.name == "gui") else Path(__file__).resolve().parent
        req_file = project_root / "requirements.txt"
        if not req_file.exists():
            return False, f"requirements.txt not found at {req_file}"
        try:
            python_exe = sys.executable or "python"
            # Use -m pip to ensure correct interpreter; upgrade pip first to improve wheel resolution
            subprocess.run([python_exe, "-m", "pip", "install", "--upgrade", "pip"], check=False)
            result = subprocess.run([python_exe, "-m", "pip", "install", "-r", str(req_file)], check=True, capture_output=True, text=True)
            return True, result.stdout
        except subprocess.CalledProcessError as e:
            return False, e.stderr or str(e)
        except Exception as e:
            return False, str(e)

    ok, msg = _auto_install_requirements()
    if not ok:
        # If GUI can't be imported and auto-install fails, print and re-raise original error
        print("Auto-install of requirements failed:", msg, file=sys.stderr)
        raise _pyqt_err
    # Retry import after installation
    from PyQt5.QtWidgets import (QApplication, QMainWindow, QPushButton, QLabel, QFileDialog, 
                                QProgressBar, QVBoxLayout, QWidget, QMessageBox, QHBoxLayout, 
                                QLineEdit, QFrame, QGridLayout, QSpacerItem, QSizePolicy)
    from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
    from PyQt5.QtGui import QFont, QIcon, QPalette, QColor, QPixmap

FFMPEG_SCENE_THRESHOLD = "0.001"  # matches v2/extract_frames.sh

def is_tool_available(tool_name: str) -> bool:
    return shutil.which(tool_name) is not None

def ensure_dirs(*dirs: Path):
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)

def resolve_bundled_ffmpeg():
    """
    Prefer a bundled ffmpeg located next to the frozen EXE or project root under 'ffmpeg_bin/ffmpeg.exe'.
    Falls back to PATH if not found.
    """
    exe_dir = None
    try:
        # When frozen by PyInstaller
        if getattr(sys, 'frozen', False):
            exe_dir = Path(sys._MEIPASS) if hasattr(sys, '_MEIPASS') else Path(sys.executable).parent
            # For onefile, binaries placed alongside the EXE end up in the same dir as sys.executable at runtime
            candidates = [
                Path(sys.executable).parent / "ffmpeg.exe",  # Windows alongside EXE
                Path(sys.executable).parent / "ffprobe.exe", # optional
            ]
        else:
            # Running from source
            project_root = Path(__file__).resolve().parents[1] if (Path(__file__).resolve().parent.name == "gui") else Path(__file__).resolve().parent
            candidates = [
                project_root / "ffmpeg_bin" / "ffmpeg.exe",
                project_root / "ffmpeg_bin" / "ffprobe.exe",
            ]
        for c in candidates:
            if c.exists():
                return str(c)
    except Exception:
        pass
    # Fallback to PATH
    return shutil.which("ffmpeg")

class ProcessingThread(QThread):
    progress_updated = pyqtSignal(str)
    processing_finished = pyqtSignal(str)
    processing_failed = pyqtSignal(str)
    
    def __init__(self, input_path, output_path, fps, regions=None, algorithm="V2", v1_config=None):
        super().__init__()
        self.input_path = input_path
        self.output_path = output_path
        self.fps = fps
        self.regions = regions or []
        self.algorithm = algorithm
        self.v1_config = v1_config or {'regions': regions or []}
    
    def run(self):
        try:
            input_video = Path(self.input_path)
            output_root = Path(self.output_path)
            
            # Choose algorithm-specific processing
            if "V1" in self.algorithm and self.regions:
                self.run_v1_multi_region_processing(input_video, output_root)
            else:
                self.run_v2_automatic_processing(input_video, output_root)
                
        except subprocess.CalledProcessError as e:
            self.processing_failed.emit(f"❌ Decryption failed: {e}")
        except Exception as e:
            self.processing_failed.emit(f"❌ Unexpected error: {e}")
    
    def run_v1_multi_region_processing(self, input_video, output_root):
        """Run V1 multi-region processing with temporal tracking support"""
        self.progress_updated.emit("🎯 Initializing V1 multi-region decryption...")
        
        # Setup directories
        frames_dir = output_root / "frames"
        windows_dir = output_root / "windows"  
        mosaics_dir = output_root / "mosaics"
        accumulated_dir = output_root / "accumulated"
        ensure_dirs(frames_dir, windows_dir, mosaics_dir, accumulated_dir)
        
        ffmpeg_path = resolve_bundled_ffmpeg()
        if not ffmpeg_path:
            self.processing_failed.emit("FFmpeg decryption engine not found")
            return
        
        # Extract frames with higher density for V1
        self.progress_updated.emit("🎬 Extracting high-density frame sequence...")
        subprocess.run([
            ffmpeg_path, "-i", str(input_video),
            "-filter_complex", f"select=bitor(gt(scene\\,0.001)\\,eq(n\\,0))",  # Lower threshold for more frames
            "-vsync", "drop", str(frames_dir / "%04d.png")
        ], check=True)
        
        # Process each region separately
        for i, region in enumerate(self.regions):
            self.progress_updated.emit(f"🔍 Processing region {i+1}/{len(self.regions)}: {region.get('name', f'Region_{i+1}')}")
            
            # Save region configuration for V1 algorithm
            region_file = output_root / f"region_{i}_config.json"
            with open(region_file, 'w') as f:
                import json
                json.dump(region, f, indent=2)
        
        # Save complete V1 configuration
        config_file = output_root / "v1_processing_config.json"
        with open(config_file, 'w') as f:
            json.dump(self.v1_config, f, indent=2)
        
        # Run V1 multi-region algorithm
        self.progress_updated.emit("🧠 Running V1 multi-region neural decryption...")
        v1_script = Path("de-pixelate_gaV-O6NPWrI") / "v1" / "multi_region_demosaic.py"
        
        if v1_script.exists():
            subprocess.run([sys.executable, str(v1_script)], check=True, cwd=str(output_root))
        else:
            # Fallback to original V1 if multi-region not available
            v1_fallback = Path("de-pixelate_gaV-O6NPWrI") / "v1" / "demosaic.py"
            subprocess.run([sys.executable, str(v1_fallback)], check=True, cwd=str(output_root))
        
        # Create final video
        self.progress_updated.emit("📹 Encoding multi-region decrypted video...")
        output_video = output_root / 'output.ts'
        fps_num = int(self.fps) if self.fps and self.fps.isdigit() and 1 <= int(self.fps) <= 240 else 30

        subprocess.run([
            ffmpeg_path, "-framerate", str(fps_num),
            "-i", str(accumulated_dir / "%04d.png"),
            "-c:v", "mpeg2video", "-q:v", "3", "-b:v", "8000k", "-an",
            "-f", "mpegts",
            str(output_video)
        ], check=True)

        region_count = len(self.regions)
        self.processing_finished.emit(f"✅ V1 Multi-Region Decryption complete! {region_count} region(s) processed. Saved to: {output_video}")
    
    def run_v2_automatic_processing(self, input_video, output_root):
        """Run V2 automatic processing (original logic)"""
        self.progress_updated.emit("🔍 Analyzing encrypted video stream...")
        
        frames_dir = output_root / "frames"
        frames_detected_dir = output_root / "frames_detected"
        windows_dir = output_root / "windows"
        mosaics_dir = output_root / "mosaics"
        accumulated_dir = output_root / "accumulated"
        ensure_dirs(frames_dir, frames_detected_dir, windows_dir, mosaics_dir, accumulated_dir)

        ffmpeg_path = resolve_bundled_ffmpeg()
        if not ffmpeg_path:
            self.processing_failed.emit("FFmpeg decryption engine not found")
            return

        self.progress_updated.emit("🎬 Extracting encrypted frames...")
        subprocess.run([
            ffmpeg_path, "-i", str(input_video),
            "-filter_complex", f"select=bitor(gt(scene\\,{FFMPEG_SCENE_THRESHOLD})\\,eq(n\\,0))",
            "-vsync", "drop", str(frames_dir / "%04d.png")
        ], check=True)

        self.progress_updated.emit("🎯 Detecting pixel matrices...")
        demosaic_script = Path("de-pixelate_gaV-O6NPWrI") / "v2" / "demosaic.py"
        subprocess.run([sys.executable, str(demosaic_script)], check=True, cwd=str(output_root))

        self.progress_updated.emit("🔓 Reconstructing hidden content...")
        output_video = output_root / 'output.webm'
        fps_num = int(self.fps) if self.fps and self.fps.isdigit() and 1 <= int(self.fps) <= 240 else 30

        self.progress_updated.emit("📹 Encoding decrypted video...")
        subprocess.run([
            ffmpeg_path, "-framerate", str(fps_num),
            "-i", str(accumulated_dir / "%04d.png"),
            "-c:v", "mpeg2video", "-q:v", "3", "-b:v", "8000k", "-an",
            "-f", "mpegts",
            str(output_video.with_suffix(".ts"))
        ], check=True)

        self.processing_finished.emit(f"✅ V2 Automatic Decryption complete! Saved to: {output_video}")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.input_path = None
        self.output_path = None
        self.processing_thread = None
        self.selected_regions = []
        self.v1_processing_config = {'regions': []}
        self.region_selector_window = None
        self.initUI()
        self.apply_cyberpunk_theme()

    def initUI(self):
        self.setWindowTitle('DEPIXELATE - Neural Decryption Engine')
        self.setGeometry(100, 100, 800, 600)
        self.setMinimumSize(700, 500)

        # Main container with dark styling
        main_widget = QWidget()
        main_widget.setObjectName("mainWidget")
        self.setCentralWidget(main_widget)

        # Main layout
        main_layout = QVBoxLayout()
        main_layout.setSpacing(20)
        main_layout.setContentsMargins(30, 30, 30, 30)

        # Header section
        header_frame = QFrame()
        header_frame.setObjectName("headerFrame")
        header_layout = QVBoxLayout()
        
        # Title
        title_label = QLabel("DEPIXELATE")
        title_label.setObjectName("titleLabel")
        title_label.setAlignment(Qt.AlignCenter)
        
        subtitle_label = QLabel("Neural Video Decryption Engine")
        subtitle_label.setObjectName("subtitleLabel")
        subtitle_label.setAlignment(Qt.AlignCenter)
        
        header_layout.addWidget(title_label)
        header_layout.addWidget(subtitle_label)
        header_frame.setLayout(header_layout)

        # Input section
        input_frame = QFrame()
        input_frame.setObjectName("sectionFrame")
        input_layout = QGridLayout()
        
        input_title = QLabel("📹 ENCRYPTED VIDEO STREAM")
        input_title.setObjectName("sectionTitle")
        input_layout.addWidget(input_title, 0, 0, 1, 2)
        
        self.input_display = QLabel("No encrypted stream selected")
        self.input_display.setObjectName("pathDisplay")
        input_layout.addWidget(self.input_display, 1, 0)
        
        self.input_button = QPushButton("🔍 SELECT STREAM")
        self.input_button.setObjectName("primaryButton")
        self.input_button.clicked.connect(self.select_input)
        input_layout.addWidget(self.input_button, 1, 1)
        
        input_frame.setLayout(input_layout)

        # Output section
        output_frame = QFrame()
        output_frame.setObjectName("sectionFrame")
        output_layout = QGridLayout()
        
        output_title = QLabel("💾 DECRYPTION OUTPUT")
        output_title.setObjectName("sectionTitle")
        output_layout.addWidget(output_title, 0, 0, 1, 2)
        
        self.output_display = QLabel("No output location selected")
        self.output_display.setObjectName("pathDisplay")
        output_layout.addWidget(self.output_display, 1, 0)
        
        self.output_button = QPushButton("📁 SELECT LOCATION")
        self.output_button.setObjectName("primaryButton")
        self.output_button.clicked.connect(self.select_output)
        output_layout.addWidget(self.output_button, 1, 1)
        
        output_frame.setLayout(output_layout)

        # Algorithm selection section
        algorithm_frame = QFrame()
        algorithm_frame.setObjectName("sectionFrame")
        algorithm_layout = QVBoxLayout()
        
        algo_title = QLabel("🧠 DECRYPTION METHOD")
        algo_title.setObjectName("sectionTitle")
        algorithm_layout.addWidget(algo_title)
        
        algo_controls = QHBoxLayout()
        
        self.algo_combo = QComboBox()
        self.algo_combo.setObjectName("settingInput")
        self.algo_combo.addItems([
            "V2 - Neural Auto-Detection",
            "V1 - Multi-Region Manual Selection"
        ])
        self.algo_combo.currentTextChanged.connect(self.algorithm_changed)
        
        self.multi_region_btn = QPushButton("🎯 SELECT REGIONS")
        self.multi_region_btn.setObjectName("primaryButton")
        self.multi_region_btn.clicked.connect(self.open_region_selector)
        self.multi_region_btn.setVisible(False)
        
        algo_controls.addWidget(self.algo_combo)
        algo_controls.addWidget(self.multi_region_btn)
        algo_controls.addStretch()
        
        algorithm_layout.addLayout(algo_controls)
        algorithm_frame.setLayout(algorithm_layout)
        
        # Settings section
        settings_frame = QFrame()
        settings_frame.setObjectName("sectionFrame")
        settings_layout = QHBoxLayout()
        
        fps_label = QLabel("⚙️ Frame Rate:")
        fps_label.setObjectName("settingLabel")
        
        self.fps_input = QLineEdit()
        self.fps_input.setObjectName("settingInput")
        self.fps_input.setPlaceholderText("30")
        self.fps_input.setMaximumWidth(100)
        
        fps_unit = QLabel("FPS")
        fps_unit.setObjectName("settingLabel")
        
        settings_layout.addWidget(fps_label)
        settings_layout.addWidget(self.fps_input)
        settings_layout.addWidget(fps_unit)
        settings_layout.addStretch()
        
        settings_frame.setLayout(settings_layout)

        # Processing section
        process_frame = QFrame()
        process_frame.setObjectName("processFrame")
        process_layout = QVBoxLayout()
        
        self.start_button = QPushButton("🔓 INITIATE DECRYPTION")
        self.start_button.setObjectName("decryptButton")
        self.start_button.clicked.connect(self.start_processing)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setObjectName("progressBar")
        self.progress_bar.setVisible(False)
        
        self.status_label = QLabel("System ready. Awaiting encrypted stream...")
        self.status_label.setObjectName("statusLabel")
        self.status_label.setAlignment(Qt.AlignCenter)
        
        process_layout.addWidget(self.start_button)
        process_layout.addWidget(self.progress_bar)
        process_layout.addWidget(self.status_label)
        process_frame.setLayout(process_layout)

        # Assemble layout
        main_layout.addWidget(header_frame)
        main_layout.addWidget(input_frame)
        main_layout.addWidget(output_frame)
        main_layout.addWidget(algorithm_frame)
        main_layout.addWidget(settings_frame)
        main_layout.addStretch()
        main_layout.addWidget(process_frame)
        
        main_widget.setLayout(main_layout)

    def apply_cyberpunk_theme(self):
        """Apply modern cyberpunk/decryption theme styling"""
        self.setStyleSheet("""
        /* Main Window */
        QMainWindow {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                stop:0 #0a0a0a, stop:1 #1a1a2e);
        }
        
        #mainWidget {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                stop:0 #0a0a0a, stop:1 #1a1a2e);
        }
        
        /* Header Styling */
        #headerFrame {
            background: rgba(26, 26, 46, 0.8);
            border: 2px solid #00ff88;
            border-radius: 15px;
            padding: 20px;
            margin-bottom: 10px;
        }
        
        #titleLabel {
            font-family: 'Courier New', monospace;
            font-size: 32px;
            font-weight: bold;
            color: #00ff88;
            text-shadow: 0 0 10px #00ff88;
            letter-spacing: 3px;
        }
        
        #subtitleLabel {
            font-family: 'Courier New', monospace;
            font-size: 14px;
            color: #88ffaa;
            margin-top: 5px;
            letter-spacing: 2px;
        }
        
        /* Section Frames */
        #sectionFrame {
            background: rgba(16, 16, 30, 0.9);
            border: 1px solid #333366;
            border-radius: 10px;
            padding: 15px;
            margin: 5px 0;
        }
        
        #sectionTitle {
            font-family: 'Courier New', monospace;
            font-size: 14px;
            font-weight: bold;
            color: #00ccff;
            margin-bottom: 10px;
            letter-spacing: 1px;
        }
        
        /* Path Displays */
        #pathDisplay {
            background: rgba(0, 0, 0, 0.7);
            border: 1px solid #444466;
            border-radius: 5px;
            padding: 8px 12px;
            color: #aaaaaa;
            font-family: 'Courier New', monospace;
            font-size: 11px;
        }
        
        /* Primary Buttons */
        #primaryButton {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                stop:0 #004466, stop:1 #002244);
            border: 2px solid #0088cc;
            border-radius: 8px;
            color: #ffffff;
            font-family: 'Courier New', monospace;
            font-size: 12px;
            font-weight: bold;
            padding: 10px 20px;
            min-width: 150px;
        }
        
        #primaryButton:hover {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                stop:0 #0066aa, stop:1 #004488);
            border-color: #00aaff;
            color: #ffffff;
        }
        
        #primaryButton:pressed {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                stop:0 #002244, stop:1 #001122);
        }
        
        /* Decrypt Button */
        #decryptButton {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                stop:0 #226600, stop:1 #113300);
            border: 3px solid #44aa00;
            border-radius: 12px;
            color: #ffffff;
            font-family: 'Courier New', monospace;
            font-size: 16px;
            font-weight: bold;
            padding: 15px 30px;
            min-height: 50px;
        }
        
        #decryptButton:hover {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                stop:0 #44aa00, stop:1 #226600);
            border-color: #66cc00;
            text-shadow: 0 0 5px #66cc00;
        }
        
        #decryptButton:pressed {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                stop:0 #113300, stop:1 #001100);
        }
        
        #decryptButton:disabled {
            background: #333333;
            border-color: #666666;
            color: #888888;
        }
        
        /* Process Frame */
        #processFrame {
            background: rgba(16, 16, 30, 0.9);
            border: 2px solid #444466;
            border-radius: 15px;
            padding: 20px;
        }
        
        /* Progress Bar */
        #progressBar {
            border: 2px solid #333366;
            border-radius: 8px;
            text-align: center;
            background: rgba(0, 0, 0, 0.7);
        }
        
        #progressBar::chunk {
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                stop:0 #00ff88, stop:1 #00ccff);
            border-radius: 6px;
        }
        
        /* Status Label */
        #statusLabel {
            color: #00ff88;
            font-family: 'Courier New', monospace;
            font-size: 13px;
            font-weight: bold;
            margin: 10px 0;
            letter-spacing: 1px;
        }
        
        /* Settings */
        #settingLabel {
            color: #aaaaaa;
            font-family: 'Courier New', monospace;
            font-size: 12px;
        }
        
        #settingInput {
            background: rgba(0, 0, 0, 0.7);
            border: 2px solid #333366;
            border-radius: 5px;
            color: #ffffff;
            font-family: 'Courier New', monospace;
            font-size: 12px;
            padding: 5px 8px;
        }
        
        #settingInput:focus {
            border-color: #0088cc;
        }
        
        QComboBox {
            background: rgba(0, 0, 0, 0.7);
            border: 2px solid #333366;
            border-radius: 5px;
            color: #ffffff;
            font-family: 'Courier New', monospace;
            font-size: 12px;
            padding: 5px 8px;
            min-width: 200px;
        }
        
        QComboBox:focus {
            border-color: #0088cc;
        }
        
        QComboBox::drop-down {
            border: none;
            width: 20px;
        }
        
        QComboBox::down-arrow {
            image: none;
            border-left: 5px solid transparent;
            border-right: 5px solid transparent;
            border-top: 5px solid #aaaaaa;
        }
        
        QComboBox QAbstractItemView {
            background: rgba(16, 16, 30, 0.95);
            border: 2px solid #333366;
            selection-background-color: rgba(0, 136, 204, 0.3);
            color: #ffffff;
            outline: none;
        }
        """)

    def show_processing_animation(self):
        """Show animated progress for processing"""
        self.progress_bar.setRange(0, 0)  # Indeterminate
        self.progress_bar.setVisible(True)

    def select_input(self):
        filename, _ = QFileDialog.getOpenFileName(
            self, "Select Encrypted Video Stream", 
            "", "Video Files (*.mp4 *.avi *.mov *.webm *.mkv);;All Files (*)"
        )
        if filename:
            self.input_path = filename
            # Update display with filename only
            display_name = Path(filename).name
            self.input_display.setText(f"🎬 {display_name}")
            self.status_label.setText("Encrypted stream loaded. Select output location...")

    def select_output(self):
        directory = QFileDialog.getExistingDirectory(self, "Select Decryption Output Location")
        if directory:
            self.output_path = directory
            # Update display with directory name
            display_name = Path(directory).name or directory
            self.output_display.setText(f"💾 {display_name}")
            if self.input_path:
                self.status_label.setText("Ready to initiate decryption sequence...")
            else:
                self.status_label.setText("Output set. Select encrypted video stream...")

    def start_processing(self):
        """Initiate the decryption process using threaded execution"""
        # Validation
        if not self.input_path or not self.output_path:
            QMessageBox.warning(
                self, "⚠️ Missing Input", 
                "Please select both encrypted video stream and output location."
            )
            return

        input_video = Path(self.input_path)
        if not input_video.exists():
            QMessageBox.critical(
                self, "❌ Stream Not Found", 
                f"Encrypted video stream not found:\n{input_video}"
            )
            return

        # Check for FFmpeg
        ffmpeg_path = resolve_bundled_ffmpeg()
        if not ffmpeg_path:
            QMessageBox.critical(
                self, "❌ Decryption Engine Missing", 
                "FFmpeg decryption engine not found.\n\nEnsure ffmpeg.exe is bundled with Depixelate.exe"
            )
            return

        # Disable UI during processing
        self.start_button.setEnabled(False)
        self.input_button.setEnabled(False)
        self.output_button.setEnabled(False)
        self.fps_input.setEnabled(False)
        
        # Show progress
        self.show_processing_animation()
        self.status_label.setText("🚀 Initializing decryption sequence...")
        
        # Get FPS value and algorithm selection
        fps_text = self.fps_input.text().strip() or "30"
        selected_algorithm = self.algo_combo.currentText()
        
        # Start processing thread with algorithm and region support
        self.processing_thread = ProcessingThread(
            self.input_path, 
            self.output_path, 
            fps_text,
            regions=self.selected_regions if "V1" in selected_algorithm else [],
            algorithm=selected_algorithm,
            v1_config=self.v1_processing_config if "V1" in selected_algorithm else None
        )
        self.processing_thread.progress_updated.connect(self.update_progress)
        self.processing_thread.processing_finished.connect(self.processing_complete)
        self.processing_thread.processing_failed.connect(self.processing_error)
        self.processing_thread.start()

    def update_progress(self, message):
        """Update progress display with current operation"""
        self.status_label.setText(message)

    def processing_complete(self, message):
        """Handle successful completion of processing"""
        self.progress_bar.setVisible(False)
        self.status_label.setText(message)
        
        # Re-enable UI
        self.start_button.setEnabled(True)
        self.input_button.setEnabled(True)
        self.output_button.setEnabled(True)
        self.fps_input.setEnabled(True)
        
        # Show success message
        QMessageBox.information(
            self, "🎉 Decryption Successful", 
            "Neural decryption process completed successfully!\n\nHidden content has been reconstructed and saved."
        )

    def processing_error(self, error_message):
        """Handle processing errors"""
        self.progress_bar.setVisible(False)
        self.status_label.setText("❌ Decryption failed. Check system logs...")
        
        # Re-enable UI
        self.start_button.setEnabled(True)
        self.input_button.setEnabled(True)
        self.output_button.setEnabled(True)
        self.fps_input.setEnabled(True)
        
        # Show error message
        QMessageBox.critical(
            self, "❌ Decryption Failed", 
            f"Neural decryption process encountered an error:\n\n{error_message}"
        )

    def algorithm_changed(self, algorithm_text):
        """Handle algorithm selection changes"""
        is_v1_selected = "V1" in algorithm_text
        self.multi_region_btn.setVisible(is_v1_selected)
        
        if is_v1_selected:
            self.status_label.setText("V1 Selected: Select regions for manual decryption...")
        else:
            self.status_label.setText("V2 Selected: Automatic neural detection enabled...")
            self.selected_regions.clear()

    def open_region_selector(self):
        """Open the multi-region selector window with temporal tracking support"""
        try:
            from gui.region_selector import MultiRegionSelector
            
            if self.region_selector_window is None:
                self.region_selector_window = MultiRegionSelector()
                self.region_selector_window.regions_configured.connect(self.regions_selected)
                self.region_selector_window.setWindowTitle('DEPIXELATE - Multi-Region Selector (Temporal Tracking Available)')
            
            # If input video is selected, prepare frames for temporal tracking
            if hasattr(self, 'input_path') and self.input_path:
                self.prepare_frames_for_temporal_tracking()
            
            self.region_selector_window.show()
            self.region_selector_window.raise_()
            self.region_selector_window.activateWindow()
            
        except ImportError as e:
            QMessageBox.critical(
                self, "❌ Feature Unavailable",
                f"Multi-region selector not available:\n{e}\n\nEnsure region_selector.py is in the gui/ folder."
            )
        except Exception as e:
            QMessageBox.critical(
                self, "❌ Error", 
                f"Failed to open region selector:\n{e}"
            )
    
    def prepare_frames_for_temporal_tracking(self):
        """Extract frames from input video for temporal tracking"""
        try:
            import subprocess
            from pathlib import Path
            import tempfile
            import os
            
            # Create temporary directory for frame extraction
            temp_dir = Path(tempfile.gettempdir()) / "depx_temporal_frames"
            temp_dir.mkdir(exist_ok=True)
            
            # Use ffmpeg to extract ~50 frames for temporal tracking preview
            ffmpeg_path = self.resolve_ffmpeg_path()
            if not ffmpeg_path:
                return
            
            # Extract frames with higher interval for temporal preview
            extract_cmd = [
                ffmpeg_path,
                '-i', str(self.input_path),
                '-vf', 'select=not(mod(n\\,10))',  # Extract every 10th frame
                '-vsync', 'vfr',
                '-q:v', '2',  # High quality
                str(temp_dir / 'frame_%04d.png')
            ]
            
            # Run extraction in background
            subprocess.run(extract_cmd, capture_output=True, check=False)
            
            # Get extracted frame paths
            frame_paths = sorted([str(p) for p in temp_dir.glob('frame_*.png')])
            
            if frame_paths and self.region_selector_window:
                # Pass frames to temporal tracker
                self.region_selector_window.load_video_frames_for_temporal(frame_paths)
                self.status_label.setText(f"Loaded {len(frame_paths)} frames for temporal tracking")
            
        except Exception as e:
            print(f"Failed to prepare frames for temporal tracking: {e}")
            # Temporal tracking will still work, just without pre-loaded frames
    
    def resolve_ffmpeg_path(self):
        """Resolve FFmpeg path (same logic as existing code)"""
        # Check if ffmpeg.exe is bundled (PyInstaller)
        if hasattr(sys, '_MEIPASS'):
            ffmpeg_exe = Path(sys._MEIPASS) / "ffmpeg.exe"
            if ffmpeg_exe.exists():
                return str(ffmpeg_exe)
        
        # Check local ffmpeg_bin folder
        local_ffmpeg = Path(__file__).parent.parent / "ffmpeg_bin" / "ffmpeg.exe"
        if local_ffmpeg.exists():
            return str(local_ffmpeg)
        
        # Check system PATH
        try:
            subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
            return "ffmpeg"
        except (subprocess.CalledProcessError, FileNotFoundError):
            pass
        
        return None

    def regions_selected(self, config):
        """Handle regions and configuration from the multi-region selector"""
        if isinstance(config, dict) and 'regions' in config:
            # New format with advanced options
            self.selected_regions = config['regions'].copy()
            self.v1_processing_config = config
            region_count = len(config['regions'])
            
            # Update status with advanced options info
            advanced_features = []
            if config.get('smart_selection_enabled'):
                advanced_features.append(f"Smart Selection ({config.get('target_frame_count', 100)} frames)")
            if config.get('neural_enhancement_enabled'):
                advanced_features.append("Neural Enhancement")
            if config.get('temporal_tracking_enabled'):
                advanced_features.append("Temporal Tracking")
            
            features_str = " + ".join(advanced_features) if advanced_features else "Standard"
            
            if region_count > 0:
                self.status_label.setText(f"✅ {region_count} region(s) configured with {features_str}")
                self.multi_region_btn.setText(f"🎯 EDIT REGIONS ({region_count})")
            else:
                self.status_label.setText("No regions selected. Configure regions for V1 processing...")
                self.multi_region_btn.setText("🎯 SELECT REGIONS")
        else:
            # Legacy format (just regions list)
            self.selected_regions = config.copy() if isinstance(config, list) else []
            self.v1_processing_config = {'regions': self.selected_regions}
            region_count = len(self.selected_regions)
            
            if region_count > 0:
                self.status_label.setText(f"✅ {region_count} region(s) configured for V1 decryption")
                self.multi_region_btn.setText(f"🎯 EDIT REGIONS ({region_count})")
            else:
                self.status_label.setText("No regions selected. Configure regions for V1 processing...")
                self.multi_region_btn.setText("🎯 SELECT REGIONS")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())