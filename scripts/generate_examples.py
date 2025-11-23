"""
Example script to generate demonstration artifacts for validation.
Creates example JSON, PDF, and QR code outputs for manual review.
"""

import os
import sys
import json
import argparse
from pathlib import Path
import numpy as np
import cv2
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from shared.schemas import (
    InspectionResponse, InspectionStatus, ModuleType, VerdictType,
    InspectionSummary, InspectionDetails, Segmentation, Finding, CheckItem, CheckStatus
)
from shared.pdf_generator import generate_inspection_pdf
from shared.qr_generator import generate_inspection_qr
from shared.storage import get_storage_client


def create_structure_example():
    """Create example Structure AI output."""
    response = InspectionResponse(
        module=ModuleType.STRUCTURE,
        vehicle_id="EXAMPLE-STR-001",
        job_id="example-structure-001",
        timestamp=datetime.utcnow(),
        status=InspectionStatus.DONE,
        summary=InspectionSummary(
            global_VIS=78.5,
            module_score=78.5,
            verdict=VerdictType.NEEDS_REPAIR,
            confidence=0.89
        ),
        details=InspectionDetails(
            segmentations=[
                Segmentation(label="chassis_rail", bbox=[100, 200, 150, 80], score=0.92),
                Segmentation(label="rust_spot", bbox=[450, 320, 60, 45], score=0.85)
            ],
            findings=[
                Finding(
                    code="STR001",
                    desc="Rust spot detected on chassis rail",
                    severity="medium",
                    confidence=0.85,
                    bbox=[450, 320, 60, 45]
                ),
                Finding(
                    code="STR002",
                    desc="Minor dent on body panel",
                    severity="low",
                    confidence=0.78
                )
            ],
            extra={
                "num_detections": 2,
                "anomaly_count": 2,
                "severity_distribution": {"rust_spot": 1, "dent": 1}
            }
        ),
        report_pdf_url="https://example.com/reports/example-structure-001.pdf",
        report_qr_code_url="https://example.com/qr/example-structure-001.png",
        model_version="v1.0.0",
        git_commit="abc123def"
    )
    return response


def create_paint_example():
    """Create example Paint AI output."""
    response = InspectionResponse(
        module=ModuleType.PAINT,
        vehicle_id="EXAMPLE-PAINT-001",
        job_id="example-paint-001",
        timestamp=datetime.utcnow(),
        status=InspectionStatus.DONE,
        summary=InspectionSummary(
            global_VIS=85.2,
            module_score=85.2,
            verdict=VerdictType.APPROVED,
            confidence=0.91
        ),
        details=InspectionDetails(
            heatmap_url="https://example.com/heatmaps/example-paint-001.jpg",
            findings=[
                Finding(
                    code="PAINT001",
                    desc="Paint condition: original",
                    severity="low",
                    confidence=0.91
                )
            ],
            extra={
                "detected_condition": "original",
                "detection_confidence": 0.91,
                "base_score": 95
            }
        ),
        report_pdf_url="https://example.com/reports/example-paint-001.pdf",
        report_qr_code_url="https://example.com/qr/example-paint-001.png",
        model_version="v1.0.0",
        git_commit="abc123def"
    )
    return response


def create_glass_example():
    """Create example Glass AI output."""
    response = InspectionResponse(
        module=ModuleType.GLASS,
        vehicle_id="EXAMPLE-GLASS-001",
        job_id="example-glass-001",
        timestamp=datetime.utcnow(),
        status=InspectionStatus.DONE,
        summary=InspectionSummary(
            global_VIS=92.0,
            module_score=92.0,
            verdict=VerdictType.APPROVED,
            confidence=0.88
        ),
        details=InspectionDetails(
            segmentations=[
                Segmentation(label="microcrack", bbox=[320, 180, 15, 8], score=0.75)
            ],
            findings=[
                Finding(
                    code="GLS001",
                    desc="Microcrack detected",
                    severity="low",
                    confidence=0.75,
                    bbox=[320, 180, 15, 8]
                )
            ],
            extra={
                "num_defects": 1,
                "severity": "low",
                "defect_distribution": {"microcrack": 1}
            }
        ),
        report_pdf_url="https://example.com/reports/example-glass-001.pdf",
        report_qr_code_url="https://example.com/qr/example-glass-001.png",
        model_version="v1.0.0",
        git_commit="abc123def"
    )
    return response


