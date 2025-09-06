# Neural Enhancement Models

This directory contains trained neural enhancement models for the V1 algorithm.

## Usage

The models are automatically loaded by the V1 multi-region processing when neural enhancement is enabled.

## Training Your Own Models

1. **Quick Start with Synthetic Data**:
   ```bash
   cd ai/
   python train_neural_enhancer.py --create-synthetic --epochs 10
   ```

2. **Training with Real Data**:
   ```bash
   python train_neural_enhancer.py --data-dir /path/to/training/data --epochs 50
   ```

3. **Training Data Format**:
   ```
   training_data/
   ├── pixelated/          # Pixelated input images
   │   ├── image_001.png
   │   └── image_002.png
   └── ground_truth/       # Original clean images
       ├── image_001.png
       └── image_002.png
   ```

## Available Models

- `neural_enhancer.pth` - General purpose enhancement model
- `neural_enhancer_v1.pth` - Specialized for V1 algorithm output
- Custom models can be placed here and selected in the GUI

## Performance Notes

- Models require CUDA-compatible GPU for optimal performance
- CPU inference is supported but significantly slower
- Larger models provide better quality but require more memory