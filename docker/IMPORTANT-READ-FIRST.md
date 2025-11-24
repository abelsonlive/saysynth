# Docker-OSX Setup - Important Information

## ✅ Validated Deployment Approach

**Docker-OSX has been successfully deployed** on DigitalOcean Ubuntu 24.04 droplets with KVM support.

## ⚠️ Important Limitation for Local Development

**Docker-OSX requires KVM**, which is only available on Linux hosts. If you're running on macOS, there are some important considerations:

### The Challenge
- Docker Desktop for Mac **does not support KVM** (it uses a different virtualization layer)
- Docker-OSX's primary use case is running macOS VMs **on Linux hosts**
- Running Docker-OSX on Mac requires **nested virtualization**, which is not officially supported

### Alternative Approaches

Since Docker-OSX may not work directly on your Mac, here are alternative approaches:

#### Option 1: Use a Linux VM or Server (Recommended)
1. Set up a Linux server (local VM or cloud instance)
2. Install Docker on Linux
3. Run Docker-OSX there
4. Access via VNC and stream audio over network
5. Eventually deploy to remote server (same setup)

#### Option 2: Native macOS 12.x VM
1. Use Parallels, VMware Fusion, or VirtualBox
2. Install macOS 12.x Monterey natively
3. Simpler setup, better performance
4. Easier audio routing (USB audio passthrough)

#### Option 3: AWS EC2 Mac or Cloud Mac Service
1. Rent macOS 12.x instance
2. Install saysynth directly
3. Use SSH tunneling for access
4. No Docker overhead

#### Option 4: Keep Development Local, Docker for Production
1. Develop and test on your local Mac (you already have everything working!)
2. Use Docker-OSX only for remote deployment on Linux server
3. Maintain separate deployment pipeline

### Recommended Path Forward

Given your requirements (local development → remote deployment):

**Phase 1 - Local Development (Now)**
- Continue using your Mac Ventura for development
- Build and test saysynth features locally
- Create the FastAPI web interface locally

**Phase 2 - Containerization (Later)**
- Deploy Docker-OSX to a **Linux cloud server** (AWS, DigitalOcean, etc.)
- Use the docker files we created
- Stream audio via WebRTC/HTTP
- Keep your local Mac for development

**Phase 3 - Production**
- Remote server runs Docker-OSX with macOS 12.x
- Users access via web interface
- Audio streams to browser
- You develop locally, deploy remotely

### What We've Built

The Docker files are configured for **remote deployment on Linux servers**, including:

✅ `Dockerfile` - Simple wrapper for sickcodes/docker-osx:latest
✅ `docker-compose.yml` - Updated with headless VNC configuration  
✅ `deploy-server.sh` - Automated deployment with screen session management  
✅ `create-droplet.sh` - DigitalOcean droplet creation script  
✅ `setup-macos.sh` - Installs saysynth dependencies in macOS  
✅ `start.sh` - Local development script (docker-compose)  
✅ Complete documentation (README.md, DEPLOYMENT.md)

**Validated on**: DigitalOcean Ubuntu 24.04 droplets (s-4vcpu-8gb) with successful macOS Monterey installation  

### Production Deployment (Validated)

The recommended approach for deploying saysynth is:

**Step 1: Create DigitalOcean Droplet**
```bash
export SSH_KEY_ID=your_key_id
./create-droplet.sh
```

**Step 2: Deploy saysynth**
```bash
./deploy-server.sh <DROPLET_IP>
```

This will:
- Install Docker and enable KVM on the server
- Start macOS Monterey in a Docker container with headless VNC
- Run the container in a persistent screen session
- Automatically configure VNC password

**Step 3: Access via VNC**
```bash
# Create SSH tunnel
ssh -L 5999:localhost:5999 root@<DROPLET_IP> -N

# Connect with VNC client (password: alpine)
open vnc://localhost:5999
```

**Step 4: Complete macOS installation via VNC GUI** (10-30 minutes)

**Step 5: Enable SSH and run setup**
```bash
# In macOS: System Preferences → Sharing → Remote Login
ssh user@<DROPLET_IP> -p 10022  # password: alpine
bash /saysynth/docker/setup-macos.sh
```

See **README.md** and **DEPLOYMENT.md** for complete documentation.
