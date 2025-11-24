#!/bin/bash
# DEPRECATED: This script was an experimental approach using Xvfb
# 
# The working solution uses QEMU's built-in VNC with:
#   -display none -vnc 0.0.0.0:99,password=on
# 
# See deploy-server.sh for the current working approach.
# This file is kept for reference only.

# Start Xvfb for headless operation
Xvfb :99 -screen 0 1024x768x16 &
export DISPLAY=:99

# Start the original Docker-OSX entry point
exec /bin/bash -c '! [[ -z $(echo ~/.ssh/id_*) ]] || ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519 -q -N "" <<< y && nohup /usr/bin/ssh-agent &; exec /bin/bash /var/tmp/launch.sh'
