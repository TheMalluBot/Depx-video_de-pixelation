# Neural Enhancement Framework for V1 Method
# SPDX-License-Identifier: CC0-1.0

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader
import torchvision.transforms as transforms
from pathlib import Path
import numpy as np
from PIL import Image
import json
import logging
from typing import Dict, List, Tuple, Optional, Union
import cv2

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PixelatedDataset(Dataset):
    """Dataset for training on pixelated/depixelated image pairs"""
    
    def __init__(self, data_dir: str, transform=None, augment=True):
        self.data_dir = Path(data_dir)
        self.transform = transform
        self.augment = augment
        
        # Find image pairs (pixelated and ground truth)
        self.image_pairs = []
        for pixelated_path in (self.data_dir / "pixelated").glob("*.png"):
            gt_path = self.data_dir / "ground_truth" / pixelated_path.name
            if gt_path.exists():
                self.image_pairs.append((pixelated_path, gt_path))
        
        logger.info(f"Found {len(self.image_pairs)} training pairs")
        
        # Default transform if none provided
        if self.transform is None:
            self.transform = transforms.Compose([
                transforms.ToTensor(),
                transforms.Normalize(mean=[0.485, 0.456, 0.406], 
                                   std=[0.229, 0.224, 0.225])
            ])
    
    def __len__(self):
        return len(self.image_pairs)
    
    def __getitem__(self, idx):
        pixelated_path, gt_path = self.image_pairs[idx]
        
        # Load images
        pixelated = Image.open(pixelated_path).convert('RGB')
        ground_truth = Image.open(gt_path).convert('RGB')
        
        # Apply augmentation if enabled
        if self.augment and torch.rand(1) > 0.5:
            # Random horizontal flip
            pixelated = pixelated.transpose(Image.FLIP_LEFT_RIGHT)
            ground_truth = ground_truth.transpose(Image.FLIP_LEFT_RIGHT)
        
        # Apply transforms
        pixelated_tensor = self.transform(pixelated)
        gt_tensor = self.transform(ground_truth)
        
        return pixelated_tensor, gt_tensor


class ResidualBlock(nn.Module):
    """Residual block for deep networks"""
    
    def __init__(self, channels: int):
        super().__init__()
        self.conv1 = nn.Conv2d(channels, channels, 3, padding=1)
        self.bn1 = nn.BatchNorm2d(channels)
        self.conv2 = nn.Conv2d(channels, channels, 3, padding=1)
        self.bn2 = nn.BatchNorm2d(channels)
        
    def forward(self, x):
        residual = x
        out = F.relu(self.bn1(self.conv1(x)))
        out = self.bn2(self.conv2(out))
        return F.relu(out + residual)


