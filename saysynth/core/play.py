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
# from saysynth.lib.effects import EffectsError, process_files_parallel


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
        self.playback_threads: List[
            threading.Thread
        ] = []  # Multiple threads, one per track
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

    def _normalize_track(self, audio: np.ndarray, track_idx: int) -> np.ndarray:
        """
        Normalize individual track with headroom.

        Args:
            audio: Audio data to normalize
            track_idx: Index of the track being normalized

        Returns:
            Normalized audio data
        """
        # Handle empty audio arrays
        if audio.size == 0:
            track_name = (
                os.path.basename(self.file_paths[track_idx])
                if track_idx < len(self.file_paths)
                else f"track_{track_idx}"
            )
            click.echo(
                f"⚠️  {yellow('warning')}: Empty audio data for {blue(track_name)}, skipping normalization",
                err=True,
            )
            return audio

        headroom_db = self._calculate_headroom(len(self.audio_data))
        headroom_factor = 10 ** (headroom_db / 20)  # Convert dB to linear

        max_val = np.abs(audio).max()
        if max_val > 0:
            target_peak = headroom_factor
            normalization_factor = target_peak / max_val
            audio = audio * normalization_factor

        return audio

    def _calculate_headroom(self, num_tracks: int) -> float:
        """
        Calculate dynamic headroom based on number of tracks.

        Args:
            num_tracks: Number of tracks being mixed

        Returns:
            Headroom in dB (negative value)
        """
        if num_tracks == 1:
            return -1.0  # 1 dB headroom for single track
        elif num_tracks <= 3:
            return -3.0  # 3 dB headroom for 2-3 tracks
        elif num_tracks <= 6:
            return -6.0  # 6 dB headroom for 4-6 tracks
        return -9.0  # 9 dB headroom for 7+ tracks

    def _normalize_all_tracks(self) -> List[np.ndarray]:
        """
        Normalize all audio tracks with dynamic headroom.

        Returns:
            List of normalized audio data
        """
        num_tracks = len(self.audio_data)
        headroom_db = self._calculate_headroom(num_tracks)

        normalized = []
        for idx, audio in enumerate(self.audio_data):
            normalized.append(self._normalize_track(audio, idx))

        click.echo(
            f"🎚️  {green('normalizing')} ➡️ "
            f"headroom: {yellow(f'{headroom_db:.1f}dB')} "
            f"tracks: {blue(num_tracks)}",
            err=True,
        )

        return normalized

    def _prepare_audio_for_playback(self) -> tuple[List[np.ndarray], int]:
        """
        Prepare audio data for simultaneous multi-threaded playback.

        Returns:
            Tuple of (list of normalized audio tracks, sample_rate)
        """
        if not self.audio_data:
            raise PlaybackError("No audio data loaded")

        target_sr = self.sample_rates[0]
        normalized_tracks = self._normalize_all_tracks()

        return normalized_tracks, target_sr

    def _playback_worker(
        self,
        track_idx: int,
        audio_data: np.ndarray,
        sample_rate: int,
        device_id: Optional[int],
    ):
        """Worker function for playback of a single track in a separate thread."""
        try:
            # Play the audio
            # Note: All threads share the same PID, so PID registration is handled once in play()
            sd.play(audio_data, sample_rate, device=device_id)
            sd.wait()  # Wait until playback is finished

        except Exception as e:
            track_name = (
                os.path.basename(self.file_paths[track_idx])
                if track_idx < len(self.file_paths)
                else f"track_{track_idx}"
            )
            click.echo(
                f"❌ {red('playback error')} [{blue(track_name)}]: {e}", err=True
            )

    def _cleanup_worker(self, temp_dirs: List[str]):
        """Worker function for cleanup after playback completes."""
        try:
            # Wait for all playback threads to complete
            for thread in self.playback_threads:
                thread.join()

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
        normalized_tracks, sample_rate = self._prepare_audio_for_playback()

        # Calculate max duration across all tracks
        max_duration = max(len(track) / sample_rate for track in normalized_tracks)
        effects_status = (
            f" {yellow('effects')}: {blue(len(self.effects_config))}"
            if self.effects_config
            else ""
        )
        click.echo(
            f"▶️  {green('playing')} ➡️ "
            f"{yellow('duration')}: {blue(f'{max_duration:.2f}s')} "
            f"{yellow('tracks')}: {blue(len(self.file_paths))} "
            f"{yellow('device')}: {blue(self.audio_device or 'default')}"
            f"{effects_status}",
            err=True,
        )

        # Start playback thread for each track
        self.playback_threads = []
        for idx, track_audio in enumerate(normalized_tracks):
            thread = threading.Thread(
                target=self._playback_worker,
                args=(idx, track_audio, sample_rate, device_id),
                daemon=False,
            )
            thread.start()
            self.playback_threads.append(thread)

        # Start cleanup thread
        if temp_dirs or self.parent_pid_file:
            self.cleanup_thread = threading.Thread(
                target=self._cleanup_worker, args=(temp_dirs or [],), daemon=True
            )
            self.cleanup_thread.start()

        # Optionally wait for playback to complete
        if wait:
            for thread in self.playback_threads:
                thread.join()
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
