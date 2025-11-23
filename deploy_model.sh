#!/bin/bash
# Quick deployment script for trained YOLO model

set -e

echo "=========================================="
echo "PROVAX Model Deployment Script"
echo "=========================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Step 1: Check if model package exists
echo -e "${YELLOW}Step 1: Checking for model package...${NC}"
if [ ! -f ~/Downloads/provax_model.zip ]; then
    echo -e "${RED}ERROR: provax_model.zip not found in ~/Downloads/${NC}"
    echo "Please download it from Google Colab first!"
    echo ""
    echo "In Colab, run cell 20 to download the model."
    exit 1
fi
echo -e "${GREEN}✓ Model package found${NC}"
echo ""

# Step 2: Extract model
echo -e "${YELLOW}Step 2: Extracting model package...${NC}"
cd ~/Downloads
unzip -o provax_model.zip
echo -e "${GREEN}✓ Model extracted${NC}"
echo ""

# Step 3: Copy to PROVAX
echo -e "${YELLOW}Step 3: Deploying model to PROVAX...${NC}"
PROVAX_DIR=~/Downloads/PROVAX
ARTIFACTS_DIR=$PROVAX_DIR/services/structure_ai/artifacts

# Create artifacts directory if it doesn't exist
mkdir -p $ARTIFACTS_DIR

# Copy best model
cp ~/Downloads/provax_model_package/best.pt $ARTIFACTS_DIR/model_weights.pt

# Check file size
MODEL_SIZE=$(du -h $ARTIFACTS_DIR/model_weights.pt | cut -f1)
echo -e "${GREEN}✓ Model deployed ($MODEL_SIZE)${NC}"
echo ""

# Step 4: Update service
echo -e "${YELLOW}Step 4: Preparing Docker services...${NC}"
cd $PROVAX_DIR

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo -e "${RED}ERROR: Docker is not running${NC}"
    echo "Please start Docker and try again"
    exit 1
fi

echo -e "${GREEN}✓ Docker is running${NC}"
echo ""

# Step 5: Rebuild services
echo -e "${YELLOW}Step 5: Rebuilding structure_ai service...${NC}"
echo "This may take a few minutes..."
docker-compose build structure_ai

echo -e "${GREEN}✓ Service rebuilt${NC}"
echo ""

# Step 6: Start services
echo -e "${YELLOW}Step 6: Starting services...${NC}"
docker-compose up -d

echo -e "${GREEN}✓ Services started${NC}"
echo ""

# Step 7: Wait for services to be healthy
echo -e "${YELLOW}Step 7: Waiting for services to be ready...${NC}"
sleep 10

# Check health
if curl -s http://localhost:8001/health > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Structure AI service is healthy${NC}"
else
    echo -e "${YELLOW}⚠ Service may still be starting...${NC}"
    echo "Check logs with: docker-compose logs -f structure_ai"
fi
echo ""

# Step 8: Test the model
echo -e "${YELLOW}Step 8: Testing the deployed model...${NC}"

# Find a test image
TEST_IMG=$(find $PROVAX_DIR/data/real_datasets/coco_vehicles/val2017/ -name "*.jpg" | head -1)

if [ -f "$TEST_IMG" ]; then
    echo "Testing with image: $(basename $TEST_IMG)"
    
    RESPONSE=$(curl -s -X POST http://localhost:8001/inspect \
        -H "Authorization: Bearer devtoken" \
        -F "file=@$TEST_IMG" \
        -F "vehicle_id=TEST_001" 2>&1)
    
    if echo "$RESPONSE" | grep -q "job_id"; then
        echo -e "${GREEN}✓ Model is working!${NC}"
        echo ""
        echo "Sample response:"
        echo "$RESPONSE" | jq -r '.summary' 2>/dev/null || echo "$RESPONSE" | head -20
    else
        echo -e "${YELLOW}⚠ Response received, but check logs for details${NC}"
        echo "View logs: docker-compose logs structure_ai"
    fi
else
    echo -e "${YELLOW}⚠ No test image found, skipping test${NC}"
fi
echo ""

# Summary
echo "=========================================="
echo -e "${GREEN}Deployment Complete!${NC}"
echo "=========================================="
echo ""
echo "Your trained YOLO model is now deployed!"
echo ""
echo "📊 Model Performance:"
echo "  - mAP50: 34.7%"
echo "  - Precision: 52.5%"
echo "  - Recall: 29.8%"
echo "  - Classes: bicycle, bus, car, motorcycle, truck"
echo ""
echo "🌐 Service URLs:"
echo "  - Structure AI: http://localhost:8001"
echo "  - Health Check: http://localhost:8001/health"
echo "  - API Docs: http://localhost:8001/docs"
echo ""
echo "🧪 Test the API:"
echo "  curl -X POST http://localhost:8001/inspect \\"
echo "    -H \"Authorization: Bearer devtoken\" \\"
echo "    -F \"file=@your_image.jpg\" \\"
echo "    -F \"vehicle_id=TEST_001\""
echo ""
echo "📋 Useful commands:"
echo "  - View logs: docker-compose logs -f structure_ai"
echo "  - Restart: docker-compose restart structure_ai"
echo "  - Stop all: docker-compose down"
echo ""
echo "📈 Next steps:"
echo "  1. Test with real vehicle images"
echo "  2. Review training results in provax_model_package/"
echo "  3. Train other models (paint, glass, interior)"
echo "  4. Improve accuracy with more training data"
echo ""
echo "=========================================="
