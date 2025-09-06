(),
            self.output_path.text(),
            int(self.fps_input.text()),
            algorithm=algorithm,
            use_gpu=self.use_gpu_check.isChecked(),
            use_enhanced=use_enhanced,
            settings=settings
        )
        
        # Connect signals
        self.processing_thread.progress_updated.connect(self.update_progress)
        self.processing_thread.processing_finished.connect(self.processing_complete)
        self.processing_thread.processing_failed.connect(self.processing_failed)
        self.processing_thread.quality_metrics.connect(self.update_metrics)
        
        # Disable UI during processing
        self.process_button.setEnabled(False)
        self.progress_bar.setRange(0, 0)  # Indeterminate progress
        
        # Clear status
        self.status_text.clear()
        self.status_text.append("🚀 Starting enhanced processing...")
        
        # Start processing
        self.processing_thread.start()
    
    def update_progress(self, message):
        """Update progress display"""
        self.status_text.append(message)
        # Auto-scroll to bottom
        cursor = self.status_text.textCursor()
        cursor.movePosition(cursor.End)
        self.status_text.setTextCursor(cursor)
    
    def processing_complete(self, message):
        """Handle processing completion"""
        self.status_text.append(message)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(100)
        self.process_button.setEnabled(True)
        
        QMessageBox.information(self, "Success", "Processing completed successfully!")
    
    def processing_failed(self, error):
        """Handle processing failure"""
        self.status_text.append(error)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.process_button.setEnabled(True)
        
        QMessageBox.critical(self, "Error", f"Processing failed:\n{error}")
    
    def update_metrics(self, metrics):
        """Update quality metrics display"""
        metrics_text = "Quality Metrics:\n"
        
        if 'detection_success_rate' in metrics:
            metrics_text += f"• Detection Rate: {metrics['detection_success_rate']*100:.1f}%\n"
        
        if 'average_sharpness' in metrics:
            metrics_text += f"• Average Sharpness: {metrics['average_sharpness']:.2f}\n"
        
        if 'num_frames_processed' in metrics:
            metrics_text += f"• Frames Processed: {metrics['num_frames_processed']}\n"
        
        self.metrics_label.setText(metrics_text)

def main():
    """Main entry point"""
    app = QApplication(sys.argv)
    
    # Set application style
    app.setStyle('Fusion')
    
    # Create and show main window
    window = EnhancedMainWindow()
    window.show()
    
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
