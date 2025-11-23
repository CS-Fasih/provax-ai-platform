#!/usr/bin/env python3
"""
Download real automotive datasets from open sources.
Includes vehicle inspection, damage detection, and component datasets.
"""

import os
import sys
import json
import requests
import zipfile
import tarfile
from pathlib import Path
from tqdm import tqdm
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Dataset configurations
DATASETS = {
    # Car damage detection dataset from RoboFlow
    "car_damage": {
        "name": "Car Damage Detection",
        "url": "https://universe.roboflow.com/ds/1UTRZ8iuRF?key=WktzqAI7nO",
        "type": "roboflow",
        "format": "coco",
        "target_dir": "car_damage",
        "description": "Vehicle damage detection with bounding boxes (dents, scratches, etc.)"
    },
    
    # Vehicle parts dataset from Kaggle (via API)
    "vehicle_parts": {
        "name": "Vehicle Parts Detection",
        "type": "kaggle",
        "dataset": "andrewmvd/car-plate-detection",
        "format": "voc",
        "target_dir": "vehicle_parts",
        "description": "Vehicle parts and components"
    },
    
    # VGG Vehicle Dataset (more general, for classification)
    "vgg_vehicles": {
        "name": "VGG Vehicle Dataset",
        "url": "https://www.robots.ox.ac.uk/~vgg/data/vehicles/",
        "type": "vgg",
        "format": "images",
        "target_dir": "vgg_vehicles",
        "description": "Large-scale vehicle classification dataset"
    }
}


def download_file(url: str, dest_path: Path, desc: str = "Downloading"):
    """Download file with progress bar."""
    try:
        response = requests.get(url, stream=True)
        response.raise_for_status()
        
        total_size = int(response.headers.get('content-length', 0))
        
        with open(dest_path, 'wb') as f, tqdm(
            desc=desc,
            total=total_size,
            unit='iB',
            unit_scale=True,
            unit_divisor=1024,
        ) as pbar:
            for data in response.iter_content(chunk_size=1024):
                size = f.write(data)
                pbar.update(size)
        
        return True
    except Exception as e:
        logger.error(f"Failed to download {url}: {e}")
        return False


def download_roboflow_dataset(config: dict, base_dir: Path):
    """Download dataset from RoboFlow Universe."""
    logger.info(f"Downloading {config['name']} from RoboFlow...")
    
    target_dir = base_dir / config['target_dir']
    target_dir.mkdir(parents=True, exist_ok=True)
    
    # Note: RoboFlow datasets require API key or direct download link
    logger.warning("RoboFlow datasets require manual download or API key.")
    logger.info("Please visit: https://universe.roboflow.com/")
    logger.info("Search for 'car damage detection' or 'vehicle inspection'")
    logger.info(f"Download to: {target_dir}")
    
    return False


def download_coco_sample():
    """Download COCO sample images for vehicle/car categories."""
    logger.info("Downloading COCO sample data...")
    
    # COCO 2017 validation images (~778MB)
    base_url = "http://images.cocodataset.org/zips/val2017.zip"
    annotations_url = "http://images.cocodataset.org/annotations/annotations_trainval2017.zip"
    
    data_dir = Path("data/real_datasets/coco_vehicles")
    data_dir.mkdir(parents=True, exist_ok=True)
    
    # Download validation images
    images_zip = data_dir / "val2017.zip"
    if not images_zip.exists():
        logger.info("Downloading COCO validation images (~778MB)...")
        if download_file(base_url, images_zip, "COCO Images"):
            logger.info(f"Extracting images...")
            with zipfile.ZipFile(images_zip, 'r') as zip_ref:
                zip_ref.extractall(data_dir)
    
    # Download annotations
    annotations_zip = data_dir / "annotations.zip"
    if not annotations_zip.exists():
        logger.info("Downloading COCO annotations (241MB)...")
        if download_file(annotations_url, annotations_zip, "COCO Annotations"):
            logger.info(f"Extracting annotations...")
            with zipfile.ZipFile(annotations_zip, 'r') as zip_ref:
                zip_ref.extractall(data_dir)
    
    # Filter for vehicle categories
    filter_coco_vehicles(data_dir)
    
    return True


