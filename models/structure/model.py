"""
Structural AI Model - Chassis and Body Segmentation + Anomaly Detection
Uses Mask R-CNN for instance segmentation and anomaly scoring.
"""

import os
import torch
import torch.nn as nn
import torchvision
from torchvision.models.detection import maskrcnn_resnet50_fpn
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor
from torchvision.models.detection.mask_rcnn import MaskRCNNPredictor
import numpy as np
from typing import Dict, List, Tuple, Optional
import cv2
from PIL import Image

import logging
logger = logging.getLogger(__name__)


class StructuralAnomalyDetector(nn.Module):
    """
    Structural integrity detector using Mask R-CNN.
    Detects chassis components and identifies anomalies.
    """
    
    # Class labels for structural components
    CLASSES = [
        'background',
        'chassis_rail',
        'body_panel',
        'weld_seam',
        'frame_member',
        'suspension_mount',
        'rust_spot',
        'dent',
        'crack',
        'corrosion'
    ]
    
    # Anomaly classes (subset of CLASSES)
    ANOMALY_CLASSES = {'rust_spot', 'dent', 'crack', 'corrosion'}
    
    def __init__(
        self,
        num_classes: int = 10,
        pretrained: bool = True,
        min_score_threshold: float = 0.5
    ):
        """
        Initialize structural detector.
        
        Args:
            num_classes: Number of classes (including background)
            pretrained: Use pretrained backbone
            min_score_threshold: Minimum confidence threshold
        """
        super().__init__()
        
        self.num_classes = num_classes
        self.min_score_threshold = min_score_threshold
        
        # Load Mask R-CNN with ResNet-50 backbone
        self.model = maskrcnn_resnet50_fpn(pretrained=pretrained)
        
        # Replace box predictor
        in_features = self.model.roi_heads.box_predictor.cls_score.in_features
        self.model.roi_heads.box_predictor = FastRCNNPredictor(in_features, num_classes)
        
        # Replace mask predictor
        in_features_mask = self.model.roi_heads.mask_predictor.conv5_mask.in_channels
        hidden_layer = 256
        self.model.roi_heads.mask_predictor = MaskRCNNPredictor(
            in_features_mask,
            hidden_layer,
            num_classes
        )
        
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.model.to(self.device)
        
        logger.info(f"StructuralAnomalyDetector initialized on {self.device}")
    
    def forward(self, images: List[torch.Tensor], targets: Optional[List[Dict]] = None):
        """Forward pass (training mode)."""
        return self.model(images, targets)
    
    def preprocess_image(self, image: np.ndarray) -> torch.Tensor:
        """
        Preprocess image for inference.
        
        Args:
            image: Input image (H, W, 3) BGR
            
        Returns:
            Preprocessed tensor
        """
        # Convert BGR to RGB
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # Resize maintaining aspect ratio
        h, w = image_rgb.shape[:2]
        max_size = 1024
        
        if max(h, w) > max_size:
            scale = max_size / max(h, w)
            new_h, new_w = int(h * scale), int(w * scale)
            image_rgb = cv2.resize(image_rgb, (new_w, new_h))
        
        # Convert to tensor and normalize
        image_tensor = torch.from_numpy(image_rgb).permute(2, 0, 1).float() / 255.0
        
        return image_tensor
    
    @torch.no_grad()
    def predict(
        self,
        image: np.ndarray,
        return_masks: bool = True
    ) -> Dict:
        """
        Run inference on single image.
        
        Args:
            image: Input image (H, W, 3) BGR
            return_masks: Whether to return segmentation masks
            
        Returns:
            Dictionary with detections
        """
        self.model.eval()
        
        # Preprocess
        image_tensor = self.preprocess_image(image)
        
        # Inference
        predictions = self.model([image_tensor.to(self.device)])[0]
        
        # Filter by score threshold
        keep_indices = predictions['scores'] > self.min_score_threshold
        
        result = {
            'boxes': predictions['boxes'][keep_indices].cpu().numpy(),
            'labels': predictions['labels'][keep_indices].cpu().numpy(),
            'scores': predictions['scores'][keep_indices].cpu().numpy(),
        }
        
        if return_masks and 'masks' in predictions:
            masks = predictions['masks'][keep_indices].cpu().numpy()
            # Threshold masks
            result['masks'] = (masks > 0.5).squeeze(1)
        
        return result
    
    def compute_integrity_score(self, predictions: Dict) -> Tuple[float, Dict]:
        """
        Compute structural integrity score from predictions.
        
        Args:
            predictions: Model predictions
            
        Returns:
            (score, details) tuple where score is 0-100
        """
        if len(predictions['labels']) == 0:
            # No detections - could be good or bad, default to review
            return 85.0, {
                'num_detections': 0,
                'anomaly_count': 0,
                'severity_distribution': {}
            }
        
        # Count anomalies
        labels = predictions['labels']
        scores = predictions['scores']
        
        anomaly_count = 0
        severity_weights = {'rust_spot': 0.3, 'dent': 0.5, 'crack': 0.8, 'corrosion': 0.7}
        total_severity = 0.0
        severity_distribution = {cls: 0 for cls in self.ANOMALY_CLASSES}
        
        for label, score in zip(labels, scores):
            class_name = self.CLASSES[label]
            if class_name in self.ANOMALY_CLASSES:
                anomaly_count += 1
                severity = severity_weights.get(class_name, 0.5) * score
                total_severity += severity
                severity_distribution[class_name] += 1
        
        # Compute score (100 - penalty for anomalies)
        # Each anomaly reduces score based on severity
        penalty = min(total_severity * 15, 80)  # Cap penalty at 80 points
        integrity_score = max(100 - penalty, 0)
        
        details = {
            'num_detections': len(labels),
            'anomaly_count': anomaly_count,
            'severity_distribution': severity_distribution,
            'total_severity': float(total_severity),
            'penalty': float(penalty)
        }
        
        return integrity_score, details
    
    def generate_findings(self, predictions: Dict) -> List[Dict]:
        """
        Generate structured findings from predictions.
        
        Args:
            predictions: Model predictions
            
        Returns:
            List of finding dictionaries
        """
        findings = []
        
        for i, (label, score, bbox) in enumerate(
            zip(predictions['labels'], predictions['scores'], predictions['boxes'])
        ):
            class_name = self.CLASSES[label]
            
            if class_name in self.ANOMALY_CLASSES:
                # Determine severity
                if score > 0.8:
                    severity = 'high'
                elif score > 0.6:
                    severity = 'medium'
                else:
                    severity = 'low'
                
                finding = {
                    'code': f'STR{i:03d}',
                    'desc': f'{class_name.replace("_", " ").title()} detected',
                    'severity': severity,
                    'confidence': float(score),
                    'bbox': bbox.tolist()
                }
                findings.append(finding)
        
        return findings
    
    def save_model(self, path: str):
        """Save model weights."""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        torch.save({
            'model_state_dict': self.model.state_dict(),
            'num_classes': self.num_classes,
            'min_score_threshold': self.min_score_threshold
        }, path)
        logger.info(f"Model saved to {path}")
    
    def load_model(self, path: str):
        """Load model weights."""
        checkpoint = torch.load(path, map_location=self.device)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.min_score_threshold = checkpoint.get('min_score_threshold', 0.5)
        logger.info(f"Model loaded from {path}")


def create_structure_model(
    weights_path: Optional[str] = None,
    num_classes: int = 10,
    device: str = 'cuda'
) -> StructuralAnomalyDetector:
    """
    Factory function to create and optionally load structure model.
    
    Args:
        weights_path: Path to model weights
        num_classes: Number of classes
        device: Device to use
        
    Returns:
        Model instance
    """
    model = StructuralAnomalyDetector(
        num_classes=num_classes,
        pretrained=(weights_path is None)
    )
    
    if weights_path and os.path.exists(weights_path):
        model.load_model(weights_path)
    
    return model
