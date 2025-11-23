# PROVAX Validation Checklist

## Purpose
This checklist ensures that all AI microservices meet requirements before web integration.

## Prerequisites
- [ ] Docker and Docker Compose installed
- [ ] Python 3.10+ environment set up
- [ ] At least 16GB RAM available
- [ ] GPU available (optional but recommended)

## Setup Validation

### 1. Infrastructure Setup
```bash
# Start infrastructure
docker-compose up -d redis minio mlflow

# Verify services are running
docker ps | grep provax

# Initialize storage
python scripts/init_storage.py
```

**Expected Result:**
- [ ] Redis running on port 6379
- [ ] MinIO running on ports 9000 (API) and 9001 (console)
- [ ] MLflow running on port 5000
- [ ] Storage buckets created: `provax-reports`, `provax-artifacts`, `provax-models`

### 2. Synthetic Data Generation
```bash
# Generate test data for all modules
python data/synthetic_generators/generate_all.py --num-samples 100
```

**Expected Result:**
- [ ] Structure data: `./data/structure/synthetic/` contains 100 images
- [ ] Paint data: `./data/paint/synthetic/` structure created
- [ ] Glass data: `./data/glass/synthetic/` structure created
- [ ] Interior data: `./data/interior/synthetic/` structure created
- [ ] COCO format annotations present

### 3. Model Training (Optional - Skip if using pretrained)
```bash
# Train structure module
./run_train.sh --module structure --epochs 10 --batch-size 4

# Check training outputs
ls -la models/structure/weights/
```

**Expected Result:**
- [ ] Model weights saved to `models/structure/weights/model.pth`
- [ ] Training logs present
- [ ] No critical errors during training

## Service Validation

### 4. Build Docker Images
```bash
# Build all services
docker-compose build
```

**Expected Result:**
- [ ] All 4 service images build successfully
- [ ] No build errors
- [ ] Images appear in `docker images | grep provax`

### 5. Start All Services
```bash
# Start all services
docker-compose up
```

**Expected Result:**
- [ ] All 4 AI services start without errors
- [ ] Health checks pass
- [ ] Logs show "ready" status

## API Testing

### 6. Health Check - All Modules
```bash
# Structure AI
curl http://localhost:8000/health

# Paint AI
curl http://localhost:8001/health

# Glass AI
curl http://localhost:8002/health

# Interior AI
curl http://localhost:8003/health
```

**Expected Result:**
- [ ] All return HTTP 200
- [ ] Response includes `"status": "healthy"`
- [ ] `model_loaded: true` for all services

### 7. Test Structural AI Inspection

**Prepare test image:**
```bash
# Use a synthetic sample or real image
TEST_IMAGE="./data/structure/synthetic/images/sample_00001.jpg"
```

**Run inspection:**
```bash
curl -X POST \
  -H "Authorization: Bearer devtoken" \
  -F "image=@$TEST_IMAGE" \
  -F "vehicle_id=TEST001" \
  http://localhost:8000/inspect | jq .
```

**Validation Checklist:**
- [ ] HTTP 200 response
- [ ] JSON contains all required fields:
  - [ ] `module: "structure"`
  - [ ] `job_id` (UUID format)
  - [ ] `timestamp` (ISO8601)
  - [ ] `status: "done"`
  - [ ] `summary.global_VIS` (0-100)
  - [ ] `summary.module_score` (0-100)
  - [ ] `summary.verdict` (one of: approved, needs_repair, replace, review)
  - [ ] `summary.confidence` (0-1)
  - [ ] `details.segmentations` (array)
  - [ ] `details.findings` (array)
  - [ ] `report_pdf_url` (valid URL)
  - [ ] `report_qr_code_url` (valid URL)
  - [ ] `model_version`
  - [ ] `git_commit`

**Verify artifacts:**
```bash
# Check PDF was generated
ls -la artifacts/reports/

# Download and open PDF
# Verify PDF contains:
```
- [ ] Header with job ID and timestamp
- [ ] Summary table with VIS score
- [ ] Verdict badge (color-coded)
- [ ] Findings list
- [ ] Input image(s)
- [ ] Footer with model version

**Verify QR code:**
```bash
# Check QR code was generated
ls -la artifacts/qr_codes/

# Scan QR code with phone or QR reader
```
- [ ] QR code scans successfully
- [ ] QR code links to PDF URL
- [ ] PDF is accessible via the URL

### 8. Test Paint AI Inspection
```bash
curl -X POST \
  -H "Authorization: Bearer devtoken" \
  -F "image=@./tests/fixtures/paint_test.jpg" \
  -F "vehicle_id=TEST002" \
  http://localhost:8001/inspect | jq .
```

**Validation:**
- [ ] Returns valid JSON matching schema
- [ ] `module: "paint"`
- [ ] `details.heatmap_url` present
- [ ] Heatmap accessible and shows anomaly regions
- [ ] PDF contains heatmap visualization

### 9. Test Glass AI Inspection
```bash
curl -X POST \
  -H "Authorization: Bearer devtoken" \
  -F "image=@./tests/fixtures/glass_test.jpg" \
  -F "vehicle_id=TEST003" \
  http://localhost:8002/inspect | jq .
```

**Validation:**
- [ ] Returns valid JSON
- [ ] `module: "glass"`
- [ ] `details.findings` contains defect detections
- [ ] Bounding boxes present for defects

