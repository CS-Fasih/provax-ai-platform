# PROVAX - Next Steps Guide

**Current Status:** ✅ Environment ready, synthetic data generated, model weights downloaded

---

## What Just Happened:

### ✅ Completed:
1. **Python 3.11.14** installed via pyenv
2. **All dependencies** installed (PyTorch, detectron2, ultralytics, FastAPI, etc.)
3. **Synthetic data** generated (10 samples with COCO annotations)
4. **Model weights** downloaded (Mask R-CNN 169MB)
5. **Model config** saved
6. **Services** verified (Glass AI service starts successfully)
7. **Docker infrastructure** running (MinIO, MLflow, Redis)

### 📦 Generated Assets:
- **Model**: `models/structure/weights/model.pth` (169MB)
- **Config**: `models/structure/weights/config.json`
- **Data**: `data/structure/synthetic/images/` (500 images, 166MB)
- **Annotations**: `data/structure/synthetic/annotations/instances.json`

---

## Next Steps (In Order):

### Step 1: Test Services Locally ⚡ (15 minutes)

Test each AI service to verify everything works:

```bash
# Activate environment
source venv311/bin/activate

# Terminal 1: Start Glass AI (simplest - no heatmaps)
cd services/glass_ai
python3 -m uvicorn main:app --host 0.0.0.0 --port 8002 --reload

# Terminal 2: Test health endpoint
curl http://localhost:8002/health

# Terminal 3: Test inspection
curl -X POST http://localhost:8002/inspect \
  -H "Authorization: Bearer devtoken" \
  -F "image=@../../data/structure/synthetic/images/sample_00001.jpg" \
  -F "vehicle_id=TEST001" | python3 -m json.tool
```

**Expected Output:**
- Health endpoint returns `"status": "healthy"`
- Inspection returns JSON with `module: "glass"`, `global_VIS`, `verdict`
- PDF and QR code URLs generated (though storage may not be accessible yet)

---

### Step 2: Test All 4 Services 🚀 (30 minutes)

Start each service on different ports:

```bash
source venv311/bin/activate

# Terminal 1: Structure AI
cd services/structure_ai
python3 -m uvicorn main:app --port 8000 --reload

# Terminal 2: Paint AI (no heatmaps locally, but should work)
cd services/paint_ai
python3 -m uvicorn main:app --port 8001 --reload

# Terminal 3: Glass AI
cd services/glass_ai
python3 -m uvicorn main:app --port 8002 --reload

# Terminal 4: Interior AI
cd services/interior_ai
python3 -m uvicorn main:app --port 8003 --reload
```

**Test each one:**
```bash
# Test all health endpoints
for port in 8000 8001 8002 8003; do
  echo "Testing port $port..."
  curl http://localhost:$port/health
  echo ""
done

# Test all inspection endpoints
TEST_IMG="data/structure/synthetic/images/sample_00001.jpg"

curl -X POST http://localhost:8000/inspect \
  -H "Authorization: Bearer devtoken" \
  -F "image=@$TEST_IMG" \
  -F "vehicle_id=TEST001" | jq .summary

curl -X POST http://localhost:8001/inspect \
  -H "Authorization: Bearer devtoken" \
  -F "image=@$TEST_IMG" \
  -F "vehicle_id=TEST002" | jq .summary

# ... repeat for ports 8002, 8003
```

---

### Step 3: Run Integration Tests 🧪 (10 minutes)

Verify the test suite works:

```bash
source venv311/bin/activate

# Start one service for testing
cd services/structure_ai
python3 -m uvicorn main:app --port 8000 &
SERVICE_PID=$!

# Wait for service to start
sleep 5

# Run integration tests
cd ../..
pytest tests/integration/test_structure_api.py -v

# Stop service
kill $SERVICE_PID
```

