#!/bin/bash
# deploy-server.sh
# Script to deploy Docker-OSX with saysynth to a remote Linux server

set -e

# Configuration
SERVER_IP="${1:-138.197.72.141}"
SERVER_USER="${2:-root}"

echo "🚀 Deploying saysynth Docker-OSX to ${SERVER_USER}@${SERVER_IP}"

# Step 1: Install Docker and dependencies on server
echo ""
echo "📦 Step 1: Installing Docker and dependencies on server..."
ssh ${SERVER_USER}@${SERVER_IP} << 'ENDSSH'
set -e

# Update system
apt-get update
apt-get upgrade -y

# Install required packages
apt-get install -y \
    apt-transport-https \
    ca-certificates \
    curl \
    gnupg \
    lsb-release \
    qemu-kvm \
    libvirt-daemon-system \
    libvirt-clients \
    bridge-utils \
    cpu-checker

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh
rm get-docker.sh

# Enable and start Docker
systemctl enable docker
systemctl start docker

# Enable KVM
modprobe kvm
echo 1 > /sys/module/kvm/parameters/ignore_msrs

# Make KVM settings persistent
echo "kvm" >> /etc/modules
echo "options kvm ignore_msrs=1" > /etc/modprobe.d/kvm.conf

# Verify KVM is available
if [ -e /dev/kvm ]; then
    echo "✅ KVM is available"
    ls -la /dev/kvm
else
    echo "❌ KVM not available - Docker-OSX will not work!"
    exit 1
fi

# Install Docker Compose
COMPOSE_VERSION=$(curl -s https://api.github.com/repos/docker/compose/releases/latest | grep 'tag_name' | cut -d\" -f4)
curl -L "https://github.com/docker/compose/releases/download/${COMPOSE_VERSION}/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose

# Verify installations
docker --version
docker-compose --version
kvm-ok || echo "KVM check completed"

echo "✅ Server setup complete!"
ENDSSH

# Step 2: Create deployment directory and transfer files
echo ""
echo "📁 Step 2: Creating deployment directory and transferring files..."
ssh ${SERVER_USER}@${SERVER_IP} "mkdir -p /opt/saysynth/docker"

# Transfer Docker files
scp docker-compose.yml ${SERVER_USER}@${SERVER_IP}:/opt/saysynth/docker/
scp Dockerfile ${SERVER_USER}@${SERVER_IP}:/opt/saysynth/docker/
scp setup-macos.sh ${SERVER_USER}@${SERVER_IP}:/opt/saysynth/docker/
scp README.md ${SERVER_USER}@${SERVER_IP}:/opt/saysynth/docker/
scp IMPORTANT-READ-FIRST.md ${SERVER_USER}@${SERVER_IP}:/opt/saysynth/docker/

# Transfer saysynth source (read-only mount)
echo "📦 Transferring saysynth source code..."
rsync -avz --exclude='.git' --exclude='__pycache__' --exclude='*.pyc' \
    ../ ${SERVER_USER}@${SERVER_IP}:/opt/saysynth/source/

# Create output and shared directories
ssh ${SERVER_USER}@${SERVER_IP} "mkdir -p /opt/saysynth/docker/output /opt/saysynth/docker/shared"

# Step 3: Build and start container
echo ""
echo "🐳 Step 3: Building and starting Docker-OSX container..."
ssh ${SERVER_USER}@${SERVER_IP} << 'ENDSSH'
cd /opt/saysynth/docker

# Pull the base image
docker pull sickcodes/docker-osx:latest

# Start the container
docker-compose up -d

echo ""
echo "✅ Container started! Checking status..."
docker-compose ps
docker-compose logs --tail=50

echo ""
echo "🎉 Deployment complete!"
echo ""
echo "Next steps:"
echo "1. Wait 10-20 minutes for macOS to boot"
echo "2. Connect via VNC: vnc://138.197.72.141:5901"
echo "3. Or SSH: ssh user@138.197.72.141 -p 10022 (password: alpine)"
echo "4. Run setup script inside macOS: bash /saysynth/docker/setup-macos.sh"
ENDSSH

echo ""
echo "📊 To monitor the container:"
echo "   ssh ${SERVER_USER}@${SERVER_IP} 'cd /opt/saysynth/docker && docker-compose logs -f'"
echo ""
echo "🔌 To connect to macOS:"
echo "   VNC: vnc://${SERVER_IP}:5901"
echo "   SSH: ssh user@${SERVER_IP} -p 10022"