def filter_coco_vehicles(data_dir: Path):
    """Filter COCO dataset for vehicle-related categories."""
    logger.info("Filtering COCO for vehicle categories...")
    
    annotations_file = data_dir / "annotations" / "instances_val2017.json"
    if not annotations_file.exists():
        logger.warning("COCO annotations not found")
        return
    
    with open(annotations_file, 'r') as f:
        coco_data = json.load(f)
    
    # Vehicle categories in COCO
    vehicle_categories = ['car', 'truck', 'bus', 'motorcycle', 'bicycle']
    
    # Get category IDs
    category_ids = [
        cat['id'] for cat in coco_data['categories']
        if cat['name'] in vehicle_categories
    ]
    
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
    
    # Save filtered dataset
    filtered_data = {
        'images': filtered_images[:200],  # Limit to 200 images for demo
        'annotations': [
            ann for ann in filtered_annotations
            if ann['image_id'] in [img['id'] for img in filtered_images[:200]]
        ],
        'categories': [
            cat for cat in coco_data['categories']
            if cat['id'] in category_ids
        ]
    }
    
    output_file = data_dir / "vehicle_subset.json"
    with open(output_file, 'w') as f:
        json.dump(filtered_data, f)
    
    logger.info(f"Filtered {len(filtered_images[:200])} vehicle images")
    logger.info(f"Saved to: {output_file}")


def download_stanford_cars():
    """Download Stanford Cars dataset."""
    logger.info("Stanford Cars Dataset information:")
    logger.info("  URL: http://ai.stanford.edu/~jkrause/cars/car_dataset.html")
    logger.info("  Images: 16,185 images of 196 car classes")
    logger.info("  Note: Manual download required due to terms of use")
    logger.info("  Download 'cars_train.tgz' and 'cars_test.tgz'")
    logger.info("  Extract to: data/real_datasets/stanford_cars/")
    

def download_sample_datasets():
    """Download small sample datasets for immediate testing."""
    logger.info("Downloading sample automotive images from Unsplash...")
    
    # Create sample directory
    sample_dir = Path("data/real_datasets/sample_images")
    sample_dir.mkdir(parents=True, exist_ok=True)
    
    # Sample automotive images (using Unsplash API - free)
    sample_urls = [
        "https://source.unsplash.com/800x600/?car,damage",
        "https://source.unsplash.com/800x600/?car,inspection",
        "https://source.unsplash.com/800x600/?car,paint",
        "https://source.unsplash.com/800x600/?car,interior",
        "https://source.unsplash.com/800x600/?car,windshield",
        "https://source.unsplash.com/800x600/?vehicle,body",
        "https://source.unsplash.com/800x600/?automobile,detail",
        "https://source.unsplash.com/800x600/?car,scratch",
    ]
    
    for idx, url in enumerate(sample_urls):
        dest = sample_dir / f"sample_{idx:03d}.jpg"
        if not dest.exists():
            logger.info(f"Downloading sample image {idx+1}/{len(sample_urls)}...")
            download_file(url, dest, f"Sample {idx+1}")
    
    logger.info(f"Downloaded {len(sample_urls)} sample images to {sample_dir}")
    return sample_dir


def main():
    """Main download script."""
    print("=" * 70)
    print("PROVAX - Real Automotive Dataset Downloader")
    print("=" * 70)
    
    base_dir = Path("data/real_datasets")
    base_dir.mkdir(parents=True, exist_ok=True)
    
    print("\nAvailable Datasets:")
    print("1. COCO Vehicles (Free, ~1.2GB) - Recommended for quick start")
    print("2. Stanford Cars (Manual download, 1.8GB)")
    print("3. Sample Images from Unsplash (Free, ~5MB) - For immediate testing")
    print("4. RoboFlow Car Damage (Requires account)")
    
    choice = input("\nSelect dataset to download (1-4, or 'all' for samples): ").strip()
    
    if choice == '1':
        download_coco_sample()
    elif choice == '2':
        download_stanford_cars()
    elif choice == '3' or choice.lower() == 'all':
        download_sample_datasets()
    elif choice == '4':
        logger.info("RoboFlow datasets:")
        logger.info("  1. Visit https://universe.roboflow.com/")
        logger.info("  2. Search for 'car damage', 'vehicle inspection'")
        logger.info("  3. Export in COCO format")
        logger.info("  4. Download and extract to data/real_datasets/")
    else:
        logger.info("Invalid choice. Running sample download...")
        download_sample_datasets()
    
    print("\n" + "=" * 70)
    print("Download complete!")
    print("=" * 70)
    print("\nNext steps:")
    print("1. Review downloaded data in data/real_datasets/")
    print("2. Run: python scripts/prepare_training_data.py")
    print("3. Start training: python training/structure/train.py")
    print("=" * 70)


if __name__ == "__main__":
    main()
