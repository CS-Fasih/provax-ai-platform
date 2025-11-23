"""
Interior AI FastAPI Service
"""

import os
import sys
import uuid
from datetime import datetime
from typing import Optional
import numpy as np
import cv2

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Header
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST, REGISTRY
from starlette.responses import Response

from shared.schemas import *
from shared.storage import get_storage_client
from shared.pdf_generator import generate_inspection_pdf
from shared.qr_generator import generate_inspection_qr
from shared.logging_config import setup_logging, create_request_logger

from models.interior.model import create_interior_model

setup_logging(service_name='interior_ai')
import logging
logger = logging.getLogger(__name__)

app = FastAPI(title="PROVAX Interior AI", version="1.0.0")

REQUEST_COUNT = Counter('interior_inspection_requests_total', 'Total requests')
INFERENCE_TIME = Histogram('interior_inference_duration_seconds', 'Inference duration')

MODEL = None
STORAGE_CLIENT = None
API_TOKEN = os.getenv('API_TOKEN', 'devtoken')
MODEL_VERSION = os.getenv('MODEL_VERSION', 'v1.0.0')
GIT_COMMIT = os.getenv('GIT_COMMIT_HASH', 'dev')


def verify_token(authorization: str = Header(None)):
    if not authorization or not authorization.startswith('Bearer '):
        raise HTTPException(status_code=401, detail="Invalid authorization")
    if authorization.split()[1] != API_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid token")


@app.on_event("startup")
async def startup_event():
    global MODEL, STORAGE_CLIENT
    logger.info("Starting Interior AI service...")
    STORAGE_CLIENT = get_storage_client()
    
    model_path = os.getenv('MODEL_PATH', '/app/models/interior/weights/model.pt')
    MODEL = create_interior_model(weights_path=model_path if os.path.exists(model_path) else None)
    logger.info("Interior AI service ready")


@app.get("/health", response_model=HealthResponse)
async def health_check():
    import torch
    return HealthResponse(
        status="healthy" if MODEL else "unhealthy",
        module="interior",
        model_loaded=MODEL is not None,
        model_version=MODEL_VERSION,
        gpu_available=torch.cuda.is_available(),
        timestamp=datetime.utcnow()
    )


@app.get("/metrics")
async def metrics():
    return Response(generate_latest(REGISTRY), media_type=CONTENT_TYPE_LATEST)


@app.post("/inspect", response_model=InspectionResponse)
async def inspect_interior(
    image: UploadFile = File(...),
    vehicle_id: Optional[str] = Form(None),
    authorization: str = Header(None)
):
    verify_token(authorization)
    REQUEST_COUNT.inc()
    
    job_id = str(uuid.uuid4())
    req_logger = create_request_logger(job_id, vehicle_id)
    
    try:
        # Read image
        image_bytes = await image.read()
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if img is None:
            raise HTTPException(status_code=400, detail="Invalid image")
        
        # Inference
        with INFERENCE_TIME.time():
            predictions = MODEL.predict(img)
        
        # Build checklist
        checklist = MODEL.build_checklist(predictions)
        
        # Compute score
        functionality_score, details = MODEL.compute_functionality_score(checklist)
        
        # Determine verdict
        if functionality_score >= 90:
            verdict = VerdictType.APPROVED
        elif functionality_score >= 70:
            verdict = VerdictType.NEEDS_REPAIR
        elif functionality_score >= 50:
            verdict = VerdictType.REVIEW
        else:
            verdict = VerdictType.REPLACE
        
        avg_confidence = float(np.mean([c['confidence'] for c in checklist])) if checklist else 0.85
        
        # Convert checklist to CheckItem objects
        check_items = [
            CheckItem(
                item=c['item'],
                status=CheckStatus(c['status']),
                notes=c.get('notes'),
                confidence=c.get('confidence')
            )
            for c in checklist
        ]
        
        response = InspectionResponse(
            module=ModuleType.INTERIOR,
            vehicle_id=vehicle_id,
            job_id=job_id,
            timestamp=datetime.utcnow(),
            status=InspectionStatus.DONE,
            summary=InspectionSummary(
                global_VIS=functionality_score,
                module_score=functionality_score,
                verdict=verdict,
                confidence=avg_confidence
            ),
            details=InspectionDetails(
                checks=check_items,
                extra=details
            ),
            model_version=MODEL_VERSION,
            git_commit=GIT_COMMIT
        )
        
        # Generate PDF
        try:
            temp_img_path = f"/tmp/{job_id}_input.jpg"
            cv2.imwrite(temp_img_path, img)
            
            pdf_path = f"./artifacts/reports/{job_id}.pdf"
            os.makedirs(os.path.dirname(pdf_path), exist_ok=True)
            
            generate_inspection_pdf(response, pdf_path, [temp_img_path])
            
            pdf_url = STORAGE_CLIENT.upload_file(
                pdf_path,
                f"reports/{job_id}.pdf",
                bucket=STORAGE_CLIENT.bucket_reports,
                content_type="application/pdf"
            )
            response.report_pdf_url = pdf_url
            
            qr_path = generate_inspection_qr(pdf_url, job_id)
            qr_url = STORAGE_CLIENT.upload_file(qr_path, f"qr_codes/{job_id}_qr.png", content_type="image/png")
            response.report_qr_code_url = qr_url
            
            if os.path.exists(temp_img_path):
                os.remove(temp_img_path)
        except Exception as e:
            req_logger.error(f"Report generation failed: {e}")
        
        return response
        
    except Exception as e:
        req_logger.error(f"Inspection failed: {e}", exc_info=True)
        return InspectionResponse(
            module=ModuleType.INTERIOR,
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


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
