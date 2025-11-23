FROM python:3.10-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    libgl1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    git \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements
COPY services/structure_ai/requirements_yolo.txt ./requirements.txt

# Install PyTorch CPU version (much smaller, faster download)
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu \
    torch==2.1.0+cpu torchvision==0.16.0+cpu

# Install other dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY shared/ /app/shared/
COPY models/structure/ /app/models/structure/
COPY services/structure_ai/ /app/services/structure_ai/

# Create directories
RUN mkdir -p /app/artifacts/reports /app/artifacts/qr_codes

# Set Python path
ENV PYTHONPATH=/app

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8000/health')"

# Run service
CMD ["uvicorn", "services.structure_ai.main:app", "--host", "0.0.0.0", "--port", "8000"]
