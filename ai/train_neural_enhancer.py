# Neural Enhancement Training Script
# SPDX-License-Identifier: CC0-1.0

import sys
import argparse
from pathlib import Path
import logging
from neural_enhancer import NeuralEnhancer, PixelatedDataset

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_synthetic_dataset(output_dir: str, num_samples: int = 100):
    """Create a synthetic dataset for training/testing"""
    output_path = Path(output_dir)
    pixelated_dir = output_path / "pixelated"
    ground_truth_dir = output_path / "ground_truth"
    
    pixelated_dir.mkdir(parents=True, exist_ok=True)
    ground_truth_dir.mkdir(parents=True, exist_ok=True)
    
    import numpy as np
    from PIL import Image, ImageFilter
    
    logger.info(f"Creating {num_samples} synthetic training samples...")
    
    for i in range(num_samples):
        # Create synthetic ground truth image
        size = (128, 128)
        gt_array = np.random.randint(0, 255, (*size, 3), dtype=np.uint8)
        
        # Add some structure (gradients, patterns)
        x, y = np.meshgrid(np.linspace(0, 1, size[0]), np.linspace(0, 1, size[1]))
        pattern = np.sin(x * 10) * np.cos(y * 10) * 50 + 127
        gt_array[:, :, 0] = np.clip(gt_array[:, :, 0] + pattern, 0, 255)
        
        gt_img = Image.fromarray(gt_array.astype(np.uint8))
        
        # Create pixelated version
        cell_size = np.random.randint(8, 20)
        small_size = (size[0] // cell_size, size[1] // cell_size)
        
        pixelated_img = gt_img.resize(small_size, Image.NEAREST)
        pixelated_img = pixelated_img.resize(size, Image.NEAREST)
        
        # Add slight blur to simulate real pixelation
        pixelated_img = pixelated_img.filter(ImageFilter.GaussianBlur(0.5))
        
        # Save both images
        gt_img.save(ground_truth_dir / f"sample_{i:04d}.png")
        pixelated_img.save(pixelated_dir / f"sample_{i:04d}.png")
    
    logger.info(f"Synthetic dataset created at {output_path}")
    return str(output_path)

def main():
    parser = argparse.ArgumentParser(description="Train Neural Enhancement Model")
    parser.add_argument("--data-dir", type=str, help="Training data directory")
    parser.add_argument("--create-synthetic", action="store_true", 
                       help="Create synthetic dataset for training")
    parser.add_argument("--output-model", type=str, default="models/neural_enhancer.pth",
                       help="Output model path")
    parser.add_argument("--epochs", type=int, default=20, help="Training epochs")
    parser.add_argument("--batch-size", type=int, default=4, help="Batch size")
    parser.add_argument("--learning-rate", type=float, default=1e-4, help="Learning rate")
    
    args = parser.parse_args()
    
    # Create output directory
    model_path = Path(args.output_model)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Handle dataset
    if args.create_synthetic:
        data_dir = create_synthetic_dataset("data/synthetic_training", 200)
        # Create validation set too
        val_data_dir = create_synthetic_dataset("data/synthetic_validation", 50)
    else:
        if not args.data_dir:
            logger.error("Must provide --data-dir or use --create-synthetic")
            sys.exit(1)
        data_dir = args.data_dir
        val_data_dir = args.data_dir  # Use same for validation in this case
    
    # Initialize model
    logger.info("Initializing Neural Enhancement model...")
    enhancer = NeuralEnhancer()
    
    # Create datasets
    logger.info("Loading training data...")
    train_dataset = PixelatedDataset(data_dir, augment=True)
    val_dataset = PixelatedDataset(val_data_dir, augment=False)
    
    if len(train_dataset) == 0:
        logger.error(f"No training data found in {data_dir}")
        sys.exit(1)
    
    logger.info(f"Training samples: {len(train_dataset)}, Validation samples: {len(val_dataset)}")
    
    # Train model
    logger.info("Starting training...")
    try:
        enhancer.train_model(
            train_dataset=train_dataset,
            val_dataset=val_dataset,
            epochs=args.epochs,
            batch_size=args.batch_size,
            lr=args.learning_rate
        )
        
        # Save trained model
        enhancer.save_model(args.output_model)
        logger.info(f"Training completed! Model saved to {args.output_model}")
        
        # Test the model
        logger.info("Testing model...")
        enhancer.model.eval()
        
        # Create a test sample
        import torch
        test_input = torch.randn(1, 3, 128, 128).to(enhancer.device)
        with torch.no_grad():
            test_output = enhancer.model(test_input)
            logger.info(f"Model test successful - Input: {test_input.shape}, Output: {test_output.shape}")
        
    except KeyboardInterrupt:
        logger.info("Training interrupted by user")
        enhancer.save_model(args.output_model.replace('.pth', '_interrupted.pth'))
    except Exception as e:
        logger.error(f"Training failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()