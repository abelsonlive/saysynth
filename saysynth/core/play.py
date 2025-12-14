"""
Audio playback module with multi-track support, effects processing, and PID management.

The Player class handles loading audio files, applying effects with pedalboard,
simultaneous multi-track playback, PID registration for process tracking,
and cleanup after playback completes.
"""

import os
import shutil
import tempfile
import threading
import time
from typing import Any, Dict, List, Optional

import click
import numpy as np
import sounddevice as sd
import soundfile as sf

from saysynth.cli.colors import blue, green, red, yellow
from saysynth.core import controller
from saysynth.lib.effects import EffectsError, process_files_parallel


class PlaybackError(Exception):
    """Exception raised when playback fails."""

    pass


class Player:
    """
    Audio player with multi-track support and PID management.

    Handles:
    - Loading multiple audio files
    - Simultaneous playback with sounddevice
    - PID registration and cleanup
    - Temporary file cleanup
    """

    def __init__(
        self,
        file_paths: List[str],
        seq_name: Optional[str] = None,
        track_name: Optional[str] = None,
        audio_device: Optional[str] = None,
        keep_temp: bool = False,
        effects_config: Optional[List[Dict[str, Any]]] = None,
        vst_paths: Optional[List[str]] = None,
    ):
        """
        Initialize the player.

        Args:
            file_paths: List of audio file paths to play
            seq_name: Optional sequence name for PID management
            track_name: Optional track name for PID management
            audio_device: Optional audio device name
            keep_temp: If True, keep temporary files after playback
            effects_config: Optional list of effect configurations
            vst_paths: Optional list of VST search paths
        """
        self.file_paths = file_paths
        self.seq_name = seq_name or "player"
        self.track_name = track_name or "audio"
        self.audio_device = audio_device
        self.keep_temp = keep_temp
        self.effects_config = effects_config or []
        self.vst_paths = vst_paths or []

        self.audio_data: List[np.ndarray] = []
        self.sample_rates: List[int] = []
        self.parent_pid = os.getpid()
        self.parent_pid_file: Optional[str] = None
        self.playback_thread: Optional[threading.Thread] = None
        self.cleanup_thread: Optional[threading.Thread] = None
        self.processed_files: List[str] = []  # Track effects-processed files

    def load_audio_files(self):
        """Load all audio files into memory."""
        click.echo(
            f"📂 {green('loading')} ➡️ {blue(len(self.file_paths))} audio files",
            err=True,
        )

        for file_path in self.file_paths:
            try:
                data, samplerate = sf.read(file_path)
                self.audio_data.append(data)
                self.sample_rates.append(samplerate)
                click.echo(
                    f"   ✓ {blue(os.path.basename(file_path))} "
                    f"({yellow(f'{len(data) / samplerate:.2f}s')} @ {yellow(f'{samplerate}Hz')})",
                    err=True,
                )
            except Exception as e:
                raise PlaybackError(f"Failed to load {file_path}: {e}")

        # Verify all files have the same sample rate
        if len(set(self.sample_rates)) > 1:
            click.echo(
                f"⚠️  {yellow('warning')}: Files have different sample rates, "
                f"playback may be degraded",
                err=True,
            )

    def _get_audio_device_id(self) -> Optional[int]:
        """Get the device ID for the specified audio device name."""
        if not self.audio_device:
            return None

        devices = sd.query_devices()
        for idx, device in enumerate(devices):
            if self.audio_device.lower() in device["name"].lower():
                return idx

        click.echo(
            f"⚠️  {yellow('warning')}: Audio device '{self.audio_device}' not found, "
            f"using default",
            err=True,
        )
        return None

    def _prepare_audio_for_playback(self) -> tuple[np.ndarray, int]:
        """
        Prepare audio data for simultaneous playback.

        Returns:
            Tuple of (mixed_audio, sample_rate)
        """
        if not self.audio_data:
            raise PlaybackError("No audio data loaded")

        # Use the first file's sample rate as reference
        target_sr = self.sample_rates[0]

        # Find the longest audio duration
        max_length = max(len(data) for data in self.audio_data)

        # Initialize output buffer
        # Check if files are mono or stereo
        channels = 2  # Default to stereo
        if self.audio_data[0].ndim == 1:
            channels = 1
        elif self.audio_data[0].shape[1] == 1:
            channels = 1

        if channels == 1:
            mixed = np.zeros(max_length, dtype=np.float32)
        else:
            mixed = np.zeros((max_length, channels), dtype=np.float32)

        # Mix all audio files together
        for data in self.audio_data:
            # Pad shorter files with zeros
            if len(data) < max_length:
                if data.ndim == 1:
                    padded = np.pad(data, (0, max_length - len(data)))
                else:
                    padded = np.pad(data, ((0, max_length - len(data)), (0, 0)))
            else:
                padded = data

            # Handle mono/stereo mismatches
            if padded.ndim == 1 and mixed.ndim == 2:
                # Convert mono to stereo
                padded = np.column_stack([padded, padded])
            elif padded.ndim == 2 and mixed.ndim == 1:
                # Convert stereo to mono (average channels)
                padded = padded.mean(axis=1)

            # Mix into output
            mixed += padded

        # Normalize if clipping would occur
        max_val = np.abs(mixed).max()
        if max_val > 1.0:
            click.echo(
                f"⚠️  {yellow('normalizing')} audio (peak: {max_val:.2f})", err=True
            )
            mixed = mixed / max_val

        return mixed, target_sr

    def _playback_worker(
        self, audio_data: np.ndarray, sample_rate: int, device_id: Optional[int]
    ):
        """Worker function for playback in a separate thread."""
        try:
            # Register this as a child PID
            child_pid = os.getpid()
            if self.parent_pid_file:
                controller._append_pid_file(self.parent_pid_file, child_pid)

            # Play the audio
            sd.play(audio_data, sample_rate, device=device_id)
            sd.wait()  # Wait until playback is finished

        except Exception as e:
            click.echo(f"❌ {red('playback error')}: {e}", err=True)

    def _cleanup_worker(self, temp_dirs: List[str]):
        """Worker function for cleanup after playback completes."""
        try:
            # Wait for playback to complete
            if self.playback_thread:
                self.playback_thread.join()

            # Small delay to ensure everything is settled
            time.sleep(0.5)

            # Clean up PID files
            if self.parent_pid_file and os.path.exists(self.parent_pid_file):
                try:
                    os.remove(self.parent_pid_file)
                    click.echo(f"🧹 {green('cleaned')} ➡️ PID file", err=True)
                except Exception as e:
                    click.echo(
                        f"⚠️  {yellow('warning')}: Failed to remove PID file: {e}",
                        err=True,
                    )

            # Clean up temporary files/directories
            if not self.keep_temp:
                for temp_dir in temp_dirs:
                    if os.path.exists(temp_dir):
                        try:
                            shutil.rmtree(temp_dir)
                            click.echo(
                                f"🧹 {green('cleaned')} ➡️ {blue(os.path.basename(temp_dir))}",
                                err=True,
                            )
                        except Exception as e:
                            click.echo(
                                f"⚠️  {yellow('warning')}: Failed to remove temp dir: {e}",
                                err=True,
                            )
            else:
                click.echo(
                    f"💾 {yellow('keeping')} temp files: {blue(', '.join(temp_dirs))}",
                    err=True,
                )

        except Exception as e:
            click.echo(f"❌ {red('cleanup error')}: {e}", err=True)

    def _process_effects(self, temp_dir: str) -> List[str]:
        """
        Process audio files through effects chain.

        Args:
            temp_dir: Directory to store processed files

        Returns:
            List of processed file paths
        """
        if not self.effects_config:
            # No effects, return original files
            return self.file_paths

        # Create output paths
        output_files = []
        for i, input_file in enumerate(self.file_paths):
            basename = os.path.basename(input_file)
            name, ext = os.path.splitext(basename)
            output_file = os.path.join(temp_dir, f"{name}_fx{ext}")
            output_files.append(output_file)

        # Process files in parallel
        try:
            processed = process_files_parallel(
                input_files=self.file_paths,
                output_files=output_files,
                effects_configs=self.effects_config,
                vst_paths=self.vst_paths,
                num_workers=len(self.file_paths),
            )
            return processed
        except EffectsError as e:
            click.echo(
                f"⚠️  {yellow('warning')}: Effects processing failed: {e}", err=True
            )
            click.echo("   ➡️  Continuing with unprocessed audio", err=True)
            return self.file_paths
        except Exception as e:
            click.echo(
                f"⚠️  {yellow('warning')}: Unexpected error in effects: {e}", err=True
            )
            click.echo("   ➡️  Continuing with unprocessed audio", err=True)
            return self.file_paths

    def play(self, temp_dirs: Optional[List[str]] = None, wait: bool = False):
        """
        Play all loaded audio files simultaneously with optional effects processing.

        Args:
            temp_dirs: Optional list of temporary directories to clean up after playback
            wait: If True, block until playback completes
        """
        # Process effects if configured
        effects_temp_dir = None
        if self.effects_config:
            # Create temp directory for effects processing
            effects_temp_dir = tempfile.mkdtemp(prefix="saysynth_effects_")
            click.echo(f"🎛️  {green('processing effects')}...", err=True)

            # Process files through effects chain
            self.processed_files = self._process_effects(effects_temp_dir)

            # Update file_paths to use processed files
            self.file_paths = self.processed_files

            # Add effects temp dir to cleanup list
            if temp_dirs is None:
                temp_dirs = []
            temp_dirs.append(effects_temp_dir)

        # Load audio files (original or processed)
        if not self.audio_data:
            self.load_audio_files()

        # Register parent PID
        controller.ensure_pid_log()
        self.parent_pid_file = controller.add_parent_pid(
            self.seq_name, self.track_name, self.audio_device, self.parent_pid
        )

        # Get audio device
        device_id = self._get_audio_device_id()

        # Prepare audio for playback
        click.echo(f"🎵 {green('preparing')} playback...", err=True)
        mixed_audio, sample_rate = self._prepare_audio_for_playback()

        duration = len(mixed_audio) / sample_rate
        effects_status = (
            f" {yellow('effects')}: {blue(len(self.effects_config))}"
            if self.effects_config
            else ""
        )
        click.echo(
            f"▶️  {green('playing')} ➡️ "
            f"{yellow('duration')}: {blue(f'{duration:.2f}s')} "
            f"{yellow('tracks')}: {blue(len(self.file_paths))} "
            f"{yellow('device')}: {blue(self.audio_device or 'default')}"
            f"{effects_status}",
            err=True,
        )

        # Start playback in a thread
        self.playback_thread = threading.Thread(
            target=self._playback_worker,
            args=(mixed_audio, sample_rate, device_id),
            daemon=False,
        )
        self.playback_thread.start()

        # Start cleanup thread
        if temp_dirs or self.parent_pid_file:
            self.cleanup_thread = threading.Thread(
                target=self._cleanup_worker, args=(temp_dirs or [],), daemon=True
            )
            self.cleanup_thread.start()

        # Optionally wait for playback to complete
        if wait:
            self.playback_thread.join()
            if self.cleanup_thread:
                self.cleanup_thread.join()


def play_files(
    file_paths: List[str],
    seq_name: Optional[str] = None,
    track_name: Optional[str] = None,
    audio_device: Optional[str] = None,
    keep_temp: bool = False,
    wait: bool = False,
    temp_dirs: Optional[List[str]] = None,
    effects_config: Optional[List[Dict[str, Any]]] = None,
    vst_paths: Optional[List[str]] = None,
):
    """
    Convenience function to play audio files with optional effects processing.

    Args:
        file_paths: List of audio file paths to play
        seq_name: Optional sequence name for PID management
        track_name: Optional track name for PID management
        audio_device: Optional audio device name
        keep_temp: If True, keep temporary files after playback
        wait: If True, block until playback completes
        temp_dirs: Optional list of temporary directories to clean up after playback
        effects_config: Optional list of effect configurations
        vst_paths: Optional list of VST search paths
    """
    player = Player(
        file_paths=file_paths,
        seq_name=seq_name,
        track_name=track_name,
        audio_device=audio_device,
        keep_temp=keep_temp,
        effects_config=effects_config,
        vst_paths=vst_paths,
    )
    player.play(temp_dirs=temp_dirs, wait=wait)
