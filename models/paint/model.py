"""
Paint AI Model - Repainting Detection + Texture/Color Anomaly Analysis
Uses EfficientNet with Grad-CAM for anomaly heatmaps.
"""

import os
import torch
import torch.nn as nn
import torch.nn.functional as F
import timm
import numpy as np
from typing import Dict, Tuple, Optional
import cv2
import logging

logger = logging.getLogger(__name__)

# Make pytorch-grad-cam optional
try:
    from pytorch_grad_cam import GradCAM
    from pytorch_grad_cam.utils.image import show_cam_on_image
    HAS_GRAD_CAM = True
except ImportError:
    HAS_GRAD_CAM = False
    logger.warning("pytorch-grad-cam not available. Heatmaps will use simpler activation maps.")


class PaintAnomalyDetector(nn.Module):
    """
    Paint quality and anomaly detector.
    Detects repainting, color inconsistencies, texture defects.
    """
    
    ANOMALY_TYPES = [
        'original',
        'repainted',
        'color_mismatch',
        'texture_defect',
        'orange_peel',
        'overspray',
        'scratches',
        'fade'
    ]
    
    def __init__(
        self,
        model_name: str = 'efficientnet_b3',
        num_classes: int = 8,
        pretrained: bool = True
    ):
        """
        Initialize paint detector.
        
        Args:
            model_name: timm model name
            num_classes: Number of anomaly classes
            pretrained: Use ImageNet pretrained weights
        """
        super().__init__()
        
        self.num_classes = num_classes
        
        # Load EfficientNet backbone
        self.backbone = timm.create_model(
            model_name,
            pretrained=pretrained,
            num_classes=num_classes
        )
        
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.to(self.device)
        
        # Setup Grad-CAM if available
        if HAS_GRAD_CAM:
            target_layers = [self.backbone.conv_head]  # For EfficientNet
            self.grad_cam = GradCAM(model=self.backbone, target_layers=target_layers)
            logger.info(f"PaintAnomalyDetector initialized with {model_name} on {self.device} (Grad-CAM enabled)")
        else:
            self.grad_cam = None
            logger.info(f"PaintAnomalyDetector initialized with {model_name} on {self.device} (Grad-CAM disabled)")
    
    def forward(self, x):
        """Forward pass."""
        return self.backbone(x)
    
    def preprocess_image(self, image: np.ndarray) -> Tuple[torch.Tensor, np.ndarray]:
        """
        Preprocess image for inference.
        
        Args:
            image: Input image BGR (H, W, 3)
            
        Returns:
            (tensor, normalized_rgb_image)
        """
        # Convert BGR to RGB
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # Resize
        h, w = image_rgb.shape[:2]
        max_size = 1024
        if max(h, w) > max_size:
            scale = max_size / max(h, w)
            new_h, new_w = int(h * scale), int(w * scale)
            image_rgb = cv2.resize(image_rgb, (new_w, new_h))
        
        # Normalize for model (ImageNet stats)
        img_normalized = image_rgb.astype(np.float32) / 255.0
        mean = np.array([0.485, 0.456, 0.406])
        std = np.array([0.229, 0.224, 0.225])
        img_tensor = (img_normalized - mean) / std
        
        # To tensor
        tensor = torch.from_numpy(img_tensor).permute(2, 0, 1).float()
        
        return tensor, img_normalized
    
    @torch.no_grad()
    def predict(self, image: np.ndarray) -> Dict:
        """
        Run inference on image.
        
        Args:
            image: Input BGR image
            
        Returns:
            Predictions dict
        """
        self.eval()
        
        tensor, normalized_img = self.preprocess_image(image)
        tensor = tensor.unsqueeze(0).to(self.device)
        
        # Forward pass
        logits = self.forward(tensor)
        probs = F.softmax(logits, dim=1)
        
        # Get predictions
        confidence, predicted_class = torch.max(probs, dim=1)
        
        result = {
            'predicted_class': int(predicted_class.item()),
            'confidence': float(confidence.item()),
            'class_name': self.ANOMALY_TYPES[predicted_class.item()],
            'class_probabilities': probs.cpu().numpy()[0],
            'normalized_image': normalized_img
        }
        
        return result
    
    def generate_heatmap(
        self,
        image: np.ndarray,
        target_class: Optional[int] = None
    ) -> np.ndarray:
        """
        Generate Grad-CAM heatmap or fallback activation map.
        
        Args:
            image: Input BGR image
            target_class: Target class for CAM (None = predicted class)
            
        Returns:
            Heatmap overlaid on image
        """
        tensor, normalized_img = self.preprocess_image(image)
        tensor = tensor.unsqueeze(0).to(self.device)
        
        if HAS_GRAD_CAM and self.grad_cam is not None:
            # Generate CAM using pytorch-grad-cam
            grayscale_cam = self.grad_cam(
                input_tensor=tensor,
                targets=None if target_class is None else [target_class]
            )
            
            # Overlay on image
            cam_image = show_cam_on_image(
                normalized_img,
                grayscale_cam[0],
                use_rgb=True
            )
        else:
            # Fallback: Simple activation-based heatmap
            cam_image = self._generate_simple_heatmap(tensor, normalized_img)
        
        return cam_image
    
    def _generate_simple_heatmap(self, tensor: torch.Tensor, normalized_img: np.ndarray) -> np.ndarray:
        """
        Generate simple activation-based heatmap without Grad-CAM.
        
        Args:
            tensor: Input tensor
            normalized_img: Normalized image for overlay
            
        Returns:
            Heatmap overlaid on image
        """
        self.eval()
        
        # Get intermediate activations from last conv layer
        with torch.no_grad():
            # Forward through backbone up to last conv
            if hasattr(self.backbone, 'forward_features'):
                features = self.backbone.forward_features(tensor)
            else:
                # Manual forward for EfficientNet
                x = self.backbone.conv_stem(tensor)
                x = self.backbone.bn1(x)
                x = self.backbone.act1(x)
                x = self.backbone.blocks(x)
                features = self.backbone.conv_head(x)
        
        # Average across channels to get activation map
        activation_map = features.mean(dim=1).squeeze().cpu().numpy()
        
        # Normalize to 0-1
        activation_map = (activation_map - activation_map.min()) / (activation_map.max() - activation_map.min() + 1e-8)
        
        # Resize to match input image
        h, w = normalized_img.shape[:2]
        activation_map_resized = cv2.resize(activation_map, (w, h))
        
        # Create heatmap
        heatmap = cv2.applyColorMap(np.uint8(255 * activation_map_resized), cv2.COLORMAP_JET)
        heatmap = cv2.cvtColor(heatmap, cv2.COLOR_BGR2RGB) / 255.0
        
        # Overlay on image
        cam_image = np.uint8(255 * (0.4 * heatmap + 0.6 * normalized_img))
        
        return cam_image
    
    def compute_paint_score(self, predictions: Dict) -> Tuple[float, Dict]:
        """
        Compute paint quality score.
        
        Args:
            predictions: Model predictions
            
        Returns:
            (score, details) where score is 0-100
        """
        class_name = predictions['class_name']
        confidence = predictions['confidence']
        
        # Scoring logic
        if class_name == 'original':
            base_score = 95
        elif class_name == 'scratches':
            base_score = 80
        elif class_name == 'fade':
            base_score = 75
        elif class_name in ['color_mismatch', 'texture_defect', 'orange_peel']:
            base_score = 60
        elif class_name in ['repainted', 'overspray']:
            base_score = 50
        else:
            base_score = 70
        
        # Adjust by confidence
        final_score = base_score * confidence + (100 - base_score) * (1 - confidence)
        final_score = np.clip(final_score, 0, 100)
        
        details = {
            'detected_condition': class_name,
            'detection_confidence': confidence,
            'base_score': base_score,
            'class_probabilities': {
                cls: float(prob)
                for cls, prob in zip(self.ANOMALY_TYPES, predictions['class_probabilities'])
            }
        }
        
        return float(final_score), details
    
    def save_model(self, path: str):
        """Save model weights."""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        torch.save({
            'model_state_dict': self.state_dict(),
            'num_classes': self.num_classes
        }, path)
        logger.info(f"Model saved to {path}")
    
    def load_model(self, path: str):
        """Load model weights."""
        checkpoint = torch.load(path, map_location=self.device)
        self.load_state_dict(checkpoint['model_state_dict'])
        logger.info(f"Model loaded from {path}")


def create_paint_model(
    weights_path: Optional[str] = None,
    num_classes: int = 8
) -> PaintAnomalyDetector:
    """
    Factory function to create paint model.
    
    Args:
        weights_path: Path to weights
        num_classes: Number of classes
        
    Returns:
        Model instance
    """
    model = PaintAnomalyDetector(
        num_classes=num_classes,
        pretrained=(weights_path is None)
    )
    
    if weights_path and os.path.exists(weights_path):
        model.load_model(weights_path)
    
    return model
