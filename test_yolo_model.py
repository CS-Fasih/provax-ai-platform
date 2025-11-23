#!/usr/bin/env python3
"""Quick test of the trained YOLO model"""

from ultralytics import YOLO
import glob

# Load model
print("Loading model...")
model = YOLO('artifacts/model_weights.pt')
print(f"Model loaded. Classes: {model.names}")
print()

# Test on a few images with low confidence threshold
test_images = glob.glob('data/real_datasets/coco_vehicles/val2017/*.jpg')[:10]

print(f"Testing on {len(test_images)} images with conf=0.05 threshold...")
print("-" * 70)

total_detections = 0
for img_path in test_images:
    results = model.predict(img_path, conf=0.05, verbose=False)
    detections = len(results[0].boxes)
    total_detections += detections
    
    img_name = img_path.split('/')[-1]
    print(f"{img_name}: {detections} detections", end="")
    
    if detections > 0:
        print(" - Classes:", end="")
        for box in results[0].boxes[:3]:  # Show first 3
            cls = int(box.cls[0])
            conf = float(box.conf[0])
            print(f" {model.names[cls]}({conf:.2f})", end="")
    print()

print("-" * 70)
print(f"Total: {total_detections} detections across {len(test_images)} images")
print(f"Average: {total_detections/len(test_images):.1f} detections per image")

if total_detections == 0:
    print("\n⚠️  WARNING: No detections found!")
    print("This could mean:")
    print("  1. Model didn't train properly")
    print("  2. Validation images are very different from training data")
    print("  3. Confidence threshold needs adjustment")
    print("\nTrying with even lower threshold (conf=0.01)...")
    
    for img_path in test_images[:3]:
        results = model.predict(img_path, conf=0.01, verbose=False)
        detections = len(results[0].boxes)
        print(f"  {img_path.split('/')[-1]}: {detections} detections")
