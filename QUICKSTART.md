# PROVAX Quick Start Guide

## Current Environment Issues & Solutions

### Issue 1: Python 3.13 Compatibility
**Problem:** Detectron2 (used by Structure AI) doesn't support Python 3.13 yet.

**Solutions:**
1. **Recommended:** Install Python 3.11
   ```bash
   sudo apt update
   sudo apt install python3.11 python3.11-venv
   python3.11 -m venv venv
   source venv/bin/activate
   ```

2. **Alternative:** Continue without detectron2 (3 of 4 services will work)
   - Paint AI ✓ (uses timm/EfficientNet)
   - Glass AI ✓ (uses YOLOv8)
   - Interior AI ✓ (uses YOLOv8)
   - Structure AI ✗ (requires detectron2)

### Issue 2: Docker Not Installed
**Problem:** Docker and Docker Compose are not installed.

**Solution:**
```bash
# Install Docker
sudo apt update
sudo apt install docker.io docker-compose

# Start Docker service
sudo systemctl start docker
sudo systemctl enable docker

# Add your user to docker group (logout/login required)
sudo usermod -aG docker $USER
```

**Alternative:** Skip Docker for now and just generate example artifacts.

---

## Quick Start (Without Docker)

If you just want to see example outputs without running services:

```bash
# Use the fixed setup script
./run_local_fixed.sh

# Generate example artifacts
source venv/bin/activate
python3 scripts/generate_examples.py --all-modules

# View generated files
ls -lh artifacts/examples/
```

This will create:
- Example JSON responses (schema-compliant)
- Example PDF reports
- Example QR codes
- Sample images

---

## Quick Start (With Docker - Recommended)

### 1. Setup Environment

**Option A: Use Python 3.11 (Recommended)**
```bash
# Install Python 3.11
sudo apt install python3.11 python3.11-venv

# Create venv with Python 3.11
python3.11 -m venv venv
source venv/bin/activate

# Install dependencies manually
pip install --upgrade pip
pip install torch==2.1.0 torchvision==0.16.0 --index-url https://download.pytorch.org/whl/cpu

# Install other dependencies
pip install fastapi uvicorn python-multipart pydantic pillow opencv-python \
    numpy minio redis reportlab "qrcode[pil]" prometheus-client \
    pythonjsonlogger ultralytics timm pytorch-grad-cam \
    pytest pytest-asyncio httpx mlflow

# Install detectron2
pip install 'git+https://github.com/facebookresearch/detectron2.git'
```

**Option B: Skip detectron2**
```bash
./run_local_fixed.sh
# Answer 'y' when prompted to continue without detectron2
```

### 2. Install Docker

```bash
sudo apt update
sudo apt install docker.io docker-compose
sudo systemctl start docker
sudo usermod -aG docker $USER
```

**Important:** Logout and login again after adding yourself to docker group.

### 3. Start Services

```bash
# Start infrastructure
docker-compose up -d redis minio mlflow

# Initialize storage
python3 scripts/init_storage.py

# Start AI services (choose one method)

# Method 1: All services via Docker
docker-compose up --build structure-ai paint-ai glass-ai interior-ai

# Method 2: Individual service locally
source venv/bin/activate
python3 -m uvicorn services.paint_ai.main:app --host 0.0.0.0 --port 8001 --reload
```

### 4. Test Services

```bash
# Generate test data first
python3 scripts/generate_examples.py --all-modules

# Test Paint AI (port 8001)
curl -X POST http://localhost:8001/inspect \
  -H "Authorization: Bearer devtoken" \
  -F "image=@artifacts/examples/paint_sample.jpg"

# Test Glass AI (port 8002)
curl -X POST http://localhost:8002/inspect \
  -H "Authorization: Bearer devtoken" \
  -F "image=@artifacts/examples/glass_sample.jpg"

# Test Interior AI (port 8003)
curl -X POST http://localhost:8003/inspect \
  -H "Authorization: Bearer devtoken" \
  -F "image=@artifacts/examples/interior_sample.jpg"
```

---

## What You Can Do Right Now

### Without Any Installation
- Review documentation: `cat VALIDATION_CHECKLIST.md`
- Review project summary: `cat PROJECT_SUMMARY.md`
- Review code structure: `ls -R`

### With Python 3.13 (No Docker)
```bash
./run_local_fixed.sh  # Answer 'y' to skip detectron2
source venv/bin/activate
python3 scripts/generate_examples.py --all-modules
ls artifacts/examples/
```

This generates example outputs for validation.

### With Python 3.11 + Docker (Full Stack)
```bash
# Setup everything
python3.11 -m venv venv
source venv/bin/activate
# ... install dependencies ...
docker-compose up --build

# Test all services
pytest tests/integration/ -v
```

---

## Troubleshooting

### "Command 'python' not found"
Use `python3` instead of `python` on Ubuntu.

### "docker-compose: command not found"
Try `docker compose` (newer Docker) or install: `sudo apt install docker-compose`

### "Permission denied" on Docker commands
Add yourself to docker group and logout/login:
```bash
sudo usermod -aG docker $USER
```

### Detectron2 installation fails
You're using Python 3.13. Use Python 3.10 or 3.11 instead.

### "Failed to connect to localhost port 8000"
Service not running. Start with:
```bash
docker-compose up paint-ai  # or other service
```

---

## Recommended Path Forward

### For Validation/Review (Fastest)
```bash
./run_local_fixed.sh
source venv/bin/activate
python3 scripts/generate_examples.py --all-modules
# Review artifacts/examples/
```

### For Development (Best)
1. Install Python 3.11
2. Install Docker
3. Run full setup
4. Test all services
5. Train models on real data

### For Quick Demo (3 Services)
Just use Python 3.13 + Docker, skip Structure AI:
- Paint AI ✓
- Glass AI ✓
- Interior AI ✓

---

## Next Steps

1. **Immediate:** Generate example artifacts to validate outputs
   ```bash
   python3 scripts/generate_examples.py --all-modules
   ```

2. **Short-term:** Get Docker running for full stack testing

3. **Medium-term:** Collect real automotive datasets for training

4. **Long-term:** Deploy to production (see DEPLOYMENT.md)

---

## Support

If you encounter issues:
1. Check `VALIDATION_CHECKLIST.md` for expected behavior
2. Review `PROJECT_SUMMARY.md` for architecture details
3. Check logs: `docker-compose logs service-name`
4. Run tests: `pytest tests/ -v`
