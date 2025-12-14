"""
Remote execution utilities for rendering sequences on remote servers.

Uses SSH ControlMaster for efficient connection pooling across multiple operations.
"""

import os
import subprocess
import time
from datetime import datetime
from typing import List, Optional, Tuple

import click

from saysynth.cli.colors import blue, green, yellow


class RemoteExecutionError(Exception):
    """Exception raised when remote execution fails."""

    pass


def ensure_directories():
    """Ensure required directories exist."""
    ssh_dir = os.path.expanduser("~/.saysynth/ssh")
    tmp_dir = os.path.expanduser("~/.saysynth/tmp")
    os.makedirs(ssh_dir, exist_ok=True)
    os.makedirs(tmp_dir, exist_ok=True)
    return ssh_dir, tmp_dir


def create_temp_dir() -> str:
    """Create a timestamped temporary directory for this execution."""
    _, tmp_base = ensure_directories()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    temp_dir = os.path.join(tmp_base, timestamp)
    os.makedirs(temp_dir, exist_ok=True)
    return temp_dir


def get_control_path(server: str) -> str:
    """Get the SSH ControlMaster socket path for a server."""
    ssh_dir, _ = ensure_directories()
    # Use a safe filename based on the server hostname
    safe_server = server.replace(":", "_").replace("@", "_at_")
    return os.path.join(ssh_dir, f"control-{safe_server}")


def setup_ssh_control(server: str, control_path: str) -> Optional[subprocess.Popen]:
    """
    Set up SSH ControlMaster connection for connection pooling.

    Returns the background SSH process handle, or None if already connected.
    """
    click.echo(
        f"🔌 {green('connecting')} ➡️ {yellow('server')}: {blue(server)}", err=True
    )

    # Check if a control socket already exists and is working
    if os.path.exists(control_path):
        # Try to use the existing connection
        test_cmd = [
            "ssh",
            "-o",
            f"ControlPath={control_path}",
            "-O",
            "check",
            server,
        ]
        result = subprocess.run(
            test_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        if result.returncode == 0:
            click.echo(
                f"✅ {green('using existing connection')} ➡️ {blue(server)}", err=True
            )
            return None

    # Start SSH in ControlMaster mode in the background
    cmd = [
        "ssh",
        "-o",
        "ControlMaster=auto",  # Use auto instead of yes to allow fallback
        "-o",
        f"ControlPath={control_path}",
        "-o",
        "ControlPersist=10m",  # Keep connection alive for 10 minutes
        "-o",
        "ServerAliveInterval=60",  # Keep connection alive
        "-o",
        "ServerAliveCountMax=3",
        "-fN",  # Background mode, no command execution
        server,
    ]

    try:
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=10,
        )

        if result.returncode != 0:
            stderr = result.stderr.decode().strip()
            # If already have a master connection, that's fine
            if "already running" not in stderr.lower():
                raise RemoteExecutionError(
                    f"Failed to establish SSH connection: {stderr}"
                )

        # Give SSH a moment to establish the connection
        time.sleep(1)

        # Verify the connection works
        test_cmd = [
            "ssh",
            "-o",
            f"ControlPath={control_path}",
            "-O",
            "check",
            server,
        ]
        result = subprocess.run(
            test_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        if result.returncode != 0:
            raise RemoteExecutionError(
                "SSH ControlMaster connection verification failed"
            )

        click.echo(f"✅ {green('connected')} ➡️ {blue(server)}", err=True)
        return None  # Process is backgrounded, we don't track it

    except subprocess.TimeoutExpired:
        raise RemoteExecutionError("SSH connection timed out after 10 seconds")
    except Exception as e:
        raise RemoteExecutionError(f"Failed to set up SSH control connection: {e}")


def cleanup_ssh_control(control_path: str, server: str):
    """Close the SSH ControlMaster connection."""
    click.echo(f"🔌 {yellow('disconnecting')} ➡️ {blue(server)}", err=True)

    cmd = [
        "ssh",
        "-o",
        f"ControlPath={control_path}",
        "-O",
        "exit",
        server,
    ]

    try:
        subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=5)
    except Exception:
        # Best effort cleanup, don't fail if this doesn't work
        pass


