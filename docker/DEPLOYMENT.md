# saysynth Server Deployment Guide

This guide covers deploying saysynth with Docker-OSX to a remote Linux server.

## Why Remote Deployment?

**Docker-OSX requires KVM virtualization**, which is only available on Linux hosts. You **cannot** run Docker-OSX on macOS, even with Docker Desktop, because:

- macOS does not provide `/dev/kvm` (Linux kernel module)
- Docker Desktop on macOS runs inside a Linux VM without nested virtualization
- Apple's hypervisor doesn't support KVM passthrough

Therefore, for production use of saysynth (which requires macOS ≤12.x for the `say` DSL), you must deploy to a Linux server.

## Server Requirements

### Minimum Specs
- **CPU**: 4 vCPUs with KVM support
- **RAM**: 8 GB
- **Disk**: 50 GB SSD
- **OS**: Ubuntu 22.04 or 24.04 LTS

### Recommended Specs
- **CPU**: 8 vCPUs
- **RAM**: 16 GB
- **Disk**: 100 GB SSD

### Supported Providers
- **DigitalOcean** (recommended, KVM-enabled droplets)
- **AWS EC2** (use bare metal or KVM-enabled instances)
- **Hetzner Cloud**
- **Linode**
- Any VPS provider with KVM support

## Quick Deployment to DigitalOcean

### Prerequisites

1. Install `doctl` (DigitalOcean CLI):
   ```bash
   brew install doctl
   ```

2. Authenticate:
   ```bash
   doctl auth init
   ```

### Step 1: Create a Droplet

```bash
# Set your SSH key ID (find with: doctl compute ssh-key list)
export SSH_KEY_ID=your_key_id_here
./create-droplet.sh
```

This creates:
- 4 vCPU, 8GB RAM droplet
- Ubuntu 24.04 LTS
- ~$48/month ($0.071/hour)
- Located in NYC3 datacenter

Get the droplet IP:
```bash
doctl compute droplet list
```

### Step 2: Deploy saysynth

Run the automated deployment script:

```bash
cd /path/to/saysynth/docker
./deploy-server.sh <DROPLET_IP>
```

This script will:
1. Install Docker and dependencies
2. Enable KVM virtualization
3. Transfer all necessary files
4. Start the container in a persistent screen session
5. Automatically set VNC password to 'alpine'

**The deployment takes about 5-10 minutes**, but macOS installation inside the container takes an additional 10-20 minutes.

### Step 3: Access the macOS Environment

#### Option A: VNC (Graphical)

First, create an SSH tunnel for VNC:

```bash
ssh -L 5999:localhost:5999 root@<DROPLET_IP> -N
```

Connect to the macOS desktop using any VNC client (password: alpine):

```
vnc://localhost:5999
```

On macOS, use Screen Sharing:
1. Open Finder → Go → Connect to Server (⌘K)
2. Enter: `vnc://<DROPLET_IP>:5901`

#### Option B: SSH (Terminal)

SSH directly into the macOS container:

```bash
ssh user@<DROPLET_IP> -p 10022
# Password: alpine
```

### Step 4: Install saysynth Inside macOS

Once connected (via VNC or SSH), run the setup script:

```bash
bash /saysynth/docker/setup-macos.sh
```

This will:
- Install Homebrew
- Install Python 3.12
- Install uv package manager
- Install saysynth and dependencies
- Download NLTK data

After setup completes, test it:

```bash
cd ~/saysynth-workspace
uv run sy version
uv run sy note C3 -o ~/output/test.aiff
```

## Updating Code on the Server

### Update saysynth Source Code

When you make changes to saysynth locally, deploy them to the server:

```bash
cd /path/to/saysynth/docker
./update-server.sh <DROPLET_IP>
```

This will:
1. Rsync updated source code to `/opt/saysynth/source/`
2. Optionally restart the Docker container
3. Sync changes without rebuilding everything

### Update Inside macOS

After updating source code, reinstall saysynth inside the macOS container:

```bash
# SSH into macOS
ssh user@<DROPLET_IP> -p 10022

# Update and reinstall
cd ~/saysynth-workspace
git pull  # or rsync will have updated it
uv sync
```

### Rebuild Docker Image

If you change Docker configuration files (Dockerfile, docker-compose.yml):

