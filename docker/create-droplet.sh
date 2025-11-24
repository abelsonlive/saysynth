#!/bin/bash
# create-droplet.sh - Create DigitalOcean droplet for Docker-OSX
set -e

# Configuration
SSH_KEY_ID="${SSH_KEY_ID:-${1}}"
DROPLET_NAME="${DROPLET_NAME:-saysynth-macos}"
DROPLET_SIZE="${DROPLET_SIZE:-s-4vcpu-8gb}"
DROPLET_REGION="${DROPLET_REGION:-nyc3}"
DROPLET_IMAGE="ubuntu-24-04-x64"

# Validate SSH_KEY_ID
if [ -z "${SSH_KEY_ID}" ]; then
    echo "❌ Error: SSH_KEY_ID is required"
    echo ""
    echo "Usage:"
    echo "  $0 <ssh_key_id>"
    echo "  SSH_KEY_ID=<id> $0"
    echo ""
    echo "Find your SSH key ID:"
    echo "  doctl compute ssh-key list"
    exit 1
fi

# Create droplet
echo "🚀 Creating droplet: ${DROPLET_NAME}"
echo "   Size: ${DROPLET_SIZE} (~\$48/month)"
echo "   Region: ${DROPLET_REGION}"
echo ""

DROPLET_ID=$(doctl compute droplet create "${DROPLET_NAME}" \
  --size "${DROPLET_SIZE}" \
  --image "${DROPLET_IMAGE}" \
  --region "${DROPLET_REGION}" \
  --enable-monitoring \
  --enable-ipv6 \
  --ssh-keys "${SSH_KEY_ID}" \
  --tag-names saysynth,docker-osx \
  --format ID \
  --no-header)

if [ -z "${DROPLET_ID}" ]; then
    echo "❌ Failed to create droplet"
    exit 1
fi

echo "✅ Droplet created (ID: ${DROPLET_ID})"
echo ""
echo "⏳ Waiting for IP assignment..."

# Wait for IP assignment
for i in {1..30}; do
    DROPLET_IP=$(doctl compute droplet get "${DROPLET_ID}" --format PublicIPv4 --no-header)
    if [ -n "${DROPLET_IP}" ]; then
        break
    fi
    sleep 2
done

if [ -z "${DROPLET_IP}" ]; then
    echo "❌ Failed to get droplet IP"
    exit 1
fi

echo "✅ Droplet ready: ${DROPLET_IP}"
echo ""
echo "Next steps:"
echo "  1. Wait 30-60 seconds for SSH to become available"
echo "  2. Deploy: ./deploy-server.sh ${DROPLET_IP}"
