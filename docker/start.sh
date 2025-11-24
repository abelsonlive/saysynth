#!/bin/bash
# start.sh - Local development startup script using docker-compose
#
# NOTE: This script is for LOCAL DEVELOPMENT ONLY and uses docker-compose.
# For production deployment to remote Linux servers, use deploy-server.sh instead.
#
# The production approach uses `docker run -i` in a screen session because:
# - Avoids -monitor stdio issues that cause container exits
# - Provides persistent session management via screen
# - Uses headless VNC (display :99 on port 5999)
#
# See deploy-server.sh for the production deployment approach.

set -e

echo "🚀 Starting saysynth Docker-OSX environment..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker Desktop."
    exit 1
fi

# Check if KVM is available (for Linux hosts)
if [ "$(uname)" = "Linux" ]; then
    if [ ! -w /dev/kvm ]; then
        echo "❌ /dev/kvm is not accessible. You may need to run with sudo or add your user to the kvm group."
        exit 1
    fi
fi

# Create necessary directories
mkdir -p output shared

# Build and start the container
echo "📦 Building Docker image (this may take a while on first run)..."
docker-compose build

echo "🎬 Starting container..."
docker-compose up -d

echo ""
echo "✨ Container started!"
echo ""
echo "📺 Access macOS via VNC:"
echo "   - Connect to: vnc://localhost:5900"
echo "   - Default password: (none, press enter)"
echo ""
echo "🔌 SSH into macOS:"
echo "   - ssh user@localhost -p 10022"
echo ""
echo "📊 View container logs:"
echo "   - docker-compose logs -f"
echo ""
echo "⏹️  Stop the container:"
echo "   - docker-compose down"
echo ""
echo "⚠️  First boot will take 10-20 minutes to install macOS."
echo "   You can monitor progress via VNC or logs."
echo ""
