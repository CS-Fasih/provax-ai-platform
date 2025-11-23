# PROVAX AI Microservices - Project Summary

## 🎯 Project Overview

This repository contains **4 independent AI microservices** for automated automotive inspection:

1. **Structural AI** - Chassis/body segmentation + anomaly detection
2. **Paint AI** - Repainting detection + texture/color analysis  
3. **Armored Glass AI** - Delamination + microcrack detection
4. **Interior & Functionality AI** - Component detection + checklist validation

Each service is:
- ✅ **Self-contained** FastAPI microservice with health checks
- ✅ **Dockerized** with GPU support
- ✅ **Produces JSON** outputs matching strict schema
- ✅ **Generates PDF reports** with QR codes for human review
- ✅ **Monitored** via Prometheus metrics
- ✅ **Logged** with structured JSON logs
- ✅ **Tested** with pytest integration tests

## 📦 What's Included

### Core Infrastructure (`shared/`)
- **schemas.py** - Pydantic models for strict JSON validation
- **storage.py** - S3/MinIO client for artifact storage
- **pdf_generator.py** - Professional PDF report generation
- **qr_generator.py** - QR code creation for report URLs
- **logging_config.py** - Structured JSON logging

### AI Models (`models/`)
Each module has:
- **model.py** - Model architecture and inference logic
- Pretrained backbone initialization
- Score computation algorithms
- Finding/anomaly generation

#### Structure Module
- **Architecture**: Mask R-CNN with ResNet-50 FPN
- **Output**: Segmentation masks, integrity score (0-100), findings
- **Metrics Target**: mIoU ≥ 0.70

#### Paint Module  
- **Architecture**: EfficientNet-B3 with Grad-CAM
- **Output**: Classification, heatmap, aesthetic score (0-100)
- **Metrics Target**: mAP@0.5 ≥ 0.65

#### Glass Module
- **Architecture**: YOLOv8-M for small defect detection
- **Output**: Defect bounding boxes, optical integrity score
- **Metrics Target**: F1 ≥ 0.80

#### Interior Module
- **Architecture**: YOLOv8-L multi-class detection
- **Output**: Component checklist, pass/fail items, functionality score
- **Metrics Target**: Accuracy ≥ 0.90

### FastAPI Services (`services/`)
All services expose:
- `POST /inspect` - Upload image, get inspection JSON + PDF + QR
- `GET /health` - Service health check
- `GET /metrics` - Prometheus metrics
- `GET /result/{job_id}` - Async result retrieval (placeholder)

**Authentication**: Bearer token (configurable via `API_TOKEN` env var)

### Training Pipelines (`training/`)
- Placeholder training scripts for each module
- Support for COCO format annotations
- MLflow experiment tracking integration
- Configurable hyperparameters

### Synthetic Data Generators (`data/synthetic_generators/`)
- **structure_gen.py** - Generates chassis images with defects
- **generate_all.py** - Batch generator for all modules
- COCO format annotation export

