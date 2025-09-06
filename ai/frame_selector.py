# Quality-Based Frame Selection for Efficient Processing
# SPDX-License-Identifier: CC0-1.0

import cv2
import numpy as np
from pathlib import Path
from typing import List, Dict, Tuple, Optional
import logging
from PIL import Image
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FrameQualityAnalyzer:
    """Analyze frame quality for intelligent selection"""
    
    def __init__(self):
        self.metrics_cache = {}
    
    def analyze_frame(self, frame_path: str, region: Optional[Dict] = None) -> Dict:
        """Analyze a single frame for quality metrics"""
        
        # Check cache first
        cache_key = f"{frame_path}_{hash(str(region)) if region else 'full'}"
        if cache_key in self.metrics_cache:
            return self.metrics_cache[cache_key]
        
        try:
            # Load frame
            frame = cv2.imread(frame_path)
            if frame is None:
                raise ValueError(f"Cannot load frame: {frame_path}")
            
            # Extract region if specified
            if region:
                x, y, w, h = region['x'], region['y'], region['width'], region['height']
                frame = frame[y:y+h, x:x+w]
            
            # Convert to grayscale for analysis
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Calculate quality metrics
            metrics = {
                'blur_score': self._calculate_blur_score(gray),
                'contrast_score': self._calculate_contrast_score(gray),
                'edge_density': self._calculate_edge_density(gray),
                'texture_complexity': self._calculate_texture_complexity(gray),
                'motion_score': 0.0,  # Will be calculated relative to other frames
                'brightness_score': self._calculate_brightness_score(gray),
                'histogram_variance': self._calculate_histogram_variance(gray),
                'mosaic_potential': self._calculate_mosaic_potential(gray)
            }
            
            # Calculate composite quality score
            metrics['quality_score'] = self._calculate_composite_score(metrics)
            metrics['frame_path'] = frame_path
            
            # Cache results
            self.metrics_cache[cache_key] = metrics
            
            return metrics
            
        except Exception as e:
            logger.warning(f"Failed to analyze frame {frame_path}: {e}")
            return {
                'blur_score': 0.0,
                'contrast_score': 0.0,
                'edge_density': 0.0,
                'texture_complexity': 0.0,
                'motion_score': 0.0,
                'brightness_score': 0.5,
                'histogram_variance': 0.0,
                'mosaic_potential': 0.0,
                'quality_score': 0.0,
                'frame_path': frame_path
            }
    
    def _calculate_blur_score(self, gray: np.ndarray) -> float:
        """Calculate blur score using Laplacian variance"""
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        return laplacian.var()
    
    def _calculate_contrast_score(self, gray: np.ndarray) -> float:
        """Calculate contrast score using standard deviation"""
        return gray.std()
    
    def _calculate_edge_density(self, gray: np.ndarray) -> float:
        """Calculate edge density using Canny edge detection"""
        edges = cv2.Canny(gray, 50, 150)
        return np.sum(edges > 0) / (gray.shape[0] * gray.shape[1])
    
    def _calculate_texture_complexity(self, gray: np.ndarray) -> float:
        """Calculate texture complexity using local binary patterns"""
        # Simplified LBP-like calculation
        kernel = np.array([[-1, -1, -1], [-1, 8, -1], [-1, -1, -1]])
        texture = cv2.filter2D(gray.astype(np.float32), -1, kernel)
        return np.std(texture)
    
    def _calculate_brightness_score(self, gray: np.ndarray) -> float:
        """Calculate normalized brightness score"""
        mean_brightness = np.mean(gray) / 255.0
        # Penalize very dark or very bright images
        return 1.0 - abs(mean_brightness - 0.5) * 2
    
    def _calculate_histogram_variance(self, gray: np.ndarray) -> float:
        """Calculate histogram variance for diversity measure"""
        hist = cv2.calcHist([gray], [0], None, [256], [0, 256])
        hist = hist.flatten() / hist.sum()  # Normalize
        return np.var(hist)
    
    def _calculate_mosaic_potential(self, gray: np.ndarray) -> float:
        """Estimate how suitable frame is for mosaic detection"""
        # Look for grid-like patterns using frequency analysis
        fft = np.fft.fft2(gray)
        magnitude = np.abs(np.fft.fftshift(fft))
        
        # Look for periodic structures
        h, w = magnitude.shape
        center_y, center_x = h // 2, w // 2
        
        # Sample around center for periodic patterns
        sample_radius = min(h, w) // 8
        y_start, y_end = center_y - sample_radius, center_y + sample_radius
        x_start, x_end = center_x - sample_radius, center_x + sample_radius
        
        if y_start >= 0 and x_start >= 0 and y_end < h and x_end < w:
            center_region = magnitude[y_start:y_end, x_start:x_end]
            return np.std(center_region) / np.mean(center_region) if np.mean(center_region) > 0 else 0.0
        
        return 0.0
    
    def _calculate_composite_score(self, metrics: Dict) -> float:
        """Calculate composite quality score from individual metrics"""
        
        # Normalize and weight different metrics
        weights = {
            'blur_score': 0.25,      # Higher is better (less blur)
            'contrast_score': 0.20,   # Higher is better
            'edge_density': 0.15,     # Higher is better (more detail)
            'texture_complexity': 0.15, # Higher is better
            'brightness_score': 0.10,  # Closer to 0.5 is better
            'histogram_variance': 0.10, # Higher is better (more diverse)
            'mosaic_potential': 0.05   # Higher is better for mosaic detection
        }
        
        # Normalize metrics to 0-1 range (rough normalization)
        normalized = {
            'blur_score': min(1.0, metrics['blur_score'] / 1000.0),
            'contrast_score': min(1.0, metrics['contrast_score'] / 100.0),
            'edge_density': metrics['edge_density'],  # Already 0-1
            'texture_complexity': min(1.0, metrics['texture_complexity'] / 50.0),
            'brightness_score': metrics['brightness_score'],  # Already 0-1
            'histogram_variance': min(1.0, metrics['histogram_variance'] * 1000.0),
            'mosaic_potential': min(1.0, metrics['mosaic_potential'])
        }
        
        # Calculate weighted sum
        composite = sum(weights[key] * normalized[key] for key in weights.keys())
        
        return composite


