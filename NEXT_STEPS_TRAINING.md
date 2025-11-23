# PROVAX Training Pipeline - Next Steps

## Current Status ✓
- COCO val2017 images downloaded (778MB, 5000 images)
- COCO annotations downloading (241MB, ~6 min remaining)

## Step 1: Prepare COCO Vehicle Dataset

Once annotations download completes, run:

```bash
cd /home/muhammad-fasih/Downloads/PROVAX
source venv311/bin/activate
python3 scripts/prepare_coco_vehicles.py
```

**What this does:**
- Filters COCO dataset for vehicle categories (car, truck, bus, motorcycle, bicycle)
- Creates `vehicle_annotations.json` with all vehicle images
- Creates `vehicle_subset_500.json` for quick testing
- Sets up organized directory structure

**Expected Output:**
- ~1,200+ vehicle images identified
- Filtered annotations ready for training

---

## Step 2: Check Training Data Structure

Verify the data organization:

```bash
# Check COCO vehicles
ls -lh data/real_datasets/coco_vehicles/

# Check if val2017 images are extracted
ls data/real_datasets/coco_vehicles/val2017/ | head -20

# View filtered annotations
cat data/real_datasets/coco_vehicles/vehicle_annotations.json | head -50
```

---

## Step 3: Train Structure Detection Model

The structure model detects body damage (dents, scratches, rust):

```bash
# Start structure model training
python3 training/structure/train.py
```

**Training Configuration:**
- Model: YOLOv8m (medium, balanced speed/accuracy)
- Dataset: COCO vehicles + synthetic data (if available)
- Epochs: 50-100
- Image size: 640x640
- Batch size: 16 (adjust based on GPU memory)

**Expected Training Time:**
- CPU: 8-12 hours for 50 epochs
- GPU: 1-2 hours for 50 epochs

---

## Step 4: Monitor Training

Check training progress:

```bash
# View training logs
tail -f training/structure/runs/train/exp/results.txt

# Check model weights
ls -lh training/structure/runs/train/exp/weights/
```

**Key Metrics to Monitor:**
- mAP (mean Average Precision): Should reach >0.3-0.4
- Loss: Should decrease steadily
- Precision/Recall: Balance between false positives and detection rate

---

## Step 5: Test Trained Model

After training completes:

```bash
# Test structure model on sample image
python3 -c "
from models.structure.model import StructureModel
model = StructureModel()
result = model.predict('data/real_datasets/coco_vehicles/val2017/000000000139.jpg')
print(result)
"
```

---

## Step 6: Train Other Models

Once structure model is working:

### Paint Model
```bash
# Requires paint-specific dataset or synthetic data
python3 data/synthetic_generators/generate_all.py --type paint
python3 training/paint/train.py
```

### Glass Model
```bash
# Requires glass damage dataset
python3 data/synthetic_generators/generate_all.py --type glass
python3 training/glass/train.py
```

### Interior Model
```bash
# Requires interior damage dataset
python3 data/synthetic_generators/generate_all.py --type interior
python3 training/interior/train.py
```

---

## Step 7: Deploy Models to Services

Copy trained weights to service directories:

```bash
# Structure model
cp training/structure/runs/train/exp/weights/best.pt services/structure_ai/artifacts/model_weights.pt

# Repeat for other models when ready
```

---

## Step 8: Test Services

Start services and test:

```bash
# Start all services
docker-compose up -d

# Test structure service
curl -X POST http://localhost:8001/api/v1/predict \
  -F "file=@data/real_datasets/coco_vehicles/val2017/000000000139.jpg"

# Check logs
docker-compose logs structure_ai
```

---

## Step 9: Generate Example Reports

```bash
# Generate example inspection reports
python3 scripts/generate_examples.py
```

This creates sample PDFs with:
- Damage detection results
- Confidence scores
- QR codes for verification
- Detailed inspection reports

---

## Alternative: Quick Start with Pre-downloaded Weights

If training takes too long, you can use pre-trained YOLOv8 weights:

```bash
# Download YOLOv8 weights
cd services/structure_ai
wget https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8m.pt

# Test with pre-trained weights
python3 main.py
```

---

## Troubleshooting

### Out of Memory During Training
```bash
# Reduce batch size in training script
# Edit training/structure/train.py
# Change: batch=16 → batch=4
```

### Slow Training on CPU
```bash
# Use smaller model
# Edit training/structure/train.py
# Change: model = YOLO('yolov8m.pt') → YOLO('yolov8n.pt')
```

### Missing Dependencies
```bash
pip install ultralytics torch torchvision opencv-python pillow
```

---

## Current Priority

**Immediate Next Step:**
1. Wait for annotations download to complete (~6 minutes)
2. Run `python3 scripts/prepare_coco_vehicles.py`
3. Start structure model training
4. Monitor and adjust based on results

---

## Timeline Estimate

| Task | Duration |
|------|----------|
| COCO annotation download | 6 min (in progress) |
| Dataset preparation | 2-3 min |
| Structure model training (CPU) | 8-12 hours |
| Structure model training (GPU) | 1-2 hours |
| Testing and deployment | 30 min |
| **Total (CPU)** | **~9-13 hours** |
| **Total (GPU)** | **~2-3 hours** |

---

## Questions?

Check these files for more details:
- `README.md` - Project overview
- `TRAINING_READY.md` - Training preparation status
- `training/structure/README.md` - Structure model details
- `DEPLOYMENT.md` - Deployment instructions