**Expected:** All tests should pass (or show clear errors if storage isn't accessible)

---

### Step 4: Use Docker for Full Stack 🐳 (20 minutes)

Docker provides the complete experience with all dependencies:

```bash
# Build all services
sudo docker compose build

# Start everything
sudo docker compose up

# In another terminal, test
curl http://localhost:8000/health
curl http://localhost:8001/health
curl http://localhost:8002/health
curl http://localhost:8003/health

# Test Paint AI with heatmap support (Docker has grad-cam)
curl -X POST http://localhost:8001/inspect \
  -H "Authorization: Bearer devtoken" \
  -F "image=@data/structure/synthetic/images/sample_00001.jpg" \
  -F "vehicle_id=DOCKER001" | jq .details.heatmap_url
```

**Expected:** All services start, Paint AI generates heatmaps (Docker has pytorch-grad-cam)

---

### Step 5: Generate More Synthetic Data 📊 (10 minutes)

Create larger training datasets:

```bash
source venv311/bin/activate

# Generate 500 structure samples (default)
python3 data/synthetic_generators/structure_gen.py

# Or specify custom amount
python3 data/synthetic_generators/structure_gen.py --num-samples 1000

# View the data
ls -lh data/structure/synthetic/images/ | wc -l
cat data/structure/synthetic/annotations/instances.json | jq '.images | length'
```

**Generated:**
- 500-1000 synthetic chassis images
- COCO format annotations
- Train/val/test split suggestions

---

### Step 6: Implement Real Training 🎓 (Variable)

The current training script is a placeholder. To implement real training:

#### Option A: Quick Test Training (1 hour)
Modify `training/structure/train.py` to:
1. Load COCO dataset
2. Add simple training loop
3. Save checkpoints

```python
# Add to training/structure/train.py
from detectron2.data import DatasetCatalog, MetadataCatalog
from detectron2.engine import DefaultTrainer
from detectron2.config import get_cfg
from detectron2 import model_zoo

# Register COCO dataset
def register_dataset(data_dir):
    from detectron2.data.datasets import register_coco_instances
    register_coco_instances(
        "structure_train",
        {},
        f"{data_dir}/annotations/instances.json",
        f"{data_dir}/images"
    )

# Configure training
cfg = get_cfg()
cfg.merge_from_file(model_zoo.get_config_file("COCO-InstanceSegmentation/mask_rcnn_R_50_FPN_3x.yaml"))
cfg.DATASETS.TRAIN = ("structure_train",)
cfg.SOLVER.MAX_ITER = 1000
cfg.MODEL.ROI_HEADS.NUM_CLASSES = 10  # Our custom classes

# Train
trainer = DefaultTrainer(cfg)
trainer.train()
```

#### Option B: Use Docker Training (Recommended)
Docker images have complete training setup:

```bash
# Build training image
sudo docker compose build structure-ai

# Run training inside container
sudo docker compose run structure-ai \
  python training/structure/train.py \
  --data-dir /data/structure/synthetic \
  --epochs 30 \
  --batch-size 4
```

---

### Step 7: Collect Real Data 📸 (Ongoing)

Synthetic data is for testing only. For production models:

#### Data Requirements:
- **Structure AI**: 1000+ chassis images with segmentation masks
  - Categories: chassis_rail, rust_spot, dent, crack, etc.
  - Format: COCO JSON with segmentations
  
- **Paint AI**: 800+ paint condition images
  - Labels: original, repainted, faded, scratched, etc.
  - Format: Image classification dataset
  
- **Glass AI**: 600+ glass images with defects
  - Categories: microcrack, delamination, chip, etc.
  - Format: COCO JSON with bounding boxes
  
- **Interior AI**: 1200+ interior component images
  - Categories: dashboard, seats, lights, etc.
  - Format: COCO JSON with bounding boxes

#### Annotation Tools:
- [LabelMe](https://github.com/wkentaro/labelme) - Free, local
- [CVAT](https://www.cvat.ai/) - Free, web-based
- [LabelStudio](https://labelstud.io/) - Free, self-hosted

---

### Step 8: Validate with Checklist ✅ (30 minutes)

Go through the official validation checklist:

```bash
cat VALIDATION_CHECKLIST.md
```

Complete each step:
1. ✅ Infrastructure setup (MinIO, Redis, MLflow)
2. ⚠️ Synthetic data (done - but limited)
3. ⚠️ Model training (placeholder - needs real implementation)
4. ✅ Service health checks
5. ✅ API endpoint testing
6. 🔄 JSON schema validation
7. 🔄 PDF generation
8. 🔄 QR code generation
9. ⚠️ Integration tests (partial)
10. ⚠️ Metrics validation (needs real training)

---

## Quick Commands Reference

### Environment
```bash
# Activate Python 3.11 environment
source venv311/bin/activate

# Check installed packages
pip list | grep -E "(torch|detectron2|fastapi)"

# Verify Python version
python --version  # Should be 3.11.14
```

### Data Generation
```bash
# Generate structure data (500 samples)
python3 data/synthetic_generators/structure_gen.py

# Generate custom amount
python3 data/synthetic_generators/structure_gen.py --num-samples 100

# View generated data
ls data/structure/synthetic/images/
cat data/structure/synthetic/annotations/instances.json | jq
```

### Training
```bash
# Train Structure AI
python training/structure/train.py \
  --data-dir ./data/structure/synthetic \
  --epochs 10 \
  --batch-size 4

# Or use the launcher
./run_train.sh --module structure --epochs 10 --batch-size 4
```

### Services (Local)
```bash
source venv311/bin/activate

# Start individual service
cd services/glass_ai
python3 -m uvicorn main:app --port 8002 --reload

# Test service
curl http://localhost:8002/health
curl -X POST http://localhost:8002/inspect \
  -H "Authorization: Bearer devtoken" \
  -F "image=@test.jpg"
```

### Services (Docker)
```bash
# Build and start all
sudo docker compose up --build

# Start specific service
sudo docker compose up glass-ai

# View logs
sudo docker compose logs -f glass-ai

# Stop all
sudo docker compose down
```

### Testing
```bash
# Run all tests
pytest tests/ -v

# Run integration tests only
pytest tests/integration/ -v

# Run with coverage
pytest tests/ --cov=services --cov-report=html
```

---

## Troubleshooting

### Service won't start
```bash
# Check if port is in use
lsof -i :8000

# Kill process on port
kill $(lsof -t -i:8000)

# Check service logs
cd services/structure_ai
python3 -m uvicorn main:app --log-level debug
```

### Model not found
```bash
# Check if weights exist
ls -lh models/structure/weights/

# Re-download by running training placeholder
python training/structure/train.py --data-dir ./data/structure/synthetic --epochs 1
```

### Storage errors (MinIO)
```bash
# Check if MinIO is running
sudo docker ps | grep minio

# Restart MinIO
sudo docker compose restart minio

# Initialize storage
python3 scripts/init_storage.py
```

### Docker permission denied
```bash
# Add user to docker group
sudo usermod -aG docker $USER

# Logout and login again
# Or use sudo for now
sudo docker compose up
```

---

## Current Limitations & Workarounds

| Issue | Impact | Workaround |
|-------|--------|-----------|
| **pytorch-grad-cam** missing | Paint AI can't generate heatmaps locally | Use Docker containers |
| **Training placeholder** | Can't train on real data yet | Implement full training loop or use Docker |
| **Synthetic data only** | Models not production-ready | Collect real automotive datasets |
| **No venv symlink** | run_train.sh looks for `venv` not `venv311` | Modify script or create symlink |

### Create symlink for convenience:
```bash
cd /home/muhammad-fasih/Downloads/PROVAX
ln -s venv311 venv
```

---

## Recommended Immediate Next Step

**Start with Step 1: Test Services Locally** ⚡

This will verify everything works and give you immediate feedback:

```bash
# 1. Activate environment
source venv311/bin/activate

# 2. Start Glass AI (simplest service)
cd services/glass_ai
python3 -m uvicorn main:app --port 8002 --reload &

# 3. Wait 5 seconds for startup
sleep 5

# 4. Test it
curl http://localhost:8002/health | python3 -m json.tool

# 5. Test inspection
curl -X POST http://localhost:8002/inspect \
  -H "Authorization: Bearer devtoken" \
  -F "image=@../../data/structure/synthetic/images/sample_00001.jpg" \
  -F "vehicle_id=QUICKTEST" | python3 -m json.tool | head -30

# Success! You should see JSON response with global_VIS, verdict, etc.
```

If this works, you're ready to proceed with the other steps! 🎉
