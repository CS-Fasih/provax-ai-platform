# PROVAX - Automotive AI Inspection Platform

## Overview
Independent AI microservices for automated vehicle inspection covering:
- **Structural AI**: Chassis/body segmentation + anomaly detection
- **Paint AI**: Repainting detection + texture/color analysis
- **Armored Glass AI**: Delamination + microcrack detection
- **Interior & Functionality AI**: Dashboard, seats, lights, tires inspection

Each module produces JSON outputs, PDF reports with QR codes, and detailed findings.

## Quick Start

### Prerequisites
- Python 3.10+
- Docker & Docker Compose
- CUDA-capable GPU (optional, CPU fallback available)
- 16GB RAM minimum

### Local Development Setup
```bash
# Clone and navigate
cd PROVAX

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Install dependencies
pip install -r requirements.txt

# Start infrastructure (Redis, MinIO)
docker-compose up -d redis minio

# Initialize MinIO buckets
python scripts/init_storage.py
```

### Running Individual Modules

#### Train a module
```bash
./run_train.sh --module paint --epochs 40 --gpus 1
./run_train.sh --module structure --epochs 50 --gpus 1
./run_train.sh --module glass --epochs 30 --gpus 0  # CPU
./run_train.sh --module interior --epochs 40 --gpus 1
```

#### Start API service (development)
```bash
# Single module
cd services/paint_ai
uvicorn main:app --reload --host 0.0.0.0 --port 8001

# All modules via docker-compose
docker-compose up --build
```

#### Test API
```bash
# Paint inspection
curl -X POST \
  -H "Authorization: Bearer devtoken" \
  -F "image=@tests/fixtures/paint_test.jpg" \
  -F "vehicle_id=VIN123456" \
  http://localhost:8001/inspect

# Get result
curl http://localhost:8001/result/<job_id>

# Health check
curl http://localhost:8001/health
```

## Architecture

### Service Endpoints
- **Structural AI**: `localhost:8000`
- **Paint AI**: `localhost:8001`
- **Glass AI**: `localhost:8002`
- **Interior AI**: `localhost:8003`
- **MinIO (storage)**: `localhost:9000`
- **Redis (queue)**: `localhost:6379`

### JSON Response Schema
All modules return:
```json
{
  "module": "paint|structure|glass|interior",
  "vehicle_id": "string|null",
  "job_id": "uuid",
  "timestamp": "2025-11-21T10:30:00Z",
  "status": "processing|done|error",
  "summary": {
    "global_VIS": 85.5,
    "module_score": 78.2,
    "verdict": "approved|needs_repair|replace|review",
    "confidence": 0.92
  },
  "details": {
    "heatmap_url": "https://...",
    "segmentations": [...],
    "checks": [...],
    "findings": [...]
  },
  "report_pdf_url": "https://...",
  "report_qr_code_url": "https://...",
  "errors": null
}
```

## Model Performance Targets

| Module | Metric | Target | Current |
|--------|--------|--------|---------|
| Structure | mIoU | ≥0.70 | TBD |
| Paint | mAP@0.5 | ≥0.65 | TBD |
| Glass | F1 Score | ≥0.80 | TBD |
| Interior | Accuracy | ≥0.90 | TBD |

## Validation Checklist

Before web integration, verify:
- [ ] All 4 modules produce valid JSON matching schema
- [ ] PDF reports generated with embedded images/heatmaps
- [ ] QR codes resolve to accessible PDF URLs
- [ ] Integration tests pass (`pytest tests/`)
- [ ] Docker images build successfully
- [ ] Metrics meet minimum thresholds OR fallback plan documented
- [ ] Logs include model_version and job_id
- [ ] Example artifacts present in `artifacts/examples/`

## Project Structure
```
PROVAX/
├── models/                    # Trained model weights & configs
│   ├── structure/
│   ├── paint/
│   ├── glass/
│   └── interior/
├── services/                  # FastAPI microservices
│   ├── structure_ai/
│   ├── paint_ai/
│   ├── glass_ai/
│   └── interior_ai/
├── shared/                    # Common utilities
│   ├── storage.py            # S3/MinIO client
│   ├── pdf_generator.py      # PDF report creator
│   ├── qr_generator.py       # QR code generator
│   ├── logging_config.py     # Structured logging
│   └── schemas.py            # Pydantic models
├── training/                  # Training pipelines
│   ├── structure/
│   ├── paint/
│   ├── glass/
│   └── interior/
├── data/                      # Datasets & generators
│   ├── raw/
│   ├── processed/
│   ├── synthetic_generators/
│   └── annotations/
├── tests/                     # Unit & integration tests
│   ├── fixtures/
│   ├── unit/
│   └── integration/
├── evaluation/                # Metrics & reports
│   ├── reports/
│   └── metrics/
├── artifacts/                 # Example outputs
│   └── examples/
├── scripts/                   # Helper scripts
│   ├── init_storage.py
│   └── run_evaluation.py
├── .github/
│   └── workflows/
│       └── ci.yml
├── docker-compose.yml
├── requirements.txt
├── run_train.sh
└── run_local.sh
```

## Data Requirements

### Synthetic Data Generation
When real labeled data is limited, use synthetic generators:
```bash
python data/synthetic_generators/structure_gen.py --num-samples 1000
python data/synthetic_generators/paint_gen.py --num-samples 500
```

### Labeling Tools
- **CVAT**: Segmentation masks for structure/paint
- **LabelImg**: Bounding boxes for glass defects
- **Roboflow**: Augmentation pipeline

### Label Formats
- Detection/Segmentation: COCO JSON
- Checklist items: CSV with columns: `image_id,item,status,notes`

## Monitoring & Metrics

### Prometheus Metrics
Each service exposes `/metrics`:
- `inspection_duration_seconds`
- `inference_requests_total`
- `model_confidence_score`

### Logging
Structured JSON logs include:
```json
{
  "timestamp": "ISO8601",
  "level": "INFO",
  "service": "paint_ai",
  "job_id": "uuid",
  "model_version": "v1.0.0-abc123",
  "inference_time_ms": 245,
  "message": "Inspection completed"
}
```

## Model Versioning
- MLflow tracking: `mlflow ui --backend-store-uri ./mlruns`
- DVC for large artifacts: `dvc pull models/paint/weights`
- Git commit hash embedded in all outputs

## Troubleshooting

### GPU Memory Issues
Reduce batch size in training configs or use gradient accumulation.

### Storage Access Errors
Verify MinIO credentials in `.env`:
```
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
```

### Model Not Loading
Check model version compatibility and Python environment.

## Contributing
See individual module READMEs for architecture details and improvement plans.

## License
Proprietary - Internal Use Only
