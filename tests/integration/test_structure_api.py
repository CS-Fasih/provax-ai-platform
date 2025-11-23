"""
Integration tests for Structural AI service.
"""

import pytest
import os
import sys
from pathlib import Path
import cv2
import numpy as np
from fastapi.testclient import TestClient

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from services.structure_ai.main import app, MODEL
from shared.schemas import InspectionResponse, InspectionStatus, VerdictType


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def sample_image():
    """Create a sample test image."""
    # Generate simple test image
    img = np.ones((480, 640, 3), dtype=np.uint8) * 128
    cv2.rectangle(img, (100, 100), (500, 400), (80, 80, 80), -1)
    
    # Save to temp file
    temp_path = "/tmp/test_structure.jpg"
    cv2.imwrite(temp_path, img)
    
    yield temp_path
    
    # Cleanup
    if os.path.exists(temp_path):
        os.remove(temp_path)


def test_health_endpoint(client):
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    
    data = response.json()
    assert data['status'] in ['healthy', 'unhealthy']
    assert data['module'] == 'structure'
    assert 'model_loaded' in data
    assert 'gpu_available' in data


def test_metrics_endpoint(client):
    """Test Prometheus metrics endpoint."""
    response = client.get("/metrics")
    assert response.status_code == 200
    assert 'structure_inspection_requests_total' in response.text


def test_inspect_no_auth(client, sample_image):
    """Test inspection without authentication."""
    with open(sample_image, 'rb') as f:
        response = client.post(
            "/inspect",
            files={"image": ("test.jpg", f, "image/jpeg")}
        )
    
    assert response.status_code == 401


def test_inspect_with_auth(client, sample_image):
    """Test successful inspection with authentication."""
    with open(sample_image, 'rb') as f:
        response = client.post(
            "/inspect",
            files={"image": ("test.jpg", f, "image/jpeg")},
            data={"vehicle_id": "TEST123"},
            headers={"Authorization": "Bearer devtoken"}
        )
    
    assert response.status_code == 200
    
    # Validate response schema
    data = response.json()
    
    assert 'module' in data
    assert data['module'] == 'structure'
    
    assert 'job_id' in data
    assert 'timestamp' in data
    assert 'status' in data
    
    assert 'summary' in data
    summary = data['summary']
    assert 'global_VIS' in summary
    assert 0 <= summary['global_VIS'] <= 100
    assert 'module_score' in summary
    assert 'verdict' in summary
    assert summary['verdict'] in ['approved', 'needs_repair', 'replace', 'review']
    assert 'confidence' in summary
    assert 0 <= summary['confidence'] <= 1
    
    assert 'details' in data


def test_inspect_invalid_image(client):
    """Test inspection with invalid image."""
    response = client.post(
        "/inspect",
        files={"image": ("test.txt", b"not an image", "text/plain")},
        headers={"Authorization": "Bearer devtoken"}
    )
    
    assert response.status_code == 400


def test_json_schema_compliance(client, sample_image):
    """Test strict JSON schema compliance."""
    with open(sample_image, 'rb') as f:
        response = client.post(
            "/inspect",
            files={"image": ("test.jpg", f, "image/jpeg")},
            headers={"Authorization": "Bearer devtoken"}
        )
    
    assert response.status_code == 200
    data = response.json()
    
    # Validate with Pydantic model
    inspection_response = InspectionResponse(**data)
    
    assert inspection_response.module.value == 'structure'
    assert inspection_response.status == InspectionStatus.DONE
    assert isinstance(inspection_response.summary.global_VIS, float)
    assert isinstance(inspection_response.summary.module_score, float)
    assert isinstance(inspection_response.summary.verdict, VerdictType)


def test_multiple_inspections(client, sample_image):
    """Test multiple sequential inspections."""
    job_ids = set()
    
    for i in range(3):
        with open(sample_image, 'rb') as f:
            response = client.post(
                "/inspect",
                files={"image": ("test.jpg", f, "image/jpeg")},
                data={"vehicle_id": f"TEST{i:03d}"},
                headers={"Authorization": "Bearer devtoken"}
            )
        
        assert response.status_code == 200
        data = response.json()
        job_ids.add(data['job_id'])
    
    # Ensure unique job IDs
    assert len(job_ids) == 3


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
