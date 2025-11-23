#!/bin/bash

# PROVAX Web Interface Launcher
# This script starts the API server and opens the web interface

echo "🚗 PROVAX Vehicle Detection - Web Interface"
echo "=========================================="
echo ""

# Navigate to project directory
cd /home/muhammad-fasih/Downloads/PROVAX

# Check if virtual environment exists
if [ ! -d "venv311" ]; then
    echo "❌ Virtual environment not found!"
    echo "Please run: python3 -m venv venv311"
    exit 1
fi

# Activate virtual environment
source venv311/bin/activate

# Check if API is already running
if lsof -Pi :8000 -sTCP:LISTEN -t >/dev/null ; then
    echo "✅ API server already running on port 8000"
else
    echo "🚀 Starting API server..."
    nohup python3 services/structure_ai/main_yolo.py > api.log 2>&1 &
    API_PID=$!
    echo "   Server PID: $API_PID"
    
    # Wait for server to start
    echo "   Waiting for server to start..."
    sleep 3
    
    # Check if server started successfully
    if curl -s http://localhost:8000/health > /dev/null; then
        echo "✅ API server started successfully!"
    else
        echo "❌ Failed to start API server"
        echo "   Check api.log for details"
        exit 1
    fi
fi

echo ""
echo "📊 API Status:"
curl -s http://localhost:8000/ | jq -r '"   Service: \(.service)\n   Model: \(.model)\n   Classes: \(.classes | join(", "))"'

echo ""
echo "🌐 Opening web interface..."
echo ""

# Open web interface in default browser
if command -v xdg-open > /dev/null; then
    xdg-open /home/muhammad-fasih/Downloads/PROVAX/web_interface.html
elif command -v firefox > /dev/null; then
    firefox /home/muhammad-fasih/Downloads/PROVAX/web_interface.html &
elif command -v google-chrome > /dev/null; then
    google-chrome /home/muhammad-fasih/Downloads/PROVAX/web_interface.html &
else
    echo "⚠️  Could not open browser automatically"
    echo "   Please open manually: /home/muhammad-fasih/Downloads/PROVAX/web_interface.html"
fi

echo ""
echo "✨ Web interface ready!"
echo ""
echo "📝 Instructions:"
echo "   1. Upload a vehicle image (drag & drop or click)"
echo "   2. Click 'Detect Vehicles'"
echo "   3. View results!"
echo ""
echo "🛑 To stop the server:"
echo "   pkill -f main_yolo.py"
echo ""
echo "📋 API Logs:"
echo "   tail -f /home/muhammad-fasih/Downloads/PROVAX/api.log"
echo ""