def upload_file(local_path: str, remote_path: str, server: str, control_path: str):
    """Upload a file to the remote server using the ControlMaster connection."""
    click.echo(
        f"⬆️  {green('uploading')} ➡️ {yellow('file')}: {blue(os.path.basename(local_path))}",
        err=True,
    )

    cmd = [
        "scp",
        "-o",
        f"ControlPath={control_path}",
        local_path,
        f"{server}:{remote_path}",
    ]

    try:
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=60,
        )

        if result.returncode != 0:
            raise RemoteExecutionError(
                f"Failed to upload file: {result.stderr.decode()}"
            )

    except subprocess.TimeoutExpired:
        raise RemoteExecutionError("Upload timed out after 60 seconds")
    except Exception as e:
        raise RemoteExecutionError(f"Failed to upload file: {e}")


def execute_remote(
    command: str, server: str, control_path: str, cwd: Optional[str] = None
) -> Tuple[int, str, str]:
    """
    Execute a command on the remote server using the ControlMaster connection.

    Returns (return_code, stdout, stderr)
    """
    # Build the command with optional working directory
    if cwd:
        full_command = f"cd {cwd} && {command}"
    else:
        full_command = command

    click.echo(
        f"🖥️  {green('executing')} ➡️ {yellow('command')}: {blue(command[:60])}{'...' if len(command) > 60 else ''}",
        err=True,
    )

    cmd = [
        "ssh",
        "-o",
        f"ControlPath={control_path}",
        server,
        full_command,
    ]

    try:
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=300,  # 5 minute timeout for rendering
        )

        return result.returncode, result.stdout.decode(), result.stderr.decode()

    except subprocess.TimeoutExpired:
        raise RemoteExecutionError("Remote command timed out after 5 minutes")
    except Exception as e:
        raise RemoteExecutionError(f"Failed to execute remote command: {e}")


def download_files(
    remote_dir: str, local_dir: str, server: str, control_path: str
) -> List[str]:
    """
    Download all files from a remote directory to a local directory.

    Returns list of downloaded file paths.
    """
    click.echo(
        f"⬇️  {green('downloading')} ➡️ {yellow('from')}: {blue(remote_dir)}", err=True
    )

    # Use scp with wildcard to download all files
    cmd = [
        "scp",
        "-o",
        f"ControlPath={control_path}",
        "-r",  # Recursive to get all files
        f"{server}:{remote_dir}/*",
        local_dir,
    ]

    try:
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=120,  # 2 minute timeout for download
        )

        if result.returncode != 0:
            stderr = result.stderr.decode()
            # Check if it's just because there are no files
            if "No such file or directory" in stderr:
                raise RemoteExecutionError(
                    f"No files found in remote directory: {remote_dir}"
                )
            raise RemoteExecutionError(f"Failed to download files: {stderr}")

        # List the downloaded files
        downloaded_files = []
        for file in os.listdir(local_dir):
            file_path = os.path.join(local_dir, file)
            if os.path.isfile(file_path):
                downloaded_files.append(file_path)
                click.echo(f"   ✓ {blue(file)}", err=True)

        return downloaded_files

    except subprocess.TimeoutExpired:
        raise RemoteExecutionError("Download timed out after 2 minutes")
    except Exception as e:
        raise RemoteExecutionError(f"Failed to download files: {e}")


def cleanup_remote_files(remote_dir: str, server: str, control_path: str):
    """Clean up remote temporary files."""
    click.echo(f"🧹 {yellow('cleaning')} ➡️ {blue(remote_dir)}", err=True)

    cmd = [
        "ssh",
        "-o",
        f"ControlPath={control_path}",
        server,
        f"rm -rf {remote_dir}",
    ]

    try:
        subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    except Exception:
        # Best effort cleanup
        pass
