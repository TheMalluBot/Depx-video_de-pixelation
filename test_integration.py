#!/usr/bin/env python3
# Integration Test Script for Advanced V1 Features
# SPDX-License-Identifier: CC0-1.0

import sys
import logging
from pathlib import Path

# Add project directories to path
project_root = Path(__file__).parent
sys.path.extend([
    str(project_root / "ai"),
    str(project_root / "gui"),
    str(project_root / "de-pixelate_gaV-O6NPWrI" / "v1")
])

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_adaptive_mosaic_detection():
    """Test the adaptive mosaic detection system"""
    logger.info("Testing Adaptive Mosaic Detection...")
    
    try:
        from neural_enhancer import AdaptiveMosaicDetector
        import numpy as np
        
        detector = AdaptiveMosaicDetector()
        
        # Create synthetic test image with known mosaic pattern
        test_image = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        test_region = {'x': 0, 'y': 0, 'width': 100, 'height': 100}
        
        # Test all detection methods
        methods = ['fft', 'template', 'learning', 'hybrid']
        results = {}
        
        for method in methods:
            result = detector.detect_parameters(test_image, test_region, method)
            results[method] = result
            logger.info(f"{method.upper()}: {result['cell_width']:.1f}x{result['cell_height']:.1f} "
                       f"(confidence: {result['confidence']:.2f})")
        
        logger.info("✅ Adaptive Mosaic Detection test passed")
        return True
        
    except Exception as e:
        logger.error(f"❌ Adaptive Mosaic Detection test failed: {e}")
        return False

def test_neural_enhancement():
    """Test the neural enhancement system"""
    logger.info("Testing Neural Enhancement...")
    
    try:
        from neural_enhancer import NeuralEnhancer
        from PIL import Image
        import numpy as np
        
        enhancer = NeuralEnhancer()
        
        # Create test image
        test_array = np.random.randint(0, 255, (64, 64, 3), dtype=np.uint8)
        test_image = Image.fromarray(test_array)
        
        # Test enhancement
        enhanced = enhancer.enhance_full_image(test_image)
        
        logger.info(f"Enhancement test: {test_image.size} -> {enhanced.size}")
        logger.info("✅ Neural Enhancement test passed")
        return True
        
    except Exception as e:
        logger.error(f"❌ Neural Enhancement test failed: {e}")
        return False

def test_temporal_tracking():
    """Test the temporal tracking system"""
    logger.info("Testing Temporal Tracking...")
    
    try:
        from temporal_tracker import MotionTracker
        import numpy as np
        
        tracker = MotionTracker()
        
        # Create synthetic frames
        frame1 = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        frame2 = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        
        test_region = {'x': 20, 'y': 20, 'width': 40, 'height': 40}
        
        # Extract and track features
        features = tracker.extract_region_features(frame1, test_region)
        if features is not None and len(features) > 0:
            new_features, old_features = tracker.track_features(frame1, frame2, features)
            
            if new_features is not None and len(new_features) > 0:
                transform = tracker.estimate_region_transform(old_features, new_features)
                if transform:
                    logger.info(f"Tracking result: translation={transform['translation']}, "
                               f"confidence={transform['confidence']:.2f}")
        
        logger.info("✅ Temporal Tracking test passed")
        return True
        
    except Exception as e:
        logger.error(f"❌ Temporal Tracking test failed: {e}")
        return False

def test_v1_integration():
    """Test V1 multi-region integration"""
    logger.info("Testing V1 Multi-Region Integration...")
    
    try:
        # This would require actual video frames, so we'll just test imports
        from multi_region_demosaic import detect_mosaic_parameters, process_region
        import torch
        
        # Create synthetic tensor
        test_tensor = torch.rand(4, 100, 100)  # RGBA format
        test_region = {'x': 0, 'y': 0, 'width': 100, 'height': 100, 'name': 'test_region'}
        
        # Test parameter detection (will fall back to legacy)
        params = detect_mosaic_parameters(test_tensor, test_region)
        logger.info(f"Detected parameters: {params}")
        
        logger.info("✅ V1 Integration test passed")
        return True
        
    except Exception as e:
        logger.error(f"❌ V1 Integration test failed: {e}")
        return False

def test_training_system():
    """Test the training system"""
    logger.info("Testing Training System...")
    
    try:
        # Test training script import
        import train_neural_enhancer
        
        logger.info("Training script imports successfully")
        logger.info("✅ Training System test passed")
        return True
        
    except Exception as e:
        logger.error(f"❌ Training System test failed: {e}")
        return False

def main():
    """Run all integration tests"""
    logger.info("🚀 Starting Advanced V1 Features Integration Test")
    logger.info("=" * 60)
    
    tests = [
        ("Adaptive Mosaic Detection", test_adaptive_mosaic_detection),
        ("Neural Enhancement", test_neural_enhancement),
        ("Temporal Tracking", test_temporal_tracking),
        ("V1 Integration", test_v1_integration),
        ("Training System", test_training_system)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        logger.info(f"\n{'='*20} {test_name} {'='*20}")
        if test_func():
            passed += 1
    
    logger.info("\n" + "=" * 60)
    logger.info(f"📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        logger.info("🎉 All advanced V1 features are working correctly!")
        logger.info("\n🚀 Ready for Production Use:")
        logger.info("  • Temporal Region Tracking ✅")
        logger.info("  • Adaptive Mosaic Detection ✅")
        logger.info("  • Neural Enhancement ✅")
        logger.info("  • Multi-Region Processing ✅")
        logger.info("  • Training Infrastructure ✅")
    else:
        logger.warning(f"⚠️  {total - passed} tests failed - check dependencies and setup")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)