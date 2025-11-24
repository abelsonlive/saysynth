# saysynth Docker-OSX Deployment

Run saysynth on macOS Monterey 12.x in a Docker container on remote Linux servers.

## Overview

This setup deploys macOS Monterey (the last version with full `say` command support) on a remote Linux server using Docker-OSX with KVM virtualization.

**Architecture:**
- **Host**: Ubuntu 24.04 Linux server with KVM
- **Container**: Docker-OSX running macOS Monterey
- **Access**: VNC (GUI) and SSH (CLI)
- **Workflow**: Generate audio in macOS, retrieve via SCP

### Why Remote Deployment?

**Docker-OSX requires KVM virtualization**, which is only available on Linux hosts. You **cannot** run Docker-OSX on macOS, even with Docker Desktop, because:

- macOS does not provide `/dev/kvm` (Linux kernel module)
- Docker Desktop on macOS runs inside a Linux VM without nested virtualization
- Apple's hypervisor doesn't support KVM passthrough

### Supported Providers

- **DigitalOcean** (recommended, KVM-enabled droplets)
- **AWS EC2** (use bare metal or KVM-enabled instances)
- **Hetzner Cloud**
- **Linode**
- Any VPS provider with KVM support

## Quick Start

### 1. Prerequisites

- **Local Machine**: macOS or Linux with `doctl`, `ssh`, `scp`
- **DigitalOcean Account**: API token configured with `doctl`
- **SSH Key**: Added to DigitalOcean (`doctl compute ssh-key list`)

### 2. Create Server

```bash
export SSH_KEY_ID=your_key_id  # From: doctl compute ssh-key list
./create-droplet.sh
```

Wait 30-60 seconds for server to boot, then note the IP address.

### 3. Deploy

```bash
./deploy-server.sh <SERVER_IP>
```

This installs Docker, starts the macOS container, and sets up VNC access (10-15 minutes).

### 4. Install macOS

**Terminal 1** - Create VNC tunnel:
```bash
ssh -L 5999:localhost:5999 root@<SERVER_IP> -N
```

**Terminal 2** - Connect via VNC:
```bash
open vnc://localhost:5999  # Password: alpine
```

In macOS:
1. **Disk Utility**: Erase largest disk (~200GB) as APFS
2. **Install macOS Monterey** (10-30 minutes)
3. **Create user account** during setup
4. **Enable SSH**: System Preferences → Sharing → Remote Login

### 5. Install saysynth

**Set up SSH key** (optional but recommended):
```bash
ssh-keygen -t ed25519 -f ~/.ssh/saysynth_macos -N ""
ssh-copy-id -i ~/.ssh/saysynth_macos -p 10022 <USERNAME>@<SERVER_IP>

# Add to ~/.ssh/config
cat >> ~/.ssh/config << EOF
Host saysynth-macos
    HostName <SERVER_IP>
    Port 10022
    User <USERNAME>
    IdentityFile ~/.ssh/saysynth_macos
EOF
```

**Install dependencies**:
```bash
scp -P 10022 setup-macos.sh <USERNAME>@<SERVER_IP>:~/
ssh -p 10022 <USERNAME>@<SERVER_IP>
bash ~/setup-macos.sh  # Requires your macOS password for Homebrew
```

### 6. Generate Audio

```bash
# Generate audio file
ssh saysynth-macos 'cd ~/saysynth-workspace && uv run sy note C3 --output ~/test.aiff'

# Copy to local machine
scp saysynth-macos:~/saysynth-workspace/test.aiff ~/Desktop/

# Play it
open ~/Desktop/test.aiff
```

## Usage

### Generate Audio Files

```bash
# Single note
ssh saysynth-macos 'cd ~/saysynth-workspace && uv run sy note A4 --duration 3000 --output ~/note.aiff'

# With phoneme randomization
ssh saysynth-macos 'cd ~/saysynth-workspace && uv run sy note D#3 --randomize-phoneme Fred:drone --output ~/drone.aiff'

# Chord
ssh saysynth-macos 'cd ~/saysynth-workspace && uv run sy chord C2 --chord min6 --duration 5000 --output ~/chord.aiff'
```

### Retrieve Files

```bash
# Single file
scp saysynth-macos:~/saysynth-workspace/test.aiff ~/Desktop/

# Multiple files
scp saysynth-macos:~/saysynth-workspace/*.aiff ~/Desktop/audio/

# List files
ssh saysynth-macos 'ls -lh ~/saysynth-workspace/*.aiff'
```

### Update saysynth Code

```bash
# Update source on server
./update-server.sh <SERVER_IP>

# Reinstall in macOS
ssh saysynth-macos 'cd ~/saysynth-workspace && uv sync'
```

## Management

### Container Status

```bash
# Check running containers
ssh root@<SERVER_IP> 'docker ps'

# View logs
ssh root@<SERVER_IP> 'docker logs -f saysynth-macos'

# Check screen session
ssh root@<SERVER_IP> 'screen -ls'
ssh root@<SERVER_IP> 'screen -r macos'  # Ctrl+A then D to detach
```

### Restart Container

```bash
ssh root@<SERVER_IP>
screen -S macos -X quit  # Stop screen session and container
/opt/saysynth/docker/start-container.sh  # Restart
```

### Monitor Resources

```bash
ssh root@<SERVER_IP>
htop              # CPU/RAM usage
docker stats      # Container stats
df -h             # Disk usage
```

### Clean Up

```bash
# Delete droplet (saves $$$)
doctl compute droplet delete saysynth-macos --force
```

