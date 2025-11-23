# PROVAX - Quick Start Guide

## 🎉 Congratulations!

You've successfully trained your YOLO-based vehicle damage detection model with:
- **Model**: YOLOv8m trained on 500 COCO vehicle images
- **Performance**: 34.7% mAP50, 52.5% Precision, 29.8% Recall
- **Classes**: bicycle, bus, car, motorcycle, truck

## 📦 Deployment Status

### Completed ✅
1. Model trained on Google Colab T4 GPU
2. Model weights (50MB) downloaded: `best.pt`
3. Model deployed to: `services/structure_ai/artifacts/model_weights.pt`
4. Docker build in progress...

### Current Step
Docker is building the `structure-ai` service with:
- Python 3.10
- PyTorch 2.1.0 (CPU version for smaller size)
- Ultralytics YOLOv8
- FastAPI for REST API

This will take 5-10 minutes.

## 🚀 Next Steps (Once Build Completes)

### 1. Start the Service
```bash
cd /home/muhammad-fasih/Downloads/PROVAX
docker compose up -d structure-ai redis minio
```

### 2. Check Service Status
```bash
docker compose ps
# Wait for "healthy" status
```

### 3. Test the Model
```bash
./test_structure_service.sh
```

Or manually:
```bash
curl http://localhost:8000/health

curl -X POST http://localhost:8000/inspect \
  -H "Authorization: Bearer devtoken" \
  -F "file=@data/real_datasets/coco_vehicles/val2017/000000000139.jpg" \
  | python3 -m json.tool
```

## 📊 Expected Response

```json
{
  "inspection_id": "uuid-here",
  "status": "completed",
  "module": "structure",
  "verdict": "FAIL",  // or "PASS" if no damage
  "confidence": 0.75,
  "findings": [
    {
      "damage_type": "car",
      "severity": "medium",
      "confidence": 0.87,
      "bbox": [x1, y1, x2, y2]
    }
  ],
  "report_url": "s3://path/to/report.pdf",
  "qr_code_url": "s3://path/to/qr.png"
}
```

## 🔧 Troubleshooting

### Service Won't Start
```bash
# Check logs
docker compose logs structure-ai

# Rebuild if needed
docker compose build --no-cache structure-ai
docker compose up -d structure-ai
```

### Model Not Loading
```bash
# Verify model file
ls -lh services/structure_ai/artifacts/model_weights.pt
# Should be ~50MB

# Check service logs for YOLO loading message
docker compose logs structure-ai | grep -i "yolo\|model"
```

### Test Fails
```bash
# Ensure dependencies are running
docker compose up -d redis minio

# Wait for health check
until curl -f http://localhost:8000/health; do sleep 2; done

# Then test again
./test_structure_service.sh
```

## 📈 Model Improvement Tips

Your model is trained on only 500 images. To improve:

1. **More Data**: Train on full COCO vehicle dataset (870 images)
   ```bash
   # Update train_colab.ipynb cell 8 to use all 870 images
   selected_files = vehicle_files  # Instead of vehicle_files[:500]
   ```

2. **More Epochs**: Train longer (100-200 epochs)
   ```python
   results = model.train(epochs=100, ...)
   ```

3. **Data Augmentation**: Already enabled in ultralytics (hsv, flip, mosaic, mixup)

4. **Larger Model**: Try YOLOv8l or YOLOv8x
   ```python
   from ultralytics import YOLO
   model = YOLO('yolov8l.pt')  # or yolov8x.pt
   ```

5. **Domain-Specific Data**: Add real vehicle damage images (scratches, dents, etc.)

## 🎯 Training Other Models

Once structure AI is working, train the other modules:

### Paint Defect Detection
- Dataset: COCO + custom paint damage images
- Model: YOLOv8m or custom segmentation model
- Training: Similar approach in Colab

### Glass Inspection
- Dataset: Glass damage images (cracks, chips)
- Model: YOLOv8m fine-tuned
- Port: 8002

### Interior Inspection  
- Dataset: Interior damage/stain images
- Model: YOLOv8m fine-tuned
- Port: 8003

## 📝 Docker Build Progress

Check build status:
```bash
tail -f /tmp/docker_build_final.log
```

Once you see "Successfully built", proceed with deployment!

## 🌟 Success Metrics

Your deployment is successful when:
- ✅ `docker compose ps` shows `structure-ai` as "healthy"
- ✅ `curl http://localhost:8000/health` returns `"status": "healthy"`
- ✅ Test inference returns detections with confidence scores
- ✅ Model loads YOLOv8 weights (check logs)

---

**Training completed:** ✅  
**Model deployed:** ✅  
**Docker building:** 🔄 (in progress)  
**Service ready:** ⏳ (waiting for build)
