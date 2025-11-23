#!/bin/bash

echo "🔧 PROVAX API Server - Quick Fix & Restart"
echo "=========================================="
echo ""

# Kill any running instances
echo "🛑 Stopping any running servers..."
pkill -f main_yolo.py 2>/dev/null
sleep 1

# Navigate to project
cd /home/muhammad-fasih/Downloads/PROVAX

# Activate environment
source venv311/bin/activate

# Clean up old logs
rm -f api_server.log api.log nohup.out 2>/dev/null

echo "🚀 Starting API server..."
echo ""

# Start server
python3 -u services/structure_ai/main_yolo.py > api_server.log 2>&1 &
SERVER_PID=$!

echo "   Server PID: $SERVER_PID"
echo "   Log file: api_server.log"
echo ""

# Wait for server to start
echo "⏳ Waiting for server to start..."
sleep 3

# Test server
if curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo "✅ Server is running successfully!"
    echo ""
    curl -s http://localhost:8000/ | python3 -m json.tool 2>/dev/null || curl -s http://localhost:8000/
    echo ""
    echo "🌐 API Endpoints:"
    echo "   Health: http://localhost:8000/health"
    echo "   Predict: http://localhost:8000/predict"
    echo "   Root: http://localhost:8000/"
    echo ""
    echo "📊 Test the API:"
    echo "   Open: test_api.html (for diagnostics)"
    echo "   Open: web_interface.html (for vehicle detection)"
    echo ""
    echo "🛑 To stop server:"
    echo "   pkill -f main_yolo.py"
    echo ""
    echo "📋 View logs:"
    echo "   tail -f api_server.log"
else
    echo "❌ Server failed to start!"
    echo ""
    echo "Check the log file:"
    tail -20 api_server.log
    exit 1
fi
