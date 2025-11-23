#!/usr/bin/env python3
"""
YOLOv8-based training for structure/damage detection using COCO vehicles dataset.
"""

import os
import sys
import json
import argparse
from pathlib import Path
import shutil
from PIL import Image
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

try:
    from ultralytics import YOLO
except ImportError:
    logger.error("ultralytics not installed. Run: pip install ultralytics")
    sys.exit(1)


def convert_coco_to_yolo(coco_json_path: Path, images_dir: Path, output_dir: Path, split_ratio=0.8):
    """Convert COCO format annotations to YOLO format."""
    logger.info(f"Converting COCO annotations from {coco_json_path}")
    
    with open(coco_json_path, 'r') as f:
        coco_data = json.load(f)
    
    # Create YOLO directory structure
    (output_dir / "images" / "train").mkdir(parents=True, exist_ok=True)
    (output_dir / "images" / "val").mkdir(parents=True, exist_ok=True)
    (output_dir / "labels" / "train").mkdir(parents=True, exist_ok=True)
    (output_dir / "labels" / "val").mkdir(parents=True, exist_ok=True)
    
    # Create category mapping (COCO ID -> YOLO class ID)
    categories = {cat['id']: idx for idx, cat in enumerate(coco_data['categories'])}
    category_names = {idx: cat['name'] for idx, cat in enumerate(coco_data['categories'])}
    
    logger.info(f"Categories: {category_names}")
    
    # Group annotations by image
    img_annotations = {}
    for ann in coco_data['annotations']:
        img_id = ann['image_id']
        if img_id not in img_annotations:
            img_annotations[img_id] = []
        img_annotations[img_id].append(ann)
    
    # Process each image
    total_images = len(coco_data['images'])
    train_count = int(total_images * split_ratio)
    
    logger.info(f"Processing {total_images} images...")
    logger.info(f"Train: {train_count}, Val: {total_images - train_count}")
    
    for idx, img_info in enumerate(coco_data['images']):
        img_id = img_info['id']
        img_filename = img_info['file_name']
        img_width = img_info['width']
        img_height = img_info['height']
        
        # Determine split
        split = "train" if idx < train_count else "val"
        
        # Source and destination paths
        src_img = images_dir / img_filename
        if not src_img.exists():
            logger.warning(f"Image not found: {src_img}")
            continue
        
        dst_img = output_dir / "images" / split / img_filename
        dst_label = output_dir / "labels" / split / f"{Path(img_filename).stem}.txt"
        
        # Copy image
        if not dst_img.exists():
            shutil.copy(src_img, dst_img)
        
        # Convert annotations to YOLO format
        yolo_annotations = []
        if img_id in img_annotations:
            for ann in img_annotations[img_id]:
                cat_id = ann['category_id']
                if cat_id not in categories:
                    continue
                
                class_id = categories[cat_id]
                bbox = ann['bbox']  # [x, y, width, height]
                
                # Convert to YOLO format (normalized center_x, center_y, width, height)
                x_center = (bbox[0] + bbox[2] / 2) / img_width
                y_center = (bbox[1] + bbox[3] / 2) / img_height
                width = bbox[2] / img_width
                height = bbox[3] / img_height
                
                # Ensure values are within bounds
                x_center = max(0, min(1, x_center))
                y_center = max(0, min(1, y_center))
                width = max(0, min(1, width))
                height = max(0, min(1, height))
                
                yolo_annotations.append(f"{class_id} {x_center:.6f} {y_center:.6f} {width:.6f} {height:.6f}")
        
        # Write label file
        with open(dst_label, 'w') as f:
            f.write('\n'.join(yolo_annotations))
    
    # Create data.yaml for YOLO
    data_yaml = {
        'path': str(output_dir.absolute()),
        'train': 'images/train',
        'val': 'images/val',
        'nc': len(categories),
        'names': category_names
    }
    
    yaml_path = output_dir / "data.yaml"
    with open(yaml_path, 'w') as f:
        for key, value in data_yaml.items():
            if key == 'names':
                f.write(f"{key}:\n")
                for idx, name in value.items():
                    f.write(f"  {idx}: '{name}'\n")
            else:
                f.write(f"{key}: {value}\n")
    
    logger.info(f"YOLO dataset created at {output_dir}")
    logger.info(f"data.yaml created at {yaml_path}")
    
    return yaml_path


def parse_args():
    parser = argparse.ArgumentParser(description='Train YOLO structure detection model')
    parser.add_argument('--coco-json', type=str,
                       default='data/real_datasets/coco_vehicles/vehicle_subset_500.json',
                       help='Path to COCO JSON annotations')
    parser.add_argument('--images-dir', type=str,
                       default='data/real_datasets/coco_vehicles/val2017',
                       help='Directory containing images')
    parser.add_argument('--output-dir', type=str,
                       default='data/real_datasets/coco_vehicles/yolo_format',
                       help='Output directory for YOLO format dataset')
    parser.add_argument('--model', type=str, default='yolov8m.pt',
                       help='YOLO model to use (n/s/m/l/x)')
    parser.add_argument('--epochs', type=int, default=50,
                       help='Number of training epochs')
    parser.add_argument('--batch', type=int, default=16,
                       help='Batch size')
    parser.add_argument('--imgsz', type=int, default=640,
                       help='Image size')
    parser.add_argument('--device', type=str, default='',
                       help='Device to use (e.g., 0 for GPU, cpu for CPU)')
    parser.add_argument('--project', type=str, default='training/structure/runs',
                       help='Project directory')
    parser.add_argument('--name', type=str, default='vehicle_detection',
                       help='Experiment name')
    parser.add_argument('--skip-conversion', action='store_true',
                       help='Skip COCO to YOLO conversion')
    return parser.parse_args()


