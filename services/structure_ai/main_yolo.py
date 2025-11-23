from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from ultralytics import YOLO
import os
import tempfile
from typing import Dict, List

app = FastAPI(title="PROVAX Structure AI - YOLOv8")

# Enable CORS for web browser access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load your trained model
MODEL_PATH = "/home/muhammad-fasih/Downloads/PROVAX/best.pt"
model = YOLO(MODEL_PATH)

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "model_loaded": True,
        "model_path": MODEL_PATH,
        "classes": model.names
    }

@app.post("/predict")
async def predict(file: UploadFile = File(...)):
    """
    Detect vehicles in uploaded image
    
    Returns:
        - detections: List of detected vehicles with confidence scores
        - count: Number of vehicles detected
    """
    if not file.content_type.startswith('image/'):
        raise HTTPException(400, "File must be an image")
    
    # Save uploaded file temporarily
    with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name
    
    try:
        # Run detection with lower confidence threshold
        results = model(tmp_path, conf=0.1, verbose=False)
        
        detections = []
        for r in results:
            for box in r.boxes:
                detections.append({
                    'class': r.names[int(box.cls[0])],
                    'confidence': float(box.conf[0]),
                    'bbox': box.xyxy[0].tolist()  # [x1, y1, x2, y2]
                })
        
        return {
            'status': 'success',
            'detections': detections,
            'count': len(detections),
            'model_version': 'yolov8m-coco-vehicles'
        }
    
    finally:
        # Clean up temp file
        os.unlink(tmp_path)

@app.get("/")
def root():
    return {
        "service": "PROVAX Structure AI",
        "model": "YOLOv8m",
        "classes": list(model.names.values()),
        "endpoints": ["/health", "/predict"]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
