# Region Selection GUI for V1 Multi-Area Workflow
# SPDX-License-Identifier: CC0-1.0

import sys
import os
from pathlib import Path
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, 
                           QListWidget, QListWidgetItem, QFrame, QScrollArea, QSpinBox,
                           QGroupBox, QGridLayout, QMessageBox, QFileDialog, QDialog,
                           QDialogButtonBox, QLineEdit, QComboBox, QCheckBox, QTabWidget)
from PyQt5.QtCore import Qt, pyqtSignal, QRect
from PyQt5.QtGui import QPixmap, QPainter, QPen, QColor, QFont, QBrush
from PIL import Image
import json

# Import temporal tracking components
from .temporal_tracker import TemporalRegionWidget
# Import real-time preview system
from .preview_system import RealTimePreviewWidget


class RegionDrawWidget(QLabel):
    """Interactive widget for drawing selection rectangles on video frames"""
    
    region_selected = pyqtSignal(dict)  # Emits region data: {x, y, width, height, name}
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.image_path = None
        self.original_pixmap = None
        self.regions = []  # List of selected regions
        self.current_region = None
        self.drawing = False
        self.start_point = None
        self.setMinimumSize(800, 600)
        self.setStyleSheet("""
            QLabel {
                background: #1a1a2e;
                border: 2px solid #333366;
                border-radius: 10px;
            }
        """)
        
    def load_image(self, image_path):
        """Load video frame for region selection"""
        self.image_path = Path(image_path)
        if not self.image_path.exists():
            return False
            
        # Load and scale image to fit widget
        pixmap = QPixmap(str(image_path))
        scaled_pixmap = pixmap.scaled(
            self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
        )
        self.original_pixmap = scaled_pixmap
        self.update_display()
        return True
        
    def update_display(self):
        """Update display with current regions drawn"""
        if not self.original_pixmap:
            return
            
        display_pixmap = self.original_pixmap.copy()
        painter = QPainter(display_pixmap)
        
        # Draw existing regions
        for i, region in enumerate(self.regions):
            color = QColor(0, 255, 136) if i % 2 == 0 else QColor(0, 204, 255)
            pen = QPen(color, 3)
            painter.setPen(pen)
            
            rect = QRect(region['x'], region['y'], region['width'], region['height'])
            painter.drawRect(rect)
            
            # Draw region label
            painter.setFont(QFont('Courier New', 12, QFont.Bold))
            painter.drawText(rect.topLeft() + QPoint(5, -5), region['name'])
            
        # Draw current region being drawn
        if self.current_region and self.drawing:
            pen = QPen(QColor(255, 255, 0), 2, Qt.DashLine)
            painter.setPen(pen)
            rect = QRect(
                self.current_region['x'], self.current_region['y'],
                self.current_region['width'], self.current_region['height']
            )
            painter.drawRect(rect)
            
        painter.end()
        self.setPixmap(display_pixmap)
        
    def mousePressEvent(self, event):
        """Start drawing a new region"""
        if event.button() == Qt.LeftButton and self.original_pixmap:
            self.drawing = True
            self.start_point = event.pos()
            self.current_region = {
                'x': event.x(),
                'y': event.y(), 
                'width': 0,
                'height': 0,
                'name': f'Region_{len(self.regions) + 1}'
            }
            
    def mouseMoveEvent(self, event):
        """Update region size while drawing"""
        if self.drawing and self.current_region:
            self.current_region['width'] = event.x() - self.current_region['x']
            self.current_region['height'] = event.y() - self.current_region['y']
            self.update_display()
            
    def mouseReleaseEvent(self, event):
        """Finish drawing region"""
        if self.drawing and self.current_region:
            self.drawing = False
            
            # Validate region size (minimum 50x50 pixels)
            if abs(self.current_region['width']) >= 50 and abs(self.current_region['height']) >= 50:
                # Normalize negative dimensions
                if self.current_region['width'] < 0:
                    self.current_region['x'] += self.current_region['width']
                    self.current_region['width'] = abs(self.current_region['width'])
                if self.current_region['height'] < 0:
                    self.current_region['y'] += self.current_region['height']
                    self.current_region['height'] = abs(self.current_region['height'])
                    
                self.regions.append(self.current_region.copy())
                self.region_selected.emit(self.current_region)
                
            self.current_region = None
            self.update_display()
            
    def clear_regions(self):
        """Clear all selected regions"""
        self.regions.clear()
        self.update_display()
        
    def remove_region(self, index):
        """Remove specific region by index"""
        if 0 <= index < len(self.regions):
            self.regions.pop(index)
            # Rename remaining regions
            for i, region in enumerate(self.regions):
                region['name'] = f'Region_{i + 1}'
            self.update_display()