def main():
    args = parse_args()
    
    print("=" * 70)
    print("PROVAX Structure AI - YOLOv8 Training")
    print("=" * 70)
    
    coco_json = Path(args.coco_json)
    images_dir = Path(args.images_dir)
    output_dir = Path(args.output_dir)
    
    # Convert COCO to YOLO format
    if not args.skip_conversion:
        logger.info("Step 1: Converting COCO format to YOLO format...")
        yaml_path = convert_coco_to_yolo(coco_json, images_dir, output_dir)
    else:
        yaml_path = output_dir / "data.yaml"
        if not yaml_path.exists():
            logger.error(f"data.yaml not found at {yaml_path}")
            logger.error("Run without --skip-conversion first")
            return
    
    logger.info(f"\nStep 2: Initializing YOLOv8 model ({args.model})...")
    model = YOLO(args.model)
    
    # Training configuration
    logger.info("\nStep 3: Starting training...")
    print("\nTraining Configuration:")
    print(f"  Model: {args.model}")
    print(f"  Epochs: {args.epochs}")
    print(f"  Batch size: {args.batch}")
    print(f"  Image size: {args.imgsz}")
    print(f"  Device: {args.device if args.device else 'auto'}")
    print(f"  Dataset: {yaml_path}")
    print("=" * 70)
    
    # Train the model
    results = model.train(
        data=str(yaml_path),
        epochs=args.epochs,
        batch=args.batch,
        imgsz=args.imgsz,
        device=args.device if args.device else None,
        project=args.project,
        name=args.name,
        patience=10,  # Early stopping
        save=True,
        save_period=10,  # Save checkpoint every 10 epochs
        cache=False,  # Don't cache images (saves RAM)
        workers=4,
        exist_ok=True,
        pretrained=True,
        optimizer='AdamW',
        verbose=True,
        seed=42,
        deterministic=True,
        single_cls=False,
        rect=False,  # Rectangular training
        cos_lr=True,  # Cosine learning rate scheduler
        close_mosaic=10,  # Disable mosaic augmentation in last 10 epochs
        amp=True,  # Automatic Mixed Precision
        fraction=1.0,  # Use 100% of data
        profile=False,
        freeze=None,
        lr0=0.01,
        lrf=0.01,
        momentum=0.937,
        weight_decay=0.0005,
        warmup_epochs=3.0,
        warmup_momentum=0.8,
        warmup_bias_lr=0.1,
        box=7.5,
        cls=0.5,
        dfl=1.5,
        pose=12.0,
        kobj=1.0,
        label_smoothing=0.0,
        nbs=64,
        hsv_h=0.015,
        hsv_s=0.7,
        hsv_v=0.4,
        degrees=0.0,
        translate=0.1,
        scale=0.5,
        shear=0.0,
        perspective=0.0,
        flipud=0.0,
        fliplr=0.5,
        mosaic=1.0,
        mixup=0.0,
        copy_paste=0.0
    )
    
    print("\n" + "=" * 70)
    print("Training Complete!")
    print("=" * 70)
    print(f"\nBest model saved to: {args.project}/{args.name}/weights/best.pt")
    print(f"Last model saved to: {args.project}/{args.name}/weights/last.pt")
    print(f"Training results: {args.project}/{args.name}/")
    
    # Validate the model
    logger.info("\nStep 4: Validating model...")
    metrics = model.val()
    
    print("\nValidation Metrics:")
    print(f"  mAP50: {metrics.box.map50:.4f}")
    print(f"  mAP50-95: {metrics.box.map:.4f}")
    print(f"  Precision: {metrics.box.mp:.4f}")
    print(f"  Recall: {metrics.box.mr:.4f}")
    
    # Copy best model to service directory
    best_model = Path(args.project) / args.name / "weights" / "best.pt"
    service_model = Path("services/structure_ai/artifacts/model_weights.pt")
    service_model.parent.mkdir(parents=True, exist_ok=True)
    
    if best_model.exists():
        shutil.copy(best_model, service_model)
        logger.info(f"\n✓ Model copied to service directory: {service_model}")
    
    print("\n" + "=" * 70)
    print("Next Steps:")
    print("  1. Review training results in:", f"{args.project}/{args.name}/")
    print("  2. Test model: python -c \"from ultralytics import YOLO; model = YOLO('{}'); model.predict('test.jpg')\"".format(best_model))
    print("  3. Deploy service: docker-compose up -d structure_ai")
    print("  4. Test API: curl -X POST http://localhost:8001/api/v1/predict -F 'file=@test.jpg'")
    print("=" * 70)


if __name__ == '__main__':
    main()
