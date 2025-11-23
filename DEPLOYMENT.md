# PROVAX Deployment Guide

## 🎯 Deployment Options

### Option 1: Local Development (Docker Compose)
**Best for**: Testing, development, demos

```bash
# 1. Clone repository
git clone <repo-url>
cd PROVAX

# 2. Setup environment
cp .env.example .env
# Edit .env with your settings

# 3. Start all services
docker-compose up --build

# 4. Verify
curl http://localhost:8000/health  # Structure AI
curl http://localhost:8001/health  # Paint AI
curl http://localhost:8002/health  # Glass AI
curl http://localhost:8003/health  # Interior AI
```

**Ports**:
- 8000: Structure AI
- 8001: Paint AI
- 8002: Glass AI
- 8003: Interior AI
- 9000: MinIO (storage)
- 9001: MinIO Console
- 6379: Redis
- 5000: MLflow

---

### Option 2: Kubernetes (Production)
**Best for**: Production, scalability, high availability

#### Prerequisites
- Kubernetes cluster (1.24+)
- kubectl configured
- Helm 3.x
- Container registry access

#### Steps

1. **Build and push images**
```bash
# Build all images
docker-compose build

# Tag for your registry
docker tag provax/structure-ai:latest your-registry.io/provax/structure-ai:v1.0.0
docker tag provax/paint-ai:latest your-registry.io/provax/paint-ai:v1.0.0
docker tag provax/glass-ai:latest your-registry.io/provax/glass-ai:v1.0.0
docker tag provax/interior-ai:latest your-registry.io/provax/interior-ai:v1.0.0

# Push
docker push your-registry.io/provax/structure-ai:v1.0.0
docker push your-registry.io/provax/paint-ai:v1.0.0
docker push your-registry.io/provax/glass-ai:v1.0.0
docker push your-registry.io/provax/interior-ai:v1.0.0
```

2. **Create namespace**
```bash
kubectl create namespace provax
```

3. **Deploy infrastructure (Redis, MinIO)**
```bash
# Redis
helm repo add bitnami https://charts.bitnami.com/bitnami
helm install redis bitnami/redis --namespace provax \
  --set auth.password=your-redis-password

# MinIO
helm install minio bitnami/minio --namespace provax \
  --set auth.rootUser=minioadmin \
  --set auth.rootPassword=minioadmin
```

4. **Create ConfigMap and Secrets**
```bash
# ConfigMap
kubectl create configmap provax-config \
  --from-literal=MINIO_ENDPOINT=minio.provax.svc.cluster.local:9000 \
  --from-literal=REDIS_URL=redis://redis-master.provax.svc.cluster.local:6379 \
  --namespace provax

# Secret
kubectl create secret generic provax-secrets \
  --from-literal=API_TOKEN=your-production-token \
  --from-literal=MINIO_ACCESS_KEY=minioadmin \
  --from-literal=MINIO_SECRET_KEY=minioadmin \
  --namespace provax
```

5. **Deploy AI services**
```yaml
# structure-ai-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: structure-ai
  namespace: provax
spec:
  replicas: 2
  selector:
    matchLabels:
      app: structure-ai
  template:
    metadata:
      labels:
        app: structure-ai
    spec:
      containers:
      - name: structure-ai
        image: your-registry.io/provax/structure-ai:v1.0.0
        ports:
        - containerPort: 8000
        env:
        - name: API_TOKEN
          valueFrom:
            secretKeyRef:
              name: provax-secrets
              key: API_TOKEN
        - name: MINIO_ENDPOINT
          valueFrom:
            configMapKeyRef:
              name: provax-config
              key: MINIO_ENDPOINT
        resources:
          requests:
            memory: "4Gi"
            cpu: "2"
            nvidia.com/gpu: "1"
          limits:
            memory: "8Gi"
            cpu: "4"
            nvidia.com/gpu: "1"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: structure-ai
  namespace: provax
spec:
  selector:
    app: structure-ai
  ports:
  - port: 80
    targetPort: 8000
  type: ClusterIP
```

Apply:
```bash
kubectl apply -f structure-ai-deployment.yaml
# Repeat for paint-ai, glass-ai, interior-ai
```

6. **Setup Ingress**
```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: provax-ingress
  namespace: provax
  annotations:
    nginx.ingress.kubernetes.io/rewrite-target: /
spec:
  rules:
  - host: provax.yourdomain.com
    http:
      paths:
      - path: /api/structure
        pathType: Prefix
        backend:
          service:
            name: structure-ai
            port:
              number: 80
      - path: /api/paint
        pathType: Prefix
        backend:
          service:
            name: paint-ai
            port:
              number: 80
      # Add other services...
```

7. **Setup monitoring**
```bash
# Prometheus
helm install prometheus prometheus-community/kube-prometheus-stack \
  --namespace monitoring --create-namespace

# Add ServiceMonitor for PROVAX services
kubectl apply -f k8s/service-monitor.yaml
```

---

### Option 3: Cloud Deployment (AWS/GCP/Azure)

#### AWS Example (ECS Fargate)

1. **Push to ECR**
```bash
# Login
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin <account-id>.dkr.ecr.us-east-1.amazonaws.com

# Create repositories
aws ecr create-repository --repository-name provax/structure-ai
aws ecr create-repository --repository-name provax/paint-ai
aws ecr create-repository --repository-name provax/glass-ai
aws ecr create-repository --repository-name provax/interior-ai

# Tag and push
docker tag provax/structure-ai:latest <account-id>.dkr.ecr.us-east-1.amazonaws.com/provax/structure-ai:latest
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/provax/structure-ai:latest
```

