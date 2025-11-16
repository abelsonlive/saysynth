# Dockerfile for macOS 12.x (Monterey) with saysynth
# Based on sickcodes/docker-osx
# Using 'latest' tag which supports macOS 12.x

FROM sickcodes/docker-osx:latest

# Set environment variables
ENV DISPLAY=:0

# Create volume mount points
VOLUME ["/home/arch/saysynth"]
VOLUME ["/home/arch/output"]

# Expose ports
# VNC: 5900
# Screen sharing: 5900
# SSH: 10022
EXPOSE 5900 10022

# Note: The actual macOS installation and saysynth setup 
# will happen via the init script after the container starts
# Audio configuration will be done inside macOS using the setup script
