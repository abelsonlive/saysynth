#!/bin/bash
# deploy-server.sh - Deploy Docker-OSX with saysynth to remote server
set -e

# Validate arguments
if [ -z "$1" ]; then
    echo "❌ Error: Server IP required"
    echo ""
    echo "Usage: $0 <server_ip> [user]"
    echo "Example: $0 68.183.49.108"
    exit 1
fi

SERVER_IP="$1"
SERVER_USER="${2:-root}"

echo "🚀 Deploying saysynth to ${SERVER_USER}@${SERVER_IP}"
echo ""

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

# Transfer setup script
echo "Copying setup script..."
scp setup-macos.sh ${SERVER_USER}@${SERVER_IP}:/opt/saysynth/docker/

# Transfer saysynth source
echo "Transferring saysynth source (~2-5 minutes)..."
rsync -az --exclude='.git' --exclude='__pycache__' --exclude='*.pyc' --exclude='.venv' \
    ../ ${SERVER_USER}@${SERVER_IP}:/opt/saysynth/source/

# Step 3: Start container
echo ""
echo "🐳 Step 3: Starting Docker-OSX container..."
ssh ${SERVER_USER}@${SERVER_IP} << 'ENDSSH'
cd /opt/saysynth/docker

# Pull Docker-OSX image
echo "Pulling sickcodes/docker-osx:latest..."
docker pull sickcodes/docker-osx:latest

# Create startup script
cat > start-container.sh << 'EOF'
#!/bin/bash
docker run -i \
  --name saysynth-macos \
  --device /dev/kvm \
  --privileged \
  -p 10022:10022 \
  -p 5999:5999 \
  -v /opt/saysynth/source:/saysynth:ro \
  -v macos-disk:/home/arch/OSX-KVM \
  -e GENERATE_UNIQUE=true \
  -e SHORTNAME=monterey \
  -e RAM=4 \
  -e CPU_STRING=2 \
  -e CORES=2 \
  -e AUDIO_DRIVER=none \
  -e MASTER_PLIST_URL=https://raw.githubusercontent.com/sickcodes/osx-serial-generator/master/config-custom.plist \
  -e "EXTRA=-display none -vnc 0.0.0.0:99,password=on" \
  sickcodes/docker-osx:latest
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
echo "✅ Container started!"
\\\$DOCKER ps
ENDSSH

echo ""
echo "🎉 Deployment complete!"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "NEXT STEPS"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "1. Wait 2-3 minutes for QEMU to start"
echo ""
echo "2. Connect via VNC:"
echo "   Terminal 1: ssh -L 5999:localhost:5999 ${SERVER_USER}@${SERVER_IP} -N"
echo "   Terminal 2: open vnc://localhost:5999"
echo "   Password: alpine"
echo ""
echo "3. Install macOS Monterey (10-30 minutes):"
echo "   - Disk Utility: Erase largest disk as APFS"
echo "   - Install macOS Monterey"
echo "   - Create user account during setup"
echo ""
echo "4. In macOS, enable SSH:"
echo "   System Preferences → Sharing → Remote Login"
echo ""
echo "5. SSH into macOS and run setup:"
echo "   scp -P 10022 setup-macos.sh <username>@${SERVER_IP}:~/"
echo "   ssh -p 10022 <username>@${SERVER_IP}"
echo "   bash ~/setup-macos.sh"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "MONITORING"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "Container status:  ssh ${SERVER_USER}@${SERVER_IP} 'docker ps'"
echo "Container logs:    ssh ${SERVER_USER}@${SERVER_IP} 'docker logs -f saysynth-macos'"
echo "Screen session:    ssh ${SERVER_USER}@${SERVER_IP} 'screen -r macos'"
echo "                   (Press Ctrl+A then D to detach)"
echo ""