2. **Create ECS Cluster**
```bash
aws ecs create-cluster --cluster-name provax-cluster
```

3. **Define Task Definition**
```json
{
  "family": "structure-ai",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "2048",
  "memory": "8192",
  "containerDefinitions": [
    {
      "name": "structure-ai",
      "image": "<account-id>.dkr.ecr.us-east-1.amazonaws.com/provax/structure-ai:latest",
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {"name": "MINIO_ENDPOINT", "value": "s3.amazonaws.com"},
        {"name": "REDIS_URL", "value": "redis://elasticache-endpoint:6379"}
      ],
      "secrets": [
        {
          "name": "API_TOKEN",
          "valueFrom": "arn:aws:secretsmanager:us-east-1:account-id:secret:provax-api-token"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/provax",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "structure-ai"
        }
      }
    }
  ]
}
```

4. **Create Service**
```bash
aws ecs create-service \
  --cluster provax-cluster \
  --service-name structure-ai \
  --task-definition structure-ai \
  --desired-count 2 \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-xxx],securityGroups=[sg-xxx],assignPublicIp=ENABLED}"
```

5. **Setup ALB**
```bash
# Create target group
aws elbv2 create-target-group \
  --name provax-structure-tg \
  --protocol HTTP \
  --port 8000 \
  --vpc-id vpc-xxx \
  --target-type ip \
  --health-check-path /health

# Create load balancer and listeners...
```

---

## 📊 Monitoring Setup

### Prometheus + Grafana

1. **Add Prometheus scrape config**
```yaml
scrape_configs:
  - job_name: 'provax-structure'
    static_configs:
      - targets: ['structure-ai:8000']
  - job_name: 'provax-paint'
    static_configs:
      - targets: ['paint-ai:8000']
  # Add others...
```

2. **Import Grafana dashboard**
Use `k8s/grafana-dashboard.json` for pre-built dashboard

3. **Key metrics to monitor**
- Request rate (requests/sec)
- Inference latency (p50, p95, p99)
- Error rate
- GPU utilization
- Memory usage
- Queue depth (Redis)

---

## 🔒 Security Checklist

- [ ] Change default API token
- [ ] Use secrets management (Vault, AWS Secrets Manager)
- [ ] Enable TLS for all endpoints
- [ ] Implement rate limiting
- [ ] Setup network policies (K8s)
- [ ] Enable pod security policies
- [ ] Use read-only root filesystem
- [ ] Scan images for vulnerabilities
- [ ] Implement RBAC
- [ ] Enable audit logging

---

## 🔄 CI/CD Pipeline

### GitHub Actions (Included)
See `.github/workflows/ci.yml`

### GitLab CI Example
```yaml
stages:
  - test
  - build
  - deploy

test:
  stage: test
  image: python:3.10
  script:
    - pip install -r requirements.txt
    - pytest tests/ -v

build:
  stage: build
  script:
    - docker build -t $CI_REGISTRY_IMAGE/structure-ai:$CI_COMMIT_SHA -f services/structure_ai/Dockerfile .
    - docker push $CI_REGISTRY_IMAGE/structure-ai:$CI_COMMIT_SHA

deploy:
  stage: deploy
  script:
    - kubectl set image deployment/structure-ai structure-ai=$CI_REGISTRY_IMAGE/structure-ai:$CI_COMMIT_SHA
  only:
    - main
```

---

## 📈 Scaling Guidelines

### Horizontal Scaling
- **Load-based**: Scale based on request rate
- **GPU-based**: 1 replica per GPU recommended
- **Target**: 70-80% GPU utilization

### Vertical Scaling
Minimum resources per service:
- **CPU**: 2 cores
- **Memory**: 4GB (8GB recommended)
- **GPU**: 1x NVIDIA T4 or better (optional)

### Auto-scaling (K8s)
```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: structure-ai-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: structure-ai
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
```

---

## 🧪 Testing Deployment

```bash
# Health checks
for port in 8000 8001 8002 8003; do
  curl http://your-domain.com/api/$([ $port -eq 8000 ] && echo "structure" || [ $port -eq 8001 ] && echo "paint" || [ $port -eq 8002 ] && echo "glass" || echo "interior")/health
done

# Load test
ab -n 1000 -c 10 -H "Authorization: Bearer your-token" -p test.jpg http://your-domain.com/api/structure/inspect

# Smoke test all modules
pytest tests/integration/ --base-url=http://your-domain.com
```

---

## 🆘 Troubleshooting

### Pods not starting
```bash
kubectl describe pod <pod-name> -n provax
kubectl logs <pod-name> -n provax
```

### Out of GPU memory
- Reduce batch size in inference
- Enable model quantization
- Use smaller model variants

### Storage access errors
- Verify MinIO/S3 credentials
- Check bucket policies
- Verify network connectivity

### High latency
- Check GPU availability
- Monitor queue depth
- Review batch processing settings
- Consider model optimization (TensorRT, ONNX)

---

## 📞 Support

For deployment issues:
1. Check logs: `kubectl logs <pod> -n provax`
2. Review metrics: Grafana dashboard
3. Test health endpoints
4. Verify infrastructure (Redis, MinIO)
