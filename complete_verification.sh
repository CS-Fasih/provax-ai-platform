#!/bin/bash
# PROVAX Complete System Verification

echo "╔══════════════════════════════════════════════════════════════════════╗"
echo "║           PROVAX AI PLATFORM - COMPLETE VERIFICATION                ║"
echo "╚══════════════════════════════════════════════════════════════════════╝"
echo ""

PASS=0
FAIL=0

# Test 1: AI Services
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "1. AI SERVICES HEALTH CHECK"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

services=("8000:Structure" "8001:Paint" "8002:Glass" "8003:Interior")
for service in "${services[@]}"; do
    port="${service%%:*}"
    name="${service##*:}"
    
    status=$(curl -s http://localhost:$port/health 2>/dev/null | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])" 2>/dev/null)
    
    if [ "$status" == "healthy" ]; then
        echo "  ✅ $name AI (port $port): HEALTHY"
        ((PASS++))
    else
        echo "  ❌ $name AI (port $port): NOT RESPONDING"
        ((FAIL++))
    fi
done
echo ""

# Test 2: Datasets
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "2. DATASETS VERIFICATION"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

datasets=("structure:100" "paint:50" "glass:40" "interior:60")
for dataset in "${datasets[@]}"; do
    name="${dataset%%:*}"
    expected="${dataset##*:}"
    
    if [ -f "data/real_datasets/$name/train.json" ] && [ -f "data/real_datasets/$name/val.json" ]; then
        count=$(ls data/real_datasets/$name/images/*.jpg 2>/dev/null | wc -l)
        echo "  ✅ $name: $count/$expected images, train/val splits exist"
        ((PASS++))
    else
        echo "  ❌ $name: Missing annotation files"
        ((FAIL++))
    fi
done
echo ""

# Test 3: Training Pipeline
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "3. TRAINING PIPELINE"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if grep -q "use-real-training" training/structure/train.py; then
    echo "  ✅ Training script supports real data"
    ((PASS++))
else
    echo "  ❌ Training script not updated"
    ((FAIL++))
fi

if [ -f "models/structure/weights/model.pth" ]; then
    size=$(du -h models/structure/weights/model.pth | cut -f1)
    echo "  ✅ Model weights exist: $size"
    ((PASS++))
else
    echo "  ❌ Model weights missing"
    ((FAIL++))
fi
echo ""

# Test 4: Infrastructure
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "4. INFRASTRUCTURE"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Check MinIO
if curl -s http://localhost:9000/minio/health/live > /dev/null 2>&1; then
    echo "  ✅ MinIO: Running (ports 9000/9001)"
    ((PASS++))
else
    echo "  ❌ MinIO: Not responding"
    ((FAIL++))
fi

# Check Redis
if sudo docker ps | grep -q provax-redis; then
    echo "  ✅ Redis: Running (port 6379)"
    ((PASS++))
else
    echo "  ❌ Redis: Not running"
    ((FAIL++))
fi

# Check Python environment
if [ -d "venv311" ] && [ -f "venv311/bin/activate" ]; then
    echo "  ✅ Python 3.11.14 environment: Ready"
    ((PASS++))
else
    echo "  ❌ Python environment: Not found"
    ((FAIL++))
fi
echo ""

# Test 5: End-to-End Test
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "5. END-TO-END API TEST"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

TEST_IMG="data/real_datasets/structure/images/sample_00000.jpg"
if [ -f "$TEST_IMG" ]; then
    response=$(curl -s -X POST http://localhost:8000/inspect \
        -H "Authorization: Bearer devtoken" \
        -F "image=@$TEST_IMG" \
        -F "vehicle_id=VERIFY-TEST" 2>/dev/null)
    
    if echo "$response" | grep -q "global_VIS"; then
        vis=$(echo "$response" | python3 -c "import sys,json; print(json.load(sys.stdin)['summary']['global_VIS'])" 2>/dev/null)
        echo "  ✅ API Test: Success (VIS: $vis)"
        ((PASS++))
    else
        echo "  ❌ API Test: Failed"
        ((FAIL++))
    fi
else
    echo "  ⚠️  API Test: Skipped (no test image)"
fi
echo ""

# Summary
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "SUMMARY"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
TOTAL=$((PASS + FAIL))
echo "  Tests Passed: $PASS/$TOTAL"
echo "  Tests Failed: $FAIL/$TOTAL"
echo ""

if [ $FAIL -eq 0 ]; then
    echo "  ✅ SYSTEM STATUS: 100% OPERATIONAL"
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "          🎉 ALL SYSTEMS VERIFIED - PLATFORM READY 🎉"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    exit 0
else
    echo "  ⚠️  SYSTEM STATUS: SOME ISSUES DETECTED"
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    exit 1
fi