class RegionConfigDialog(QDialog):
    """Dialog for configuring individual region properties"""
    
    def __init__(self, region_data, parent=None):
        super().__init__(parent)
        self.region_data = region_data.copy()
        self.init_ui()
        
    def init_ui(self):
        self.setWindowTitle(f"Configure {self.region_data['name']}")
        self.setFixedSize(400, 350)
        
        layout = QVBoxLayout()
        
        # Region name
        name_group = QGroupBox("Region Identification")
        name_layout = QGridLayout()
        
        name_layout.addWidget(QLabel("Name:"), 0, 0)
        self.name_input = QLineEdit(self.region_data['name'])
        name_layout.addWidget(self.name_input, 0, 1)
        
        name_group.setLayout(name_layout)
        layout.addWidget(name_group)
        
        # Position and size
        pos_group = QGroupBox("Region Geometry") 
        pos_layout = QGridLayout()
        
        pos_layout.addWidget(QLabel("X Position:"), 0, 0)
        self.x_spin = QSpinBox()
        self.x_spin.setRange(0, 9999)
        self.x_spin.setValue(self.region_data['x'])
        pos_layout.addWidget(self.x_spin, 0, 1)
        
        pos_layout.addWidget(QLabel("Y Position:"), 1, 0)  
        self.y_spin = QSpinBox()
        self.y_spin.setRange(0, 9999)
        self.y_spin.setValue(self.region_data['y'])
        pos_layout.addWidget(self.y_spin, 1, 1)
        
        pos_layout.addWidget(QLabel("Width:"), 2, 0)
        self.width_spin = QSpinBox()
        self.width_spin.setRange(50, 9999)
        self.width_spin.setValue(self.region_data['width'])
        pos_layout.addWidget(self.width_spin, 2, 1)
        
        pos_layout.addWidget(QLabel("Height:"), 3, 0)
        self.height_spin = QSpinBox()
        self.height_spin.setRange(50, 9999) 
        self.height_spin.setValue(self.region_data['height'])
        pos_layout.addWidget(self.height_spin, 3, 1)
        
        pos_group.setLayout(pos_layout)
        layout.addWidget(pos_group)
        
        # Processing options
        process_group = QGroupBox("Processing Options")
        process_layout = QGridLayout()
        
        process_layout.addWidget(QLabel("Mosaic Cell Size:"), 0, 0)
        self.cell_combo = QComboBox()
        self.cell_combo.addItems([
            "Auto-detect", "25x25px", "20x20px", "30x30px", "Custom"
        ])
        process_layout.addWidget(self.cell_combo, 0, 1)
        
        process_layout.addWidget(QLabel("Priority:"), 1, 0)
        self.priority_combo = QComboBox()
        self.priority_combo.addItems(["Normal", "High", "Low"])
        process_layout.addWidget(self.priority_combo, 1, 1)
        
        process_group.setLayout(process_layout)
        layout.addWidget(process_group)
        
        # Dialog buttons
        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel,
            Qt.Horizontal
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        
        self.setLayout(layout)
        
    def get_region_data(self):
        """Return updated region data"""
        return {
            'name': self.name_input.text(),
            'x': self.x_spin.value(),
            'y': self.y_spin.value(), 
            'width': self.width_spin.value(),
            'height': self.height_spin.value(),
            'cell_size': self.cell_combo.currentText(),
            'priority': self.priority_combo.currentText()
        }