def create_interior_example():
    """Create example Interior AI output."""
    response = InspectionResponse(
        module=ModuleType.INTERIOR,
        vehicle_id="EXAMPLE-INT-001",
        job_id="example-interior-001",
        timestamp=datetime.utcnow(),
        status=InspectionStatus.DONE,
        summary=InspectionSummary(
            global_VIS=88.0,
            module_score=88.0,
            verdict=VerdictType.APPROVED,
            confidence=0.86
        ),
        details=InspectionDetails(
            checks=[
                CheckItem(item="dashboard", status=CheckStatus.OK, confidence=0.95),
                CheckItem(item="steering_wheel", status=CheckStatus.OK, confidence=0.92),
                CheckItem(item="seats_front", status=CheckStatus.OK, confidence=0.88),
                CheckItem(item="headlight", status=CheckStatus.OK, confidence=0.90),
                CheckItem(item="taillight", status=CheckStatus.FAULT, notes="Dim light detected", confidence=0.75)
            ],
            extra={
                "total_items": 5,
                "ok_count": 4,
                "fault_count": 1,
                "missing_count": 0
            }
        ),
        report_pdf_url="https://example.com/reports/example-interior-001.pdf",
        report_qr_code_url="https://example.com/qr/example-interior-001.png",
        model_version="v1.0.0",
        git_commit="abc123def"
    )
    return response


def generate_sample_image(module: str) -> str:
    """Generate a simple sample image for the module."""
    img = np.ones((480, 640, 3), dtype=np.uint8) * 200
    
    # Add module-specific content
    if module == "structure":
        cv2.rectangle(img, (50, 50), (590, 100), (80, 80, 80), -1)
        cv2.putText(img, "CHASSIS SAMPLE", (150, 85), cv2.FONT_HERSHEY_SIMPLEX, 1, (200, 200, 200), 2)
    elif module == "paint":
        cv2.rectangle(img, (100, 100), (540, 380), (60, 100, 180), -1)
        cv2.putText(img, "PAINT SAMPLE", (180, 250), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    elif module == "glass":
        cv2.ellipse(img, (320, 240), (200, 150), 0, 0, 360, (150, 180, 200), -1)
        cv2.putText(img, "GLASS SAMPLE", (200, 250), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    elif module == "interior":
        cv2.rectangle(img, (150, 100), (490, 380), (100, 80, 60), -1)
        cv2.putText(img, "INTERIOR SAMPLE", (160, 250), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    
    # Save image
    output_path = f"./artifacts/examples/{module}_sample.jpg"
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    cv2.imwrite(output_path, img)
    
    return output_path


def main():
    parser = argparse.ArgumentParser(description='Generate example artifacts')
    parser.add_argument('--all-modules', action='store_true', help='Generate for all modules')
    parser.add_argument('--module', type=str, choices=['structure', 'paint', 'glass', 'interior'],
                       help='Generate for specific module')
    args = parser.parse_args()
    
    modules_to_generate = []
    if args.all_modules:
        modules_to_generate = ['structure', 'paint', 'glass', 'interior']
    elif args.module:
        modules_to_generate = [args.module]
    else:
        print("Please specify --all-modules or --module <name>")
        return
    
    print("=" * 60)
    print("PROVAX Example Artifact Generator")
    print("=" * 60)
    
    # Create examples directory
    examples_dir = Path("./artifacts/examples")
    examples_dir.mkdir(parents=True, exist_ok=True)
    
    generators = {
        'structure': create_structure_example,
        'paint': create_paint_example,
        'glass': create_glass_example,
        'interior': create_interior_example
    }
    
    for module in modules_to_generate:
        print(f"\n→ Generating {module} example artifacts...")
        
        # Create response object
        response = generators[module]()
        
        # Save JSON
        json_path = examples_dir / f"{module}_example.json"
        with open(json_path, 'w') as f:
            json.dump(response.model_dump(mode='json'), f, indent=2, default=str)
        print(f"  ✓ JSON: {json_path}")
        
        # Generate sample image
        img_path = generate_sample_image(module)
        print(f"  ✓ Image: {img_path}")
        
        # Generate PDF
        pdf_path = examples_dir / f"{module}_example.pdf"
        generate_inspection_pdf(response, str(pdf_path), [img_path])
        print(f"  ✓ PDF: {pdf_path}")
        
        # Generate QR code (using example URL)
        qr_path = generate_inspection_qr(
            f"https://example.com/reports/{response.job_id}.pdf",
            response.job_id,
            output_dir=str(examples_dir)
        )
        print(f"  ✓ QR Code: {qr_path}")
    
    print("\n" + "=" * 60)
    print("✓ Example artifacts generated successfully!")
    print("=" * 60)
    print(f"\nOutput directory: {examples_dir.absolute()}")
    print("\nGenerated files:")
    for module in modules_to_generate:
        print(f"  - {module}_example.json")
        print(f"  - {module}_example.pdf")
        print(f"  - {module}_sample.jpg")
        print(f"  - example-{module}-001_qr.png")
    
    print("\nUse these artifacts to validate:")
    print("  1. JSON schema compliance")
    print("  2. PDF report format and content")
    print("  3. QR code generation and scanning")
    print("  4. Overall output quality")


if __name__ == '__main__':
    main()