class AttentionBlock(nn.Module):
    """Self-attention mechanism for feature enhancement"""
    
    def __init__(self, channels: int):
        super().__init__()
        self.channels = channels
        self.query = nn.Conv2d(channels, channels // 8, 1)
        self.key = nn.Conv2d(channels, channels // 8, 1)
        self.value = nn.Conv2d(channels, channels, 1)
        self.gamma = nn.Parameter(torch.zeros(1))
        
    def forward(self, x):
        B, C, H, W = x.size()
        
        # Generate query, key, value
        query = self.query(x).view(B, -1, H * W).permute(0, 2, 1)
        key = self.key(x).view(B, -1, H * W)
        value = self.value(x).view(B, -1, H * W)
        
        # Attention computation
        attention = torch.bmm(query, key)
        attention = F.softmax(attention, dim=-1)
        
        # Apply attention to values
        out = torch.bmm(value, attention.permute(0, 2, 1))
        out = out.view(B, C, H, W)
        
        return self.gamma * out + x


class DepixelationCNN(nn.Module):
    """Convolutional Neural Network for depixelation"""
    
    def __init__(self, in_channels: int = 3, out_channels: int = 3, 
                 base_channels: int = 64, num_residual_blocks: int = 8):
        super().__init__()
        
        # Initial feature extraction
        self.initial = nn.Sequential(
            nn.Conv2d(in_channels, base_channels, 9, padding=4),
            nn.ReLU(inplace=True)
        )
        
        # Residual blocks
        self.residual_blocks = nn.ModuleList([
            ResidualBlock(base_channels) for _ in range(num_residual_blocks)
        ])
        
        # Attention mechanism
        self.attention = AttentionBlock(base_channels)
        
        # Upsampling path
        self.upconv1 = nn.Sequential(
            nn.ConvTranspose2d(base_channels, base_channels * 2, 4, stride=2, padding=1),
            nn.BatchNorm2d(base_channels * 2),
            nn.ReLU(inplace=True)
        )
        
        self.upconv2 = nn.Sequential(
            nn.ConvTranspose2d(base_channels * 2, base_channels, 4, stride=2, padding=1),
            nn.BatchNorm2d(base_channels),
            nn.ReLU(inplace=True)
        )
        
        # Final output
        self.final = nn.Sequential(
            nn.Conv2d(base_channels, base_channels, 3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(base_channels, out_channels, 9, padding=4),
            nn.Tanh()  # Output in [-1, 1] range
        )
        
    def forward(self, x):
        # Initial features
        features = self.initial(x)
        
        # Residual processing
        for block in self.residual_blocks:
            features = block(features)
        
        # Apply attention
        features = self.attention(features)
        
        # Upsampling
        features = self.upconv1(features)
        features = self.upconv2(features)
        
        # Generate output
        output = self.final(features)
        
        return output


class PerceptualLoss(nn.Module):
    """Perceptual loss using pre-trained VGG features"""
    
    def __init__(self):
        super().__init__()
        # Use pre-trained VGG16
        vgg = torch.hub.load('pytorch/vision:v0.10.0', 'vgg16', pretrained=True)
        self.features = vgg.features[:16]  # Use features up to conv3_3
        
        # Freeze VGG parameters
        for param in self.features.parameters():
            param.requires_grad = False
            
        self.mse_loss = nn.MSELoss()
        
    def forward(self, generated, target):
        # Extract features
        generated_features = self.features(generated)
        target_features = self.features(target)
        
        # Compute perceptual loss
        perceptual_loss = self.mse_loss(generated_features, target_features)
        
        # Also include pixel-wise loss
        pixel_loss = self.mse_loss(generated, target)
        
        return perceptual_loss + 0.1 * pixel_loss


class NeuralEnhancer:
    """Main neural enhancement system for V1 method"""
    
    def __init__(self, model_path: Optional[str] = None, device: str = 'auto'):
        # Device selection
        if device == 'auto':
            self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        else:
            self.device = torch.device(device)
            
        logger.info(f"Neural enhancer using device: {self.device}")
        
        # Initialize model
        self.model = DepixelationCNN()
        
        # Load pre-trained weights if provided
        if model_path and Path(model_path).exists():
            self.load_model(model_path)
            logger.info(f"Loaded pre-trained model from {model_path}")
        else:
            logger.info("Using randomly initialized model")
            
        self.model.to(self.device)
        self.model.eval()
        
        # Preprocessing transforms
        self.preprocess = transforms.Compose([
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], 
                               std=[0.229, 0.224, 0.225])
        ])
        
        self.postprocess = transforms.Compose([
            transforms.Normalize(mean=[-0.485/0.229, -0.456/0.224, -0.406/0.225],
                               std=[1/0.229, 1/0.224, 1/0.225]),
            transforms.ToPILImage()
        ])
    
    def enhance_region(self, image: Union[np.ndarray, Image.Image], 
                      region: Dict) -> Image.Image:
        """Enhance a specific region using neural network"""
        
        # Convert to PIL if needed
        if isinstance(image, np.ndarray):
            image = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        
        # Extract region
        x, y, w, h = region['x'], region['y'], region['width'], region['height']
        region_img = image.crop((x, y, x + w, y + h))
        
        # Preprocess
        input_tensor = self.preprocess(region_img).unsqueeze(0).to(self.device)
        
        # Enhance
        with torch.no_grad():
            enhanced_tensor = self.model(input_tensor)
            enhanced_tensor = enhanced_tensor.squeeze(0).cpu()
        
        # Postprocess
        enhanced_img = self.postprocess(enhanced_tensor)
        
        return enhanced_img
    
    def enhance_full_image(self, image: Union[np.ndarray, Image.Image]) -> Image.Image:
        """Enhance entire image"""
        
        # Convert to PIL if needed
        if isinstance(image, np.ndarray):
            image = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        
        # Handle large images by tiling
        if max(image.size) > 1024:
            return self._enhance_tiled(image)
        
        # Preprocess
        input_tensor = self.preprocess(image).unsqueeze(0).to(self.device)
        
        # Enhance
        with torch.no_grad():
            enhanced_tensor = self.model(input_tensor)
            enhanced_tensor = enhanced_tensor.squeeze(0).cpu()
        
        # Postprocess
        enhanced_img = self.postprocess(enhanced_tensor)
        
        return enhanced_img
    
    def _enhance_tiled(self, image: Image.Image, tile_size: int = 512, 
                      overlap: int = 32) -> Image.Image:
        """Enhance large image using tiled processing"""
        
        width, height = image.size
        result = Image.new('RGB', (width, height))
        
        for y in range(0, height, tile_size - overlap):
            for x in range(0, width, tile_size - overlap):
                # Extract tile
                x2 = min(x + tile_size, width)
                y2 = min(y + tile_size, height)
                tile = image.crop((x, y, x2, y2))
                
                # Enhance tile
                enhanced_tile = self.enhance_full_image(tile)
                
                # Blend into result (handle overlap)
                if overlap > 0 and x > 0 and y > 0:
                    # Simple blending for overlapping regions
                    result.paste(enhanced_tile, (x + overlap//2, y + overlap//2))
                else:
                    result.paste(enhanced_tile, (x, y))
        
        return result
    
    def train_model(self, train_dataset: Dataset, val_dataset: Dataset,
                   epochs: int = 50, batch_size: int = 4, lr: float = 1e-4):
        """Train the neural enhancement model"""
        
        # Data loaders
        train_loader = DataLoader(train_dataset, batch_size=batch_size, 
                                shuffle=True, num_workers=4)
        val_loader = DataLoader(val_dataset, batch_size=batch_size, 
                              shuffle=False, num_workers=4)
        
        # Optimizer and loss
        optimizer = torch.optim.Adam(self.model.parameters(), lr=lr)
        criterion = PerceptualLoss().to(self.device)
        scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
            optimizer, mode='min', patience=5, factor=0.5
        )
        
        self.model.train()
        
        for epoch in range(epochs):
            # Training phase
            train_loss = 0.0
            for batch_idx, (pixelated, ground_truth) in enumerate(train_loader):
                pixelated = pixelated.to(self.device)
                ground_truth = ground_truth.to(self.device)
                
                optimizer.zero_grad()
                
                # Forward pass
                enhanced = self.model(pixelated)
                loss = criterion(enhanced, ground_truth)
                
                # Backward pass
                loss.backward()
                optimizer.step()
                
                train_loss += loss.item()
                
                if batch_idx % 10 == 0:
                    logger.info(f'Epoch {epoch}, Batch {batch_idx}, Loss: {loss.item():.6f}')
            
            # Validation phase
            val_loss = 0.0
            self.model.eval()
            with torch.no_grad():
                for pixelated, ground_truth in val_loader:
                    pixelated = pixelated.to(self.device)
                    ground_truth = ground_truth.to(self.device)
                    
                    enhanced = self.model(pixelated)
                    loss = criterion(enhanced, ground_truth)
                    val_loss += loss.item()
            
            self.model.train()
            
            # Learning rate scheduling
            scheduler.step(val_loss)
            
            avg_train_loss = train_loss / len(train_loader)
            avg_val_loss = val_loss / len(val_loader)
            
            logger.info(f'Epoch {epoch}: Train Loss: {avg_train_loss:.6f}, '
                       f'Val Loss: {avg_val_loss:.6f}')
    
    def save_model(self, path: str):
        """Save model state"""
        torch.save({
            'model_state_dict': self.model.state_dict(),
            'model_config': {
                'in_channels': 3,
                'out_channels': 3,
                'base_channels': 64,
                'num_residual_blocks': 8
            }
        }, path)
        logger.info(f"Model saved to {path}")
    
    def load_model(self, path: str):
        """Load model state"""
        checkpoint = torch.load(path, map_location=self.device)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        logger.info(f"Model loaded from {path}")


class AdaptiveMosaicDetector:
    """AI-powered mosaic parameter detection"""
    
    def __init__(self):
        self.detection_methods = {
            'fft': self._fft_based_detection,
            'template': self._template_matching,
            'learning': self._learning_based_detection,
            'hybrid': self._hybrid_detection
        }
    
    def detect_parameters(self, image: np.ndarray, region: Dict, 
                         method: str = 'hybrid') -> Dict:
        """Detect optimal mosaic parameters for region"""
        
        if method not in self.detection_methods:
            method = 'hybrid'
        
        return self.detection_methods[method](image, region)
    
    def _fft_based_detection(self, image: np.ndarray, region: Dict) -> Dict:
        """Use FFT to detect periodic patterns in mosaic"""
        try:
            x, y, w, h = region['x'], region['y'], region['width'], region['height']
            roi = image[y:y+h, x:x+w]
            
            if len(roi.shape) == 3:
                roi = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
            
            # Apply FFT
            fft = np.fft.fft2(roi)
            fft_shift = np.fft.fftshift(fft)
            magnitude = np.abs(fft_shift)
            
            # Log magnitude for better peak detection
            magnitude_log = np.log1p(magnitude)
            
            # Find peaks in frequency domain
            h_freq, w_freq = magnitude_log.shape
            center_y, center_x = h_freq // 2, w_freq // 2
            
            # Search for periodic patterns in horizontal direction
            h_profile = np.mean(magnitude_log, axis=0)
            h_peaks = self._find_frequency_peaks(h_profile, center_x)
            
            # Search for periodic patterns in vertical direction  
            v_profile = np.mean(magnitude_log, axis=1)
            v_peaks = self._find_frequency_peaks(v_profile, center_y)
            
            # Convert frequency peaks to pixel sizes
            cell_width = self._frequency_to_pixels(h_peaks, w) if h_peaks else 25.0
            cell_height = self._frequency_to_pixels(v_peaks, h) if v_peaks else 25.0
            
            # Calculate confidence based on peak strength
            confidence = min(0.9, max(0.3, (len(h_peaks) + len(v_peaks)) / 4.0))
            
            return {
                'cell_width': max(8.0, min(100.0, cell_width)),  # Clamp to reasonable range
                'cell_height': max(8.0, min(100.0, cell_height)),
                'confidence': confidence,
                'method': 'fft',
                'peaks_h': len(h_peaks),
                'peaks_v': len(v_peaks)
            }
            
        except Exception as e:
            logger.warning(f"FFT-based detection failed: {e}")
            return {
                'cell_width': 25.0,
                'cell_height': 25.0, 
                'confidence': 0.3,
                'method': 'fft_fallback'
            }
    
    def _find_frequency_peaks(self, profile: np.ndarray, center: int) -> List[int]:
        """Find significant peaks in frequency profile"""
        from scipy import signal
        
        # Use scipy peak finding if available, otherwise simple implementation
        try:
            # Find peaks with minimum height and distance requirements
            peaks, properties = signal.find_peaks(
                profile, 
                height=np.mean(profile) * 1.5,  # 50% above average
                distance=5  # Minimum distance between peaks
            )
            
            # Filter peaks that are too close to DC component
            valid_peaks = [p for p in peaks if abs(p - center) > 3]
            return valid_peaks[:4]  # Return top 4 peaks
            
        except ImportError:
            # Fallback implementation without scipy
            peaks = []
            threshold = np.mean(profile) * 1.5
            
            for i in range(5, len(profile) - 5):
                if (profile[i] > threshold and 
                    profile[i] > profile[i-1] and profile[i] > profile[i+1] and
                    abs(i - center) > 3):
                    peaks.append(i)
                    
            return peaks[:4]
    
    def _frequency_to_pixels(self, peaks: List[int], dimension: int) -> float:
        """Convert frequency domain peaks to pixel sizes"""
        if not peaks:
            return 25.0
        
        # Calculate distances from center (DC component)
        center = dimension // 2
        distances = [abs(p - center) for p in peaks]
        
        if not distances:
            return 25.0
            
        # Convert frequency distance to spatial period
        avg_freq_dist = np.mean(distances)
        if avg_freq_dist == 0:
            return 25.0
            
        # Spatial frequency to pixel size conversion
        pixel_size = dimension / (2 * avg_freq_dist)
        
        return max(8.0, min(100.0, pixel_size))
    
    def _template_matching(self, image: np.ndarray, region: Dict) -> Dict:
        """Use template matching to detect mosaic grid patterns"""
        try:
            x, y, w, h = region['x'], region['y'], region['width'], region['height']
            roi = image[y:y+h, x:x+w]
            
            if len(roi.shape) == 3:
                roi = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
            
            # Try different cell sizes
            cell_sizes = range(8, min(w//4, h//4, 100), 2)  # Test sizes from 8 to max reasonable size
            best_match = {'score': 0, 'width': 25, 'height': 25}
            
            for cell_size in cell_sizes:
                score = self._evaluate_grid_match(roi, cell_size, cell_size)
                if score > best_match['score']:
                    best_match = {'score': score, 'width': cell_size, 'height': cell_size}
                    
                # Also try rectangular cells (different width/height ratios)
                if cell_size < 50:  # Only for smaller sizes to avoid too many combinations
                    for ratio in [0.8, 1.25]:  # 4:5 and 5:4 ratios
                        cell_h = int(cell_size * ratio)
                        if 8 <= cell_h <= min(h//4, 100):
                            score = self._evaluate_grid_match(roi, cell_size, cell_h)
                            if score > best_match['score']:
                                best_match = {'score': score, 'width': cell_size, 'height': cell_h}
            
            # Convert match score to confidence
            confidence = min(0.9, max(0.2, best_match['score']))
            
            return {
                'cell_width': float(best_match['width']),
                'cell_height': float(best_match['height']),
                'confidence': confidence,
                'method': 'template',
                'match_score': best_match['score']
            }
            
        except Exception as e:
            logger.warning(f"Template matching failed: {e}")
            return {
                'cell_width': 25.0,
                'cell_height': 25.0,
                'confidence': 0.4,
                'method': 'template_fallback'
            }
    
    def _evaluate_grid_match(self, roi: np.ndarray, cell_w: int, cell_h: int) -> float:
        """Evaluate how well a given cell size matches the mosaic pattern"""
        h, w = roi.shape
        
        if cell_w >= w//2 or cell_h >= h//2:
            return 0.0
            
        # Sample cells from the grid
        cells = []
        for y in range(0, h - cell_h, cell_h):
            for x in range(0, w - cell_w, cell_w):
                if y + cell_h <= h and x + cell_w <= w:
                    cell = roi[y:y+cell_h, x:x+cell_w]
                    cells.append(cell.flatten())
                    
                if len(cells) >= 16:  # Limit to avoid excessive computation
                    break
            if len(cells) >= 16:
                break
        
        if len(cells) < 4:
            return 0.0
            
        # Calculate similarity between cells (mosaic should have similar cell structure)
        cells = np.array(cells)
        
        # Use variance of cell means as a metric
        # Higher variance suggests more distinct blocks (better mosaic detection)
        cell_means = np.mean(cells, axis=1)
        mean_variance = np.var(cell_means)
        
        # Also check internal cell variance
        # Lower internal variance suggests uniform blocks
        internal_variances = [np.var(cell) for cell in cells]
        avg_internal_variance = np.mean(internal_variances)
        
        # Scoring: high inter-cell variance, low intra-cell variance
        if avg_internal_variance == 0:
            return 0.0
            
        score = mean_variance / (avg_internal_variance + 1.0)
        
        # Normalize score to 0-1 range
        return min(1.0, score / 1000.0)
    
    def _learning_based_detection(self, image: np.ndarray, region: Dict) -> Dict:
        """Use machine learning for pattern detection"""
        try:
            x, y, w, h = region['x'], region['y'], region['width'], region['height']
            roi = image[y:y+h, x:x+w]
            
            if len(roi.shape) == 3:
                roi = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
            
            # Feature extraction for ML-based detection
            features = self._extract_mosaic_features(roi)
            
            # Use pattern recognition heuristics (simplified ML approach)
            predicted_size = self._predict_cell_size_from_features(features, w, h)
            
            # Confidence based on feature strength
            confidence = self._calculate_ml_confidence(features)
            
            return {
                'cell_width': predicted_size[0],
                'cell_height': predicted_size[1], 
                'confidence': confidence,
                'method': 'learning',
                'features': len(features)
            }
            
        except Exception as e:
            logger.warning(f"Learning-based detection failed: {e}")
            return {
                'cell_width': 25.0,
                'cell_height': 25.0,
                'confidence': 0.6,
                'method': 'learning_fallback'
            }
    
    def _extract_mosaic_features(self, roi: np.ndarray) -> Dict:
        """Extract features that indicate mosaic patterns"""
        h, w = roi.shape
        features = {}
        
        # 1. Edge density features
        edges = cv2.Canny(roi, 50, 150)
        features['edge_density'] = np.sum(edges) / (w * h)
        
        # 2. Gradient features
        grad_x = cv2.Sobel(roi, cv2.CV_64F, 1, 0, ksize=3)
        grad_y = cv2.Sobel(roi, cv2.CV_64F, 0, 1, ksize=3)
        features['gradient_magnitude'] = np.mean(np.sqrt(grad_x**2 + grad_y**2))
        
        # 3. Local binary pattern (simplified)
        features['texture_uniformity'] = self._calculate_texture_uniformity(roi)
        
        # 4. Frequency domain features
        fft = np.fft.fft2(roi)
        fft_magnitude = np.abs(fft)
        features['frequency_energy'] = np.sum(fft_magnitude) / (w * h)
        
        # 5. Block-wise statistics
        features.update(self._calculate_block_statistics(roi))
        
        return features
    
    def _calculate_texture_uniformity(self, roi: np.ndarray) -> float:
        """Calculate texture uniformity measure"""
        h, w = roi.shape
        
        # Calculate local standard deviation
        kernel = np.ones((3, 3), np.float32) / 9
        mean_img = cv2.filter2D(roi.astype(np.float32), -1, kernel)
        sqr_img = cv2.filter2D((roi.astype(np.float32))**2, -1, kernel)
        std_img = np.sqrt(sqr_img - mean_img**2)
        
        return np.mean(std_img)
    
    def _calculate_block_statistics(self, roi: np.ndarray, block_size: int = 16) -> Dict:
        """Calculate statistics on regular blocks"""
        h, w = roi.shape
        block_stats = {'block_variance': [], 'block_means': []}
        
        for y in range(0, h - block_size, block_size):
            for x in range(0, w - block_size, block_size):
                if y + block_size <= h and x + block_size <= w:
                    block = roi[y:y+block_size, x:x+block_size]
                    block_stats['block_variance'].append(np.var(block))
                    block_stats['block_means'].append(np.mean(block))
        
        return {
            'mean_block_variance': np.mean(block_stats['block_variance']) if block_stats['block_variance'] else 0,
            'variance_of_means': np.var(block_stats['block_means']) if block_stats['block_means'] else 0,
            'num_blocks': len(block_stats['block_variance'])
        }
    
    def _predict_cell_size_from_features(self, features: Dict, w: int, h: int) -> Tuple[float, float]:
        """Predict mosaic cell size from extracted features"""
        
        # Heuristic-based prediction (simplified ML)
        base_size = 25.0
        
        # Adjust based on edge density
        edge_factor = 1.0
        if features.get('edge_density', 0) > 0.1:
            edge_factor = 0.7  # Dense edges suggest smaller cells
        elif features.get('edge_density', 0) < 0.05:
            edge_factor = 1.3  # Sparse edges suggest larger cells
        
        # Adjust based on variance patterns
        variance_factor = 1.0
        mean_variance = features.get('mean_block_variance', 0)
        if mean_variance > 1000:
            variance_factor = 1.2  # High variance suggests larger cells
        elif mean_variance < 100:
            variance_factor = 0.8  # Low variance suggests smaller cells
        
        # Adjust based on region size
        size_factor = min(2.0, max(0.5, min(w, h) / 200.0))
        
        predicted_width = base_size * edge_factor * variance_factor * size_factor
        predicted_height = predicted_width  # Assume square cells by default
        
        # Clamp to reasonable range
        predicted_width = max(8.0, min(100.0, predicted_width))
        predicted_height = max(8.0, min(100.0, predicted_height))
        
        return predicted_width, predicted_height
    
    def _calculate_ml_confidence(self, features: Dict) -> float:
        """Calculate confidence score based on features"""
        confidence = 0.5  # Base confidence
        
        # Higher edge density increases confidence
        edge_density = features.get('edge_density', 0)
        if 0.05 < edge_density < 0.2:
            confidence += 0.2
        
        # Consistent block statistics increase confidence
        num_blocks = features.get('num_blocks', 0)
        if num_blocks > 10:
            confidence += 0.1
            
        variance_of_means = features.get('variance_of_means', 0)
        if variance_of_means > 100:  # Good contrast between blocks
            confidence += 0.2
        
        return min(0.9, max(0.3, confidence))
    
    def _hybrid_detection(self, image: np.ndarray, region: Dict) -> Dict:
        """Combine multiple detection methods with intelligent fusion"""
        
        # Run all methods and collect results
        results = []
        method_names = ['fft', 'template', 'learning']
        
        for method in method_names:
            try:
                result = self.detection_methods[method](image, region)
                results.append(result)
                logger.info(f"Method {method}: {result['cell_width']:.1f}x{result['cell_height']:.1f} (conf: {result['confidence']:.2f})")
            except Exception as e:
                logger.warning(f"Method {method} failed: {e}")
        
        if not results:
            # Fallback to default
            return {
                'cell_width': 25.0,
                'cell_height': 25.0,
                'confidence': 0.3,
                'method': 'fallback',
                'methods_used': 0
            }
        
        # Intelligent fusion strategy
        fused_result = self._fuse_detection_results(results)
        
        # Add metadata about the fusion process
        fused_result['methods_used'] = len(results)
        fused_result['individual_results'] = [
            {
                'method': r['method'], 
                'width': r['cell_width'], 
                'height': r['cell_height'], 
                'confidence': r['confidence']
            } for r in results
        ]
        
        return fused_result
    
    def _fuse_detection_results(self, results: List[Dict]) -> Dict:
        """Intelligently fuse results from multiple detection methods"""
        
        if len(results) == 1:
            result = results[0].copy()
            result['method'] = 'hybrid_single'
            return result
        
        # Strategy 1: Confidence-weighted average (conservative)
        total_confidence = sum(r['confidence'] for r in results)
        if total_confidence == 0:
            total_confidence = 1.0
        
        weighted_width = sum(r['cell_width'] * r['confidence'] for r in results) / total_confidence
        weighted_height = sum(r['cell_height'] * r['confidence'] for r in results) / total_confidence
        
        # Strategy 2: Consensus-based (if methods agree within tolerance)
        widths = [r['cell_width'] for r in results]
        heights = [r['cell_height'] for r in results]
        
        width_std = np.std(widths)
        height_std = np.std(heights)
        
        # If methods agree well (low standard deviation), increase confidence
        consensus_bonus = 0.0
        if width_std < 5.0 and height_std < 5.0:  # Methods agree within 5 pixels
            consensus_bonus = 0.2
            
        # Strategy 3: Outlier detection and removal
        if len(results) >= 3:
            # Remove outliers (values more than 1.5 std away from mean)
            mean_width = np.mean(widths)
            mean_height = np.mean(heights)
            
            filtered_results = []
            for r in results:
                if (abs(r['cell_width'] - mean_width) <= width_std * 1.5 and
                    abs(r['cell_height'] - mean_height) <= height_std * 1.5):
                    filtered_results.append(r)
            
            if filtered_results:  # Recalculate with filtered results
                total_confidence = sum(r['confidence'] for r in filtered_results)
                if total_confidence > 0:
                    weighted_width = sum(r['cell_width'] * r['confidence'] for r in filtered_results) / total_confidence
                    weighted_height = sum(r['cell_height'] * r['confidence'] for r in filtered_results) / total_confidence
        
        # Calculate final confidence
        max_confidence = max(r['confidence'] for r in results)
        avg_confidence = np.mean([r['confidence'] for r in results])
        final_confidence = min(0.95, max_confidence + consensus_bonus * 0.5)
        
        # Ensure reasonable bounds
        final_width = max(8.0, min(100.0, weighted_width))
        final_height = max(8.0, min(100.0, weighted_height))
        
        return {
            'cell_width': final_width,
            'cell_height': final_height,
            'confidence': final_confidence,
            'method': 'hybrid',
            'consensus_bonus': consensus_bonus,
            'width_std': width_std,
            'height_std': height_std,
            'max_individual_confidence': max_confidence,
            'avg_individual_confidence': avg_confidence
        }


if __name__ == "__main__":
    # Example usage
    enhancer = NeuralEnhancer()
    detector = AdaptiveMosaicDetector()
    
    # Test with a sample image
    sample_image = Image.new('RGB', (256, 256), color='red')
    sample_region = {'x': 50, 'y': 50, 'width': 100, 'height': 100}
    
    enhanced = enhancer.enhance_region(sample_image, sample_region)
    logger.info(f"Enhanced region size: {enhanced.size}")
    
    # Test mosaic detection
    sample_array = np.random.randint(0, 255, (256, 256, 3), dtype=np.uint8)
    params = detector.detect_parameters(sample_array, sample_region)
    logger.info(f"Detected parameters: {params}")