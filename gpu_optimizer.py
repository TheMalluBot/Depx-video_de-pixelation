 frames: List[torch.Tensor]) -> List[Tuple[float, float]]:
        """Detect mosaic parameters for multiple frames in parallel"""
        
        def detect_single(frame_batch):
            results = []
            for frame in frame_batch:
                # FFT-based detection
                fft = torch.fft.fft2(frame)
                magnitude = torch.abs(fft)
                
                # Find peaks
                peaks = self._find_peaks_batch(magnitude)
                results.append(peaks)
            
            return torch.stack(results)
        
        # Process all frames
        results = self.gpu.optimize_batch_processing(frames, detect_single, batch_size=8)
        
        # Convert to tuples
        mosaic_sizes = []
        for result in results:
            mosaic_sizes.append((result[0].item(), result[1].item()))
        
        return mosaic_sizes
    
    def _find_peaks_batch(self, magnitude: torch.Tensor) -> torch.Tensor:
        """Find peaks in frequency domain (batch version)"""
        
        # Simplified peak detection
        h_profile = magnitude.mean(dim=-1)
        v_profile = magnitude.mean(dim=-2)
        
        # Find maximum excluding DC component
        h_peak = torch.argmax(h_profile[..., 1:]) + 1
        v_peak = torch.argmax(v_profile[..., 1:]) + 1
        
        return torch.tensor([h_peak, v_peak], device=magnitude.device)

class StreamProcessor:
    """Stream processing for real-time preview"""
    
    def __init__(self, gpu_optimizer: GPUOptimizer):
        self.gpu = gpu_optimizer
        self.stream = torch.cuda.Stream() if torch.cuda.is_available() else None
        
    def process_stream(self, frame: torch.Tensor, 
                       fast_process_fn, 
                       quality: float = 0.5) -> torch.Tensor:
        """Process frame for real-time preview"""
        
        if self.stream is None:
            # CPU fallback
            return fast_process_fn(frame)
        
        with torch.cuda.stream(self.stream):
            # Downsample for speed
            h, w = frame.shape[-2:]
            small_h, small_w = int(h * quality), int(w * quality)
            
            small_frame = F.interpolate(
                frame.unsqueeze(0), 
                size=(small_h, small_w),
                mode='bilinear',
                align_corners=False
            ).squeeze(0)
            
            # Fast processing
            small_frame = small_frame.to(self.gpu.device)
            processed = fast_process_fn(small_frame)
            
            # Upsample back
            result = F.interpolate(
                processed.unsqueeze(0),
                size=(h, w),
                mode='bilinear',
                align_corners=False
            ).squeeze(0)
            
            return result.cpu()