### 10. Test Interior AI Inspection
```bash
curl -X POST \
  -H "Authorization: Bearer devtoken" \
  -F "image=@./tests/fixtures/interior_test.jpg" \
  -F "vehicle_id=TEST004" \
  http://localhost:8003/inspect | jq .
```

**Validation:**
- [ ] Returns valid JSON
- [ ] `module: "interior"`
- [ ] `details.checks` contains checklist items
- [ ] Items have status: ok/fault/missing

## Integration Tests

### 11. Run Automated Test Suite
```bash
# Install test dependencies
pip install pytest pytest-asyncio httpx

# Run integration tests
pytest tests/integration/ -v

# Check coverage
pytest tests/integration/ --cov=services
```

**Expected Result:**
- [ ] All tests pass
- [ ] No HTTP errors
- [ ] Schema validation passes
- [ ] Coverage > 70%

### 12. Load Test (Optional)
```bash
# Simple load test with ApacheBench
ab -n 100 -c 10 -p test_payload.json -T "multipart/form-data" \
  -H "Authorization: Bearer devtoken" \
  http://localhost:8000/inspect
```

**Expected Result:**
- [ ] No failed requests
- [ ] Average response time < 2 seconds
- [ ] No memory leaks

## Metrics & Monitoring

### 13. Prometheus Metrics
```bash
# Check metrics endpoint
curl http://localhost:8000/metrics

# Verify metrics present:
```
- [ ] `structure_inspection_requests_total`
- [ ] `structure_inference_duration_seconds`
- [ ] `structure_confidence_score`

### 14. Logging
```bash
# Check container logs
docker-compose logs structure-ai | tail -50
```

**Verify log format:**
- [ ] Structured JSON logs
- [ ] Contains `timestamp`, `level`, `service`, `job_id`
- [ ] No critical errors
- [ ] Inference time logged

## Model Performance

### 15. Run Evaluation Script
```bash
python scripts/run_evaluation.py --module structure
```

**Expected Metrics (or documented plan to reach):**
- [ ] Structure: mIoU ≥ 0.70 OR improvement plan documented
- [ ] Paint: mAP@0.5 ≥ 0.65 OR improvement plan documented
- [ ] Glass: F1 ≥ 0.80 OR improvement plan documented
- [ ] Interior: Accuracy ≥ 0.90 OR improvement plan documented

**Evaluation Report:**
- [ ] Confusion matrix present
- [ ] Per-class metrics calculated
- [ ] Example predictions shown
- [ ] Failure cases documented

## Reproducibility

### 16. Verify Model Versioning
```bash
# Check model metadata
cat models/structure/config.json
```

**Required fields:**
- [ ] Model version number
- [ ] Git commit hash
- [ ] Training date
- [ ] Hyperparameters
- [ ] Dataset info

### 17. Test Reproducibility
```bash
# Run same image twice
curl -X POST -H "Authorization: Bearer devtoken" \
  -F "image=@$TEST_IMAGE" http://localhost:8000/inspect > result1.json

curl -X POST -H "Authorization: Bearer devtoken" \
  -F "image=@$TEST_IMAGE" http://localhost:8000/inspect > result2.json

# Compare scores (should be identical)
diff <(jq .summary.global_VIS result1.json) <(jq .summary.global_VIS result2.json)
```

**Expected:**
- [ ] Scores are deterministic (identical)

## Example Artifacts

### 18. Verify Example Outputs
```bash
ls -la artifacts/examples/
```

**Required artifacts for each module:**
- [ ] 3 example JSON responses
- [ ] 3 example PDF reports
- [ ] 3 example QR codes
- [ ] README explaining each example

## Documentation

### 19. Verify Documentation Complete
- [ ] Main README.md with quick start
- [ ] Individual module READMEs
- [ ] API documentation (endpoints, schemas)
- [ ] Training pipeline documentation
- [ ] Data requirements documented
- [ ] Troubleshooting guide

### 20. Video Demonstration (Optional but Recommended)
- [ ] Screen recording showing:
  - Starting services
  - Calling API with curl
  - Showing JSON response
  - Opening generated PDF
  - Scanning QR code
  - Accessing report via QR link

## Final Sign-off

### Pre-Integration Approval
**Date:** _____________

**Reviewed by:** _____________

**Modules approved for integration:**
- [ ] Structural AI
- [ ] Paint AI
- [ ] Glass AI
- [ ] Interior AI

**Known limitations:**
_____________________________________________________________
_____________________________________________________________

**Required improvements before production:**
_____________________________________________________________
_____________________________________________________________

**Estimated timeline for improvements:**
_____________________________________________________________

**Approval status:**
- [ ] ✅ APPROVED - Ready for web integration
- [ ] ⚠️  APPROVED WITH CONDITIONS - Document conditions above
- [ ] ❌ NOT APPROVED - Improvements required

**Signature:** _____________  **Date:** _____________

---

## Quick Reference Commands

```bash
# Complete validation in one go
./run_local.sh                                    # Setup
python data/synthetic_generators/generate_all.py  # Generate data
docker-compose up --build                         # Start services
pytest tests/integration/ -v                      # Run tests
python scripts/run_evaluation.py --all-modules    # Evaluate

# Test each service
for port in 8000 8001 8002 8003; do
  curl http://localhost:$port/health
done

# Generate example artifacts
python scripts/generate_examples.py --all-modules
```
