# 🚀 PROVAX Model Deployment Guide

## Current Status ✅
- Model trained on Google Colab GPU (34.7% mAP50)
- Training completed in ~40 minutes (T4 GPU)
- Model exported and ready for deployment

---

## 📥 Step 1: Download Your Trained Model

Your model should have been downloaded from Colab as `provax_model.zip`. If not:

1. Go to your Colab notebook (cell 20)
2. Run the cell again to download the model
3. Save it to your Downloads folder

---

## 📦 Step 2: Extract and Deploy Model

```bash
cd ~/Downloads

# Extract the model package
unzip provax_model.zip

# Copy trained model to PROVAX project
cp provax_model_package/best.pt ~/Downloads/PROVAX/services/structure_ai/artifacts/model_weights.pt

# Verify the file
ls -lh ~/Downloads/PROVAX/services/structure_ai/artifacts/model_weights.pt
```

---

## 🔧 Step 3: Update Structure AI Service

The structure AI service needs to be updated to use YOLOv8 instead of Mask R-CNN:

```bash
cd ~/Downloads/PROVAX
```

### Update `services/structure_ai/main.py`:

Replace the model loading code with YOLOv8:

```python
from ultralytics import YOLO

class StructureModel:
    def __init__(self):
        self.model_path = "artifacts/model_weights.pt"
        if os.path.exists(self.model_path):
            self.model = YOLO(self.model_path)
        else:
            # Fallback to base YOLOv8m
            self.model = YOLO('yolov8m.pt')
    
    def predict(self, image_path: str):
        results = self.model(image_path)
        detections = []
        
        for r in results:
            for box in r.boxes:
                detections.append({
                    'class': r.names[int(box.cls[0])],
                    'confidence': float(box.conf[0]),
                    'bbox': box.xyxy[0].tolist()
                })
        
        return {
            'detections': detections,
            'count': len(detections)
        }
```

---

## 🐳 Step 4: Rebuild and Start Services

```bash
cd ~/Downloads/PROVAX

# Update requirements if needed
echo "ultralytics>=8.0.0" >> requirements.txt

# Rebuild the structure AI service
docker-compose build structure_ai

# Start all services
docker-compose up -d

# Check if services are running
docker-compose ps

# View logs
docker-compose logs -f structure_ai
```

---

## 🧪 Step 5: Test Your Model

### Test via API:

```bash
# Test with a vehicle image
curl -X POST http://localhost:8001/api/v1/predict \
  -F "file=@data/real_datasets/coco_vehicles/val2017/000000000139.jpg" \
  | jq .

# Expected response:
# {
#   "detections": [
#     {
#       "class": "car",
#       "confidence": 0.85,
#       "bbox": [x1, y1, x2, y2]
#     }
#   ],
#   "count": 1
# }
```

### Test with Python:

```python
from ultralytics import YOLO

# Load your trained model
model = YOLO('/home/muhammad-fasih/Downloads/PROVAX/services/structure_ai/artifacts/model_weights.pt')

# Test on an image
results = model('data/real_datasets/coco_vehicles/val2017/000000000139.jpg')

# Display results
for r in results:
    print(f"Detected {len(r.boxes)} objects")
    r.show()  # Display image with detections
```

---

## 📊 Step 6: Evaluate Model Performance

View your training results:

```bash
cd ~/Downloads

# Extract and view training results
unzip -o provax_model.zip
open provax_model_package/training_results.png
open provax_model_package/confusion_matrix.png
```

Your model metrics:
- **mAP50: 34.7%** (decent for 500 images)
- **Precision: 52.5%**
- **Recall: 29.8%**

---

## 🔄 Step 7: Improve Model (Optional)

### Option A: Train Longer (Better Results)

Go back to Colab and modify cell 12:

```python
results = model.train(
    data=data_yaml_path,
    epochs=100,          # ← Change from 50 to 100
    imgsz=640,
    batch=16,
    # ... rest of config
)
```