class MultiRegionSelector(QWidget):
    """Main widget for V1 multi-region selection workflow"""
    
    regions_configured = pyqtSignal(list)  # Emits list of configured regions
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_frame = None
        self.regions = []
        self.init_ui()
        self.apply_styling()
        
    def init_ui(self):
        main_layout = QHBoxLayout()
        
        # Left panel with tabs for different modes
        left_panel = QFrame()
        left_layout = QVBoxLayout()
        
        # Mode selection
        mode_group = QGroupBox("🎯 Selection Mode")
        mode_layout = QVBoxLayout()
        
        self.temporal_mode = QCheckBox("🕐 Enable Temporal Tracking")
        self.temporal_mode.setToolTip("Track regions across multiple video frames automatically")
        self.temporal_mode.stateChanged.connect(self.toggle_temporal_mode)
        mode_layout.addWidget(self.temporal_mode)
        
        mode_group.setLayout(mode_layout)
        left_layout.addWidget(mode_group)
        
        # Create tab widget for different interfaces
        self.mode_tabs = QTabWidget()
        
        # Static mode tab (original functionality)
        self.static_tab = QWidget()
        self.setup_static_mode_tab()
        self.mode_tabs.addTab(self.static_tab, "📍 Static Regions")
        
        # Temporal mode tab (new functionality)
        self.temporal_tab = TemporalRegionWidget()
        self.temporal_tab.region_updated.connect(self.handle_temporal_region_update)
        self.mode_tabs.addTab(self.temporal_tab, "🕐 Temporal Tracking")
        
        # Real-time preview tab (advanced functionality)
        self.preview_tab = RealTimePreviewWidget()
        self.preview_tab.preview_settings_changed.connect(self.handle_preview_settings_changed)
        self.mode_tabs.addTab(self.preview_tab, "🔬 Real-Time Preview")
        
        left_layout.addWidget(self.mode_tabs)
        left_panel.setLayout(left_layout)
        
        # Right panel - Region management (shared between modes)
        right_panel = self.setup_right_panel()
        
        main_layout.addWidget(left_panel, 2)  # 2/3 of width
        main_layout.addWidget(right_panel, 1)  # 1/3 of width
        self.setLayout(main_layout)
    
    def setup_static_mode_tab(self):
        """Setup the static mode tab with original functionality"""
        layout = QVBoxLayout()
        
        # Frame selection
        frame_group = QGroupBox("📹 Frame Selection")
        frame_layout = QHBoxLayout()
        
        self.load_frame_btn = QPushButton("🖼️ LOAD FRAME")
        self.load_frame_btn.clicked.connect(self.load_frame)
        
        self.frame_label = QLabel("No frame loaded")
        self.frame_label.setObjectName("frameLabel")
        
        frame_layout.addWidget(self.load_frame_btn)
        frame_layout.addWidget(self.frame_label)
        frame_group.setLayout(frame_layout)
        layout.addWidget(frame_group)
        
        # Drawing area
        draw_group = QGroupBox("🎯 Region Selection")
        draw_layout = QVBoxLayout()
        
        instructions = QLabel("Click and drag to select pixelated regions.\nMinimum size: 50x50 pixels")
        instructions.setObjectName("instructionLabel")
        draw_layout.addWidget(instructions)
        
        # Scrollable drawing area
        scroll_area = QScrollArea()
        self.draw_widget = RegionDrawWidget()
        self.draw_widget.region_selected.connect(self.region_added)
        scroll_area.setWidget(self.draw_widget)
        scroll_area.setWidgetResizable(True)
        draw_layout.addWidget(scroll_area)
        
        draw_group.setLayout(draw_layout)
        layout.addWidget(draw_group)
        
        self.static_tab.setLayout(layout)
    
    def setup_right_panel(self):
        """Setup the right panel for region management"""
        right_panel = QFrame()
        right_panel.setFixedWidth(350)
        right_layout = QVBoxLayout()
        
        # Region list
        regions_group = QGroupBox("🔧 Selected Regions")
        regions_layout = QVBoxLayout()
        
        self.regions_list = QListWidget()
        self.regions_list.setObjectName("regionsList")
        self.regions_list.itemDoubleClicked.connect(self.edit_region)
        self.regions_list.itemSelectionChanged.connect(self.region_selection_changed)
        regions_layout.addWidget(self.regions_list)
        
        # Region controls
        controls_layout = QHBoxLayout()
        
        self.edit_btn = QPushButton("✏️ EDIT")
        self.edit_btn.clicked.connect(self.edit_selected_region)
        self.edit_btn.setEnabled(False)
        
        self.delete_btn = QPushButton("🗑️ DELETE")
        self.delete_btn.clicked.connect(self.delete_selected_region)
        self.delete_btn.setEnabled(False)
        
        controls_layout.addWidget(self.edit_btn)
        controls_layout.addWidget(self.delete_btn)
        regions_layout.addLayout(controls_layout)
        
        # Clear all button
        self.clear_all_btn = QPushButton("🧹 CLEAR ALL")
        self.clear_all_btn.clicked.connect(self.clear_all_regions)
        regions_layout.addWidget(self.clear_all_btn)
        
        regions_group.setLayout(regions_layout)
        right_layout.addWidget(regions_group)
        
        # Preset management
        preset_group = QGroupBox("💾 Preset Management")
        preset_layout = QVBoxLayout()
        
        preset_controls = QHBoxLayout()
        self.save_preset_btn = QPushButton("💾 SAVE")
        self.save_preset_btn.clicked.connect(self.save_regions_preset)
        
        self.load_preset_btn = QPushButton("📁 LOAD")
        self.load_preset_btn.clicked.connect(self.load_regions_preset)
        
        preset_controls.addWidget(self.save_preset_btn)
        preset_controls.addWidget(self.load_preset_btn)
        preset_layout.addLayout(preset_controls)
        
        preset_group.setLayout(preset_layout)
        right_layout.addWidget(preset_group)
        
        # Advanced options
        advanced_group = QGroupBox("🔬 Advanced Options")
        advanced_layout = QVBoxLayout()
        
        self.smart_selection_cb = QCheckBox("🧠 Enable Smart Frame Selection")
        self.smart_selection_cb.setChecked(True)
        self.smart_selection_cb.setToolTip("Use AI to select only the best frames for processing")
        advanced_layout.addWidget(self.smart_selection_cb)
        
        frame_count_layout = QHBoxLayout()
        frame_count_layout.addWidget(QLabel("Target Frame Count:"))
        self.frame_count_spin = QSpinBox()
        self.frame_count_spin.setRange(20, 500)
        self.frame_count_spin.setValue(100)
        self.frame_count_spin.setEnabled(self.smart_selection_cb.isChecked())
        self.smart_selection_cb.stateChanged.connect(
            lambda checked: self.frame_count_spin.setEnabled(checked)
        )
        frame_count_layout.addWidget(self.frame_count_spin)
        advanced_layout.addLayout(frame_count_layout)
        
        self.neural_enhancement_cb = QCheckBox("🧠 Enable Neural Enhancement")
        self.neural_enhancement_cb.setToolTip("Apply AI-powered quality improvement (requires trained model)")
        advanced_layout.addWidget(self.neural_enhancement_cb)
        
        advanced_group.setLayout(advanced_layout)
        right_layout.addWidget(advanced_group)
        
        # Process controls
        process_group = QGroupBox("⚡ Process Control")
        process_layout = QVBoxLayout()
        
        self.process_btn = QPushButton("🔓 PROCESS REGIONS")
        self.process_btn.setObjectName("processButton")
        self.process_btn.clicked.connect(self.process_regions)
        self.process_btn.setEnabled(False)
        process_layout.addWidget(self.process_btn)
        
        self.status_label = QLabel("Load a frame and select regions to begin.")
        self.status_label.setObjectName("statusLabel")
        self.status_label.setWordWrap(True)
        process_layout.addWidget(self.status_label)
        
        process_group.setLayout(process_layout)
        right_layout.addWidget(process_group)
        
        right_panel.setLayout(right_layout)
        return right_panel
    
    def toggle_temporal_mode(self, enabled):
        """Toggle between static and temporal tracking modes"""
        if enabled:
            self.mode_tabs.setCurrentWidget(self.temporal_tab)
            self.status_label.setText("Temporal tracking enabled. Load video frames to begin.")
        else:
            self.mode_tabs.setCurrentWidget(self.static_tab)
            self.status_label.setText("Static mode enabled. Load a frame and select regions.")
    
    def handle_temporal_region_update(self, frame_index, region_data):
        """Handle region updates from temporal tracking"""
        # Update the regions list with temporal data
        self.regions.append(region_data)
        self.update_regions_list()
        self.process_btn.setEnabled(len(self.regions) > 0)
        self.status_label.setText(f"Temporal regions updated. {len(self.regions)} region(s) tracked.")
    
    def load_video_frames_for_temporal(self, frame_paths):
        """Load video frames for temporal tracking mode"""
        if hasattr(self, 'temporal_tab'):
            self.temporal_tab.load_video_frames(frame_paths)
        
        # Store frame paths and update preview
        self._current_frame_paths = frame_paths
        if hasattr(self, 'preview_tab'):
            self.preview_tab.set_data(frame_paths, self.regions)
    
    def handle_preview_settings_changed(self, settings):
        """Handle preview settings changes"""
        self.status_label.setText(f"Preview settings updated: {settings['quality']}")
        # Update preview when settings change
        if hasattr(self, 'preview_tab') and self.regions:
            # Get current frame paths if available
            frame_paths = getattr(self, '_current_frame_paths', [])
            if frame_paths:
                self.preview_tab.set_data(frame_paths, self.regions)
        
    def apply_styling(self):
        """Apply cyberpunk theme styling"""
        self.setStyleSheet("""
        /* Main styling */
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
        
        QPushButton:pressed {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                stop:0 #002244, stop:1 #001122);
        }
        
        QPushButton:disabled {
            background: #333333;
            border-color: #666666;
            color: #888888;
        }
        
        #processButton {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                stop:0 #226600, stop:1 #113300);
            border: 3px solid #44aa00;
            font-size: 14px;
            min-height: 40px;
        }
        
        #processButton:hover {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                stop:0 #44aa00, stop:1 #226600);
            border-color: #66cc00;
        }
        
        QListWidget {
            background: rgba(0, 0, 0, 0.7);
            border: 1px solid #444466;
            border-radius: 5px;
            padding: 5px;
        }
        
        QListWidget::item {
            background: rgba(16, 16, 30, 0.9);
            border: 1px solid #333366;
            border-radius: 3px;
            padding: 8px;
            margin: 2px;
        }
        
        QListWidget::item:selected {
            background: rgba(0, 136, 204, 0.3);
            border-color: #0088cc;
        }
        
        QListWidget::item:hover {
            background: rgba(0, 136, 204, 0.2);
        }
        
        #frameLabel, #instructionLabel, #statusLabel {
            color: #aaaaaa;
            font-size: 11px;
            padding: 5px;
        }
        
        #statusLabel {
            color: #00ff88;
            font-weight: bold;
        }
        """)
        
    def load_frame(self):
        """Load a video frame for region selection"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Video Frame",
            "", "Image Files (*.png *.jpg *.jpeg *.bmp);;All Files (*)"
        )
        
        if file_path:
            if self.draw_widget.load_image(file_path):
                self.current_frame = Path(file_path)
                self.frame_label.setText(f"📹 {self.current_frame.name}")
                self.status_label.setText("Frame loaded. Draw regions on the pixelated areas.")
            else:
                QMessageBox.critical(self, "Error", "Failed to load image file.")
                
    def region_added(self, region_data):
        """Handle new region selection"""
        self.regions.append(region_data)
        self.update_regions_list()
        self.process_btn.setEnabled(len(self.regions) > 0)
        self.status_label.setText(f"{len(self.regions)} region(s) selected. Add more or process.")
        
        # Update preview with new regions
        if hasattr(self, 'preview_tab') and hasattr(self, '_current_frame_paths'):
            self.preview_tab.set_data(self._current_frame_paths, self.regions)
        
    def update_regions_list(self):
        """Update the regions list display"""
        self.regions_list.clear()
        for i, region in enumerate(self.regions):
            item = QListWidgetItem()
            item.setText(f"{region['name']}\n{region['width']}×{region['height']} @ ({region['x']}, {region['y']})")
            item.setData(Qt.UserRole, i)  # Store region index
            self.regions_list.addItem(item)
            
    def region_selection_changed(self):
        """Handle region list selection changes"""
        selected = bool(self.regions_list.selectedItems())
        self.edit_btn.setEnabled(selected)
        self.delete_btn.setEnabled(selected)
        
    def edit_selected_region(self):
        """Edit the selected region"""
        selected = self.regions_list.selectedItems()
        if selected:
            index = selected[0].data(Qt.UserRole)
            self.edit_region_by_index(index)
            
    def edit_region_by_index(self, index):
        """Edit region by index"""
        if 0 <= index < len(self.regions):
            dialog = RegionConfigDialog(self.regions[index], self)
            if dialog.exec_() == QDialog.Accepted:
                self.regions[index] = dialog.get_region_data()
                self.update_regions_list()
                # Update drawing widget regions
                self.draw_widget.regions = self.regions.copy()
                self.draw_widget.update_display()
                
    def edit_region(self, item):
        """Edit region on double-click"""
        index = item.data(Qt.UserRole)
        self.edit_region_by_index(index)
        
    def delete_selected_region(self):
        """Delete the selected region"""
        selected = self.regions_list.selectedItems()
        if selected:
            index = selected[0].data(Qt.UserRole)
            self.regions.pop(index)
            self.draw_widget.remove_region(index)
            self.update_regions_list()
            self.process_btn.setEnabled(len(self.regions) > 0)
            
    def clear_all_regions(self):
        """Clear all regions"""
        if self.regions:
            reply = QMessageBox.question(
                self, "Clear All Regions", 
                "Are you sure you want to clear all selected regions?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                self.regions.clear()
                self.draw_widget.clear_regions()
                self.update_regions_list()
                self.process_btn.setEnabled(False)
                self.status_label.setText("All regions cleared. Select new regions.")
                
    def save_regions_preset(self):
        """Save current regions as a preset"""
        if not self.regions:
            QMessageBox.information(self, "No Regions", "No regions to save.")
            return
            
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Regions Preset",
            "", "JSON Files (*.json);;All Files (*)"
        )
        
        if file_path:
            try:
                preset_data = {
                    'frame_path': str(self.current_frame) if self.current_frame else None,
                    'regions': self.regions
                }
                with open(file_path, 'w') as f:
                    json.dump(preset_data, f, indent=2)
                QMessageBox.information(self, "Saved", f"Regions preset saved to {file_path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to save preset: {e}")
                
    def load_regions_preset(self):
        """Load regions from a preset file"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Load Regions Preset",
            "", "JSON Files (*.json);;All Files (*)"
        )
        
        if file_path:
            try:
                with open(file_path, 'r') as f:
                    preset_data = json.load(f)
                    
                # Load frame if specified
                if preset_data.get('frame_path') and Path(preset_data['frame_path']).exists():
                    if self.draw_widget.load_image(preset_data['frame_path']):
                        self.current_frame = Path(preset_data['frame_path'])
                        self.frame_label.setText(f"📹 {self.current_frame.name}")
                        
                # Load regions
                self.regions = preset_data.get('regions', [])
                self.draw_widget.regions = self.regions.copy()
                self.draw_widget.update_display()
                self.update_regions_list()
                self.process_btn.setEnabled(len(self.regions) > 0)
                
                QMessageBox.information(
                    self, "Loaded", 
                    f"Loaded {len(self.regions)} region(s) from preset."
                )
                
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to load preset: {e}")
                
    def process_regions(self):
        """Emit regions for processing with advanced options"""
        if self.regions:
            # Collect advanced processing options
            processing_config = {
                'regions': self.regions,
                'smart_selection_enabled': self.smart_selection_cb.isChecked(),
                'target_frame_count': self.frame_count_spin.value(),
                'neural_enhancement_enabled': self.neural_enhancement_cb.isChecked(),
                'temporal_tracking_enabled': self.temporal_mode.isChecked()
            }
            
            self.regions_configured.emit(processing_config)
            self.status_label.setText("Regions and advanced options sent for processing...")


if __name__ == '__main__':
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    selector = MultiRegionSelector()
    selector.setWindowTitle('DEPIXELATE - Multi-Region Selector')
    selector.resize(1200, 800)
    selector.show()
    sys.exit(app.exec_())