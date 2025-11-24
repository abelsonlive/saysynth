#!/bin/bash
# create-droplet.sh
# Create a DigitalOcean droplet for Docker-OSX with saysynth

# Configuration
SSH_KEY_ID="${SSH_KEY_ID:-${1}}"
DROPLET_NAME="${DROPLET_NAME:-saysynth-docker-osx}"
DROPLET_SIZE="${DROPLET_SIZE:-s-4vcpu-8gb}"
DROPLET_REGION="${DROPLET_REGION:-nyc3}"

# Validate SSH_KEY_ID is provided
if [ -z "${SSH_KEY_ID}" ]; then
    echo "Error: SSH_KEY_ID is required"
    echo ""
    echo "Usage: $0 <ssh_key_id>"
    echo "   or: SSH_KEY_ID=<ssh_key_id> $0"
    echo ""
    echo "Get your SSH key ID with: doctl compute ssh-key list"
    exit 1
fi

echo "Creating droplet with SSH key ID: ${SSH_KEY_ID}"

doctl compute droplet create "${DROPLET_NAME}" \
  --size "${DROPLET_SIZE}" \
  --image ubuntu-24-04-x64 \
  --region "${DROPLET_REGION}" \
  --enable-monitoring \
  --enable-ipv6 \
  --ssh-keys "${SSH_KEY_ID}" \
  --tag-names saysynth,docker-osx \
  --format ID,Name,PublicIPv4,Status,Region
