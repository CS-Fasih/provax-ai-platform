#!/bin/bash
# PROVAX Local Development Setup - Fixed for Python 3.13 and missing Docker

set -e

echo "========================================="
echo "PROVAX Local Development Setup"
echo "========================================="

# Check Python version
PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
echo "Detected Python version: $PYTHON_VERSION"

PYTHON_MAJOR=$(python3 -c 'import sys; print(sys.version_info[0])')
PYTHON_MINOR=$(python3 -c 'import sys; print(sys.version_info[1])')

if [ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -ge 13 ]; then
    echo "⚠️  WARNING: Python 3.13+ detected. Detectron2 is NOT compatible."
    echo "   Recommended: Use Python 3.10 or 3.11"
    echo ""
    echo "   Options:"
    echo "   1. Install Python 3.11: sudo apt install python3.11 python3.11-venv"
    echo "   2. Continue without detectron2 (Structure AI won't work)"
    echo ""
    read -p "Continue without detectron2? [y/N]: " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Setup cancelled. Please install Python 3.10 or 3.11 and try again."
        exit 1
    fi
    SKIP_DETECTRON2=true
else
    SKIP_DETECTRON2=false
fi

# Create virtual environment if needed
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install PyTorch first (required by several dependencies)
# Use compatible version based on Python version
echo "Installing PyTorch (CPU version)..."
if [ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -ge 13 ]; then
    # Python 3.13+ needs PyTorch 2.5.0+
    pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
else
    # Python 3.10-3.12 can use PyTorch 2.1.0
    pip install torch==2.1.0 torchvision==0.16.0 --index-url https://download.pytorch.org/whl/cpu
fi

# Install core dependencies
echo "Installing core dependencies..."
if [ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -ge 13 ]; then
    # Python 3.13+ may need newer versions (skip grad-cam, will install separately)
    pip install \
        fastapi \
        uvicorn \
        python-multipart \
        pydantic \
        pydantic-settings \
        pillow \
        opencv-python \
        numpy \
        minio \
        redis \
        reportlab \
        "qrcode[pil]" \
        prometheus-client \
        python-json-logger \
        ultralytics \
        timm \
        pytest \
        pytest-asyncio \
        httpx \
        pytest-cov \
        mlflow
else
    # Python 3.10-3.12 use pinned versions
    pip install \
        fastapi==0.104.1 \
        uvicorn==0.24.0 \
        python-multipart==0.0.6 \
        pydantic==2.5.0 \
        pydantic-settings==2.1.0 \
        pillow==10.1.0 \
        opencv-python==4.8.1.78 \
        numpy==1.24.3 \
        minio==7.2.0 \
        redis==5.0.1 \
        reportlab==4.0.7 \
        "qrcode[pil]==7.4.2" \
        prometheus-client==0.19.0 \
        pythonjsonlogger==2.0.7 \
        ultralytics==8.0.220 \
        timm==0.9.12 \
        pytorch-grad-cam==1.4.8 \
        pytest==7.4.3 \
        pytest-asyncio==0.21.1 \
        httpx==0.25.2 \
        pytest-cov==4.1.0 \
        mlflow==2.9.1
fi

if [ "$SKIP_DETECTRON2" = false ]; then
    echo "Installing detectron2..."
    if pip install 'git+https://github.com/facebookresearch/detectron2.git' 2>/dev/null; then
        echo "✓ detectron2 installed successfully"
    else
        echo "⚠️  detectron2 installation failed"
        echo "   Structure AI service will need workaround or Python 3.10/3.11"
        SKIP_DETECTRON2=true
    fi
fi

# Try to install optional Python 3.13 incompatible packages
if [ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -ge 13 ]; then
    echo "Attempting to install optional packages (may fail on Python 3.13)..."
    pip install pytorch-grad-cam 2>/dev/null || echo "⚠️  pytorch-grad-cam not available for Python 3.13 (Paint AI heatmaps will be limited)"
fi

# Copy environment file if not exists
if [ ! -f ".env" ]; then
    echo "Creating .env file..."
    cp .env.example .env
fi

# Create necessary directories
echo "Creating directory structure..."
mkdir -p artifacts/{reports,qr_codes,examples}
mkdir -p models/{structure,paint,glass,interior}/weights
mkdir -p data/{structure,paint,glass,interior}
mkdir -p evaluation/reports

# Check for Docker
DOCKER_AVAILABLE=false
COMPOSE_CMD=""

if command -v docker &> /dev/null; then
    DOCKER_AVAILABLE=true
    
    # Check for docker-compose or docker compose
    if command -v docker-compose &> /dev/null; then
        COMPOSE_CMD="docker-compose"
    elif docker compose version &> /dev/null 2>&1; then
        COMPOSE_CMD="docker compose"
    else
        DOCKER_AVAILABLE=false
    fi
fi

if [ "$DOCKER_AVAILABLE" = true ]; then
    echo "Starting infrastructure services (Redis, MinIO, MLflow)..."
    $COMPOSE_CMD up -d redis minio mlflow
    
    echo "Waiting for services to start..."
    sleep 5
    
    # Initialize storage
    echo "Initializing storage buckets..."
    python3 scripts/init_storage.py
    
    SERVICES_STARTED=true
else
    echo ""
    echo "⚠️  Docker or Docker Compose not found."
    echo ""
    echo "   To install Docker:"
    echo "   1. sudo apt update"
    echo "   2. sudo apt install docker.io docker-compose"
    echo "   3. sudo systemctl start docker"
    echo "   4. sudo usermod -aG docker $USER (logout/login required)"
    echo ""
    echo "   Without Docker, you can still:"
    echo "   - Generate example artifacts"
    echo "   - Run tests (with mocked storage)"
    echo "   - View code and documentation"
    echo ""
    SERVICES_STARTED=false
fi

echo ""
echo "========================================="
echo "Setup Complete!"
echo "========================================="
echo ""

if [ "$SKIP_DETECTRON2" = true ]; then
    echo "⚠️  Notes:"
    echo "   - detectron2 NOT installed (Python 3.13+ incompatible)"
    echo "   - Structure AI service will fail without detectron2"
    echo "   - Other services (Paint, Glass, Interior) should work"
    echo ""
fi

if [ "$SERVICES_STARTED" = true ]; then
    echo "✓ Services running:"
    echo "  - Redis: localhost:6379"
    echo "  - MinIO: localhost:9000 (console: localhost:9001)"
    echo "    Credentials: minioadmin / minioadmin"
    echo "  - MLflow: localhost:5000"
    echo ""
    echo "To start AI services:"
    echo "  $COMPOSE_CMD up structure-ai paint-ai glass-ai interior-ai"
    echo ""
    echo "Or start individual services:"
    echo "  source venv/bin/activate"
    echo "  python3 -m uvicorn services.paint_ai.main:app --host 0.0.0.0 --port 8001 --reload"
    echo ""
else
    echo "Docker services NOT started (Docker not available)"
    echo ""
    echo "You can still:"
    echo "  1. Generate example artifacts:"
    echo "     source venv/bin/activate"
    echo "     python3 scripts/generate_examples.py --all-modules"
    echo ""
    echo "  2. Review generated documentation:"
    echo "     cat VALIDATION_CHECKLIST.md"
    echo "     cat PROJECT_SUMMARY.md"
    echo ""
fi

echo "To run tests:"
echo "  source venv/bin/activate"
echo "  pytest tests/ -v"
echo ""
echo "========================================="
