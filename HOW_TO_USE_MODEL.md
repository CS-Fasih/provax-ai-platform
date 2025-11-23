# 🚗 How to Use Your PROVAX Model

## ✅ Model Status

**Your model is TRAINED and WORKING!**

- ✅ Model file: `best.pt` (50MB)
- ✅ Model type: YOLOv8m 
- ✅ Classes: bicycle, bus, car, motorcycle, truck (5 vehicle types)
- ⚠️ Performance: Low confidence (needs improvement - see below)

---

## 🚀 3 Ways to Use Your Model

### **Option 1: Simple Python Script (Easiest)**

Create a file `test_model.py`:

```python
from ultralytics import YOLO

# Load your trained model
model = YOLO('/home/muhammad-fasih/Downloads/PROVAX/best.pt')

# Test on an image
image_path = 'path/to/your/vehicle/image.jpg'
results = model(image_path, conf=0.1)  # Low confidence threshold

# Display results
for r in results:
    r.show()  # Shows image with bounding boxes
    print(f"Detected {len(r.boxes)} vehicles")
    
    # Print details
    for box in r.boxes:
        class_name = r.names[int(box.cls[0])]
        confidence = float(box.conf[0])
        print(f"  - {class_name}: {confidence:.2f}")
```

Run it:
```bash
cd /home/muhammad-fasih/Downloads/PROVAX
source venv311/bin/activate
python3 test_model.py
```

---

### **Option 2: API Service (Recommended)**

Start the API server:

```bash
cd /home/muhammad-fasih/Downloads/PROVAX
source venv311/bin/activate

# Install dependencies
pip install fastapi uvicorn python-multipart

# Start server
python3 services/structure_ai/main_yolo.py
```

**Server will run at: http://localhost:8000**

#### Test with curl:

```bash
# Health check
curl http://localhost:8000/health

# Detect vehicles in an image
curl -X POST http://localhost:8000/predict \
  -F "file=@data/real_datasets/coco_vehicles/val2017/000000435081.jpg"
```

**Example Response:**
```json
{
  "status": "success",
  "detections": [
    {
      "class": "truck",
      "confidence": 0.36,
      "bbox": [x1, y1, x2, y2]
    }
  ],
  "count": 1,
  "model_version": "yolov8m-coco-vehicles"
}
```

---

### **Option 3: Command Line Inference**

```bash
cd /home/muhammad-fasih/Downloads/PROVAX
source venv311/bin/activate

# Detect in a single image
yolo predict model=best.pt source=path/to/image.jpg conf=0.1

# Detect in all images in a folder
yolo predict model=best.pt source=data/real_datasets/coco_vehicles/val2017/ conf=0.1

# Save results to a specific folder
yolo predict model=best.pt source=image.jpg conf=0.1 save=True project=results
```

Results will be saved in `runs/detect/predict/`

---

## 📊 Understanding Your Model Performance

### Current Performance: **Needs Improvement**

Your model was trained on:
- **500 images** (very small dataset)
- **50 epochs** (good)
- **~40 minutes** training time

**Results:**
- mAP50: **34.7%** (Target: >60%)
- Precision: **52.5%**
- Recall: **29.8%**

**What this means:**
- Model works but has **low confidence**
- Misses many vehicles (low recall)
- Needs more training data

---

## 🔧 How to Improve Your Model

### Option 1: Train Longer (Easy)
Go back to your Colab notebook, change epochs from 50 to 100:

```python
# Cell 12 in Colab
results = model.train(
    data=data_yaml_path,
    epochs=100,  # ← Change this
    # ... rest
)
```

**Expected improvement:** 40-45% mAP50

---

### Option 2: Use More Data (Better)
Change dataset size in Colab:

```python
# Cell 8 in Colab
subset_size = 1000  # ← Change from 500
```

**Expected improvement:** 45-55% mAP50

---

### Option 3: Use Full COCO Dataset (Best)
Download full COCO train2017 (18GB, 118K images):

```python
# Cell 5 in Colab - uncomment full dataset lines
```

**Expected improvement:** 60-70% mAP50  
**Training time:** 4-6 hours on Colab GPU

---

## 🎯 Next Steps

### **For Production Use:**

1. **Improve model performance** (use one of the options above)
2. **Deploy trained model** to services:
   ```bash
   cp best.pt services/structure_ai/artifacts/model_weights.pt
   ```
3. **Train other models:**
   - Paint detection
   - Glass damage detection
   - Interior inspection
4. **Start all services:**
   ```bash
   docker-compose up --build
   ```

### **For Testing/Development:**

Just use the Python script or API service as shown above!

---

## 🐛 Troubleshooting

### "No detections found"
- Your model needs more training
- Try lowering confidence: `conf=0.05` 
- Or use base model: `YOLO('yolov8m.pt')`

### "Module not found: ultralytics"
```bash
source venv311/bin/activate
pip install ultralytics
```

### "Model file not found"
Check the path:
```bash
ls -lh /home/muhammad-fasih/Downloads/PROVAX/best.pt
```

### "API won't start"
```bash
# Make sure you're in virtual environment
source venv311/bin/activate

# Install dependencies
pip install fastapi uvicorn python-multipart ultralytics
```

---

## 📝 Quick Reference Commands

```bash
# Activate environment
cd /home/muhammad-fasih/Downloads/PROVAX
source venv311/bin/activate

# Test model on image
python3 -c "
from ultralytics import YOLO
model = YOLO('best.pt')
results = model('your_image.jpg', conf=0.1)
results[0].show()
"

# Start API server
python3 services/structure_ai/main_yolo.py

# Test API
curl -X POST http://localhost:8000/predict -F "file=@image.jpg"
```

---

## ✨ Summary

**Your model IS working** - it just needs more training data to improve accuracy.

**For immediate use:**
- Use Python script for quick tests
- Use API for integration with other apps
- Use command line for batch processing

**For better results:**
- Retrain with 1000+ images
- Train for 100+ epochs
- Use full COCO dataset

**Questions?** Check the documentation files:
- `README.md` - Overall project guide
- `DEPLOYMENT_GUIDE.md` - How to deploy
- `NEXT_STEPS_TRAINING.md` - Training improvements