⚠️ **Warning**: This permanently deletes all data. Download any files first!

## Troubleshooting

### Container Exits Immediately

**Check logs**:
```bash
ssh root@<SERVER_IP> 'docker logs saysynth-macos'
```

**Common causes**:
- Using `-it` instead of `-i` flag (causes monitor stdio issues)
- Insufficient RAM (need 8GB+)
- KVM not enabled: `ssh root@<SERVER_IP> 'ls -l /dev/kvm'`

### Can't Connect to VNC

1. Verify SSH tunnel is running: `ps aux | grep "ssh -L 5999"`
2. Check container is running: `ssh root@<SERVER_IP> 'docker ps'`
3. Verify VNC password is set to 'alpine'
4. Try `vnc://localhost:5999` (not vnc://localhost:5900)

### macOS Installation Stuck

1. Installation can take 10-30 minutes (sometimes longer)
2. Connect via VNC to see actual progress
3. Check disk space: `ssh root@<SERVER_IP> 'df -h'`
4. If stuck >30 minutes, restart container

### SSH to macOS Not Working

1. Verify Remote Login enabled in System Preferences → Sharing
2. Test from server: `ssh root@<SERVER_IP> 'ssh -p 10022 localhost'`
3. Check port forwarding: Container port 22 → Host port 10022
4. Try password authentication first, then set up SSH keys

### KVM Not Available

```bash
ssh root@<SERVER_IP>

# Check if KVM device exists
ls -la /dev/kvm

# Verify CPU supports virtualization
kvm-ok

# Load KVM module
modprobe kvm
modprobe kvm_intel  # or kvm_amd
```

### Out of Disk Space

```bash
# Check usage
df -h
docker system df

# Clean up
docker system prune -a
docker volume prune
```

## Technical Details

### System Requirements

**Minimum**:
- 4 vCPUs with KVM support
- 8 GB RAM
- 50 GB SSD
- Ubuntu 22.04 or 24.04 LTS

**Recommended**:
- 8 vCPUs
- 16 GB RAM
- 100 GB SSD

### Architecture

```
┌─────────────────────────────────────────┐
│ DigitalOcean Droplet (Ubuntu 24.04)    │
│                                         │
│  ┌───────────────────────────────────┐ │
│  │ Docker Container                  │ │
│  │                                   │ │
│  │  ┌─────────────────────────────┐ │ │
│  │  │ QEMU/KVM                    │ │ │
│  │  │                             │ │ │
│  │  │  ┌───────────────────────┐ │ │ │
│  │  │  │ macOS Monterey 12.x   │ │ │ │
│  │  │  │                       │ │ │ │
│  │  │  │  saysynth + `say`     │ │ │ │
│  │  │  └───────────────────────┘ │ │ │
│  │  └─────────────────────────────┘ │ │
│  │                                   │ │
│  │  Ports:                           │ │
│  │   - 5999: VNC (display :99)       │ │
│  │   - 10022: SSH to macOS           │ │
│  └───────────────────────────────────┘ │
└─────────────────────────────────────────┘
          ↑                    ↓
    SSH Tunnel              SCP Files
   (VNC access)          (Audio files)
```

### Cost Estimate (DigitalOcean)

- **s-4vcpu-8gb**: $48/month ($0.071/hour)
- **s-8vcpu-16gb**: $96/month ($0.143/hour)

💡 **Tip**: Delete when not in use, recreate as needed. You only pay for uptime.

### Port Forwarding

- **Host Port 5999** → Container VNC (display :99)
- **Host Port 10022** → macOS SSH (port 22)

### Volumes

- `/opt/saysynth/source` → Read-only saysynth source code
- `macos-disk` → Persistent macOS installation (~30GB)

## Security

### Firewall Configuration

```bash
ssh root@<SERVER_IP>
ufw allow 22/tcp      # SSH
ufw allow 10022/tcp   # macOS SSH
ufw enable
```

**Important**: VNC (port 5999) is **unencrypted**. Always use SSH tunneling:
```bash
ssh -L 5999:localhost:5999 root@<SERVER_IP> -N
```

### Change Default Password

```bash
ssh -p 10022 <USERNAME>@<SERVER_IP>
passwd
```

### Set Up SSH Keys

```bash
ssh-keygen -t ed25519 -f ~/.ssh/saysynth_macos -N ""
ssh-copy-id -i ~/.ssh/saysynth_macos -p 10022 <USERNAME>@<SERVER_IP>
```

## Known Limitations

- **KVM Required**: Only works on Linux hosts with KVM support
- **First Boot Slow**: macOS installation takes 10-30 minutes
- **Resource Intensive**: Minimum 4 vCPUs, 8GB RAM, 50GB disk
- **Manual Setup**: User account and SSH must be configured via VNC
- **File Transfer**: No automatic volume mounts; use SCP
- **macOS Version**: Limited to Monterey 12.x for full `say` command support
- **No Encryption**: VNC traffic is unencrypted (use SSH tunneling)
- **Single User**: One macOS instance per container

## Files

- **create-droplet.sh** - Create DigitalOcean droplet
- **deploy-server.sh** - Deploy container to server
- **update-server.sh** - Update saysynth source code
- **setup-macos.sh** - Install dependencies in macOS

## Resources

- [Docker-OSX Documentation](https://github.com/sickcodes/Docker-OSX)
- [saysynth Documentation](https://docs.saysynth.org)
- [DigitalOcean API](https://docs.digitalocean.com/reference/api/)
