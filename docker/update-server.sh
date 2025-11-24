#!/bin/bash
# update-server.sh - Update saysynth code on remote server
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

echo "🔄 Updating saysynth on ${SERVER_IP}"
echo ""

# Transfer updated source code
echo "📦 Transferring source code..."
rsync -az --exclude='.git' --exclude='__pycache__' --exclude='*.pyc' --exclude='.venv' \
    ../ ${SERVER_USER}@${SERVER_IP}:/opt/saysynth/source/

# Update setup script
echo "📦 Updating setup script..."
scp setup-macos.sh ${SERVER_USER}@${SERVER_IP}:/opt/saysynth/docker/

echo ""
echo "✅ Update complete!"
echo ""
echo "To update saysynth in macOS, SSH in and run:"
echo "  ssh -p 10022 <username>@${SERVER_IP}"
echo "  cd ~/saysynth-workspace && uv sync"
