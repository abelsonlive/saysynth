#!/bin/bash
# setup-macos.sh
# Script to run inside macOS after boot to install Python, uv, and saysynth

set -e

echo "🍎 Setting up saysynth on macOS Monterey..."

# Install Homebrew if not already installed
if ! command -v brew &> /dev/null; then
    echo "📦 Installing Homebrew (you may be prompted for your password)..."
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
    
    # Add Homebrew to PATH for Apple Silicon or Intel
    if [ -d "/opt/homebrew/bin" ]; then
        echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zshrc
        eval "$(/opt/homebrew/bin/brew shellenv)"
    elif [ -d "/usr/local/bin/brew" ]; then
        echo 'eval "$(/usr/local/bin/brew shellenv)"' >> ~/.zshrc
        eval "$(/usr/local/bin/brew shellenv)"
    fi
fi

# Install Python 3.12
echo "🐍 Installing Python 3.12..."
brew install python@3.12

# Verify Python installation
if ! command -v python3.12 &> /dev/null; then
    echo "⚠️ python3.12 not in PATH, attempting to link..."
    brew link python@3.12
fi
echo "✅ Python installed: $(which python3.12 || echo 'not found')"

# Install uv package manager
echo "📦 Installing uv..."
curl -LsSf https://astral.sh/uv/install.sh | sh

# Add uv to PATH (both .cargo/bin and .local/bin for compatibility)
if [ -d "$HOME/.cargo/bin" ]; then
    echo 'export PATH="$HOME/.cargo/bin:$PATH"' >> ~/.zshrc
    export PATH="$HOME/.cargo/bin:$PATH"
fi
if [ -d "$HOME/.local/bin" ]; then
    echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc
    export PATH="$HOME/.local/bin:$PATH"
fi

# Verify uv is accessible
if ! command -v uv &> /dev/null; then
    echo "❌ uv installation failed or not in PATH"
    exit 1
fi
echo "✅ uv installed: $(which uv)"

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

echo "✨ Setup complete!"
echo ""
echo "You can now run saysynth commands:"
echo "  uv run sy version"
echo "  uv run sy note C3"
echo ""
echo "Output files will be saved to ~/output/"