```bash
ssh root@<DROPLET_IP>
cd /opt/saysynth/docker
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

## Server Management

### View Container Logs

```bash
ssh root@<DROPLET_IP>
cd /opt/saysynth/docker
docker-compose logs -f
```

### Restart Container

```bash
ssh root@<DROPLET_IP>
cd /opt/saysynth/docker
docker-compose restart
```

### Stop Container

```bash
ssh root@<DROPLET_IP>
cd /opt/saysynth/docker
docker-compose down
```

### Start Container

```bash
ssh root@<DROPLET_IP>
cd /opt/saysynth/docker
docker-compose up -d
```

### Check Container Status

```bash
ssh root@<DROPLET_IP>
cd /opt/saysynth/docker
docker-compose ps
docker stats
```

### Access Container Shell

```bash
ssh root@<DROPLET_IP>
docker exec -it saysynth-macos bash
```

## Retrieving Output Files

Rendered audio files are saved to `/opt/saysynth/docker/output/` on the server.

Download them:

```bash
# Download a specific file
scp root@<DROPLET_IP>:/opt/saysynth/docker/output/test.aiff ./

# Download all output files
rsync -avz root@<DROPLET_IP>:/opt/saysynth/docker/output/ ./local-output/
```

Or from inside macOS:

```bash
ssh user@<DROPLET_IP> -p 10022
cd ~/output
ls -lah
```

## Monitoring and Costs

### Monitor Resource Usage

```bash
ssh root@<DROPLET_IP>
htop              # CPU/RAM usage
docker stats      # Container stats
df -h             # Disk usage
```

### Cost Estimate (DigitalOcean)

- **s-4vcpu-8gb**: $48/month ($0.071/hour)
- **s-8vcpu-16gb**: $96/month ($0.143/hour)
- **Bandwidth**: Free (1TB outbound included)
- **Monitoring**: Free
- **Backups**: +20% if enabled

**Pro tip**: Delete the droplet when not in use, recreate when needed. You'll only pay for uptime.

## Destroying the Server

When you're done testing or want to save costs:

```bash
# Delete via doctl
doctl compute droplet delete saysynth-docker-osx --force

# Or via web interface
# https://cloud.digitalocean.com/droplets
```

**⚠️ Warning**: This will permanently delete the droplet and all data inside it. Make sure to download any files you need first.

## Troubleshooting

### KVM Not Available

If you see "KVM not available" errors:

```bash
ssh root@<DROPLET_IP>

# Check if KVM device exists
ls -la /dev/kvm

# Verify CPU supports virtualization
kvm-ok

# Load KVM module
modprobe kvm
modprobe kvm_intel  # or kvm_amd
```

### Container Won't Start

```bash
ssh root@<DROPLET_IP>
cd /opt/saysynth/docker
docker-compose logs
```

Common issues:
- Insufficient RAM (need 8GB+)
- KVM not enabled
- Port conflicts (5901, 10022)

### macOS Won't Boot

The first boot takes 10-20 minutes. Be patient. Check logs:

```bash
docker-compose logs -f
```

If stuck for >30 minutes, restart:

```bash
docker-compose restart
```

### Out of Disk Space

Check disk usage:

```bash
df -h
docker system df
```

Clean up:

```bash
docker system prune -a
docker volume prune
```

### Slow Performance

- Upgrade to larger droplet (8 vCPU, 16GB RAM)
- Check CPU throttling: `htop`
- Reduce Docker resource limits in docker-compose.yml

## Security Considerations

### Firewall Configuration

The deployment exposes:
- Port 5901 (VNC) - **Unencrypted!**
- Port 10022 (SSH to macOS)

**Recommendations**:

1. **Use SSH tunneling for VNC**:
   ```bash
   ssh -L 5901:localhost:5900 root@<DROPLET_IP>
   # Then connect VNC to localhost:5901
   ```

2. **Configure firewall** (ufw):
   ```bash
   ssh root@<DROPLET_IP>
   ufw allow 22/tcp
   ufw allow 10022/tcp
   ufw enable
   ```

3. **Change default password** inside macOS:
   ```bash
   ssh user@<DROPLET_IP> -p 10022
   passwd
   ```

4. **Use SSH keys** instead of passwords

### Data Security

- Droplet has **no encryption at rest** by default
- All data transmitted over VNC is **unencrypted**
- Consider DigitalOcean Volumes for persistent storage
- Set up automated backups if needed

## Next Steps

Once you have saysynth working on the server:

1. **Build a web interface** (FastAPI)
2. **Set up audio streaming** (WebRTC or file downloads)
3. **Create a YAML editor** for sequence composition
4. **Add authentication** for multi-user access
5. **Set up CI/CD** for automatic deployments

## Additional Resources

- [Docker-OSX Documentation](https://github.com/sickcodes/Docker-OSX)
- [DigitalOcean Droplet Docs](https://docs.digitalocean.com/products/droplets/)
- [saysynth Documentation](https://saysynth.org)
