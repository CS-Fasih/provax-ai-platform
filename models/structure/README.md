# Structure AI Module

## Overview
Chassis and body integrity analysis using instance segmentation and anomaly detection.

## Architecture
- **Backbone**: Mask R-CNN with ResNet-50 FPN
- **Framework**: PyTorch + Detectron2
- **Input**: RGB images (up to 1024px longest side)
- **Output**: Segmentation masks + integrity score (0-100)

## Classes Detected
1. `chassis_rail` - Main structural frame
2. `body_panel` - Body panels
3. `weld_seam` - Weld points
4. `frame_member` - Cross members
5. `suspension_mount` - Mounting points
6. `rust_spot` - Corrosion/rust (anomaly)
7. `dent` - Impact damage (anomaly)
8. `crack` - Structural cracks (anomaly)
9. `corrosion` - Advanced corrosion (anomaly)

## Scoring Algorithm
```
base_score = 100
for each anomaly:
    severity_weight = {rust: 0.3, dent: 0.5, crack: 0.8, corrosion: 0.7}
    penalty += severity_weight * confidence
integrity_score = max(100 - penalty * 15, 0)
```

## Training
```bash
./run_train.sh --module structure --epochs 50 --batch-size 8 --lr 0.0001
```

### Dataset Requirements
- Format: COCO JSON annotations
- Train: 700+ images
- Val: 150+ images
- Test: 150+ images

### Augmentations
- Random horizontal flip
- Random brightness/contrast (±20%)
- Random rotation (±15°)
- Gaussian noise
- Random crops

## Inference
```python
from models.structure.model import create_structure_model

model = create_structure_model(weights_path='weights/model.pth')
predictions = model.predict(image)
score, details = model.compute_integrity_score(predictions)
```

## Performance Targets
- **mIoU**: ≥ 0.70
- **mAP@0.5**: ≥ 0.65
- **Inference time**: < 500ms (GPU)

## Known Limitations
- Requires good lighting conditions
- May struggle with heavily rusted surfaces
- Needs diverse training data for robustness

## Improvements
1. Add temporal consistency for video inputs
2. Implement uncertainty estimation
3. Multi-scale inference for better small defect detection
4. Active learning for hard cases
