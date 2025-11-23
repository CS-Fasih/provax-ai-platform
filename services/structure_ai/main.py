"""
Structural AI Microservice - FastAPI
Exposes endpoints for chassis/body inspection.
"""

import os
import sys
import uuid
from datetime import datetime
from typing import Optional, List
from io import BytesIO

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Header, Depends
from fastapi.responses import JSONResponse
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from prometheus_client import REGISTRY
from starlette.responses import Response
import numpy as np
import cv2
import torch
from PIL import Image

from shared.schemas import (
    InspectionResponse, InspectionStatus, ModuleType, VerdictType,
    InspectionSummary, InspectionDetails, Segmentation, Finding, HealthResponse
)
from shared.storage import get_storage_client
from shared.pdf_generator import generate_inspection_pdf
from shared.qr_generator import generate_inspection_qr
from shared.logging_config import setup_logging, create_request_logger

from models.structure.model import create_structure_model

# Import YOLO for new trained model
try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False

# Setup logging
setup_logging(service_name='structure_ai')
import logging
logger = logging.getLogger(__name__)

# Initialize FastAPI
app = FastAPI(
    title="PROVAX Structural AI",
    description="Chassis and body inspection with anomaly detection",
    version="1.0.0"
)

# Prometheus metrics
REQUEST_COUNT = Counter(
    'structure_inspection_requests_total',
    'Total inspection requests'
)
INFERENCE_TIME = Histogram(
    'structure_inference_duration_seconds',
    'Inference duration'
)
CONFIDENCE_SCORE = Histogram(
    'structure_confidence_score',
    'Model confidence scores'
)

# Global state
MODEL = None
STORAGE_CLIENT = None
API_TOKEN = os.getenv('API_TOKEN', 'devtoken')
MODEL_VERSION = os.getenv('MODEL_VERSION', 'v1.0.0')
GIT_COMMIT = os.getenv('GIT_COMMIT_HASH', 'dev')


def verify_token(authorization: str = Header(None)):
    """Verify API token."""
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing authorization header")
    
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != 'bearer':
        raise HTTPException(status_code=401, detail="Invalid authorization header")
    
    if parts[1] != API_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid token")


@app.on_event("startup")
async def startup_event():
    """Load model and initialize services on startup."""
    global MODEL, STORAGE_CLIENT
    
    logger.info("Starting Structural AI service...")
    
    # Initialize storage
    STORAGE_CLIENT = get_storage_client()
    logger.info("Storage client initialized")
    
    # Try loading YOLOv8 model first (new trained model)
    yolo_model_path = './artifacts/model_weights.pt'
    legacy_model_path = os.getenv('MODEL_PATH', '/app/models/structure/weights/model.pth')
    
    try:
        if YOLO_AVAILABLE and os.path.exists(yolo_model_path):
            logger.info(f"Loading YOLOv8 model from {yolo_model_path}")
            MODEL = YOLO(yolo_model_path)
            logger.info(f"✓ YOLOv8 model loaded successfully")
            logger.info(f"  Model type: {type(MODEL)}")
            logger.info(f"  Classes: {MODEL.names}")
        elif os.path.exists(legacy_model_path):
            logger.info(f"Loading legacy model from {legacy_model_path}")
            MODEL = create_structure_model(weights_path=legacy_model_path)
            logger.info(f"Legacy model loaded from {legacy_model_path}")
        else:
            # Use pretrained YOLO or legacy backbone for demo
            if YOLO_AVAILABLE:
                logger.warning("No trained model found, using pretrained YOLOv8m")
                MODEL = YOLO('yolov8m.pt')
            else:
                logger.warning("YOLO not available, using legacy pretrained backbone")
                MODEL = create_structure_model()
    except Exception as e:
        logger.error(f"Failed to load model: {e}")
        logger.info("Falling back to legacy model")
        MODEL = create_structure_model()  # Fallback
    
    logger.info("Structural AI service ready")


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="healthy" if MODEL is not None else "unhealthy",
        module="structure",
        model_loaded=MODEL is not None,
        model_version=MODEL_VERSION,
        gpu_available=torch.cuda.is_available(),
        timestamp=datetime.utcnow()
    )


