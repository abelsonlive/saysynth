#!/bin/bash
# Start Xvfb for headless operation
Xvfb :99 -screen 0 1024x768x16 &
export DISPLAY=:99

# Start the original Docker-OSX entry point
exec /bin/bash -c '! [[ -z $(echo ~/.ssh/id_*) ]] || ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519 -q -N "" <<< y && nohup /usr/bin/ssh-agent &; exec /bin/bash /var/tmp/launch.sh'
