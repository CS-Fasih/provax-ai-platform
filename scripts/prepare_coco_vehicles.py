#!/usr/bin/env python3
"""
Prepare COCO dataset by filtering for vehicle categories and organizing for training.
"""

import json
import shutil
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def filter_coco_vehicles(data_dir: Path):
    """Filter COCO dataset for vehicle-related categories."""
    logger.info("Filtering COCO for vehicle categories...")
    
    annotations_file = data_dir / "annotations" / "instances_val2017.json"
    if not annotations_file.exists():
        logger.error(f"Annotations not found at {annotations_file}")
        return False
    
    logger.info("Loading COCO annotations...")
    with open(annotations_file, 'r') as f:
        coco_data = json.load(f)
    
    # Vehicle categories in COCO
    vehicle_categories = ['car', 'truck', 'bus', 'motorcycle', 'bicycle']
    
    logger.info(f"Total images: {len(coco_data['images'])}")
    logger.info(f"Total annotations: {len(coco_data['annotations'])}")
    
    # Get category IDs
    category_ids = [
        cat['id'] for cat in coco_data['categories']
        if cat['name'] in vehicle_categories
    ]
    
    logger.info(f"Vehicle category IDs: {category_ids}")
    
    # Filter images with vehicles
    vehicle_image_ids = set()
    filtered_annotations = []
    
    for ann in coco_data['annotations']:
        if ann['category_id'] in category_ids:
            vehicle_image_ids.add(ann['image_id'])
            filtered_annotations.append(ann)
    
    filtered_images = [
        img for img in coco_data['images']
        if img['id'] in vehicle_image_ids
    ]
    
    logger.info(f"Found {len(filtered_images)} images with vehicles")
    logger.info(f"Found {len(filtered_annotations)} vehicle annotations")
    
    # Save filtered dataset (all vehicle images)
    filtered_data = {
        'images': filtered_images,
        'annotations': filtered_annotations,
        'categories': [
            cat for cat in coco_data['categories']
            if cat['id'] in category_ids
        ]
    }
    
    output_file = data_dir / "vehicle_annotations.json"
    with open(output_file, 'w') as f:
        json.dump(filtered_data, f, indent=2)
    
    logger.info(f"Saved filtered annotations to: {output_file}")
    
    # Also create a smaller subset for quick testing
    subset_size = 500
    subset_data = {
        'images': filtered_images[:subset_size],
        'annotations': [
            ann for ann in filtered_annotations
            if ann['image_id'] in [img['id'] for img in filtered_images[:subset_size]]
        ],
        'categories': filtered_data['categories']
    }
    
    subset_file = data_dir / "vehicle_subset_500.json"
    with open(subset_file, 'w') as f:
        json.dump(subset_data, f, indent=2)
    
    logger.info(f"Saved subset ({subset_size} images) to: {subset_file}")
    
    return True


def create_dataset_structure():
    """Create organized dataset structure for training."""
    logger.info("Creating dataset structure...")
    
    base_dir = Path("data/real_datasets/coco_vehicles")
    
    # Create directories for organized data
    dirs = [
        "organized/images/train",
        "organized/images/val",
        "organized/labels/train",
        "organized/labels/val",
    ]
    
    for dir_path in dirs:
        (base_dir / dir_path).mkdir(parents=True, exist_ok=True)
    
    logger.info("Dataset structure created")
    return True


def main():
    """Main preparation script."""
    print("=" * 70)
    print("PROVAX - COCO Vehicle Dataset Preparation")
    print("=" * 70)
    
    data_dir = Path("data/real_datasets/coco_vehicles")
    
    # Check if annotations exist
    if not (data_dir / "annotations" / "instances_val2017.json").exists():
        logger.error("COCO annotations not found!")
        logger.error("Please run: python scripts/download_datasets.py")
        return 1
    
    # Filter for vehicles
    if not filter_coco_vehicles(data_dir):
        logger.error("Failed to filter COCO dataset")
        return 1
    
    # Create dataset structure
    create_dataset_structure()
    
    print("\n" + "=" * 70)
    print("Dataset preparation complete!")
    print("=" * 70)
    print(f"\nVehicle annotations: {data_dir}/vehicle_annotations.json")
    print(f"Quick test subset: {data_dir}/vehicle_subset_500.json")
    print("\nNext steps:")
    print("1. Review filtered data")
    print("2. Run: python training/structure/train.py")
    print("=" * 70)
    
    return 0


if __name__ == "__main__":
    exit(main())
