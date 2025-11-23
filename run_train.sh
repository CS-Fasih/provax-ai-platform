#!/bin/bash
# Training launcher script for all modules

set -e

# Default values
MODULE=""
EPOCHS=50
BATCH_SIZE=8
LR=0.0001
GPUS=1
DATA_DIR="./data"

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --module)
            MODULE="$2"
            shift 2
            ;;
        --epochs)
            EPOCHS="$2"
            shift 2
            ;;
        --batch-size)
            BATCH_SIZE="$2"
            shift 2
            ;;
        --lr)
            LR="$2"
            shift 2
            ;;
        --gpus)
            GPUS="$2"
            shift 2
            ;;
        --data-dir)
            DATA_DIR="$2"
            shift 2
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Validate module
if [ -z "$MODULE" ]; then
    echo "Error: --module is required"
    echo "Usage: ./run_train.sh --module <structure|paint|glass|interior> [options]"
    exit 1
fi

if [ "$MODULE" != "structure" ] && [ "$MODULE" != "paint" ] && [ "$MODULE" != "glass" ] && [ "$MODULE" != "interior" ]; then
    echo "Error: Invalid module. Must be one of: structure, paint, glass, interior"
    exit 1
fi

echo "========================================="
echo "PROVAX Training Launcher"
echo "========================================="
echo "Module:     $MODULE"
echo "Epochs:     $EPOCHS"
echo "Batch Size: $BATCH_SIZE"
echo "Learn Rate: $LR"
echo "GPUs:       $GPUS"
echo "Data Dir:   $DATA_DIR"
echo "========================================="

# Set CUDA devices
if [ "$GPUS" -eq 0 ]; then
    export CUDA_VISIBLE_DEVICES=""
    echo "Running on CPU"
else
    export CUDA_VISIBLE_DEVICES=$(seq -s, 0 $((GPUS-1)))
    echo "Using GPUs: $CUDA_VISIBLE_DEVICES"
fi

# Activate virtual environment if exists
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Run training
python training/${MODULE}/train.py \
    --data-dir "$DATA_DIR/${MODULE}" \
    --epochs "$EPOCHS" \
    --batch-size "$BATCH_SIZE" \
    --lr "$LR" \
    --output-dir "./models/${MODULE}/weights" \
    --checkpoint-interval 10

echo "Training completed for $MODULE module"
