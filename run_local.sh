#!/bin/bash
# Local development launcher

set -e

echo "========================================="
echo "PROVAX Local Development Setup"
echo "========================================="

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Copy environment file if not exists
if [ ! -f ".env" ]; then
    echo "Creating .env file..."
    cp .env.example .env
fi

# Start infrastructure services
echo "Starting infrastructure services (Redis, MinIO)..."
docker-compose up -d redis minio mlflow

# Wait for services to be ready
echo "Waiting for services to start..."
sleep 5

# Initialize storage
echo "Initializing storage buckets..."
python scripts/init_storage.py

# Create necessary directories
mkdir -p artifacts/reports
mkdir -p artifacts/qr_codes
mkdir -p artifacts/examples
mkdir -p models/{structure,paint,glass,interior}/weights
mkdir -p data/{structure,paint,glass,interior}
mkdir -p evaluation/reports

echo "========================================="
echo "Setup complete!"
echo "========================================="
echo ""
echo "Next steps:"
echo "1. Generate synthetic data: python data/synthetic_generators/generate_all.py"
echo "2. Train a model: ./run_train.sh --module structure --epochs 30"
echo "3. Start a service: cd services/structure_ai && uvicorn main:app --reload"
echo "4. Or start all services: docker-compose up --build"
echo ""
echo "Access points:"
echo "  - MinIO Console: http://localhost:9001 (minioadmin/minioadmin)"
echo "  - MLflow UI: http://localhost:5000"
echo "  - Structure AI: http://localhost:8000"
echo "  - Paint AI: http://localhost:8001"
echo "  - Glass AI: http://localhost:8002"
echo "  - Interior AI: http://localhost:8003"
echo "========================================="
