"""
Glass AI Model - Delamination and Microcrack Detection
Uses YOLOv8 for small defect detection.
"""

import os
import torch
import numpy as np
from typing import Dict, List, Tuple, Optional
import cv2
from ultralytics import YOLO

import logging
logger = logging.getLogger(__name__)


class GlassDefectDetector:
    """
    Armored glass defect detector using YOLOv8.
    Detects delamination, microcracks, chips, and scratches.
    """
    
    DEFECT_TYPES = [
        'microcrack',
        'delamination',
        'chip',
        'scratch',
        'bubble',
        'stress_crack'
    ]
    
    def __init__(
        self,
        model_size: str = 'yolov8m.pt',
        conf_threshold: float = 0.25,
        iou_threshold: float = 0.45
    ):
        """
        Initialize glass defect detector.
        
        Args:
            model_size: YOLOv8 model variant (n, s, m, l, x)
            conf_threshold: Confidence threshold
            iou_threshold: IoU threshold for NMS
        """
        self.conf_threshold = conf_threshold
        self.iou_threshold = iou_threshold
        
        # Load YOLOv8 model
        self.model = YOLO(model_size)
        
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        self.model.to(self.device)
        
        logger.info(f"GlassDefectDetector initialized with {model_size} on {self.device}")
    
    def predict(self, image: np.ndarray) -> Dict:
        """
        Run defect detection.
        
        Args:
            image: Input BGR image
            
        Returns:
            Detection results
        """
        # Run inference
        results = self.model(
            image,
            conf=self.conf_threshold,
            iou=self.iou_threshold,
            verbose=False
        )[0]
        
        # Extract detections
        boxes = []
        scores = []
        labels = []
        
        if results.boxes is not None:
            for box in results.boxes:
                boxes.append(box.xyxy[0].cpu().numpy())
                scores.append(float(box.conf[0]))
                labels.append(int(box.cls[0]))
        
        result = {
            'boxes': np.array(boxes) if boxes else np.array([]),
            'scores': np.array(scores) if scores else np.array([]),
            'labels': np.array(labels) if labels else np.array([]),
            'num_defects': len(boxes)
        }
        
        return result
    
    def compute_integrity_score(self, predictions: Dict) -> Tuple[float, Dict]:
        """
        Compute glass optical integrity score.
        
        Args:
            predictions: Detection results
            
        Returns:
            (score, details)
        """
        num_defects = predictions['num_defects']
        
        if num_defects == 0:
            return 100.0, {
                'num_defects': 0,
                'severity': 'none',
                'defect_distribution': {}
            }
        
        # Count defects by type
        defect_counts = {}
        severity_weights = {
            'microcrack': 0.8,
            'delamination': 1.0,
            'chip': 0.6,
            'scratch': 0.3,
            'bubble': 0.4,
            'stress_crack': 0.9
        }
        
        total_severity = 0.0
        for label, score in zip(predictions['labels'], predictions['scores']):
            defect_type = self.DEFECT_TYPES[label] if label < len(self.DEFECT_TYPES) else 'unknown'
            defect_counts[defect_type] = defect_counts.get(defect_type, 0) + 1
            
            weight = severity_weights.get(defect_type, 0.5)
            total_severity += weight * score
        
        # Compute score
        penalty = min(total_severity * 20 + num_defects * 5, 95)
        integrity_score = max(100 - penalty, 5)
        
        # Determine overall severity
        if integrity_score >= 90:
            severity = 'none'
        elif integrity_score >= 70:
            severity = 'low'
        elif integrity_score >= 50:
            severity = 'medium'
        else:
            severity = 'high'
        
        details = {
            'num_defects': num_defects,
            'severity': severity,
            'defect_distribution': defect_counts,
            'total_severity': float(total_severity),
            'penalty': float(penalty)
        }
        
        return float(integrity_score), details
    
    def generate_findings(self, predictions: Dict) -> List[Dict]:
        """Generate structured findings."""
        findings = []
        
        for i, (bbox, label, score) in enumerate(
            zip(predictions['boxes'], predictions['labels'], predictions['scores'])
        ):
            defect_type = self.DEFECT_TYPES[label] if label < len(self.DEFECT_TYPES) else 'unknown'
            
            if score > 0.7:
                severity = 'high'
            elif score > 0.5:
                severity = 'medium'
            else:
                severity = 'low'
            
            finding = {
                'code': f'GLS{i:03d}',
                'desc': f'{defect_type.replace("_", " ").title()} detected',
                'severity': severity,
                'confidence': float(score),
                'bbox': bbox.tolist() if isinstance(bbox, np.ndarray) else bbox
            }
            findings.append(finding)
        
        return findings
    
    def save_model(self, path: str):
        """Save model."""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.model.save(path)
        logger.info(f"Model saved to {path}")
    
    def load_model(self, path: str):
        """Load model."""
        self.model = YOLO(path)
        self.model.to(self.device)
        logger.info(f"Model loaded from {path}")


def create_glass_model(weights_path: Optional[str] = None) -> GlassDefectDetector:
    """
    Factory function to create glass model.
    
    Args:
        weights_path: Path to custom weights
        
    Returns:
        Model instance
    """
    if weights_path and os.path.exists(weights_path):
        model = GlassDefectDetector(model_size=weights_path)
    else:
        model = GlassDefectDetector()
    
    return model
