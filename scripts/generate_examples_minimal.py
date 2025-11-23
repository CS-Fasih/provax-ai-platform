#!/usr/bin/env python3
"""
Minimal example artifact generator - works without full dependencies.
Generates example JSON responses to validate schema compliance.
"""

import json
from datetime import datetime
from pathlib import Path

# Minimal schema definitions (no Pydantic required)
def create_structure_example():
    """Create example Structure AI output."""
    return {
        "module": "STRUCTURE",
        "vehicle_id": "EXAMPLE-STR-001",
        "job_id": "example-structure-001",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "status": "done",
        "summary": {
            "global_VIS": 78.5,
            "module_score": 78.5,
            "verdict": "needs_repair",
            "confidence": 0.89
        },
        "details": {
            "segmentations": [
                {
                    "label": "chassis_rail",
                    "bbox": [100, 200, 150, 80],
                    "score": 0.92
                },
                {
                    "label": "rust_spot",
                    "bbox": [450, 320, 60, 45],
                    "score": 0.85
                }
            ],
            "findings": [
                {
                    "code": "STR001",
                    "desc": "Rust spot detected on chassis rail",
                    "severity": "medium",
                    "confidence": 0.85,
                    "bbox": [450, 320, 60, 45]
                },
                {
                    "code": "STR002",
                    "desc": "Minor dent on body panel",
                    "severity": "low",
                    "confidence": 0.78
                }
            ],
            "extra": {
                "num_detections": 2,
                "anomaly_count": 2,
                "severity_distribution": {"rust_spot": 1, "dent": 1}
            }
        },
        "report_pdf_url": "https://storage.example.com/reports/example-structure-001.pdf",
        "report_qr_code_url": "https://storage.example.com/qr/example-structure-001.png",
        "model_version": "v1.0.0",
        "git_commit": "abc123def"
    }


def create_paint_example():
    """Create example Paint AI output."""
    return {
        "module": "PAINT",
        "vehicle_id": "EXAMPLE-PAINT-001",
        "job_id": "example-paint-001",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "status": "done",
        "summary": {
            "global_VIS": 85.2,
            "module_score": 85.2,
            "verdict": "approved",
            "confidence": 0.91
        },
        "details": {
            "heatmap_url": "https://storage.example.com/heatmaps/example-paint-001.jpg",
            "findings": [
                {
                    "code": "PAINT001",
                    "desc": "Paint condition: original",
                    "severity": "info",
                    "confidence": 0.91
                }
            ],
            "extra": {
                "detected_condition": "original",
                "detection_confidence": 0.91,
                "base_score": 95
            }
        },
        "report_pdf_url": "https://storage.example.com/reports/example-paint-001.pdf",
        "report_qr_code_url": "https://storage.example.com/qr/example-paint-001.png",
        "model_version": "v1.0.0",
        "git_commit": "abc123def"
    }


def create_glass_example():
    """Create example Glass AI output."""
    return {
        "module": "GLASS",
        "vehicle_id": "EXAMPLE-GLASS-001",
        "job_id": "example-glass-001",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "status": "done",
        "summary": {
            "global_VIS": 92.0,
            "module_score": 92.0,
            "verdict": "approved",
            "confidence": 0.88
        },
        "details": {
            "segmentations": [
                {
                    "label": "microcrack",
                    "bbox": [320, 180, 15, 8],
                    "score": 0.75
                }
            ],
            "findings": [
                {
                    "code": "GLS001",
                    "desc": "Microcrack detected",
                    "severity": "low",
                    "confidence": 0.75,
                    "bbox": [320, 180, 15, 8]
                }
            ],
            "extra": {
                "num_defects": 1,
                "severity": "low",
                "defect_distribution": {"microcrack": 1}
            }
        },
        "report_pdf_url": "https://storage.example.com/reports/example-glass-001.pdf",
        "report_qr_code_url": "https://storage.example.com/qr/example-glass-001.png",
        "model_version": "v1.0.0",
        "git_commit": "abc123def"
    }


def create_interior_example():
    """Create example Interior AI output."""
    return {
        "module": "INTERIOR",
        "vehicle_id": "EXAMPLE-INT-001",
        "job_id": "example-interior-001",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "status": "done",
        "summary": {
            "global_VIS": 88.0,
            "module_score": 88.0,
            "verdict": "approved",
            "confidence": 0.86
        },
        "details": {
            "checks": [
                {"item": "dashboard", "status": "ok", "confidence": 0.95},
                {"item": "steering_wheel", "status": "ok", "confidence": 0.92},
                {"item": "seats_front", "status": "ok", "confidence": 0.88},
                {"item": "headlight", "status": "ok", "confidence": 0.90},
                {
                    "item": "taillight",
                    "status": "fault",
                    "notes": "Dim light detected",
                    "confidence": 0.75
                }
            ],
            "extra": {
                "total_items": 5,
                "ok_count": 4,
                "fault_count": 1,
                "missing_count": 0
            }
        },
        "report_pdf_url": "https://storage.example.com/reports/example-interior-001.pdf",
        "report_qr_code_url": "https://storage.example.com/qr/example-interior-001.png",
        "model_version": "v1.0.0",
        "git_commit": "abc123def"
    }


def main():
    print("=" * 70)
    print("PROVAX Example JSON Generator (Minimal - No Dependencies Required)")
    print("=" * 70)
    
    # Create output directory
    output_dir = Path("./artifacts/examples")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    generators = {
        'structure': create_structure_example,
        'paint': create_paint_example,
        'glass': create_glass_example,
        'interior': create_interior_example
    }
    
    print("\nGenerating example JSON responses...\n")
    
    for module, generator in generators.items():
        print(f"→ Generating {module.upper()} example...")
        
        # Create response
        response = generator()
        
        # Save JSON with pretty formatting
        json_path = output_dir / f"{module}_example.json"
        with open(json_path, 'w') as f:
            json.dump(response, f, indent=2)
        
        print(f"  ✓ {json_path}")
    
    print("\n" + "=" * 70)
    print("✓ Example JSON files generated successfully!")
    print("=" * 70)
    print(f"\nOutput directory: {output_dir.absolute()}")
    print("\nGenerated files:")
    for module in generators.keys():
        print(f"  - {module}_example.json")
    
    print("\n" + "=" * 70)
    print("Validation Steps:")
    print("=" * 70)
    print("\n1. View example JSON:")
    print("   cat artifacts/examples/structure_example.json | python3 -m json.tool")
    print("\n2. Verify schema compliance:")
    print("   - Check 'module' field (STRUCTURE/PAINT/GLASS/INTERIOR)")
    print("   - Check 'global_VIS' range (0-100)")
    print("   - Check 'confidence' range (0-1)")
    print("   - Check 'verdict' enum (approved/needs_repair/rejected)")
    print("   - Check 'status' (done/error/processing)")
    print("\n3. Review findings structure:")
    print("   - code: Unique identifier")
    print("   - desc: Human-readable description")
    print("   - severity: low/medium/high/critical/info")
    print("   - confidence: 0.0-1.0")
    print("\n4. Check URLs:")
    print("   - report_pdf_url: Pre-signed S3/MinIO URL")
    print("   - report_qr_code_url: QR code image URL")
    print("\n" + "=" * 70)
    print("\nNext: Install full dependencies to generate PDFs and QR codes")
    print("See QUICKSTART.md for installation instructions")
    print("=" * 70)


if __name__ == '__main__':
    main()
