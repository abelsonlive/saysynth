#!/bin/bash
# update-server.sh
# Script to update saysynth code on the remote server

set -e

# Configuration
SERVER_IP="${1:-138.197.72.141}"
SERVER_USER="${2:-root}"

echo "🔄 Updating saysynth on ${SERVER_USER}@${SERVER_IP}"

# Step 1: Transfer updated source code
echo ""
echo "📦 Step 1: Transferring updated saysynth source code..."
rsync -avz --exclude='.git' --exclude='__pycache__' --exclude='*.pyc' \
    ../ ${SERVER_USER}@${SERVER_IP}:/opt/saysynth/source/

# Step 2: Update Docker files if changed
echo ""
echo "🐳 Step 2: Updating Docker configuration files..."
scp docker-compose.yml ${SERVER_USER}@${SERVER_IP}:/opt/saysynth/docker/ 2>/dev/null || true
scp Dockerfile ${SERVER_USER}@${SERVER_IP}:/opt/saysynth/docker/ 2>/dev/null || true
scp setup-macos.sh ${SERVER_USER}@${SERVER_IP}:/opt/saysynth/docker/ 2>/dev/null || true

# Step 3: Restart container (if needed)
echo ""
read -p "Restart Docker container? (y/N) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "🔄 Restarting container..."
    ssh ${SERVER_USER}@${SERVER_IP} << 'ENDSSH'
cd /opt/saysynth/docker
docker-compose restart
echo "✅ Container restarted"
docker-compose ps
ENDSSH
else
    echo "ℹ️  Skipping container restart"
    echo "   Updated files are available at /opt/saysynth/source/ inside the container"
    echo "   Run 'cd ~/saysynth-workspace && uv sync' inside macOS to update Python packages"
fi

echo ""
echo "✅ Update complete!"