### Tests (`tests/`)
- **integration/** - API contract tests for all services
- **unit/** - Model and utility tests
- Pytest with coverage reporting

### DevOps
- **docker-compose.yml** - Full stack orchestration
- **Dockerfiles** - Per-service containerization
- **.github/workflows/ci.yml** - CI/CD pipeline
- **run_train.sh** - Training launcher
- **run_local.sh** - Local setup script

## 🚀 Quick Start

### 1. Setup
```bash
# Clone and setup
git clone <repo-url>
cd PROVAX

# Initialize environment
./run_local.sh
```

This will:
- Create Python virtual environment
- Install dependencies
- Start Redis, MinIO, MLflow with Docker
- Create storage buckets
- Create necessary directories

### 2. Generate Synthetic Data
```bash
python data/synthetic_generators/generate_all.py --num-samples 500
```

### 3. Train Models (Optional)
```bash
# Train structure module
./run_train.sh --module structure --epochs 30 --gpus 1

# Train other modules
./run_train.sh --module paint --epochs 40 --gpus 1
./run_train.sh --module glass --epochs 25 --gpus 0  # CPU
./run_train.sh --module interior --epochs 35 --gpus 1
```

### 4. Start Services
```bash
# Start all services with Docker Compose
docker-compose up --build

# Or start individual service for development
cd services/structure_ai
uvicorn main:app --reload --port 8000
```

### 5. Test APIs
```bash
# Health check
curl http://localhost:8000/health

# Inspect (Structure AI)
curl -X POST \
  -H "Authorization: Bearer devtoken" \
  -F "image=@./test_image.jpg" \
  -F "vehicle_id=VIN12345" \
  http://localhost:8000/inspect | jq .
```

### 6. Generate Example Artifacts
```bash
python scripts/generate_examples.py --all-modules
```

This creates example JSON, PDF, and QR codes in `artifacts/examples/`

## 📊 JSON Response Schema

All services return this exact structure:

```json
{
  "module": "structure|paint|glass|interior",
  "vehicle_id": "VIN12345",
  "job_id": "uuid-here",
  "timestamp": "2025-11-21T10:30:00Z",
  "status": "done",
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
  "model_version": "v1.0.0",
  "git_commit": "abc123",
  "errors": null
}
```

## 🧪 Validation

Follow `VALIDATION_CHECKLIST.md` to verify:
1. All services start successfully
2. API responses match schema
3. PDFs are generated correctly
4. QR codes link to accessible reports
5. Metrics are exposed
6. Logs are structured properly

Run automated tests:
```bash
pytest tests/integration/ -v --cov=services
```

## 📈 Model Performance

Current status (baseline with pretrained backbones):

| Module | Metric | Target | Status |
|--------|--------|--------|--------|
| Structure | mIoU | ≥0.70 | ⚠️ Needs training |
| Paint | mAP@0.5 | ≥0.65 | ⚠️ Needs training |
| Glass | F1 | ≥0.80 | ⚠️ Needs training |
| Interior | Accuracy | ≥0.90 | ⚠️ Needs training |

**Note**: Models use pretrained backbones. Train on real data to meet thresholds.

### Improvement Plan
1. **Data Collection**: Annotate 1000+ real images per module
2. **Training**: Run full training pipeline with augmentation
3. **Evaluation**: Assess on holdout test set
4. **Iteration**: Tune hyperparameters, try alternative architectures

## 🎨 Architecture Decisions

### Why Mask R-CNN for Structure?
- Excellent for instance segmentation
- Pretrained on COCO dataset
- Robust to varying lighting/angles

### Why EfficientNet for Paint?
- State-of-the-art image classification
- Efficient inference
- Grad-CAM provides explainability

### Why YOLOv8 for Glass & Interior?
- Fast real-time detection
- Excellent for small objects (microcracks)
- Easy to train and deploy

## 🔒 Security

- **API Authentication**: Bearer token required
- **No PII in JSON**: Vehicle ID is optional
- **Pre-signed URLs**: Reports accessible for 7 days
- **Input Validation**: File type and size checks

## 📝 Logging Example

```json
{
  "timestamp": "2025-11-21T10:30:00Z",
  "level": "INFO",
  "service": "structure_ai",
  "job_id": "abc-123",
  "vehicle_id": "VIN12345",
  "model_version": "v1.0.0",
  "inference_time_ms": 245,
  "message": "Inspection completed"
}
```

## 🐳 Docker Images

Built images:
- `provax/structure-ai:latest`
- `provax/paint-ai:latest`
- `provax/glass-ai:latest`
- `provax/interior-ai:latest`

All images include:
- CUDA support (optional)
- Health checks
- Prometheus metrics
- Auto-reload in dev mode

## 🔍 Monitoring

Prometheus metrics exposed on `/metrics`:
- `{module}_inspection_requests_total`
- `{module}_inference_duration_seconds`
- `{module}_confidence_score`

Integrate with Grafana for dashboards.

## 📚 Documentation Structure

```
PROVAX/
├── README.md                    # Main overview
├── VALIDATION_CHECKLIST.md      # Reviewer guide
├── PROJECT_SUMMARY.md           # This file
├── services/*/README.md         # Per-service docs
└── models/*/README.md           # Per-model docs
```

## 🚦 CI/CD Pipeline

GitHub Actions workflow (`.github/workflows/ci.yml`):
1. Run unit tests
2. Run integration tests
3. Lint code (black, flake8, isort)
4. Build Docker images
5. Run evaluation (on main branch)

## 🎯 Next Steps for Production

### Required Before Web Integration:
- [ ] Train models on real labeled data
- [ ] Meet metric thresholds OR document improvement plan
- [ ] Implement async job queue (Celery + Redis)
- [ ] Add rate limiting
- [ ] Setup proper JWT authentication
- [ ] Configure production storage (AWS S3)
- [ ] Setup monitoring (Prometheus + Grafana)
- [ ] Load testing and optimization
- [ ] Security audit

### Nice to Have:
- [ ] Model versioning with DVC
- [ ] A/B testing infrastructure
- [ ] Human-in-the-loop feedback collection
- [ ] Active learning pipeline
- [ ] Multi-language PDF reports
- [ ] Webhook callbacks for async jobs

## 📞 Support & Contact

For questions about implementation:
1. Check `VALIDATION_CHECKLIST.md`
2. Review example artifacts in `artifacts/examples/`
3. Check service logs: `docker-compose logs <service-name>`
4. Review test cases in `tests/`

## 🏆 Success Criteria Checklist

Before handing off to web team:
- [x] All 4 services containerized and running
- [x] JSON schema strictly enforced
- [x] PDF generation working with all fields
- [x] QR codes generated and linkable
- [x] Integration tests passing
- [x] Example artifacts generated for validation
- [x] Documentation complete
- [ ] Models meet performance thresholds (requires training)
- [ ] Load testing completed
- [ ] Security review passed

## 📄 License

Proprietary - Internal Use Only

---

**Version**: 1.0.0  
**Last Updated**: 2025-11-21  
**Maintainer**: AI Engineering Team
