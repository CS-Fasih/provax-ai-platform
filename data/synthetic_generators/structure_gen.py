"""
Synthetic data generator for structure module.
Generates simulated vehicle chassis images with synthetic defects.
"""

import os
import sys
import numpy as np
import cv2
import json
from pathlib import Path
import argparse
from tqdm import tqdm
import random

# Add shapes and patterns for synthetic chassis
def generate_chassis_base(width=1024, height=768):
    """Generate base chassis/frame structure."""
    img = np.ones((height, width, 3), dtype=np.uint8) * 200
    
    # Add metallic texture
    noise = np.random.normal(0, 10, (height, width))
    for c in range(3):
        img[:, :, c] = np.clip(img[:, :, c] + noise, 0, 255)
    
    # Draw frame members (rectangular tubes)
    cv2.rectangle(img, (100, 100), (width-100, 150), (80, 80, 80), -1)
    cv2.rectangle(img, (100, height-150), (width-100, height-100), (80, 80, 80), -1)
    cv2.rectangle(img, (100, 100), (150, height-100), (80, 80, 80), -1)
    cv2.rectangle(img, (width-150, 100), (width-100, height-100), (80, 80, 80), -1)
    
    # Add weld seams
    for x in range(150, width-150, 200):
        cv2.line(img, (x, 100), (x, height-100), (120, 120, 130), 3)
    
    return img