# Optimized operations
class OptimizedOps:
    """Collection of optimized GPU operations"""
    
    @staticmethod
    @torch.jit.script
    def fast_convolution(image: torch.Tensor, kernel: torch.Tensor) -> torch.Tensor:
        """JIT-compiled fast convolution"""
        return F.conv2d(image, kernel, padding=kernel.shape[-1]//2)
    
    @staticmethod
    @torch.jit.script
    def fast_pool_fill(frame: torch.Tensor, iterations: int = 10) -> torch.Tensor:
        """JIT-compiled iterative filling"""
        result = frame.clone()
        
        for _ in range(iterations):
            mask = (result[3:4] == 0).float()
            if not torch.any(mask):
                break
            
            filled = F.avg_pool2d(result, 3, 1, 1, count_include_pad=False)
            result = result + mask * filled
        
        return result
    
    @staticmethod
    def batch_normalize(tensors: torch.Tensor) -> torch.Tensor:
        """Batch normalization for multiple tensors"""
        
        # Compute statistics
        mean = tensors.mean(dim=(2, 3), keepdim=True)
        std = tensors.std(dim=(2, 3), keepdim=True)
        
        # Normalize
        normalized = (tensors - mean) / (std + 1e-8)
        
        return normalized
    
    @staticmethod
    def parallel_edge_detection(frames: torch.Tensor) -> torch.Tensor:
        """Detect edges in multiple frames simultaneously"""
        
        device = frames.device
        
        # Sobel kernels
        sobel_x = torch.tensor([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], 
                               dtype=torch.float32, device=device)
        sobel_y = torch.tensor([[-1, -2, -1], [0, 0, 0], [1, 2, 1]], 
                               dtype=torch.float32, device=device)
        
        # Reshape for batch processing
        sobel_x = sobel_x.view(1, 1, 3, 3).repeat(frames.shape[1], 1, 1, 1)
        sobel_y = sobel_y.view(1, 1, 3, 3).repeat(frames.shape[1], 1, 1, 1)
        
        # Apply to all frames at once
        edges_x = F.conv2d(frames, sobel_x, padding=1, groups=frames.shape[1])
        edges_y = F.conv2d(frames, sobel_y, padding=1, groups=frames.shape[1])
        
        # Compute magnitude
        edges = torch.sqrt(edges_x**2 + edges_y**2)
        
        return edges

# Performance monitoring
class PerformanceMonitor:
    """Monitor and optimize performance"""
    
    def __init__(self):
        self.metrics = {
            'frame_times': [],
            'memory_usage': [],
            'gpu_utilization': []
        }
        
    def record_frame_time(self, time_ms: float):
        """Record frame processing time"""
        self.metrics['frame_times'].append(time_ms)
        
        # Keep only last 100 measurements
        if len(self.metrics['frame_times']) > 100:
            self.metrics['frame_times'].pop(0)
    
    def record_memory(self):
        """Record current memory usage"""
        if torch.cuda.is_available():
            allocated = torch.cuda.memory_allocated() / 1e9
            self.metrics['memory_usage'].append(allocated)
            
            if len(self.metrics['memory_usage']) > 100:
                self.metrics['memory_usage'].pop(0)
    
    def get_statistics(self) -> dict:
        """Get performance statistics"""
        
        stats = {}
        
        if self.metrics['frame_times']:
            times = self.metrics['frame_times']
            stats['avg_frame_time'] = sum(times) / len(times)
            stats['min_frame_time'] = min(times)
            stats['max_frame_time'] = max(times)
            stats['fps'] = 1000 / stats['avg_frame_time'] if stats['avg_frame_time'] > 0 else 0
        
        if self.metrics['memory_usage']:
            memory = self.metrics['memory_usage']
            stats['avg_memory_gb'] = sum(memory) / len(memory)
            stats['peak_memory_gb'] = max(memory)
        
        return stats
    
    def optimize_settings(self) -> dict:
        """Suggest optimization settings based on performance"""
        
        suggestions = {}
        stats = self.get_statistics()
        
        if 'avg_memory_gb' in stats:
            if stats['avg_memory_gb'] > 6:
                suggestions['reduce_batch_size'] = True
                suggestions['enable_tiling'] = True
                suggestions['suggested_tile_size'] = 256
            elif stats['avg_memory_gb'] < 2:
                suggestions['increase_batch_size'] = True
                suggestions['suggested_batch_size'] = 8
        
        if 'fps' in stats:
            if stats['fps'] < 10:
                suggestions['reduce_quality'] = True
                suggestions['suggested_quality'] = 0.5
            elif stats['fps'] > 60:
                suggestions['increase_quality'] = True
                suggestions['suggested_quality'] = 1.0
        
        return suggestions

# Export main components
__all__ = [
    'GPUOptimizer',
    'ParallelProcessor',
    'StreamProcessor',
    'OptimizedOps',
    'PerformanceMonitor'
]

# Test GPU optimization
if __name__ == "__main__":
    log.info("Testing GPU Optimization Module...")
    
    optimizer = GPUOptimizer()
    monitor = PerformanceMonitor()
    
    # Test with dummy data
    test_frames = [torch.randn(4, 512, 512) for _ in range(10)]
    
    # Test batch processing
    def dummy_process(batch):
        return F.avg_pool2d(batch, 3, 1, 1)
    
    log.info("Testing batch processing...")
    results = optimizer.optimize_batch_processing(test_frames, dummy_process)
    log.info(f"Processed {len(results)} frames")
    
    # Test memory optimization
    optimizer.optimize_memory()
    
    # Get performance statistics
    stats = monitor.get_statistics()
    log.info(f"Performance stats: {stats}")
    
    log.info("GPU optimization test complete!")
