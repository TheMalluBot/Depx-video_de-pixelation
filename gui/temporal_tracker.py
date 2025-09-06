# Temporal Region Tracker - Prototype Implementation
# SPDX-License-Identifier: CC0-1.0

import sys
import cv2
import numpy as np
from pathlib import Path
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, 
                           QSlider, QFrame, QGridLayout, QSpinBox, QCheckBox, QComboBox,
                           QMessageBox, QProgressBar, QGroupBox)
from PyQt5.QtCore import Qt, pyqtSignal, QTimer, QThread, QRect
from PyQt5.QtGui import QPixmap, QPainter, QPen, QColor, QFont
from PIL import Image
import json
from typing import List, Dict, Tuple, Optional


class MotionTracker:
    """OpenCV-based motion tracking for regions"""
    
    def __init__(self):
        # Lucas-Kanade optical flow parameters
        self.lk_params = dict(
            winSize=(15, 15),
            maxLevel=2,
            criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 10, 0.03)
        )
        
        # Feature detection parameters
        self.feature_params = dict(
            maxCorners=100,
            qualityLevel=0.3,
            minDistance=7,
            blockSize=7
        )
    
    def extract_region_features(self, frame: np.ndarray, region: Dict) -> np.ndarray:
        """Extract trackable features from region"""
        x, y, w, h = region['x'], region['y'], region['width'], region['height']
        
        # Extract region of interest
        roi = frame[y:y+h, x:x+w]
        gray_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY) if len(roi.shape) == 3 else roi
        
        # Detect features
        features = cv2.goodFeaturesToTrack(gray_roi, **self.feature_params)
        
        if features is not None:
            # Convert to global coordinates
            features[:, :, 0] += x  # Add x offset
            features[:, :, 1] += y  # Add y offset
            
        return features
    
    def track_features(self, prev_frame: np.ndarray, curr_frame: np.ndarray, 
                      prev_features: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Track features using Lucas-Kanade optical flow"""
        if prev_features is None or len(prev_features) == 0:
            return None, None
        
        # Convert to grayscale
        prev_gray = cv2.cvtColor(prev_frame, cv2.COLOR_BGR2GRAY) if len(prev_frame.shape) == 3 else prev_frame
        curr_gray = cv2.cvtColor(curr_frame, cv2.COLOR_BGR2GRAY) if len(curr_frame.shape) == 3 else curr_frame
        
        # Track features
        next_features, status, error = cv2.calcOpticalFlowPyrLK(
            prev_gray, curr_gray, prev_features, None, **self.lk_params
        )
        
        # Filter good features
        good_new = next_features[status == 1]
        good_old = prev_features[status == 1]
        
        return good_new, good_old
    
    def estimate_region_transform(self, old_features: np.ndarray, 
                                 new_features: np.ndarray) -> Optional[Dict]:
        """Estimate region transformation from feature correspondences"""
        if old_features is None or new_features is None or len(old_features) < 4:
            return None
        
        try:
            # Calculate transformation matrix
            transform_matrix, mask = cv2.estimateAffinePartial2D(
                old_features, new_features, method=cv2.RANSAC, ransacReprojThreshold=3.0
            )
            
            if transform_matrix is not None:
                # Extract translation, rotation, and scale
                tx, ty = transform_matrix[0, 2], transform_matrix[1, 2]
                scale = np.sqrt(transform_matrix[0, 0]**2 + transform_matrix[0, 1]**2)
                angle = np.arctan2(transform_matrix[1, 0], transform_matrix[0, 0])
                
                return {
                    'translation': (tx, ty),
                    'scale': scale,
                    'rotation': angle,
                    'confidence': np.sum(mask) / len(mask) if mask is not None else 0.0
                }
        except Exception as e:
            print(f"Transform estimation failed: {e}")
            
        return None


class TemporalRegionWidget(QWidget):
    """Widget for temporal region tracking visualization and control"""
    
    region_updated = pyqtSignal(int, dict)  # frame_index, region_data
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.video_frames = []
        self.regions = {}  # frame_index -> list of regions
        self.current_frame = 0
        self.tracker = MotionTracker()
        self.region_features = {}  # region_id -> features for current frame
        self.init_ui()
        self.apply_styling()
        
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Video control section
        control_group = QGroupBox("🎬 Temporal Navigation")
        control_layout = QVBoxLayout()
        
        # Frame slider
        slider_layout = QHBoxLayout()
        self.frame_slider = QSlider(Qt.Horizontal)
        self.frame_slider.valueChanged.connect(self.frame_changed)
        
        self.frame_label = QLabel("Frame: 0/0")
        self.frame_label.setMinimumWidth(100)
        
        slider_layout.addWidget(self.frame_slider)
        slider_layout.addWidget(self.frame_label)
        control_layout.addLayout(slider_layout)
        
        # Playback controls
        playback_layout = QHBoxLayout()
        
        self.play_btn = QPushButton("▶️ PLAY")
        self.play_btn.clicked.connect(self.toggle_playback)
        
        self.step_back_btn = QPushButton("⏮️")
        self.step_back_btn.clicked.connect(self.step_backward)
        
        self.step_forward_btn = QPushButton("⏭️")  
        self.step_forward_btn.clicked.connect(self.step_forward)
        
        self.speed_combo = QComboBox()
        self.speed_combo.addItems(["0.25x", "0.5x", "1x", "2x", "4x"])
        self.speed_combo.setCurrentText("1x")
        
        playback_layout.addWidget(self.step_back_btn)
        playback_layout.addWidget(self.play_btn)
        playback_layout.addWidget(self.step_forward_btn)
        playback_layout.addWidget(QLabel("Speed:"))
        playback_layout.addWidget(self.speed_combo)
        playback_layout.addStretch()
        
        control_layout.addLayout(playback_layout)
        control_group.setLayout(control_layout)
        layout.addWidget(control_group)
        
        # Tracking controls
        tracking_group = QGroupBox("🎯 Region Tracking")
        tracking_layout = QGridLayout()
        
        tracking_layout.addWidget(QLabel("Tracking Method:"), 0, 0)
        self.tracking_method = QComboBox()
        self.tracking_method.addItems([
            "Optical Flow (Lucas-Kanade)",
            "Template Matching", 
            "Feature Matching",
            "Manual Keyframes Only"
        ])
        tracking_layout.addWidget(self.tracking_method, 0, 1)
        
        self.auto_track_enabled = QCheckBox("Enable Auto-Tracking")
        self.auto_track_enabled.setChecked(True)
        tracking_layout.addWidget(self.auto_track_enabled, 1, 0)
        
        self.show_features = QCheckBox("Show Tracking Features")
        tracking_layout.addWidget(self.show_features, 1, 1)
        
        tracking_layout.addWidget(QLabel("Confidence Threshold:"), 2, 0)
        self.confidence_threshold = QSpinBox()
        self.confidence_threshold.setRange(50, 95)
        self.confidence_threshold.setValue(75)
        self.confidence_threshold.setSuffix("%")
        tracking_layout.addWidget(self.confidence_threshold, 2, 1)
        
        tracking_group.setLayout(tracking_layout)
        layout.addWidget(tracking_group)
        
        # Region management
        region_group = QGroupBox("📝 Keyframe Management")
        region_layout = QHBoxLayout()
        
        self.set_keyframe_btn = QPushButton("🔑 SET KEYFRAME")
        self.set_keyframe_btn.clicked.connect(self.set_keyframe)
        
        self.interpolate_btn = QPushButton("🔄 INTERPOLATE")
        self.interpolate_btn.clicked.connect(self.interpolate_regions)
        
        self.track_forward_btn = QPushButton("⏩ TRACK FORWARD")
        self.track_forward_btn.clicked.connect(self.track_forward)
        
        region_layout.addWidget(self.set_keyframe_btn)
        region_layout.addWidget(self.interpolate_btn)
        region_layout.addWidget(self.track_forward_btn)
        region_layout.addStretch()
        
        region_group.setLayout(region_layout)
        layout.addWidget(region_group)
        
        # Progress and status
        status_group = QGroupBox("📊 Tracking Status")
        status_layout = QVBoxLayout()
        
        self.tracking_progress = QProgressBar()
        self.tracking_progress.setVisible(False)
        
        self.status_label = QLabel("Load video frames to begin temporal tracking")
        self.status_label.setAlignment(Qt.AlignCenter)
        
        status_layout.addWidget(self.tracking_progress)
        status_layout.addWidget(self.status_label)
        status_group.setLayout(status_layout)
        layout.addWidget(status_group)
        
        self.setLayout(layout)
        
        # Timer for playback
        self.playback_timer = QTimer()
        self.playback_timer.timeout.connect(self.next_frame)
        self.playing = False
        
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
        
        QPushButton {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                stop:0 #004466, stop:1 #002244);
            border: 2px solid #0088cc;
            border-radius: 6px;
            color: #ffffff;
            font-size: 11px;
            font-weight: bold;
            padding: 8px 15px;
            min-height: 25px;
        }
        
        QPushButton:hover {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                stop:0 #0066aa, stop:1 #004488);
            border-color: #00aaff;
        }
        
        QSlider::groove:horizontal {
            border: 1px solid #333366;
            height: 8px;
            background: rgba(0, 0, 0, 0.7);
            border-radius: 4px;
        }
        
        QSlider::handle:horizontal {
            background: #0088cc;
            border: 2px solid #00aaff;
            width: 18px;
            margin: -2px 0;
            border-radius: 9px;
        }
        
        QSlider::sub-page:horizontal {
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                stop:0 #00ff88, stop:1 #00ccff);
            border: 1px solid #333366;
            height: 8px;
            border-radius: 4px;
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
        
        QLabel {
            color: #aaaaaa;
            font-size: 11px;
        }
        """)
        
    def load_video_frames(self, frame_paths: List[str]):
        """Load video frames for temporal tracking"""
        self.video_frames.clear()
        
        for frame_path in frame_paths:
            try:
                frame = cv2.imread(frame_path)
                if frame is not None:
                    self.video_frames.append(frame)
            except Exception as e:
                print(f"Error loading frame {frame_path}: {e}")
                
        if self.video_frames:
            self.frame_slider.setRange(0, len(self.video_frames) - 1)
            self.frame_slider.setValue(0)
            self.current_frame = 0
            self.update_frame_display()
            self.status_label.setText(f"Loaded {len(self.video_frames)} frames for tracking")
        else:
            self.status_label.setText("No frames loaded - check file paths")
            
    def frame_changed(self, frame_index: int):
        """Handle frame slider changes"""
        self.current_frame = frame_index
        self.update_frame_display()
        
    def update_frame_display(self):
        """Update frame display and tracking visualization"""
        if self.video_frames:
            total_frames = len(self.video_frames)
            self.frame_label.setText(f"Frame: {self.current_frame + 1}/{total_frames}")
            
            # Update region display for current frame
            if self.current_frame in self.regions:
                regions = self.regions[self.current_frame]
                self.status_label.setText(f"Frame {self.current_frame + 1}: {len(regions)} region(s) tracked")
            else:
                self.status_label.setText(f"Frame {self.current_frame + 1}: No regions defined")
                
    def toggle_playback(self):
        """Toggle video playback"""
        if not self.playing:
            speed_text = self.speed_combo.currentText()
            speed_multiplier = float(speed_text.replace('x', ''))
            interval = int(33 / speed_multiplier)  # ~30fps base
            
            self.playback_timer.start(interval)
            self.play_btn.setText("⏸️ PAUSE")
            self.playing = True
        else:
            self.playback_timer.stop()
            self.play_btn.setText("▶️ PLAY")
            self.playing = False
            
    def next_frame(self):
        """Advance to next frame during playback"""
        if self.current_frame < len(self.video_frames) - 1:
            self.frame_slider.setValue(self.current_frame + 1)
        else:
            self.toggle_playback()  # Stop at end
            
    def step_backward(self):
        """Step backward one frame"""
        if self.current_frame > 0:
            self.frame_slider.setValue(self.current_frame - 1)
            
    def step_forward(self):
        """Step forward one frame"""
        if self.current_frame < len(self.video_frames) - 1:
            self.frame_slider.setValue(self.current_frame + 1)
            
    def set_keyframe(self):
        """Set current frame as keyframe for region tracking"""
        if not self.video_frames:
            QMessageBox.warning(self, "No Video", "Load video frames first")
            return
            
        # This would integrate with the region selector
        # For now, show placeholder functionality
        self.status_label.setText(f"Keyframe set at frame {self.current_frame + 1}")
        
    def interpolate_regions(self):
        """Interpolate regions between keyframes"""
        if len(self.regions) < 2:
            QMessageBox.information(self, "Need Keyframes", "Set at least 2 keyframes to interpolate")
            return
            
        # Placeholder for interpolation logic
        self.status_label.setText("Interpolating regions between keyframes...")
        
    def track_forward(self):
        """Track regions forward from current frame"""
        if not self.auto_track_enabled.isChecked():
            QMessageBox.information(self, "Tracking Disabled", "Enable auto-tracking first")
            return
            
        if self.current_frame not in self.regions:
            QMessageBox.warning(self, "No Regions", "Define regions for current frame first")
            return
            
        # Start tracking from current frame
        self.start_forward_tracking()
        
    def start_forward_tracking(self):
        """Begin forward tracking operation"""
        start_frame = self.current_frame
        regions = self.regions.get(start_frame, [])
        
        if not regions:
            return
            
        # Show progress
        self.tracking_progress.setVisible(True)
        self.tracking_progress.setRange(start_frame, len(self.video_frames) - 1)
        
        # Track each region forward
        for region in regions:
            self.track_region_forward(region, start_frame)
            
        self.tracking_progress.setVisible(False)
        self.status_label.setText("Forward tracking completed")
        
    def track_region_forward(self, region: Dict, start_frame: int):
        """Track a single region forward through frames"""
        if start_frame >= len(self.video_frames) - 1:
            return
            
        # Extract features from initial region
        prev_frame = self.video_frames[start_frame]
        features = self.tracker.extract_region_features(prev_frame, region)
        
        if features is None or len(features) == 0:
            return
            
        current_region = region.copy()
        
        # Track through subsequent frames
        for frame_idx in range(start_frame + 1, len(self.video_frames)):
            curr_frame = self.video_frames[frame_idx]
            
            # Track features
            new_features, old_features = self.tracker.track_features(
                prev_frame, curr_frame, features
            )
            
            if new_features is None or len(new_features) < 4:
                break  # Lost tracking
                
            # Estimate transformation
            transform = self.tracker.estimate_region_transform(old_features, new_features)
            
            if transform and transform['confidence'] >= self.confidence_threshold.value() / 100.0:
                # Apply transformation to region
                tx, ty = transform['translation']
                current_region['x'] += int(tx)
                current_region['y'] += int(ty)
                
                # Store tracked region
                if frame_idx not in self.regions:
                    self.regions[frame_idx] = []
                self.regions[frame_idx].append(current_region.copy())
                
                # Update for next iteration
                features = new_features
                prev_frame = curr_frame
                
                # Update progress
                self.tracking_progress.setValue(frame_idx)
            else:
                break  # Low confidence, stop tracking
                
        return current_region


if __name__ == '__main__':
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    widget = TemporalRegionWidget()
    widget.setWindowTitle('Temporal Region Tracker - Prototype')
    widget.resize(800, 600)
    widget.show()
    sys.exit(app.exec_())