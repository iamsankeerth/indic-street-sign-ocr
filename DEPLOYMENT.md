# Deployment Guide

Complete deployment instructions for various platforms.

## 📋 Table of Contents

- [Local Deployment](#local-deployment)
- [Docker Deployment](#docker-deployment)
- [Cloud Deployment](#cloud-deployment)
  - [AWS](#aws)
  - [Google Cloud Platform](#google-cloud-platform)
  - [Azure](#azure)
  - [Heroku](#heroku)
  - [Railway](#railway)
- [GPU Server Deployment](#gpu-server-deployment)

---

## Local Deployment

### Prerequisites

- Python 3.8+
- Node.js 18+
- CUDA 11.8+ (for GPU support)
- 4GB+ RAM (8GB+ recommended)
- 2GB free disk space

### Step-by-Step

1. **Clone Repository**
   ```bash
   git clone https://github.com/yourusername/indic-street-sign-ocr.git
   cd indic-street-sign-ocr
   ```

2. **Setup Python Environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   # or: venv\Scripts\activate  # Windows
   
   pip install -r requirements.txt
   ```

3. **Setup Node.js**
   ```bash
   npm install
   ```

4. **Start Services**
   
   Terminal 1 - OCR Backend:
   ```bash
   python scripts/paddleocr_backend.py
   ```
   
   Terminal 2 - Web Server:
   ```bash
   npm start
   ```

5. **Access Application**
   
   Open browser: `http://localhost:3000`

---

## Docker Deployment

### Dockerfile

Create `Dockerfile`:

```dockerfile
# Multi-stage build
FROM python:3.9-slim as python-base

# Install system dependencies
RUN apt-get update && apt-get install -y \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    wget \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy Python requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy Python scripts
COPY scripts/ ./scripts/

# Node.js stage
FROM node:18-alpine as node-base

WORKDIR /app

# Copy package files
COPY package*.json ./
RUN npm install --production

# Copy application files
COPY server.js ./
COPY public/ ./public/

# Final stage
FROM python:3.9-slim

WORKDIR /app

# Copy from previous stages
COPY --from=python-base /app/scripts ./scripts
COPY --from=python-base /usr/local/lib/python3.9/site-packages /usr/local/lib/python3.9/site-packages
COPY --from=python-base /usr/local/bin /usr/local/bin
COPY --from=node-base /app ./
COPY --from=node-base /usr/local/bin/node /usr/local/bin/
COPY --from=node-base /usr/local/lib/node_modules /usr/local/lib/node_modules

# Environment variables
ENV NODE_ENV=production
ENV PORT=3000
ENV PADDLEOCR_BACKEND_PORT=5057
ENV PADDLEOCR_USE_GPU=false

# Expose ports
EXPOSE 3000 5057

# Start script
COPY docker-start.sh ./
RUN chmod +x docker-start.sh

CMD ["./docker-start.sh"]
```

### docker-start.sh

```bash
#!/bin/bash

# Start OCR backend in background
python scripts/paddleocr_backend.py &

# Wait for backend to initialize
sleep 10

# Start web server
node server.js
```

### Build and Run

```bash
# Build image
docker build -t indic-ocr:latest .

# Run container
docker run -d \
  -p 3000:3000 \
  -p 5057:5057 \
  --name indic-ocr \
  indic-ocr:latest

# View logs
docker logs -f indic-ocr

# Stop container
docker stop indic-ocr

# Remove container
docker rm indic-ocr
```

### Docker Compose

Create `docker-compose.yml`:

```yaml
version: '3.8'

services:
  ocr-backend:
    build: .
    ports:
      - "3000:3000"
      - "5057:5057"
    environment:
      - NODE_ENV=production
      - PADDLEOCR_USE_GPU=false
    volumes:
      - ./models:/root/.paddlex
      - ./uploads:/app/uploads
    restart: unless-stopped
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 4G
        reservations:
          cpus: '1'
          memory: 2G

  # Optional: Add nginx reverse proxy
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
    depends_on:
      - ocr-backend
    restart: unless-stopped
```

Run:
```bash
docker-compose up -d
```

---

## Cloud Deployment

### AWS

#### EC2 Deployment

1. **Launch EC2 Instance**
   - Instance type: `g4dn.xlarge` (GPU) or `t3.medium` (CPU)
   - AMI: Ubuntu 20.04 LTS
   - Security group: Open ports 22, 80, 3000, 5057

2. **Connect and Setup**
   ```bash
   ssh -i your-key.pem ubuntu@your-ec2-ip
   
   # Update system
   sudo apt update && sudo apt upgrade -y
   
   # Install Docker
   curl -fsSL https://get.docker.com -o get-docker.sh
   sudo sh get-docker.sh
   sudo usermod -aG docker ubuntu
   
   # Install NVIDIA drivers (for GPU)
   sudo apt install -y nvidia-driver-470
   sudo reboot
   
   # Install nvidia-docker
   distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
   curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
   curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | \
     sudo tee /etc/apt/sources.list.d/nvidia-docker.list
   sudo apt update
   sudo apt install -y nvidia-docker2
   sudo systemctl restart docker
   ```

3. **Deploy Application**
   ```bash
   # Clone repo
   git clone https://github.com/yourusername/indic-street-sign-ocr.git
   cd indic-street-sign-ocr
   
   # Build and run with GPU
   sudo docker build -t indic-ocr .
   sudo docker run -d \
     --gpus all \
     -p 80:3000 \
     -p 5057:5057 \
     --name indic-ocr \
     indic-ocr
   ```

#### AWS Elastic Beanstalk

1. **Install EB CLI**
   ```bash
   pip install awsebcli
   ```

2. **Initialize EB**
   ```bash
   eb init -p docker indic-ocr-app
   ```

3. **Create Environment**
   ```bash
   eb create indic-ocr-env
   ```

4. **Deploy**
   ```bash
   eb deploy
   ```

---

### Google Cloud Platform

#### Compute Engine

1. **Create VM Instance**
   - Machine type: `n1-standard-2` (CPU) or add GPU
   - Boot disk: Ubuntu 20.04 LTS
   - Allow HTTP/HTTPS traffic

2. **SSH and Deploy**
   ```bash
   gcloud compute ssh your-instance-name
   
   # Install Docker
   sudo apt update
   sudo apt install -y docker.io
   sudo usermod -aG docker $USER
   newgrp docker
   
   # Deploy
   git clone https://github.com/yourusername/indic-street-sign-ocr.git
   cd indic-street-sign-ocr
   docker build -t indic-ocr .
   docker run -d -p 80:3000 -p 5057:5057 indic-ocr
   ```

#### Cloud Run (Serverless)

Create `cloudbuild.yaml`:

```yaml
steps:
  - name: 'gcr.io/cloud-builders/docker'
    args: ['build', '-t', 'gcr.io/$PROJECT_ID/indic-ocr', '.']
  - name: 'gcr.io/cloud-builders/docker'
    args: ['push', 'gcr.io/$PROJECT_ID/indic-ocr']
  - name: 'gcr.io/google.com/cloudsdktool/cloud-sdk'
    entrypoint: gcloud
    args:
      - 'run'
      - 'deploy'
      - 'indic-ocr'
      - '--image'
      - 'gcr.io/$PROJECT_ID/indic-ocr'
      - '--region'
      - 'us-central1'
      - '--platform'
      - 'managed'
      - '--allow-unauthenticated'
      - '--memory'
      - '4Gi'
      - '--cpu'
      - '2'
```

Deploy:
```bash
gcloud builds submit --config cloudbuild.yaml
```

---

### Azure

#### Virtual Machine

1. **Create VM**
   - Image: Ubuntu Server 20.04 LTS
   - Size: Standard_D4s_v3 (or NC6 for GPU)
   - Ports: Allow 22, 80, 3000, 5057

2. **Deploy**
   ```bash
   ssh azureuser@your-vm-ip
   
   # Install Docker
   curl -fsSL https://get.docker.com -o get-docker.sh
   sudo sh get-docker.sh
   
   # Clone and deploy
   git clone https://github.com/yourusername/indic-street-sign-ocr.git
   cd indic-street-sign-ocr
   sudo docker build -t indic-ocr .
   sudo docker run -d -p 80:3000 -p 5057:5057 indic-ocr
   ```

#### Container Instances

```bash
# Create resource group
az group create --name indic-ocr-rg --location eastus

# Create container
az container create \
  --resource-group indic-ocr-rg \
  --name indic-ocr \
  --image yourdockerhub/indic-ocr:latest \
  --cpu 2 \
  --memory 4 \
  --ports 3000 5057 \
  --ip-address Public \
  --dns-name-label indic-ocr
```

---

### Heroku

Create `heroku.yml`:

```yaml
build:
  docker:
    web: Dockerfile
run:
  web: ./docker-start.sh
```

Deploy:
```bash
# Login
heroku login

# Create app
heroku create indic-ocr-app

# Set stack to container
heroku stack:set container

# Deploy
git push heroku main

# Scale
heroku ps:scale web=1

# View logs
heroku logs --tail
```

**Note**: Heroku has limited GPU support. Use CPU mode only.

---

### Railway

1. **Connect Repository**
   - Go to [Railway](https://railway.app)
   - New Project → Deploy from GitHub repo
   - Select your repository

2. **Add Environment Variables**
   ```
   NODE_ENV=production
   PADDLEOCR_USE_GPU=false
   PORT=3000
   ```

3. **Deploy**
   - Railway auto-deploys on push
   - Add custom domain in Settings

---

## GPU Server Deployment

### Requirements

- NVIDIA GPU (GTX 1060 6GB or better)
- CUDA 11.8+ and cuDNN
- 8GB+ RAM
- Ubuntu 20.04 LTS recommended

### Setup Script

Create `setup-gpu-server.sh`:

```bash
#!/bin/bash

# Update system
sudo apt update && sudo apt upgrade -y

# Install NVIDIA drivers
sudo apt install -y nvidia-driver-470
sudo reboot

# After reboot, install CUDA
wget https://developer.download.nvidia.com/compute/cuda/repos/ubuntu2004/x86_64/cuda-ubuntu2004.pin
sudo mv cuda-ubuntu2004.pin /etc/apt/preferences.d/cuda-repository-pin-600
wget https://developer.download.nvidia.com/compute/cuda/12.2.0/local_installers/cuda-repo-ubuntu2004-12-2-local_12.2.0-535.54.03-1_amd64.deb
sudo dpkg -i cuda-repo-ubuntu2004-12-2-local_12.2.0-535.54.03-1_amd64.deb
sudo cp /var/cuda-repo-ubuntu2004-12-2-local/cuda-*-keyring.gpg /usr/share/keyrings/
sudo apt update
sudo apt install -y cuda

# Add to PATH
echo 'export PATH=/usr/local/cuda/bin:$PATH' >> ~/.bashrc
source ~/.bashrc

# Install Docker and nvidia-docker
sudo apt install -y docker.io
sudo usermod -aG docker $USER

distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | \
  sudo tee /etc/apt/sources.list.d/nvidia-docker.list
sudo apt update
sudo apt install -y nvidia-docker2
sudo systemctl restart docker

# Clone and deploy
git clone https://github.com/yourusername/indic-street-sign-ocr.git
cd indic-street-sign-ocr

# Build with GPU support
docker build -t indic-ocr:gpu -f Dockerfile.gpu .

# Run with GPU
docker run -d \
  --gpus all \
  --name indic-ocr \
  -p 80:3000 \
  -p 5057:5057 \
  -e PADDLEOCR_USE_GPU=true \
  indic-ocr:gpu

echo "Setup complete! Access at http://$(curl -s ifconfig.me)"
```

Run:
```bash
chmod +x setup-gpu-server.sh
./setup-gpu-server.sh
```

---

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `PORT` | Web server port | `3000` |
| `PADDLEOCR_BACKEND_PORT` | OCR backend port | `5057` |
| `PADDLEOCR_USE_GPU` | Enable GPU acceleration | `true` |
| `NODE_ENV` | Environment mode | `development` |
| `OCR_BACKEND` | Default OCR backend | `paddle` |
| `OCR_FALLBACK` | Fallback backend | `tesseract` |
| `PADDLEOCR_MODEL_DIR` | Model cache directory | `~/.paddleocr` |

---

## Monitoring

### Health Checks

Add to your deployment:

```bash
# Check web server
curl -f http://localhost:3000/api/health || exit 1

# Check OCR backend
curl -f http://localhost:5057/health || exit 1
```

### Logging

```bash
# Docker logs
docker logs -f indic-ocr

# Systemd service logs
journalctl -u indic-ocr -f
```

### Performance Monitoring

Enable GPU monitoring:
```bash
nvidia-smi -l 1  # Update every second
```

---

## Troubleshooting

### Backend won't start
- Check port availability: `netstat -tlnp | grep 5057`
- Check logs: `docker logs indic-ocr`
- Verify CUDA: `nvidia-smi`

### Out of memory
- Reduce batch size in `paddleocr_backend.py`
- Use CPU mode: `PADDLEOCR_USE_GPU=false`
- Increase Docker memory limit

### Slow inference
- Verify GPU is being used: Check logs for "Device: gpu"
- Check CUDA version compatibility
- Ensure models are cached

---

## 📚 Additional Resources

- [Docker Documentation](https://docs.docker.com)
- [AWS EC2 Documentation](https://docs.aws.amazon.com/ec2)
- [GCP Compute Engine](https://cloud.google.com/compute)
- [Azure VMs](https://docs.microsoft.com/azure/virtual-machines)

## ✅ Deployment Checklist

- [ ] Environment variables configured
- [ ] Ports opened in firewall
- [ ] Health checks enabled
- [ ] Logging configured
- [ ] SSL/TLS certificates (for production)
- [ ] Backup strategy
- [ ] Monitoring alerts
- [ ] Documentation updated

---

**Need Help?** Open an issue on GitHub!