### Option B: More Training Data

Modify cell 8 in Colab:

```python
subset_size = 1000  # ← Change from 500 to 1000
```

### Option C: Use Full Dataset

Download COCO train2017 (18GB, 118K images):
- Much better accuracy (60-70% mAP50)
- Requires Colab Pro or local GPU
- Training time: 4-6 hours on T4

---

## 🎯 Step 8: Train Other Models

Now train models for other damage types:

### Paint Detection:
```bash
# Similar to structure, but for paint damage
# Requires paint-specific dataset
```

### Glass Detection:
```bash
# For windshield cracks, chips
# Requires glass damage dataset
```

### Interior Detection:
```bash
# For dashboard, seat damage
# Requires interior damage dataset
```

---

## 📱 Step 9: Create End-to-End Test

```bash
cd ~/Downloads/PROVAX

# Create test script
cat > test_full_pipeline.py << 'EOF'
import requests
import json

# Test structure AI
response = requests.post(
    'http://localhost:8001/api/v1/predict',
    files={'file': open('data/real_datasets/coco_vehicles/val2017/000000000139.jpg', 'rb')}
)

print("Structure AI Response:")
print(json.dumps(response.json(), indent=2))

# Expected output shows detected vehicles
EOF

python3 test_full_pipeline.py
```

---

## 🚀 Step 10: Production Deployment

### A. Local Deployment (Current):
```bash
docker-compose up -d
# Services run on localhost:8001-8004
```

### B. Cloud Deployment:

**Option 1: Deploy to AWS/GCP/Azure**
```bash
# Build production images
docker-compose -f docker-compose.prod.yml build

# Push to container registry
docker tag provax_structure_ai:latest your-registry/provax_structure_ai:v1
docker push your-registry/provax_structure_ai:v1

# Deploy to cloud (K8s, ECS, etc.)
```

**Option 2: Deploy to Railway/Render/Fly.io**
- Push code to GitHub
- Connect repository
- Auto-deploy on push

---

## 📈 Performance Monitoring

Track model performance in production:

```python
# Add to services/structure_ai/main.py
import mlflow

@app.post("/api/v1/predict")
async def predict(file: UploadFile):
    start_time = time.time()
    
    # Run prediction
    result = model.predict(image_path)
    
    # Log metrics
    mlflow.log_metric("inference_time", time.time() - start_time)
    mlflow.log_metric("detections_count", len(result['detections']))
    
    return result
```

---

## 🎓 Summary

**What You've Accomplished:**
1. ✅ Trained YOLOv8 model on 500 COCO vehicle images
2. ✅ Achieved 34.7% mAP50 (good baseline)
3. ✅ Trained 15-20x faster using Colab GPU
4. ✅ Model ready for deployment

**Immediate Next Steps:**
1. 📥 Extract `provax_model.zip`
2. 📋 Copy `best.pt` to services/structure_ai/artifacts/
3. 🔧 Update structure_ai service to use YOLO
4. 🐳 Rebuild and restart Docker services
5. 🧪 Test the deployed model

**Future Improvements:**
1. Train with more data (1000+ images)
2. Train for more epochs (100-200)
3. Add damage-specific training data
4. Train paint/glass/interior models
5. Deploy to production cloud

---

## 🆘 Troubleshooting

**Model not loading?**
```bash
# Check file exists
ls -lh services/structure_ai/artifacts/model_weights.pt

# Check file size (should be ~50MB)
du -h services/structure_ai/artifacts/model_weights.pt
```

**Docker errors?**
```bash
# View logs
docker-compose logs structure_ai

# Rebuild from scratch
docker-compose down
docker-compose build --no-cache structure_ai
docker-compose up -d
```

**Low accuracy?**
- Normal for 500 images
- Increase to 1000+ images
- Train for 100+ epochs
- Add domain-specific data

---

**Your model is trained and ready! Start with Step 1 above.** 🎉
