#!/bin/bash
# start.sh
# Convenience script to start the Docker-OSX environment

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
