# Real-Time Preview System for V1 Processing
# SPDX-License-Identifier: CC0-1.0

import sys
import cv2
import numpy as np
from pathlib import Path
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, 
                           QSlider, QFrame, QProgressBar, QGroupBox, QComboBox,
                           QCheckBox, QSpinBox)
from PyQt5.QtCore import Qt, pyqtSignal, QTimer, QThread
from PyQt5.QtGui import QPixmap, QPainter, QPen, QColor, QFont
from PIL import Image
import torch
from typing import List, Dict, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PreviewProcessor(QThread):
    """Background thread for processing preview frames"""
    
    preview_ready = pyqtSignal(object)  # QPixmap
    processing_failed = pyqtSignal(str)  # Error message
    
    def __init__(self, frame_paths: List[str], regions: List[Dict], preview_config: Dict):
        super().__init__()
        self.frame_paths = frame_paths
        self.regions = regions
        self.preview_config = preview_config
        self.should_stop = False
    
    def run(self):
        """Process frames for preview"""
        try:
            # Import processing modules
            sys.path.append(str(Path(__file__).parent.parent / "ai"))
            sys.path.append(str(Path(__file__).parent.parent / "de-pixelate_gaV-O6NPWrI" / "v1"))
            
            from neural_enhancer import AdaptiveMosaicDetector
            
            # Initialize detector
            detector = AdaptiveMosaicDetector()
            
            # Process a subset of frames for preview
            max_preview_frames = min(10, len(self.frame_paths))
            preview_frames = self.frame_paths[:max_preview_frames]
            
            accumulated_results = {}
            
            for i, frame_path in enumerate(preview_frames):
                if self.should_stop:
                    return
                
                # Load frame
                frame = cv2.imread(frame_path)
                if frame is None:
                    continue
                
                # Process each region
                for region in self.regions:
                    region_name = region['name']
                    
                    if region_name not in accumulated_results:
                        accumulated_results[region_name] = []
                    
                    # Extract region
                    x, y, w, h = region['x'], region['y'], region['width'], region['height']
                    region_frame = frame[y:y+h, x:x+w]
                    
                    # Quick mosaic detection for preview
                    if self.preview_config.get('use_adaptive_detection', True):
                        detection_result = detector.detect_parameters(
                            region_frame, 
                            {'x': 0, 'y': 0, 'width': w, 'height': h},
                            method='hybrid'
                        )
                        cell_w, cell_h = detection_result['cell_width'], detection_result['cell_height']
                    else:
                        cell_w, cell_h = 25.0, 25.0  # Default
                    
                    # Simulate pixel sampling for preview
                    preview_result = self._create_preview_result(region_frame, cell_w, cell_h)
                    accumulated_results[region_name].append(preview_result)
                
                # Create combined preview after processing several frames
                if i >= 3:  # After processing a few frames
                    combined_preview = self._create_combined_preview(accumulated_results)
                    self.preview_ready.emit(combined_preview)
            
            # Final preview
            if accumulated_results:
                final_preview = self._create_combined_preview(accumulated_results)
                self.preview_ready.emit(final_preview)
                
        except Exception as e:
            logger.error(f"Preview processing failed: {e}")
            self.processing_failed.emit(str(e))
    
    def stop(self):
        """Stop preview processing"""
        self.should_stop = True
    
    def _create_preview_result(self, region_frame: np.ndarray, cell_w: float, cell_h: float) -> np.ndarray:
        """Create preview result for a region"""
        h, w = region_frame.shape[:2]
        
        # Create accumulator
        accumulator = np.zeros_like(region_frame, dtype=np.float32)
        count_mask = np.zeros((h, w), dtype=np.float32)
        
        # Sample from cell centers (simplified)
        y_pos = cell_h / 2
        while y_pos < h:
            x_pos = cell_w / 2
            while x_pos < w:
                y_int, x_int = int(y_pos), int(x_pos)
                if 0 <= y_int < h and 0 <= x_int < w:
                    accumulator[y_int, x_int] = region_frame[y_int, x_int]
                    count_mask[y_int, x_int] = 1.0
                x_pos += cell_w
            y_pos += cell_h
        
        return accumulator
    
    def _create_combined_preview(self, accumulated_results: Dict) -> QPixmap:
        """Create combined preview from all regions"""
        # Find canvas size
        max_width, max_height = 0, 0
        for region_name, results in accumulated_results.items():
            if results:
                h, w = results[0].shape[:2]
                max_width = max(max_width, w)
                max_height = max(max_height, h)
        
        # Create preview canvas
        canvas_width = max_width * len(accumulated_results)
        canvas_height = max_height
        canvas = np.zeros((canvas_height, canvas_width, 3), dtype=np.uint8)
        
        # Place region previews side by side
        x_offset = 0
        for region_name, results in accumulated_results.items():
            if results:
                # Average the accumulated results
                avg_result = np.mean(results, axis=0).astype(np.uint8)
                h, w = avg_result.shape[:2]
                
                canvas[0:h, x_offset:x_offset+w] = avg_result
                x_offset += max_width
        
        # Convert to QPixmap
        if canvas.shape[2] == 3:  # BGR to RGB
            canvas = cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB)
        
        height, width, channel = canvas.shape
        bytes_per_line = 3 * width
        q_image = QPixmap.fromImage(
            Image.fromarray(canvas).toqimage() if hasattr(Image.fromarray(canvas), 'toqimage')
            else QPixmap()
        )
        
        # Fallback: create simple preview
        if q_image.isNull():
            q_image = QPixmap(canvas_width, canvas_height)
            q_image.fill(QColor(50, 50, 50))
        
        return q_image


