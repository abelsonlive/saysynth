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
COMPOSE_VERSION=\\\$(curl -s https://api.github.com/repos/docker/compose/releases/latest | grep 'tag_name' | cut -d\\" -f4)
curl -L "https://github.com/docker/compose/releases/download/\\\${COMPOSE_VERSION}/docker-compose-\\\$(uname -s)-\\\$(uname -m)" -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose

# Verify installations using full paths
echo "Verifying Docker installation..."
if ! /usr/bin/docker --version &> /dev/null; then
    echo "❌ Docker not found at /usr/bin/docker"
    exit 1
fi

# Wait for Docker daemon to be ready
echo "Waiting for Docker daemon to start..."
for i in {1..30}; do
    if /usr/bin/docker info &> /dev/null; then
        echo "✅ Docker daemon is ready"
        break
    fi
    if [ \\\$i -eq 30 ]; then
        echo "❌ Docker daemon failed to start"
        exit 1
    fi
    sleep 2
done

/usr/bin/docker --version
/usr/local/bin/docker-compose --version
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

# Use full paths to Docker binaries
DOCKER=/usr/bin/docker

# Pull the base image
echo "Pulling Docker-OSX image..."
\\\$DOCKER pull sickcodes/docker-osx:latest

# Build the custom image
echo "Building custom saysynth macOS image..."
\\\$DOCKER build -t saysynth-macos:monterey .

# Create start script
cat > start-container.sh << 'EOF'
#!/bin/bash
cd /opt/saysynth/docker
docker run -i \
  --device /dev/kvm \
  -p 10022:10022 \
  -p 5999:5999 \
  -v /opt/saysynth/source:/saysynth:ro \
  -v \${PWD}/output:/output \
  -v \${PWD}/shared:/shared \
  -v macos-disk:/home/arch/OSX-KVM \
  --privileged \
  -e GENERATE_UNIQUE=true \
  -e SHORTNAME=monterey \
  -e RAM=4 \
  -e CPU_STRING=2 \
  -e CORES=2 \
  -e AUDIO_DRIVER=none \
  -e MASTER_PLIST_URL=https://raw.githubusercontent.com/sickcodes/osx-serial-generator/master/config-custom.plist \
  -e EXTRA="-display none -vnc 0.0.0.0:99,password=on" \
  saysynth-macos:monterey
EOF
chmod +x start-container.sh

# Install screen if not present
if ! command -v screen &> /dev/null; then
    echo "Installing screen..."
    apt-get install -y screen
fi

# Start container in screen session
echo "Starting container in screen session..."
screen -dmS macos ./start-container.sh

# Wait a moment for container to start
sleep 10

# Check container status
echo ""
echo "✅ Container started! Checking status..."
\\\$DOCKER ps | head -2

echo ""
echo "Waiting for QEMU to start (60 seconds)..."
sleep 60

# Set VNC password
echo "Setting VNC password..."
screen -S macos -X stuff "change vnc password^M"
sleep 2
screen -S macos -X stuff "alpine^M"
sleep 1
echo "✅ VNC password set to: alpine"

echo ""
echo "🎉 Deployment complete!"
echo ""
echo "Next steps:"
echo "1. Connect via VNC to complete macOS installation:"
echo "   ssh -L 5999:localhost:5999 root@${SERVER_IP} -N"
echo "   Then connect to vnc://localhost:5999 (password: alpine)"
echo ""
echo "2. In macOS Disk Utility:"
echo "   - Erase the largest disk (~200GB) as APFS"
echo "   - Install macOS Monterey"
echo ""
echo "3. After installation, enable SSH in System Preferences → Sharing → Remote Login"
echo ""
echo "4. Then SSH in and run setup: ssh user@${SERVER_IP} -p 10022"
echo "   (Create username 'user' with password 'alpine' during setup)"
ENDSSH

echo ""
echo "📊 To monitor the container:"
echo "   ssh ${SERVER_USER}@${SERVER_IP} 'screen -r macos'  # Ctrl+A then D to detach"
echo "   ssh ${SERVER_USER}@${SERVER_IP} 'docker ps'"
echo "   ssh ${SERVER_USER}@${SERVER_IP} 'docker logs <container-id>'"
echo ""
echo "🔌 To connect to macOS:"
echo "   VNC: ssh -L 5999:localhost:5999 ${SERVER_USER}@${SERVER_IP} -N"
echo "        Then: vnc://localhost:5999 (password: alpine)"
echo "   SSH: ssh user@${SERVER_IP} -p 10022 (after enabling in macOS)"
