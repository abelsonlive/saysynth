"""
Play one or more audio files with optional audio device selection and effects processing.
"""

import json
import os

import click
import yaml

from saysynth.cli.options import (
    audio_device_opt,
    effects_opt,
    keep_temp_opt,
    vst_path_opt,
    wait_opt,
)
from saysynth.core.play import play_files


@click.command()
@click.argument("files", nargs=-1, type=click.Path(exists=True), required=True)
@audio_device_opt
@keep_temp_opt
@wait_opt
@vst_path_opt
@effects_opt
def cli(files, audio_device, keep_temp, wait, vst_path, effects):
    """
    Play one or more audio files simultaneously with optional effects processing.

    FILES are paths to audio files (AIFF, WAV, etc.) to play.

    Multiple files will be mixed together and played simultaneously.

    Effects can be applied using the --effects option with JSON/YAML configuration:

    \b
    Example:
      sy play audio.aiff --effects '[{"type": "reverb", "params": {"room_size": 0.8}, "dry_wet": 0.5}]'

    \b
    Available built-in effects:
      reverb, delay, compressor, distortion, chorus, phaser, limiter, gain,
      highpass, lowpass, bitcrush, clipping, noisegate, peakfilter,
      highshelf, lowshelf, pitchshift

    \b
    VST plugins can also be loaded:
      --effects '[{"type": "vst", "vst_path": "MyPlugin.vst3", "params": {...}, "dry_wet": 0.7}]'
    """
    if not files:
        click.echo("Error: No files provided", err=True)
        return

    # Convert to absolute paths
    file_paths = [os.path.abspath(f) for f in files]

    # Parse effects configuration
    effects_config = None
    if effects:
        try:
            # Try JSON first
            effects_config = json.loads(effects)
        except json.JSONDecodeError:
            try:
                # Try YAML
                effects_config = yaml.safe_load(effects)
            except yaml.YAMLError as e:
                click.echo(f"Error parsing effects configuration: {e}", err=True)
                return

        # Ensure it's a list
        if not isinstance(effects_config, list):
            effects_config = [effects_config]

    # Play the files
    play_files(
        file_paths=file_paths,
        audio_device=audio_device,
        keep_temp=keep_temp,
        wait=wait,
        effects_config=effects_config,
        vst_paths=list(vst_path) if vst_path else None,
    )