class MotionAnalyzer:
    """Analyze motion between frames for temporal selection"""
    
    def __init__(self):
        self.prev_frame = None
        self.prev_path = None
    
    def calculate_motion_score(self, frame_path: str, region: Optional[Dict] = None) -> float:
        """Calculate motion score relative to previous frame"""
        
        try:
            # Load current frame
            curr_frame = cv2.imread(frame_path)
            if curr_frame is None:
                return 0.0
            
            # Extract region if specified
            if region:
                x, y, w, h = region['x'], region['y'], region['width'], region['height']
                curr_frame = curr_frame[y:y+h, x:x+w]
            
            curr_gray = cv2.cvtColor(curr_frame, cv2.COLOR_BGR2GRAY)
            
            if self.prev_frame is not None:
                # Calculate frame difference
                diff = cv2.absdiff(self.prev_frame, curr_gray)
                motion_score = np.mean(diff) / 255.0
            else:
                motion_score = 1.0  # First frame gets high score
            
            # Update for next iteration
            self.prev_frame = curr_gray.copy()
            self.prev_path = frame_path
            
            return motion_score
            
        except Exception as e:
            logger.warning(f"Motion analysis failed for {frame_path}: {e}")
            return 0.0


class SmartFrameSelector:
    """Select optimal frames for processing based on quality metrics"""
    
    def __init__(self, target_frame_count: int = 100, quality_threshold: float = 0.3):
        self.target_frame_count = target_frame_count
        self.quality_threshold = quality_threshold
        self.quality_analyzer = FrameQualityAnalyzer()
        self.motion_analyzer = MotionAnalyzer()
    
    def select_frames(self, frame_paths: List[str], regions: Optional[List[Dict]] = None) -> Dict:
        """Select optimal frames for processing"""
        
        logger.info(f"Analyzing {len(frame_paths)} frames for quality-based selection...")
        
        if not frame_paths:
            return {'selected_frames': [], 'analysis': {}}
        
        # Analyze all frames
        frame_analysis = []
        
        for i, frame_path in enumerate(frame_paths):
            logger.info(f"Analyzing frame {i+1}/{len(frame_paths)}: {Path(frame_path).name}")
            
            # Analyze each region if specified, otherwise full frame
            if regions:
                region_scores = []
                for region in regions:
                    metrics = self.quality_analyzer.analyze_frame(frame_path, region)
                    motion_score = self.motion_analyzer.calculate_motion_score(frame_path, region)
                    metrics['motion_score'] = motion_score
                    region_scores.append(metrics)
                
                # Average scores across regions
                avg_metrics = self._average_region_metrics(region_scores)
                avg_metrics['frame_path'] = frame_path
                avg_metrics['frame_index'] = i
                frame_analysis.append(avg_metrics)
            else:
                metrics = self.quality_analyzer.analyze_frame(frame_path)
                motion_score = self.motion_analyzer.calculate_motion_score(frame_path)
                metrics['motion_score'] = motion_score
                metrics['frame_index'] = i
                frame_analysis.append(metrics)
        
        # Select frames based on analysis
        selected_frames = self._select_optimal_frames(frame_analysis)
        
        # Prepare results
        results = {
            'selected_frames': [f['frame_path'] for f in selected_frames],
            'frame_indices': [f['frame_index'] for f in selected_frames],
            'analysis': {
                'total_frames': len(frame_paths),
                'selected_count': len(selected_frames),
                'selection_ratio': len(selected_frames) / len(frame_paths),
                'avg_quality_score': np.mean([f['quality_score'] for f in selected_frames]),
                'avg_motion_score': np.mean([f['motion_score'] for f in selected_frames]),
                'quality_improvement': self._calculate_quality_improvement(frame_analysis, selected_frames)
            }
        }
        
        logger.info(f"Selected {len(selected_frames)}/{len(frame_paths)} frames "
                   f"(ratio: {results['analysis']['selection_ratio']:.2f})")
        logger.info(f"Average quality score: {results['analysis']['avg_quality_score']:.3f}")
        logger.info(f"Quality improvement: {results['analysis']['quality_improvement']:.1f}%")
        
        return results
    
    def _average_region_metrics(self, region_scores: List[Dict]) -> Dict:
        """Average metrics across multiple regions"""
        if not region_scores:
            return {}
        
        keys = ['blur_score', 'contrast_score', 'edge_density', 'texture_complexity', 
                'brightness_score', 'histogram_variance', 'mosaic_potential', 'quality_score', 'motion_score']
        
        averaged = {}
        for key in keys:
            if key in region_scores[0]:
                averaged[key] = np.mean([score[key] for score in region_scores])
        
        return averaged
    
    def _select_optimal_frames(self, frame_analysis: List[Dict]) -> List[Dict]:
        """Select optimal subset of frames"""
        
        if len(frame_analysis) <= self.target_frame_count:
            return frame_analysis  # Use all frames if we have few enough
        
        # Strategy 1: Quality-based filtering
        quality_filtered = [f for f in frame_analysis if f['quality_score'] >= self.quality_threshold]
        
        if len(quality_filtered) <= self.target_frame_count:
            return sorted(quality_filtered, key=lambda x: x['quality_score'], reverse=True)
        
        # Strategy 2: Diversity-based selection
        selected = self._diversified_selection(quality_filtered, self.target_frame_count)
        
        return selected
    
    def _diversified_selection(self, frames: List[Dict], target_count: int) -> List[Dict]:
        """Select diverse set of high-quality frames"""
        
        if len(frames) <= target_count:
            return frames
        
        # Sort by quality score
        frames_sorted = sorted(frames, key=lambda x: x['quality_score'], reverse=True)
        
        # Always include top quality frames
        selected = frames_sorted[:target_count // 3]
        remaining = frames_sorted[target_count // 3:]
        
        # Add frames with high motion (temporal diversity)
        motion_sorted = sorted(remaining, key=lambda x: x['motion_score'], reverse=True)
        motion_budget = target_count // 3
        for frame in motion_sorted:
            if len(selected) >= target_count:
                break
            if frame not in selected:
                selected.append(frame)
                motion_budget -= 1
                if motion_budget <= 0:
                    break
        
        # Fill remaining slots with best overall scores
        remaining_frames = [f for f in frames_sorted if f not in selected]
        while len(selected) < target_count and remaining_frames:
            selected.append(remaining_frames.pop(0))
        
        # Sort by frame index to maintain temporal order
        return sorted(selected, key=lambda x: x['frame_index'])
    
    def _calculate_quality_improvement(self, all_frames: List[Dict], selected_frames: List[Dict]) -> float:
        """Calculate percentage improvement in average quality"""
        if not all_frames or not selected_frames:
            return 0.0
        
        avg_all = np.mean([f['quality_score'] for f in all_frames])
        avg_selected = np.mean([f['quality_score'] for f in selected_frames])
        
        if avg_all == 0:
            return 0.0
        
        return ((avg_selected - avg_all) / avg_all) * 100.0


def save_selection_report(results: Dict, output_path: str):
    """Save detailed selection report"""
    report = {
        'selection_summary': results['analysis'],
        'selected_frames': [
            {'path': path, 'index': idx} 
            for path, idx in zip(results['selected_frames'], results['frame_indices'])
        ]
    }
    
    with open(output_path, 'w') as f:
        json.dump(report, f, indent=2)
    
    logger.info(f"Selection report saved to {output_path}")


if __name__ == "__main__":
    # Example usage
    selector = SmartFrameSelector(target_frame_count=50, quality_threshold=0.4)
    
    # This would normally use real frame paths
    example_frames = [f"frame_{i:04d}.png" for i in range(200)]
    
    logger.info("Quality-based frame selection system ready")
    logger.info("Use selector.select_frames(frame_paths, regions) to select optimal frames")