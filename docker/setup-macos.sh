#!/bin/bash
# setup-macos.sh
# Script to run inside macOS after boot to install Python, uv, and saysynth

set -e

echo "🍎 Setting up saysynth on macOS Monterey..."

# Install Homebrew if not already installed
if ! command -v brew &> /dev/null; then
    echo "📦 Installing Homebrew..."
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
fi

# Install Python 3.12
echo "🐍 Installing Python 3.12..."
brew install python@3.12

# Install uv package manager
echo "📦 Installing uv..."
curl -LsSf https://astral.sh/uv/install.sh | sh

# Add uv to PATH
export PATH="$HOME/.cargo/bin:$PATH"

# Create working directory
mkdir -p ~/saysynth-workspace
cd ~/saysynth-workspace

# Clone or copy saysynth
if [ -d "/Volumes/saysynth" ]; then
    echo "📂 Copying saysynth from shared volume..."
    cp -r /Volumes/saysynth/* .
elif [ -d "/saysynth" ]; then
    echo "📂 Copying saysynth from mount..."
    cp -r /saysynth/* .
else
    echo "⚠️  Warning: saysynth source not found, will install from git..."
    git clone https://gitlab.com/gltd/saysynth.git .
fi

# Set Python version
echo "3.12" > .python-version

# Install saysynth
echo "🎵 Installing saysynth..."
uv sync --extra dev

# Verify installation
echo "✅ Verifying installation..."
uv run sy --help

# Download NLTK data
echo "📚 Downloading NLTK data..."
uv run python -c "from saysynth.lib import nlp; print('NLTK data ready')"

# Configure audio output
echo "🔊 Configuring audio..."
# Set default audio device to TCP stream
defaults write com.apple.audio.AudioDeviceOutput -dict "PulseAudio" -bool true

echo "✨ Setup complete!"
echo ""
echo "You can now run saysynth commands:"
echo "  uv run sy version"
echo "  uv run sy note C3"
echo ""
echo "Output files will be saved to ~/output/"
