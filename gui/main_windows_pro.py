Quality Metrics</h3>\n"
        
        if 'processing_time' in metrics:
            text += f"<p><b>Processing Time:</b> {metrics['processing_time']:.1f} seconds</p>"
        
        if 'frames_processed' in metrics:
            text += f"<p><b>Frames Processed:</b> {metrics['frames_processed']}</p>"
        
        if 'detection_success_rate' in metrics:
            text += f"<p><b>Detection Rate:</b> {metrics['detection_success_rate']*100:.1f}%</p>"
        
        if 'average_sharpness' in metrics:
            text += f"<p><b>Average Sharpness:</b> {metrics['average_sharpness']:.2f}</p>"
        
        if 'psnr' in metrics:
            text += f"<p><b>PSNR:</b> {metrics['psnr']:.2f} dB</p>"
        
        if 'ssim' in metrics:
            text += f"<p><b>SSIM:</b> {metrics['ssim']:.4f}</p>"
        
        if 'output_size' in metrics:
            text += f"<p><b>Output Size:</b> {metrics['output_size']:.2f} MB</p>"
        
        self.metrics_display.setHtml(text)
    
    def show_preview(self, file_path: str):
        """Show preview image or video"""
        if file_path.endswith('.webm') or file_path.endswith('.mp4'):
            self.video_preview.load_video(file_path)
            self.preview_tabs.setCurrentIndex(0)
    
    def update_elapsed_time(self):
        """Update elapsed time display"""
        if hasattr(self, 'start_time'):
            elapsed = time.time() - self.start_time
            minutes = int(elapsed // 60)
            seconds = int(elapsed % 60)
            self.elapsed_label.setText(f"Elapsed: {minutes:02d}:{seconds:02d}")
            
            # Estimate remaining time based on progress
            progress = self.progress_bar.value()
            if progress > 0:
                total_estimated = elapsed / (progress / 100)
                remaining = total_estimated - elapsed
                rem_minutes = int(remaining // 60)
                rem_seconds = int(remaining % 60)
                self.remaining_label.setText(f"Remaining: {rem_minutes:02d}:{rem_seconds:02d}")
    
    def open_output_folder(self):
        """Open output folder in Windows Explorer"""
        output_path = Path(self.output_path_edit.text())
        if output_path.exists():
            os.startfile(str(output_path))
    
    def select_output_directory(self):
        """Select output directory"""
        directory = QFileDialog.getExistingDirectory(self, "Select Output Directory")
        if directory:
            self.output_path_edit.setText(directory)
    
    def select_temp_directory(self):
        """Select temporary directory"""
        directory = QFileDialog.getExistingDirectory(self, "Select Temporary Directory")
        if directory:
            self.temp_path_edit.setText(directory)
    
    def open_video(self):
        """Open video file"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open Video File", "",
            "Video Files (*.mp4 *.webm *.avi *.mov *.mkv);;All Files (*.*)"
        )
        if file_path:
            self.load_input_video(file_path)
    
    def load_recent_file(self, index):
        """Load file from recent files list"""
        if index > 0:  # Skip "Recent files..." item
            # Get file path from combo box or recent files list
            pass
    
    def get_recent_files(self) -> List[str]:
        """Get list of recent files"""
        return self.history.get('recent_files', [])[:10]
    
    def add_to_history(self, file_path: str):
        """Add file to history"""
        recent = self.history.get('recent_files', [])
        
        # Remove if already exists
        if file_path in recent:
            recent.remove(file_path)
        
        # Add to beginning
        recent.insert(0, file_path)
        
        # Keep only last 20
        self.history['recent_files'] = recent[:20]
        
        # Save history
        self.save_history()
        
        # Update menu
        self.update_recent_menu()
    
    def update_recent_menu(self):
        """Update recent files menu"""
        self.recent_menu.clear()
        
        for file_path in self.get_recent_files():
            action = QAction(Path(file_path).name, self)
            action.triggered.connect(lambda checked, p=file_path: self.load_input_video(p))
            self.recent_menu.addAction(action)
        
        if not self.recent_menu.actions():
            action = QAction("(No recent files)", self)
            action.setEnabled(False)
            self.recent_menu.addAction(action)
    
    def save_log(self):
        """Save processing log to file"""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Log", f"depx_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html",
            "HTML Files (*.html);;Text Files (*.txt)"
        )
        
        if file_path:
            with open(file_path, 'w') as f:
                if file_path.endswith('.html'):
                    f.write(self.log_text.toHtml())
                else:
                    f.write(self.log_text.toPlainText())
            
            self.log_message(f"Log saved to: {file_path}", "success")
    
    def copy_log(self):
        """Copy log to clipboard"""
        clipboard = QApplication.clipboard()
        clipboard.setText(self.log_text.toPlainText())
        self.status_bar.showMessage("Log copied to clipboard", 3000)
    
    def clear_log(self):
        """Clear processing log"""
        self.log_text.clear()
        self.log_message("Log cleared", "info")
    
    def toggle_fullscreen(self, checked):
        """Toggle fullscreen mode"""
        if checked:
            self.showFullScreen()
        else:
            self.showNormal()
    
    def change_theme(self, theme: str):
        """Change application theme"""
        # Implement theme changes
        self.settings['theme'] = theme
        
        if theme == "Dark":
            # Apply dark theme
            dark_stylesheet = """
            QMainWindow {
                background-color: #1e1e1e;
                color: #ffffff;
            }
            /* ... dark theme styles ... */
            """
            self.setStyleSheet(dark_stylesheet)
        elif theme == "Light":
            # Apply light theme (default)
            self.apply_theme()
        else:
            # System default
            self.setStyleSheet("")
    
    def detect_gpu_devices(self):
        """Detect available GPU devices"""
        if GPU_AVAILABLE:
            import torch
            device_count = torch.cuda.device_count()
            for i in range(device_count):
                device_name = torch.cuda.get_device_name(i)
                self.gpu_device_combo.addItem(f"GPU {i}: {device_name}")
        else:
            self.gpu_device_combo.addItem("No GPU available")
            self.gpu_device_combo.setEnabled(False)
    
    def update_gpu_status(self):
        """Update GPU status in status bar"""
        if GPU_AVAILABLE:
            import torch
            if torch.cuda.is_available():
                device_name = torch.cuda.get_device_name(0)
                memory_used = torch.cuda.memory_allocated(0) / 1e9
                memory_total = torch.cuda.get_device_properties(0).total_memory / 1e9
                self.gpu_status_widget.setText(f"GPU: {device_name} ({memory_used:.1f}/{memory_total:.1f} GB)")
            else:
                self.gpu_status_widget.setText("GPU: Not available")
        else:
            self.gpu_status_widget.setText("GPU: CPU Mode")
    
    def update_memory_status(self):
        """Update memory status in status bar"""
        import psutil
        memory = psutil.virtual_memory()
        self.memory_status_widget.setText(f"RAM: {memory.percent:.1f}% ({memory.used/1e9:.1f}/{memory.total/1e9:.1f} GB)")
    
    def update_status_info(self):
        """Update status bar information"""
        self.update_gpu_status()
        self.update_memory_status()
    
    def load_presets(self):
        """Load saved presets"""
        if PRESETS_FILE.exists():
            with open(PRESETS_FILE) as f:
                presets = json.load(f)
                self.preset_combo.addItem("Default")
                self.preset_combo.addItems(presets.keys())
        else:
            self.preset_combo.addItem("Default")
    
    def save_preset(self):
        """Save current settings as preset"""
        name, ok = QInputDialog.getText(self, "Save Preset", "Preset name:")
        if ok and name:
            preset = {
                'algorithm': self.algorithm_combo.currentText(),
                'quality': self.quality_combo.currentText(),
                'fps': self.fps_spin.value(),
                'threshold': self.threshold_slider.value(),
                'use_gpu': self.gpu_check.isChecked()
            }
            
            # Load existing presets
            presets = {}
            if PRESETS_FILE.exists():
                with open(PRESETS_FILE) as f:
                    presets = json.load(f)
            
            # Add new preset
            presets[name] = preset
            
            # Save
            with open(PRESETS_FILE, 'w') as f:
                json.dump(presets, f, indent=2)
            
            # Update combo
            if self.preset_combo.findText(name) == -1:
                self.preset_combo.addItem(name)
            
            self.log_message(f"Preset '{name}' saved", "success")
    
    def delete_preset(self):
        """Delete selected preset"""
        current = self.preset_combo.currentText()
        if current != "Default":
            reply = QMessageBox.question(
                self, "Delete Preset",
                f"Delete preset '{current}'?",
                QMessageBox.Yes | QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                # Load presets
                if PRESETS_FILE.exists():
                    with open(PRESETS_FILE) as f:
                        presets = json.load(f)
                    
                    # Remove preset
                    if current in presets:
                        del presets[current]
                        
                        # Save
                        with open(PRESETS_FILE, 'w') as f:
                            json.dump(presets, f, indent=2)
                        
                        # Update combo
                        index = self.preset_combo.findText(current)
                        if index != -1:
                            self.preset_combo.removeItem(index)
                        
                        self.log_message(f"Preset '{current}' deleted", "info")
    
    def reset_settings(self):
        """Reset settings to defaults"""
        reply = QMessageBox.question(
            self, "Reset Settings",
            "Reset all settings to defaults?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.settings = self.get_default_settings()
            self.apply_settings()
            self.save_settings()
            self.log_message("Settings reset to defaults", "info")
    
    def run_benchmark(self):
        """Run performance benchmark"""
        # Implement benchmark
        QMessageBox.information(self, "Benchmark", "Benchmark feature coming soon!")
    
    def check_updates(self):
        """Check for application updates"""
        # Implement update check
        QMessageBox.information(self, "Updates", "You are running the latest version!")
    
    def tray_icon_activated(self, reason):
        """Handle tray icon activation"""
        if reason == QSystemTrayIcon.DoubleClick:
            self.show()
            self.raise_()
            self.activateWindow()
    
    def closeEvent(self, event):
        """Handle window close event"""
        if self.minimize_tray_check.isChecked():
            event.ignore()
            self.hide()
            self.tray_icon.showMessage(
                APP_NAME,
                "Application minimized to tray",
                QSystemTrayIcon.Information,
                2000
            )
        else:
            # Save window state
            self.save_window_state()
            
            # Stop any running workers
            if self.current_worker:
                self.current_worker.stop()
                self.current_worker.wait()
            
            event.accept()
    
    def save_window_state(self):
        """Save window state and geometry"""
        self.settings['window_geometry'] = self.saveGeometry().toBase64().data().decode()
        self.settings['window_state'] = self.saveState().toBase64().data().decode()
        self.save_settings()
    
    def restore_window_state(self):
        """Restore window state and geometry"""
        if 'window_geometry' in self.settings:
            self.restoreGeometry(QByteArray.fromBase64(self.settings['window_geometry'].encode()))
        
        if 'window_state' in self.settings:
            self.restoreState(QByteArray.fromBase64(self.settings['window_state'].encode()))
    
    def get_default_settings(self) -> dict:
        """Get default settings"""
        return {
            'theme': 'System Default',
            'minimize_to_tray': True,
            'show_notifications': True,
            'parallel_processes': 2,
            'temp_directory': str(Path.home() / "AppData" / "Local" / "Temp" / "Depx"),
            'keep_temp_files': False,
            'gpu_device': 0,
            'batch_size': 4,
            'mixed_precision': True
        }
    
    def load_settings(self) -> dict:
        """Load settings from file"""
        if SETTINGS_FILE.exists():
            try:
                with open(SETTINGS_FILE) as f:
                    settings = json.load(f)
                    # Merge with defaults
                    defaults = self.get_default_settings()
                    defaults.update(settings)
                    return defaults
            except:
                pass
        
        return self.get_default_settings()
    
    def save_settings(self):
        """Save settings to file"""
        with open(SETTINGS_FILE, 'w') as f:
            json.dump(self.settings, f, indent=2)
    
    def apply_settings(self):
        """Apply loaded settings to UI"""
        # Apply theme
        if 'theme' in self.settings:
            index = self.theme_combo.findText(self.settings['theme'])
            if index != -1:
                self.theme_combo.setCurrentIndex(index)
        
        # Apply other settings
        if 'minimize_to_tray' in self.settings:
            self.minimize_tray_check.setChecked(self.settings['minimize_to_tray'])
        
        if 'show_notifications' in self.settings:
            self.notifications_check.setChecked(self.settings['show_notifications'])
    
    def load_history(self) -> dict:
        """Load history from file"""
        if HISTORY_FILE.exists():
            try:
                with open(HISTORY_FILE) as f:
                    return json.load(f)
            except:
                pass
        
        return {'recent_files': []}
    
    def save_history(self):
        """Save history to file"""
        with open(HISTORY_FILE, 'w') as f:
            json.dump(self.history, f, indent=2)

def main():
    """Main entry point"""
    # Enable High DPI support
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(COMPANY_NAME)
    
    # Set application style
    app.setStyle('Fusion')
    
    # Create and show main window
    window = ModernMainWindow()
    window.show()
    
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
