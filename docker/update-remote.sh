#!/bin/bash
# update-remote.sh - Update saysynth, midi-utils, and asclpy on remote macOS server
set -e

REMOTE_HOST="saysynth-macos"
SAYSYNTH_DIR="~/saysynth-workspace"

echo "🔄 Updating saysynth and dependencies on ${REMOTE_HOST}"
echo ""

# Update saysynth - this is the main package with pyproject.toml
echo "📦 Transferring saysynth source code..."
rsync -az --delete --exclude='.git' --exclude='__pycache__' --exclude='*.pyc' --exclude='.venv' --exclude='*.egg-info' --exclude='build/' --exclude='dist/' --exclude='public/' \
    /Users/abelsonlive/code/saysynth/ ${REMOTE_HOST}:${SAYSYNTH_DIR}/

# Update midi-utils as an editable dependency
echo "📦 Transferring midi-utils source code..."
rsync -az --delete --exclude='.git' --exclude='__pycache__' --exclude='*.pyc' --exclude='.venv' --exclude='*.egg-info' --exclude='build/' --exclude='dist/' \
    /Users/abelsonlive/code/midi-utils/ ${REMOTE_HOST}:~/midi-utils/

# Update asclpy as an editable dependency  
echo "📦 Transferring asclpy source code..."
rsync -az --delete --exclude='.git' --exclude='__pycache__' --exclude='*.pyc' --exclude='.venv' --exclude='*.egg-info' --exclude='build/' --exclude='dist/' \
    /Users/abelsonlive/code/asclpy/ ${REMOTE_HOST}:~/asclpy/

# Sync dependencies on remote
echo ""
echo "🔧 Installing dependencies on remote server..."
ssh ${REMOTE_HOST} "cd ${SAYSYNTH_DIR} && ~/.local/bin/uv sync --dev"

echo ""
echo "✅ Update complete!"
echo ""
echo "The remote server now has:"
echo "  - Latest saysynth code with tuning fix"
echo "  - Latest midi-utils with asclpy integration"
echo "  - Latest asclpy with 150+ tuning systems"
echo ""
echo "You can now test the tuning functionality:"
echo "  ./docker/play-remote-seq.sh performances/2022-08-24/1-monks.yml"