def add_rust(img, num_spots=3):
    """Add rust spots to image."""
    annotations = []
    h, w = img.shape[:2]
    
    for _ in range(num_spots):
        # Random location
        x = random.randint(50, w - 150)
        y = random.randint(50, h - 150)
        size = random.randint(30, 100)
        
        # Draw rust
        color = (20, 60, 140)  # Rust color (BGR)
        cv2.ellipse(img, (x, y), (size, size//2), 0, 0, 360, color, -1)
        
        # Add texture
        mask = np.zeros((h, w), dtype=np.uint8)
        cv2.ellipse(mask, (x, y), (size, size//2), 0, 0, 360, 255, -1)
        noise = np.random.randint(0, 50, (h, w, 3), dtype=np.uint8)
        img = np.where(mask[..., None] > 0, np.clip(img + noise, 0, 255), img)
        
        annotations.append({
            'category_id': 6,  # rust_spot
            'bbox': [x - size, y - size//2, size*2, size],
            'area': size * size * 2,
            'iscrowd': 0
        })
    
    return img, annotations


def add_dents(img, num_dents=2):
    """Add dents/deformations."""
    annotations = []
    h, w = img.shape[:2]
    
    for _ in range(num_dents):
        x = random.randint(100, w - 100)
        y = random.randint(100, h - 100)
        size = random.randint(40, 80)
        
        # Create dent shadow
        cv2.ellipse(img, (x, y), (size, size), 0, 0, 360, (50, 50, 50), -1)
        cv2.ellipse(img, (x-10, y-10), (size-10, size-10), 0, 0, 360, (150, 150, 150), -1)
        
        annotations.append({
            'category_id': 7,  # dent
            'bbox': [x - size, y - size, size*2, size*2],
            'area': size * size * 4,
            'iscrowd': 0
        })
    
    return img, annotations


def add_cracks(img, num_cracks=2):
    """Add cracks."""
    annotations = []
    h, w = img.shape[:2]
    
    for _ in range(num_cracks):
        x_start = random.randint(100, w - 100)
        y_start = random.randint(100, h - 100)
        
        # Generate crack path
        points = [(x_start, y_start)]
        x, y = x_start, y_start
        
        for _ in range(random.randint(5, 15)):
            x += random.randint(-30, 30)
            y += random.randint(-30, 30)
            x = np.clip(x, 50, w - 50)
            y = np.clip(y, 50, h - 50)
            points.append((x, y))
        
        # Draw crack
        for i in range(len(points) - 1):
            cv2.line(img, points[i], points[i+1], (30, 30, 30), 2)
        
        # Bounding box
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        bbox = [min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)]
        
        annotations.append({
            'category_id': 8,  # crack
            'bbox': bbox,
            'area': bbox[2] * bbox[3],
            'iscrowd': 0
        })
    
    return img, annotations


def generate_sample(output_dir, sample_id, defect_type='mixed'):
    """Generate one synthetic sample."""
    img = generate_chassis_base()
    annotations = []
    
    if defect_type == 'rust' or defect_type == 'mixed':
        img, rust_ann = add_rust(img, num_spots=random.randint(1, 4))
        annotations.extend(rust_ann)
    
    if defect_type == 'dent' or defect_type == 'mixed':
        img, dent_ann = add_dents(img, num_dents=random.randint(1, 3))
        annotations.extend(dent_ann)
    
    if defect_type == 'crack' or defect_type == 'mixed':
        img, crack_ann = add_cracks(img, num_cracks=random.randint(1, 2))
        annotations.extend(crack_ann)
    
    # Save image
    img_path = os.path.join(output_dir, 'images', f'sample_{sample_id:05d}.jpg')
    cv2.imwrite(img_path, img)
    
    return {
        'id': sample_id,
        'file_name': f'sample_{sample_id:05d}.jpg',
        'width': img.shape[1],
        'height': img.shape[0],
        'annotations': annotations
    }


def main():
    parser = argparse.ArgumentParser(description='Generate synthetic structural data')
    parser.add_argument('--num-samples', type=int, default=500, help='Number of samples')
    parser.add_argument('--output-dir', type=str, default='./data/structure/synthetic', 
                       help='Output directory')
    args = parser.parse_args()
    
    # Create directories
    output_dir = Path(args.output_dir)
    (output_dir / 'images').mkdir(parents=True, exist_ok=True)
    (output_dir / 'annotations').mkdir(parents=True, exist_ok=True)
    
    print(f"Generating {args.num_samples} synthetic chassis images...")
    
    # Generate samples
    dataset = {
        'images': [],
        'annotations': [],
        'categories': [
            {'id': 0, 'name': 'background'},
            {'id': 1, 'name': 'chassis_rail'},
            {'id': 2, 'name': 'body_panel'},
            {'id': 3, 'name': 'weld_seam'},
            {'id': 4, 'name': 'frame_member'},
            {'id': 5, 'name': 'suspension_mount'},
            {'id': 6, 'name': 'rust_spot'},
            {'id': 7, 'name': 'dent'},
            {'id': 8, 'name': 'crack'},
            {'id': 9, 'name': 'corrosion'}
        ]
    }
    
    annotation_id = 0
    defect_types = ['rust', 'dent', 'crack', 'mixed', 'mixed']
    
    for i in tqdm(range(args.num_samples)):
        defect = random.choice(defect_types)
        sample = generate_sample(str(output_dir), i, defect)
        
        # Add to dataset
        dataset['images'].append({
            'id': sample['id'],
            'file_name': sample['file_name'],
            'width': sample['width'],
            'height': sample['height']
        })
        
        # Add annotations
        for ann in sample['annotations']:
            ann['id'] = annotation_id
            ann['image_id'] = sample['id']
            dataset['annotations'].append(ann)
            annotation_id += 1
    
    # Convert numpy types to Python native types for JSON serialization
    def convert_to_native(obj):
        if isinstance(obj, np.integer):
            return int(obj)
        elif isinstance(obj, np.floating):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, dict):
            return {k: convert_to_native(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [convert_to_native(item) for item in obj]
        return obj
    
    dataset_clean = convert_to_native(dataset)
    
    # Save COCO format annotations
    with open(output_dir / 'annotations' / 'instances.json', 'w') as f:
        json.dump(dataset_clean, f, indent=2)
    
    print(f"✓ Generated {args.num_samples} samples")
    print(f"✓ Total annotations: {annotation_id}")
    print(f"✓ Saved to {output_dir}")
    print(f"\nSplit suggestions:")
    print(f"  Train: 0-{int(args.num_samples*0.7)}")
    print(f"  Val:   {int(args.num_samples*0.7)}-{int(args.num_samples*0.85)}")
    print(f"  Test:  {int(args.num_samples*0.85)}-{args.num_samples}")


if __name__ == '__main__':
    main()
