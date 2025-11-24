#!/bin/bash
# setup-audio-host.sh
# DEPRECATED: This script was for streaming audio from Docker to host via PulseAudio
#
# The current deployment approach runs headless on a remote server without audio streaming.
# Audio files are generated and saved to disk, then copied back to the local machine.
#
# This file is kept for reference only in case audio streaming is needed in the future.
# Script to run on macOS HOST to set up PulseAudio for receiving audio from Docker

set -e

echo "🔊 Setting up audio streaming on macOS host..."

# Install PulseAudio via Homebrew on host
if ! command -v pulseaudio &> /dev/null; then
    echo "📦 Installing PulseAudio..."
    brew install pulseaudio
fi

# Create PulseAudio config directory
mkdir -p ~/.config/pulse

# Configure PulseAudio to accept network connections
cat > ~/.config/pulse/default.pa << 'EOF'
#!/usr/bin/pulseaudio -nF

# Load standard modules
.include /opt/homebrew/etc/pulse/default.pa

# Load network modules for receiving audio from Docker
load-module module-native-protocol-tcp auth-ip-acl=127.0.0.1;172.16.0.0/12 auth-anonymous=1

# Load module to play audio through macOS speakers
load-module module-coreaudio-detect
EOF

# Create PulseAudio client config
cat > ~/.config/pulse/client.conf << 'EOF'
# Allow local connections
autospawn = yes
daemon-binary = /opt/homebrew/bin/pulseaudio
EOF

# Start PulseAudio in the background
echo "🎵 Starting PulseAudio daemon..."
pulseaudio --kill 2>/dev/null || true
sleep 1
pulseaudio --start --log-target=syslog

# Verify PulseAudio is running
if pgrep -x "pulseaudio" > /dev/null; then
    echo "✅ PulseAudio is running"
    pactl info
else
    echo "❌ Failed to start PulseAudio"
    exit 1
fi

echo ""
echo "✨ Audio setup complete!"
echo ""
echo "PulseAudio is now listening on port 4713"
echo "Docker containers can stream audio to: host.docker.internal:4713"
echo ""
echo "To stop PulseAudio: pulseaudio --kill"
echo "To restart: pulseaudio --start"
