# Docker-OSX Setup for saysynth

This directory contains the Docker-OSX setup for running saysynth on macOS Monterey 12.x in a containerized environment.

## 🎯 Goals

- Run saysynth on macOS 12.x (the last version fully supporting the `say` command's synthesis features)
- Stream audio from the Docker container to your host machine
- Provide a foundation for web-based interface development

## 📋 Prerequisites

### For Local Development (macOS with Docker Desktop)
- **Docker Desktop** for Mac (with sufficient resources allocated)
- **VNC Viewer** (built-in Screen Sharing app works)
- At least **30GB free disk space** for the macOS image
- At least **4GB RAM** allocated to Docker

### For Remote Server Deployment (Recommended)
- **Linux server** with KVM support (DigitalOcean, AWS, etc.)
- Minimum: 4 vCPUs, 8GB RAM, 50GB disk
- **SSH access** to the server
- **doctl** (DigitalOcean CLI) if using DigitalOcean

### Recommended Resources
- 4-8 CPU cores
- 8-16GB RAM
- 50-100GB disk space

## 🌐 Remote Server Deployment (Recommended)

**⚠️ Important**: Docker-OSX requires KVM virtualization, which is **only available on Linux hosts**. You cannot run this on macOS. For production use, deploy to a Linux server.

### Quick Deploy to DigitalOcean

1. **Create a droplet**:
   ```bash
   # Set your SSH key ID (find with: doctl compute ssh-key list)
   export SSH_KEY_ID=your_key_id_here
   ./create-droplet.sh
   ```

2. **Run the deployment script**:
   ```bash
   ./deploy-server.sh <SERVER_IP>
   ```
   
   This will:
   - Install Docker and dependencies on the server
   - Enable KVM virtualization
   - Transfer all necessary files
   - Start the container in a persistent screen session
   - Automatically set VNC password to 'alpine'

3. **Wait for macOS to boot** (10-20 minutes for initial installation)

4. **Connect via VNC** to access the macOS desktop:
   
   First, create an SSH tunnel:
   ```bash
   ssh -L 5999:localhost:5999 root@<SERVER_IP> -N
   ```
   
   Then connect with VNC (password: alpine):
   ```
   vnc://localhost:5999
   ```

5. **Run setup inside macOS**:
   ```bash
   # SSH into the macOS container
   ssh user@<SERVER_IP> -p 10022
   # Password: alpine
   
   # Run the setup script
   bash /saysynth/docker/setup-macos.sh
   ```

### Updating Code on the Server

When you make changes to saysynth locally, deploy updates with:

```bash
./update-server.sh <SERVER_IP>
```

This will:
- Transfer updated source code to the server
- Optionally restart the container
- Keep your remote deployment in sync

### Server Management

**View container status**:
```bash
ssh root@<SERVER_IP>
screen -r macos  # Reattach to the container session
# Press Ctrl+A then D to detach without stopping
```

**View logs**:
```bash
ssh root@<SERVER_IP>
docker logs -f saysynth-macos
```

**Restart container**:
```bash
ssh root@<SERVER_IP>
screen -S macos -X quit  # Stop the screen session
/opt/saysynth/docker/start-container.sh  # Restart
```

**Stop container**:
```bash
ssh root@<SERVER_IP>
screen -S macos -X quit  # This will stop the container
```

**Access macOS terminal via SSH**:
```bash
ssh user@<SERVER_IP> -p 10022
# Password: alpine
```

**Delete droplet** (when done):
```bash
doctl compute droplet delete saysynth-docker-osx --force
```

## 🚀 Local Development (Not Recommended - Use Remote Server Instead)

**⚠️ Note**: This only works on Linux hosts with KVM. macOS users should use the remote server deployment above.

### 1. Start the Docker-OSX container

```bash
# If using docker-compose (tty: false required)
docker-compose up -d

# OR use docker run directly (recommended)
docker run -i \
  --device /dev/kvm \
  -p 10022:10022 \
  -p 5999:5999 \
  -e "EXTRA=-display none -vnc 0.0.0.0:99,password=on" \
  -v /opt/saysynth/source:/saysynth:ro \
  -v ./output:/output \
  -v ./shared:/shared \
  sickcodes/docker-osx:latest
```

This will:

- Build/start the container with headless VNC
- Use display :99 (port 5999)
- Boot macOS Monterey

**⚠️ Important**: The first boot will take 10-20 minutes to install macOS. Be patient!

### 2. Connect via VNC

Once the container is running, connect to macOS:

```bash
open vnc://localhost:5999
```

Or use the built-in Screen Sharing app:
1. Open Finder → Go → Connect to Server (⌘K)
2. Enter: `vnc://localhost:5999`
3. Enter password: `alpine` when prompted

### 3. Set up saysynth inside macOS

Once logged into macOS via VNC:

1. Open Terminal
2. Copy the setup script into macOS:
   ```bash
   # The setup script should be available at /saysynth/docker/setup-macos.sh
   bash /saysynth/docker/setup-macos.sh
   ```

This will:
- Install Homebrew
- Install Python 3.12
- Install uv package manager
- Install saysynth and dependencies
- Download NLTK data
- Configure audio output

### 4. Test saysynth

Inside the macOS container terminal:

```bash
cd ~/saysynth-workspace
uv run sy version
uv run sy note C3 --duration 2000
```

You should hear the audio on your host machine!

## 🔧 Usage

### Running saysynth commands

All commands should be run with `uv run` prefix inside the container:

```bash
# Play a note
uv run sy note D#3 --randomize-phoneme Fred:drone

# Play a chord
uv run sy chord C2 --chord min6 --duration 5000

# Render a sequence
uv run sy seq render /shared/my-sequence.yml --output-dir ~/output
```

### Sharing files between host and container

Use the `shared` directory for sequences and the `output` directory for rendered files:

```bash
# On your host Mac:
cd docker
echo "name: test" > shared/test-sequence.yml

# Inside the macOS container:
uv run sy seq play /shared/test-sequence.yml
```

Rendered files in `~/output` inside the container will appear in `docker/output` on your host.

## 🎵 Audio Configuration

### How audio routing works

1. **Inside macOS container**: The `say` command generates audio
2. **PulseAudio client**: Sends audio over network to host
3. **PulseAudio server** (on host): Receives audio stream
4. **Host speakers**: Plays the audio through your Mac's speakers

### Troubleshooting audio

If you don't hear audio:

1. **Check PulseAudio on host**:
   ```bash
   # On your host Mac
   pgrep pulseaudio  # Should show a process ID
   pactl info        # Should show server information
   ```

2. **Restart PulseAudio**:
   ```bash
   pulseaudio --kill
   pulseaudio --start
   ```

3. **Check network connectivity** from container:
   ```bash
   # Inside macOS container
   nc -zv host.docker.internal 4713
   ```

4. **Verify PULSE_SERVER** environment variable:
   ```bash
   echo $PULSE_SERVER  # Should show: host.docker.internal
   ```

## 🛠️ Management Commands

### Start the container
```bash
./start.sh
```

### Stop the container
```bash
docker-compose down
```

### View logs
```bash
docker-compose logs -f
```

### SSH into macOS
```bash
ssh user@localhost -p 10022
```

### Rebuild the image
```bash
docker-compose build --no-cache
```

### Clean up everything (including macOS disk image)
```bash
docker-compose down -v
rm -rf mac_hdd_ng.img output/* shared/*
```

## 📁 Directory Structure

```
docker/
├── Dockerfile              # Docker image definition
├── docker-compose.yml      # Container orchestration
├── setup-macos.sh          # Script to run inside macOS
├── setup-audio-host.sh     # Script to run on host for audio
├── start.sh                # Convenience script to start everything
├── README.md               # This file
├── output/                 # Rendered audio files (shared with container)
├── shared/                 # Sequence files and configs (shared with container)
└── mac_hdd_ng.img          # macOS disk image (created on first run)
```

## 🐛 Troubleshooting

### Container won't start

1. Check Docker resources in Docker Desktop preferences
2. Ensure KVM is available (Linux hosts): `ls -l /dev/kvm`
3. Check logs: `docker-compose logs`

### macOS installation stuck

1. Connect via VNC to see the installation screen
2. Be patient - first boot takes 10-20 minutes
3. Check container logs for errors

### Can't connect via VNC

1. Ensure container is running: `docker ps`
2. Check port mapping: `docker port saysynth-macos`
3. Try connecting to `127.0.0.1:5900` instead of `localhost:5900`

### Audio not working

1. See "Audio Configuration" section above
2. Check that PulseAudio is running on host
3. Verify network connectivity from container
4. Check Docker network settings

## 🔮 Next Steps

Once you have saysynth working in Docker-OSX:

1. **Test rendering**: Try `sy seq render` with example sequences
2. **Optimize performance**: Adjust CPU/RAM allocation based on usage
3. **Web interface**: We'll add FastAPI web layer next
4. **Remote deployment**: Prepare for deployment to remote server

## 📚 Resources

- [Docker-OSX GitHub](https://github.com/sickcodes/Docker-OSX)
- [saysynth Documentation](https://saysynth.org)
- [PulseAudio Documentation](https://www.freedesktop.org/wiki/Software/PulseAudio/)

## ⚠️ Known Limitations

- macOS 12.x is the last version with full `say` command synthesis support
- Docker-OSX requires KVM (not available on macOS hosts without nested virtualization)
- Audio latency is higher than native (~100-500ms)
- First boot is slow (10-20 minutes)
- Resource intensive (4GB RAM minimum)

## 🤝 Contributing

For issues or improvements to the Docker setup, please open an issue on the saysynth GitLab repository.
