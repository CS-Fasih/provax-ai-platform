"""
Interior & Functionality AI Model
Multi-class object detection for dashboard, seats, lights, tires, upholstery.
"""

import os
import torch
import numpy as np
from typing import Dict, List, Tuple, Optional
import cv2
from ultralytics import YOLO

import logging
logger = logging.getLogger(__name__)


class InteriorFunctionalityDetector:
    """
    Interior and functionality checker using YOLOv8.
    Detects and validates interior components and their condition.
    """
    
    COMPONENTS = [
        'dashboard',
        'steering_wheel',
        'seats_front',
        'seats_rear',
        'headlight',
        'taillight',
        'tire_fl',  # front-left
        'tire_fr',
        'tire_rl',
        'tire_rr',
        'door_panel',
        'center_console',
        'mirror_interior',
        'seatbelt',
        'airbag'
    ]
    
    CRITICAL_COMPONENTS = {
        'steering_wheel', 'headlight', 'taillight',
        'tire_fl', 'tire_fr', 'tire_rl', 'tire_rr', 'seatbelt'
    }
    
    def __init__(
        self,
        model_size: str = 'yolov8l.pt',
        conf_threshold: float = 0.3
    ):
        """
        Initialize interior detector.
        
        Args:
            model_size: YOLOv8 variant
            conf_threshold: Confidence threshold
        """
        self.conf_threshold = conf_threshold
        
        self.model = YOLO(model_size)
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        self.model.to(self.device)
        
        logger.info(f"InteriorFunctionalityDetector initialized on {self.device}")
    
    def predict(self, image: np.ndarray) -> Dict:
        """
        Run detection.
        
        Args:
            image: Input BGR image
            
        Returns:
            Detection results
        """
        results = self.model(
            image,
            conf=self.conf_threshold,
            verbose=False
        )[0]
        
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
            'num_detections': len(boxes)
        }
        
        return result
    
    def build_checklist(self, predictions: Dict) -> List[Dict]:
        """
        Build functionality checklist from detections.
        
        Args:
            predictions: Detection results
            
        Returns:
            List of check items
        """
        checklist = []
        detected_components = set()
        
        # Mark detected components
        for label, score in zip(predictions['labels'], predictions['scores']):
            if label < len(self.COMPONENTS):
                component = self.COMPONENTS[label]
                detected_components.add(component)
                
                # Determine status based on confidence
                if score > 0.7:
                    status = 'ok'
                elif score > 0.5:
                    status = 'ok'
                    notes = 'Low confidence detection'
                else:
                    status = 'review'
                    notes = 'Very low confidence'
                
                checklist.append({
                    'item': component,
                    'status': status,
                    'notes': notes if score <= 0.7 else None,
                    'confidence': float(score)
                })
        
        # Check for missing critical components
        for component in self.CRITICAL_COMPONENTS:
            if component not in detected_components:
                checklist.append({
                    'item': component,
                    'status': 'missing',
                    'notes': 'Component not detected in image',
                    'confidence': 0.0
                })
        
        return checklist
    
    def compute_functionality_score(
        self,
        checklist: List[Dict]
    ) -> Tuple[float, Dict]:
        """
        Compute overall functionality score.
        
        Args:
            checklist: Checklist items
            
        Returns:
            (score, details)
        """
        if not checklist:
            return 50.0, {
                'total_items': 0,
                'ok_count': 0,
                'fault_count': 0,
                'missing_count': 0
            }
        
        ok_count = sum(1 for item in checklist if item['status'] == 'ok')
        fault_count = sum(1 for item in checklist if item['status'] == 'fault')
        missing_count = sum(1 for item in checklist if item['status'] == 'missing')
        
        # Score calculation
        total = len(checklist)
        ok_score = (ok_count / total) * 100
        fault_penalty = (fault_count / total) * 30
        missing_penalty = (missing_count / total) * 50
        
        score = max(ok_score - fault_penalty - missing_penalty, 0)
        
        details = {
            'total_items': total,
            'ok_count': ok_count,
            'fault_count': fault_count,
            'missing_count': missing_count,
            'ok_percentage': (ok_count / total) * 100
        }
        
        return float(score), details
    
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


def create_interior_model(weights_path: Optional[str] = None) -> InteriorFunctionalityDetector:
    """Factory function."""
    if weights_path and os.path.exists(weights_path):
        model = InteriorFunctionalityDetector(model_size=weights_path)
    else:
        model = InteriorFunctionalityDetector()
    
    return model
