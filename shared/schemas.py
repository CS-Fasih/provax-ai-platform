"""
Pydantic schemas for API request/response validation.
Ensures strict compliance with the required JSON output format.
"""

from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator


class ModuleType(str, Enum):
    STRUCTURE = "structure"
    PAINT = "paint"
    GLASS = "glass"
    INTERIOR = "interior"


class InspectionStatus(str, Enum):
    PROCESSING = "processing"
    DONE = "done"
    ERROR = "error"


class VerdictType(str, Enum):
    APPROVED = "approved"
    NEEDS_REPAIR = "needs_repair"
    REPLACE = "replace"
    REVIEW = "review"


class CheckStatus(str, Enum):
    OK = "ok"
    FAULT = "fault"
    MISSING = "missing"


class BoundingBox(BaseModel):
    """Bounding box in [x, y, width, height] format."""
    x: float
    y: float
    w: float
    h: float


class Segmentation(BaseModel):
    """Detection/segmentation result."""
    label: str
    bbox: List[float] = Field(..., min_length=4, max_length=4)
    score: float = Field(..., ge=0.0, le=1.0)
    mask_url: Optional[str] = None


class CheckItem(BaseModel):
    """Checklist item for functionality inspection."""
    item: str
    status: CheckStatus
    notes: Optional[str] = None
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)


class Finding(BaseModel):
    """Individual finding/anomaly detected."""
    code: str  # e.g., "STR001", "PAINT042"
    desc: str
    severity: str  # "low", "medium", "high", "critical"
    confidence: float = Field(..., ge=0.0, le=1.0)
    bbox: Optional[List[float]] = None
    image_url: Optional[str] = None


class InspectionSummary(BaseModel):
    """Summary metrics for inspection."""
    global_VIS: float = Field(..., ge=0.0, le=100.0, description="Vehicle Integrity Score 0-100")
    module_score: float = Field(..., ge=0.0, le=100.0, description="Module-specific score 0-100")
    verdict: VerdictType
    confidence: float = Field(..., ge=0.0, le=1.0)


class InspectionDetails(BaseModel):
    """Module-specific detailed results."""
    heatmap_url: Optional[str] = None
    segmentations: List[Segmentation] = []
    checks: List[CheckItem] = []
    findings: List[Finding] = []
    # Allow additional custom fields per module
    extra: Dict[str, Any] = {}


class InspectionResponse(BaseModel):
    """
    Standard API response for all inspection modules.
    Strict compliance with required schema.
    """
    module: ModuleType
    vehicle_id: Optional[str] = None
    job_id: str
    timestamp: datetime
    status: InspectionStatus
    summary: InspectionSummary
    details: InspectionDetails
    report_pdf_url: Optional[str] = None
    report_qr_code_url: Optional[str] = None
    errors: Optional[str] = None
    model_version: Optional[str] = None
    git_commit: Optional[str] = None

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class InspectionRequest(BaseModel):
    """Request payload for inspection."""
    vehicle_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = {}
    async_processing: bool = False


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    module: str
    model_loaded: bool
    model_version: str
    gpu_available: bool
    timestamp: datetime


class JobResultRequest(BaseModel):
    """Request to retrieve job result."""
    job_id: str


# Training/Evaluation Schemas

class TrainingConfig(BaseModel):
    """Training configuration."""
    module: ModuleType
    epochs: int = Field(default=50, ge=1)
    batch_size: int = Field(default=8, ge=1)
    learning_rate: float = Field(default=1e-4, gt=0.0)
    optimizer: str = "adamw"
    scheduler: str = "cosine"
    num_workers: int = 4
    device: str = "cuda"
    checkpoint_dir: str = "./checkpoints"
    log_interval: int = 10


class EvaluationMetrics(BaseModel):
    """Evaluation metrics for a model."""
    module: ModuleType
    map_50: Optional[float] = Field(None, ge=0.0, le=1.0)
    map_75: Optional[float] = Field(None, ge=0.0, le=1.0)
    miou: Optional[float] = Field(None, ge=0.0, le=1.0)
    accuracy: Optional[float] = Field(None, ge=0.0, le=1.0)
    precision: Optional[float] = Field(None, ge=0.0, le=1.0)
    recall: Optional[float] = Field(None, ge=0.0, le=1.0)
    f1_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    inference_time_ms: Optional[float] = None
    model_size_mb: Optional[float] = None
    meets_threshold: bool = False
    notes: Optional[str] = None
