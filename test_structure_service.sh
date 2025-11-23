#!/bin/bash
# Test script for structure AI service

set -e

echo "🔍 Testing PROVAX Structure AI Service"
echo "======================================="
echo ""

# Check if service is running
echo "1. Checking service health..."
curl -s http://localhost:8000/health | python3 -m json.tool || {
    echo "❌ Service health check failed"
    echo "Is the container running? Check: docker compose ps"
    exit 1
}
echo "✅ Service is healthy"
echo ""

# Test with a sample image
TEST_IMAGE="data/real_datasets/coco_vehicles/val2017/000000000139.jpg"
if [ ! -f "$TEST_IMAGE" ]; then
    echo "❌ Test image not found: $TEST_IMAGE"
    echo "Using first available vehicle image..."
    TEST_IMAGE=$(find data/real_datasets/coco_vehicles/val2017/ -name "*.jpg" | head -1)
fi

echo "2. Testing inspection with: $TEST_IMAGE"
curl -X POST http://localhost:8000/inspect \
    -H "Authorization: Bearer devtoken" \
    -F "image=@$TEST_IMAGE" \
    -s | python3 -m json.tool > /tmp/inspection_result.json

echo "✅ Inspection completed successfully"
echo ""

echo "3. Inspection Results:"
cat /tmp/inspection_result.json | python3 -c "
import json, sys
data = json.load(sys.stdin)
print(f'  Inspection ID: {data.get(\"inspection_id\", \"N/A\")}')
print(f'  Status: {data.get(\"status\", \"N/A\")}')
print(f'  Verdict: {data.get(\"verdict\", \"N/A\")}')
print(f'  Confidence: {data.get(\"confidence\", 0):.2f}')
if 'findings' in data:
    print(f'  Findings: {len(data[\"findings\"])} damage areas detected')
    for i, finding in enumerate(data['findings'][:3]):
        print(f'    - {finding.get(\"damage_type\", \"unknown\")}: {finding.get(\"severity\", \"unknown\")} (conf: {finding.get(\"confidence\", 0):.2f})')
"

echo ""
echo "✅ All tests passed!"
echo ""
echo "Full results saved to: /tmp/inspection_result.json"