class RealTimePreviewWidget(QWidget):
    """Real-time preview widget for V1 processing"""
    
    preview_settings_changed = pyqtSignal(dict)  # Emit when settings change
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.frame_paths = []
        self.regions = []
        self.preview_processor = None
        self.preview_enabled = False
        self.init_ui()
        self.apply_styling()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Preview controls
        controls_group = QGroupBox("🔬 Real-Time Preview")
        controls_layout = QVBoxLayout()
        
        # Enable/disable preview
        self.enable_preview_cb = QCheckBox("Enable Real-Time Preview")
        self.enable_preview_cb.setChecked(False)
        self.enable_preview_cb.stateChanged.connect(self.toggle_preview)
        controls_layout.addWidget(self.enable_preview_cb)
        
        # Preview quality settings
        quality_layout = QHBoxLayout()
        quality_layout.addWidget(QLabel("Preview Quality:"))
        
        self.quality_combo = QComboBox()
        self.quality_combo.addItems(["Fast (Low Quality)", "Balanced", "High Quality"])
        self.quality_combo.setCurrentIndex(1)  # Balanced by default
        self.quality_combo.currentTextChanged.connect(self.on_settings_changed)
        quality_layout.addWidget(self.quality_combo)
        controls_layout.addLayout(quality_layout)
        
        # Update frequency
        freq_layout = QHBoxLayout()
        freq_layout.addWidget(QLabel("Update Frequency:"))
        
        self.freq_spin = QSpinBox()
        self.freq_spin.setRange(1, 10)
        self.freq_spin.setValue(3)
        self.freq_spin.setSuffix(" sec")
        self.freq_spin.valueChanged.connect(self.on_settings_changed)
        freq_layout.addWidget(self.freq_spin)
        controls_layout.addLayout(freq_layout)
        
        # Advanced options
        self.use_adaptive_cb = QCheckBox("Use Adaptive Detection")
        self.use_adaptive_cb.setChecked(True)
        self.use_adaptive_cb.stateChanged.connect(self.on_settings_changed)
        controls_layout.addWidget(self.use_adaptive_cb)
        
        controls_group.setLayout(controls_layout)
        layout.addWidget(controls_group)
        
        # Preview display
        preview_group = QGroupBox("📺 Preview Display")
        preview_layout = QVBoxLayout()
        
        self.preview_label = QLabel("Real-time preview will appear here")
        self.preview_label.setMinimumHeight(200)
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setStyleSheet("""
            QLabel {
                background: #2a2a3e;
                border: 2px dashed #555577;
                border-radius: 8px;
                color: #888888;
                font-size: 14px;
            }
        """)
        preview_layout.addWidget(self.preview_label)
        
        # Preview status
        self.status_label = QLabel("Preview disabled - enable to see real-time results")
        self.status_label.setAlignment(Qt.AlignCenter)
        preview_layout.addWidget(self.status_label)
        
        # Progress bar for preview processing
        self.preview_progress = QProgressBar()
        self.preview_progress.setVisible(False)
        preview_layout.addWidget(self.preview_progress)
        
        preview_group.setLayout(preview_layout)
        layout.addWidget(preview_group)
        
        # Comparison controls
        comparison_group = QGroupBox("🔄 Comparison View")
        comparison_layout = QHBoxLayout()
        
        self.show_original_cb = QCheckBox("Show Original")
        self.show_original_cb.setChecked(True)
        comparison_layout.addWidget(self.show_original_cb)
        
        self.show_processed_cb = QCheckBox("Show Processed")
        self.show_processed_cb.setChecked(True)
        comparison_layout.addWidget(self.show_processed_cb)
        
        self.show_diff_cb = QCheckBox("Show Difference")
        comparison_layout.addWidget(self.show_diff_cb)
        
        comparison_group.setLayout(comparison_layout)
        layout.addWidget(comparison_group)
        
        self.setLayout(layout)
        
        # Timer for preview updates
        self.preview_timer = QTimer()
        self.preview_timer.timeout.connect(self.update_preview)
    
    def apply_styling(self):
        """Apply cyberpunk theme styling"""
        self.setStyleSheet("""
        QWidget {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                stop:0 #0a0a0a, stop:1 #1a1a2e);
            color: #ffffff;
            font-family: 'Courier New', monospace;
        }
        
        QGroupBox {
            font-size: 12px;
            font-weight: bold;
            color: #00ccff;
            border: 2px solid #333366;
            border-radius: 8px;
            margin-top: 10px;
            padding-top: 10px;
        }
        
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 8px 0 8px;
        }
        
        QCheckBox {
            spacing: 8px;
        }
        
        QCheckBox::indicator {
            width: 16px;
            height: 16px;
        }
        
        QCheckBox::indicator:unchecked {
            border: 2px solid #555577;
            background: #2a2a3e;
            border-radius: 3px;
        }
        
        QCheckBox::indicator:checked {
            border: 2px solid #00ccff;
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                stop:0 #00ff88, stop:1 #00ccff);
            border-radius: 3px;
        }
        
        QComboBox, QSpinBox {
            background: #2a2a3e;
            border: 2px solid #555577;
            border-radius: 4px;
            padding: 4px 8px;
            min-height: 20px;
        }
        
        QComboBox:focus, QSpinBox:focus {
            border-color: #00ccff;
        }
        
        QProgressBar {
            border: 2px solid #333366;
            border-radius: 8px;
            text-align: center;
            background: rgba(0, 0, 0, 0.7);
        }
        
        QProgressBar::chunk {
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                stop:0 #00ff88, stop:1 #00ccff);
            border-radius: 6px;
        }
        """)
    
    def set_data(self, frame_paths: List[str], regions: List[Dict]):
        """Set frame paths and regions for preview"""
        self.frame_paths = frame_paths
        self.regions = regions
        
        if self.preview_enabled:
            self.start_preview()
    
    def toggle_preview(self, enabled: bool):
        """Toggle preview on/off"""
        self.preview_enabled = enabled
        
        if enabled and self.frame_paths and self.regions:
            self.start_preview()
        else:
            self.stop_preview()
    
    def start_preview(self):
        """Start preview processing"""
        if not self.frame_paths or not self.regions:
            self.status_label.setText("No data available for preview")
            return
        
        self.status_label.setText("Starting preview generation...")
        self.preview_progress.setVisible(True)
        self.preview_progress.setRange(0, 0)  # Indeterminate
        
        # Get preview configuration
        preview_config = {
            'quality': self.quality_combo.currentText(),
            'use_adaptive_detection': self.use_adaptive_cb.isChecked(),
            'show_original': self.show_original_cb.isChecked(),
            'show_processed': self.show_processed_cb.isChecked(),
            'show_difference': self.show_diff_cb.isChecked()
        }
        
        # Start preview processor
        self.preview_processor = PreviewProcessor(
            self.frame_paths, 
            self.regions, 
            preview_config
        )
        self.preview_processor.preview_ready.connect(self.display_preview)
        self.preview_processor.processing_failed.connect(self.preview_error)
        self.preview_processor.start()
        
        # Start update timer
        update_interval = self.freq_spin.value() * 1000  # Convert to milliseconds
        self.preview_timer.start(update_interval)
    
    def stop_preview(self):
        """Stop preview processing"""
        self.preview_timer.stop()
        
        if self.preview_processor and self.preview_processor.isRunning():
            self.preview_processor.stop()
            self.preview_processor.wait()
        
        self.preview_progress.setVisible(False)
        self.status_label.setText("Preview disabled")
        self.preview_label.setText("Real-time preview will appear here")
    
    def update_preview(self):
        """Update preview (called by timer)"""
        if self.preview_enabled and self.preview_processor and not self.preview_processor.isRunning():
            # Restart preview if it stopped
            self.start_preview()
    
    def display_preview(self, preview_pixmap: QPixmap):
        """Display the generated preview"""
        if preview_pixmap and not preview_pixmap.isNull():
            # Scale pixmap to fit label
            scaled_pixmap = preview_pixmap.scaled(
                self.preview_label.size(), 
                Qt.KeepAspectRatio, 
                Qt.SmoothTransformation
            )
            self.preview_label.setPixmap(scaled_pixmap)
            self.status_label.setText(f"Preview updated - {len(self.regions)} region(s)")
        else:
            self.preview_label.setText("Preview generation failed")
        
        self.preview_progress.setVisible(False)
    
    def preview_error(self, error_message: str):
        """Handle preview error"""
        self.status_label.setText(f"Preview error: {error_message}")
        self.preview_progress.setVisible(False)
        self.preview_label.setText("Preview unavailable - check data and settings")
    
    def on_settings_changed(self):
        """Handle settings changes"""
        if self.preview_enabled:
            # Restart preview with new settings
            self.stop_preview()
            self.start_preview()
        
        # Emit settings change signal
        settings = {
            'quality': self.quality_combo.currentText(),
            'update_frequency': self.freq_spin.value(),
            'use_adaptive_detection': self.use_adaptive_cb.isChecked()
        }
        self.preview_settings_changed.emit(settings)


if __name__ == '__main__':
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    widget = RealTimePreviewWidget()
    widget.setWindowTitle('Real-Time Preview System')
    widget.resize(600, 800)
    widget.show()
    sys.exit(app.exec_())