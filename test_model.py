#!/usr/bin/env python3
"""
Quick test script for PROVAX vehicle detection model
"""

from ultralytics import YOLO
import sys
import os

def main():
    # Model path
    model_path = '/home/muhammad-fasih/Downloads/PROVAX/best.pt'
    
    # Check if model exists
    if not os.path.exists(model_path):
        print(f"❌ Model not found at: {model_path}")
        sys.exit(1)
    
    print("🚗 PROVAX Vehicle Detection - Quick Test")
    print("=" * 50)
    
    # Load model
    print(f"📦 Loading model from: {model_path}")
    model = YOLO(model_path)
    
    print(f"✅ Model loaded successfully!")
    print(f"   Classes: {list(model.names.values())}")
    print()
    
    # Get image path from argument or use default
    if len(sys.argv) > 1:
        image_path = sys.argv[1]
    else:
        # Use a sample image
        sample_dir = '/home/muhammad-fasih/Downloads/PROVAX/data/real_datasets/coco_vehicles/val2017'
        if os.path.exists(sample_dir):
            images = [f for f in os.listdir(sample_dir) if f.endswith('.jpg')]
            if images:
                image_path = os.path.join(sample_dir, images[0])
            else:
                print("❌ No sample images found")
                sys.exit(1)
        else:
            print("❌ Sample images directory not found")
            print("Usage: python3 test_model.py <path/to/image.jpg>")
            sys.exit(1)
    
    # Check if image exists
    if not os.path.exists(image_path):
        print(f"❌ Image not found: {image_path}")
        sys.exit(1)
    
    print(f"🖼️  Testing on image: {os.path.basename(image_path)}")
    print()
    
    # Run detection with low confidence threshold
    results = model(image_path, conf=0.1, verbose=False)
    
    # Display results
    for r in results:
        if len(r.boxes) > 0:
            print(f"✅ Detected {len(r.boxes)} vehicle(s):")
            print()
            for i, box in enumerate(r.boxes, 1):
                class_name = r.names[int(box.cls[0])]
                confidence = float(box.conf[0])
                bbox = box.xyxy[0].tolist()
                print(f"   {i}. {class_name.upper()}")
                print(f"      Confidence: {confidence:.2%}")
                print(f"      Location: [{bbox[0]:.0f}, {bbox[1]:.0f}, {bbox[2]:.0f}, {bbox[3]:.0f}]")
                print()
            
            
            print("📊 To improve detection accuracy:")
            print("   - Retrain with more images (1000+)")
            print("   - Train for more epochs (100+)")
            print("   - Use full COCO dataset")
        else:
            print("❌ No vehicles detected")
            print()
            print("💡 Tips:")
            print("   - Try a different image with visible vehicles")
            print("   - Model needs more training (currently low accuracy)")
            print("   - Or use: python3 test_model.py path/to/vehicle/image.jpg")

if __name__ == "__main__":
    main()