@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint."""
    return Response(generate_latest(REGISTRY), media_type=CONTENT_TYPE_LATEST)


@app.post("/inspect", response_model=InspectionResponse)
async def inspect_structure(
    image: UploadFile = File(...),
    vehicle_id: Optional[str] = Form(None),
    async_processing: bool = Form(False),
    authorization: str = Header(None)
):
    """
    Inspect vehicle structure from image.
    
    Args:
        image: Uploaded image file
        vehicle_id: Optional vehicle identifier
        async_processing: Process asynchronously (not implemented yet)
        
    Returns:
        Inspection result JSON
    """
    # Verify authentication
    verify_token(authorization)
    
    REQUEST_COUNT.inc()
    
    job_id = str(uuid.uuid4())
    req_logger = create_request_logger(job_id, vehicle_id)
    
    req_logger.info("Starting structural inspection")
    
    try:
        # Read image
        image_bytes = await image.read()
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if img is None:
            raise HTTPException(status_code=400, detail="Invalid image format")
        
        req_logger.info(f"Image loaded: {img.shape}")
        
        # Check if using YOLO model
        is_yolo_model = hasattr(MODEL, 'predict') and 'YOLO' in str(type(MODEL))
        
        # Run inference
        with INFERENCE_TIME.time():
            if is_yolo_model:
                # YOLO model inference
                results = MODEL(img)
                predictions = {
                    'boxes': [],
                    'labels': [],
                    'scores': [],
                    'masks': []
                }
                
                for r in results:
                    for box in r.boxes:
                        predictions['boxes'].append(box.xyxy[0].cpu().numpy())
                        predictions['labels'].append(int(box.cls[0]))
                        predictions['scores'].append(float(box.conf[0]))
                
                # Convert to numpy arrays
                predictions['boxes'] = np.array(predictions['boxes']) if predictions['boxes'] else np.array([])
                predictions['labels'] = np.array(predictions['labels']) if predictions['labels'] else np.array([])
                predictions['scores'] = np.array(predictions['scores']) if predictions['scores'] else np.array([])
                
                req_logger.info(f"YOLO inference complete: {len(predictions['labels'])} detections")
            else:
                # Legacy model inference
                predictions = MODEL.predict(img, return_masks=True)
                req_logger.info(f"Legacy inference complete: {len(predictions['labels'])} detections")
        
        # Compute scores
        if is_yolo_model:
            # For YOLO, compute simple integrity score based on detections
            num_detections = len(predictions['labels'])
            avg_score = float(np.mean(predictions['scores'])) if num_detections > 0 else 0.0
            
            # Simple scoring: fewer detections = better integrity
            # (vehicles detected = normal, anomalies would be additional objects)
            if num_detections == 0:
                integrity_score = 95.0  # No issues detected
            elif num_detections <= 2:
                integrity_score = 85.0  # Minor items
            elif num_detections <= 5:
                integrity_score = 70.0  # Several items
            else:
                integrity_score = 50.0  # Many items
            
            score_details = {
                'num_detections': num_detections,
                'avg_confidence': avg_score,
                'method': 'yolo_simple'
            }
            
            # Generate simple findings for YOLO
            findings = []
            class_names = MODEL.names if hasattr(MODEL, 'names') else {i: f"class_{i}" for i in range(100)}
            for i, (bbox, label, score) in enumerate(
                zip(predictions['boxes'], predictions['labels'], predictions['scores'])
            ):
                if score > 0.25:  # Confidence threshold
                    class_name = class_names.get(label, f"object_{label}")
                    findings.append({
                        'code': f"STR{label:03d}",  # e.g., STR002 for car
                        'desc': f"Detected {class_name}",
                        'severity': 'low' if score < 0.5 else ('medium' if score < 0.8 else 'high'),
                        'confidence': float(score),
                        'bbox': [float(x) for x in bbox]
                    })
        else:
            # Legacy model scoring
            integrity_score, score_details = MODEL.compute_integrity_score(predictions)
            findings = MODEL.generate_findings(predictions)
        
        # Determine verdict
        if integrity_score >= 90:
            verdict = VerdictType.APPROVED
        elif integrity_score >= 70:
            verdict = VerdictType.NEEDS_REPAIR
        elif integrity_score >= 50:
            verdict = VerdictType.REPLACE
        else:
            verdict = VerdictType.REVIEW
        
        # Calculate confidence (average of top detections)
        avg_confidence = float(np.mean(predictions['scores'])) if len(predictions['scores']) > 0 else 0.85
        
        CONFIDENCE_SCORE.observe(avg_confidence)
        
        # Create segmentation results
        segmentations = []
        class_names = MODEL.names if (is_yolo_model and hasattr(MODEL, 'names')) else (MODEL.CLASSES if hasattr(MODEL, 'CLASSES') else {})
        
        for i, (bbox, label, score) in enumerate(
            zip(predictions['boxes'], predictions['labels'], predictions['scores'])
        ):
            label_name = class_names.get(label, f"class_{label}") if isinstance(class_names, dict) else (class_names[label] if label < len(class_names) else f"class_{label}")
            
            seg = Segmentation(
                label=label_name,
                bbox=[float(x) for x in bbox],
                score=float(score)
            )
            segmentations.append(seg)
        
        # Prepare response
        response = InspectionResponse(
            module=ModuleType.STRUCTURE,
            vehicle_id=vehicle_id,
            job_id=job_id,
            timestamp=datetime.utcnow(),
            status=InspectionStatus.DONE,
            summary=InspectionSummary(
                global_VIS=integrity_score,
                module_score=integrity_score,
                verdict=verdict,
                confidence=avg_confidence
            ),
            details=InspectionDetails(
                segmentations=segmentations,
                findings=[Finding(**f) for f in findings],
                extra=score_details
            ),
            model_version=MODEL_VERSION,
            git_commit=GIT_COMMIT
        )
        
        # Generate PDF report (async in production)
        try:
            # Save input image temporarily
            temp_img_path = f"/tmp/{job_id}_input.jpg"
            cv2.imwrite(temp_img_path, img)
            
            # Generate PDF
            pdf_path = f"./artifacts/reports/{job_id}.pdf"
            os.makedirs(os.path.dirname(pdf_path), exist_ok=True)
            
            generate_inspection_pdf(
                response,
                pdf_path,
                image_paths=[temp_img_path]
            )
            
            # Upload to storage
            pdf_url = STORAGE_CLIENT.upload_file(
                pdf_path,
                f"reports/{job_id}.pdf",
                bucket=STORAGE_CLIENT.bucket_reports,
                content_type="application/pdf"
            )
            
            response.report_pdf_url = pdf_url
            req_logger.info(f"PDF report generated: {pdf_url}")
            
            # Generate QR code
            qr_path = generate_inspection_qr(pdf_url, job_id)
            qr_url = STORAGE_CLIENT.upload_file(
                qr_path,
                f"qr_codes/{job_id}_qr.png",
                content_type="image/png"
            )
            response.report_qr_code_url = qr_url
            
            # Cleanup temp file
            if os.path.exists(temp_img_path):
                os.remove(temp_img_path)
                
        except Exception as e:
            req_logger.error(f"Failed to generate report: {e}")
            # Don't fail the whole request
        
        req_logger.info("Structural inspection completed successfully")
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        req_logger.error(f"Inspection failed: {e}", exc_info=True)
        
        return InspectionResponse(
            module=ModuleType.STRUCTURE,
            vehicle_id=vehicle_id,
            job_id=job_id,
            timestamp=datetime.utcnow(),
            status=InspectionStatus.ERROR,
            summary=InspectionSummary(
                global_VIS=0.0,
                module_score=0.0,
                verdict=VerdictType.REVIEW,
                confidence=0.0
            ),
            details=InspectionDetails(),
            errors=str(e),
            model_version=MODEL_VERSION,
            git_commit=GIT_COMMIT
        )


@app.get("/result/{job_id}")
async def get_result(job_id: str):
    """
    Retrieve inspection result by job ID.
    
    Note: In this synchronous version, results are returned immediately.
    In production, implement async processing with Redis queue.
    """
    # For now, return not found (implement Redis caching for real async)
    raise HTTPException(
        status_code=404,
        detail="Async processing not implemented. Use synchronous mode."
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
