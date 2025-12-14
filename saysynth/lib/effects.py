"""
Audio effects processing module using Spotify's Pedalboard library.

Supports both built-in effects (Reverb, Delay, Compressor, etc.) and VST plugins
with dry/wet mixing capabilities.
"""

import glob
import os
from typing import Any, Dict, List, Optional

import click
import numpy as np
import pedalboard
import soundfile as sf

from saysynth.cli.colors import blue, green, yellow


class EffectsError(Exception):
    """Exception raised when effects processing fails."""

    pass


class EffectsChain:
    """
    An audio effects chain that processes audio through multiple effects.

    Supports:
    - Built-in pedalboard effects (Reverb, Delay, Compressor, etc.)
    - VST3 plugins from configurable paths
    - Dry/wet mixing for each effect
    - Serial processing through the chain
    """

    # Built-in effects that are available in pedalboard
    BUILTIN_EFFECTS = {
        "reverb": pedalboard.Reverb,
        "delay": pedalboard.Delay,
        "compressor": pedalboard.Compressor,
        "distortion": pedalboard.Distortion,
        "chorus": pedalboard.Chorus,
        "phaser": pedalboard.Phaser,
        "limiter": pedalboard.Limiter,
        "gain": pedalboard.Gain,
        "highpass": pedalboard.HighpassFilter,
        "lowpass": pedalboard.LowpassFilter,
        "bitcrush": pedalboard.Bitcrush,
        "clipping": pedalboard.Clipping,
        "noisegate": pedalboard.NoiseGate,
        "peakfilter": pedalboard.PeakFilter,
        "highshelf": pedalboard.HighShelfFilter,
        "lowshelf": pedalboard.LowShelfFilter,
        "pitchshift": pedalboard.PitchShift,
    }

    def __init__(self, vst_paths: Optional[List[str]] = None):
        """
        Initialize the effects chain.

        Args:
            vst_paths: List of directories to search for VST plugins
        """
        self.vst_paths = vst_paths or []
        self.effects: List[Dict[str, Any]] = []
        self.board = pedalboard.Pedalboard()

    def add_effect(
        self,
        effect_type: str,
        params: Optional[Dict[str, Any]] = None,
        dry_wet: float = 1.0,
        vst_path: Optional[str] = None,
    ):
        """
        Add an effect to the chain.

        Args:
            effect_type: Name of built-in effect or "vst" for VST plugin
            params: Effect parameters as key-value pairs
            dry_wet: Mix between dry (0.0) and wet (1.0) signal
            vst_path: Path to VST plugin file (required if effect_type is "vst")
        """
        params = params or {}

        # Validate dry_wet parameter
        if not 0.0 <= dry_wet <= 1.0:
            raise EffectsError(f"dry_wet must be between 0.0 and 1.0, got {dry_wet}")

        effect_config = {
            "type": effect_type,
            "params": params,
            "dry_wet": dry_wet,
            "vst_path": vst_path,
        }

        self.effects.append(effect_config)

    def _load_effect(self, effect_config: Dict[str, Any]) -> pedalboard.Plugin:
        """
        Load a single effect plugin.

        Args:
            effect_config: Effect configuration dictionary

        Returns:
            Pedalboard plugin instance
        """
        effect_type = effect_config["type"].lower()
        params = effect_config["params"]

        if effect_type == "vst":
            # Load VST plugin
            vst_path = effect_config.get("vst_path")
            if not vst_path:
                raise EffectsError("VST effect requires vst_path parameter")

            # Search for VST in configured paths if not absolute
            if not os.path.isabs(vst_path):
                vst_path = self._find_vst(vst_path)

            if not os.path.exists(vst_path):
                raise EffectsError(f"VST plugin not found: {vst_path}")

            try:
                plugin = pedalboard.load_plugin(vst_path, parameter_values=params)
                return plugin
            except Exception as e:
                raise EffectsError(f"Failed to load VST plugin {vst_path}: {e}")

        elif effect_type in self.BUILTIN_EFFECTS:
            # Load built-in effect
            effect_class = self.BUILTIN_EFFECTS[effect_type]
            try:
                plugin = effect_class(**params)
                return plugin
            except Exception as e:
                raise EffectsError(
                    f"Failed to create {effect_type} effect with params {params}: {e}"
                )

        else:
            available = ", ".join(sorted(self.BUILTIN_EFFECTS.keys()) + ["vst"])
            raise EffectsError(
                f"Unknown effect type: {effect_type}. Available: {available}"
            )

    def _find_vst(self, vst_name: str) -> str:
        """
        Search for a VST plugin in configured paths.

        Args:
            vst_name: Name of the VST plugin file

        Returns:
            Full path to the VST plugin
        """
        for search_path in self.vst_paths:
            # Expand wildcards in the path
            for expanded_path in glob.glob(os.path.expanduser(search_path)):
                # Search for the VST file
                pattern = os.path.join(expanded_path, "**", vst_name)
                matches = glob.glob(pattern, recursive=True)
                if matches:
                    return matches[0]

        raise EffectsError(
            f"VST plugin '{vst_name}' not found in paths: {self.vst_paths}"
        )

    def _apply_dry_wet_mix(
        self, dry_signal: np.ndarray, wet_signal: np.ndarray, dry_wet: float
    ) -> np.ndarray:
        """
        Mix dry and wet signals according to dry_wet parameter.

        Args:
            dry_signal: Original audio signal
            wet_signal: Processed audio signal
            dry_wet: Mix ratio (0.0 = all dry, 1.0 = all wet)

        Returns:
            Mixed audio signal
        """
        if dry_wet == 1.0:
            return wet_signal
        elif dry_wet == 0.0:
            return dry_signal
        else:
            return dry_signal * (1.0 - dry_wet) + wet_signal * dry_wet

    def build(self):
        """
        Build the effects chain by loading all configured effects.
        """
        # Recreate the pedalboard (no clear method available)
        self.board = pedalboard.Pedalboard()

        for effect_config in self.effects:
            plugin = self._load_effect(effect_config)

            # If dry_wet is not 1.0, we need to handle mixing
            # For now, we'll process and mix later
            # Pedalboard doesn't have built-in dry/wet mixing per plugin
            self.board.append(plugin)

    def process(
        self, audio: np.ndarray, sample_rate: int, buffer_size: int = 8192
    ) -> np.ndarray:
        """
        Process audio through the effects chain.

        Args:
            audio: Input audio as numpy array
            sample_rate: Sample rate of the audio
            buffer_size: Buffer size for processing

        Returns:
            Processed audio as numpy array
        """
        if not self.effects:
            return audio

        # Process each effect individually to handle dry/wet mixing
        current_audio = audio.copy()

        for effect_config in self.effects:
            dry_wet = effect_config["dry_wet"]

            if dry_wet == 0.0:
                # Skip effect entirely
                continue

            # Load the plugin for this effect
            plugin = self._load_effect(effect_config)

            # Create a pedalboard with just this plugin
            board = pedalboard.Pedalboard([plugin])

            # Process audio
            wet_audio = board.process(
                current_audio, sample_rate, buffer_size=buffer_size
            )

            # Apply dry/wet mixing
            if dry_wet < 1.0:
                current_audio = self._apply_dry_wet_mix(
                    current_audio, wet_audio, dry_wet
                )
            else:
                current_audio = wet_audio

        return current_audio

    def process_file(self, input_path: str, output_path: str, buffer_size: int = 8192):
        """
        Process an audio file through the effects chain.

        Args:
            input_path: Path to input audio file
            output_path: Path to output audio file
            buffer_size: Buffer size for processing
        """
        # Load audio file
        try:
            audio, sample_rate = sf.read(input_path)
        except Exception as e:
            raise EffectsError(f"Failed to load audio file {input_path}: {e}")

        # Process audio
        try:
            processed = self.process(audio, sample_rate, buffer_size=buffer_size)
        except Exception as e:
            raise EffectsError(f"Failed to process audio: {e}")

        # Save processed audio
        try:
            sf.write(output_path, processed, sample_rate)
        except Exception as e:
            raise EffectsError(f"Failed to save audio file {output_path}: {e}")


def process_file_with_effects(
    input_path: str,
    output_path: str,
    effects_configs: List[Dict[str, Any]],
    vst_paths: Optional[List[str]] = None,
) -> str:
    """
    Process a single file with effects.

    Args:
        input_path: Path to input audio file
        output_path: Path to output audio file
        effects_configs: List of effect configurations
        vst_paths: List of VST search paths

    Returns:
        Path to the processed output file
    """
    # Create effects chain
    chain = EffectsChain(vst_paths=vst_paths or [])

    # Add effects to chain
    for effect_config in effects_configs:
        # Map "type" to "effect_type" for add_effect()
        config = effect_config.copy()
        if "type" in config:
            config["effect_type"] = config.pop("type")
        chain.add_effect(**config)

    # Process file
    click.echo(
        f"   🎛️  {green('processing')} ➡️ {blue(os.path.basename(input_path))}", err=True
    )

    try:
        chain.process_file(input_path, output_path)
        return output_path
    except Exception as e:
        click.echo(
            f"   ❌ {yellow('failed')}: {os.path.basename(input_path)} - {e}", err=True
        )
        # Copy input to output if processing fails
        import shutil

        shutil.copy(input_path, output_path)
        return output_path


def process_files_parallel(
    input_files: List[str],
    output_files: List[str],
    effects_configs: List[Dict[str, Any]],
    vst_paths: Optional[List[str]] = None,
    num_workers: Optional[int] = None,
) -> List[str]:
    """
    Process multiple audio files sequentially with effects.

    Note: Despite the name "parallel", this processes files sequentially
    to avoid multiprocessing overhead which is slower for typical use cases.

    Args:
        input_files: List of input file paths
        output_files: List of output file paths
        effects_configs: List of effect configurations
        vst_paths: List of VST search paths
        num_workers: Ignored (kept for API compatibility)

    Returns:
        List of processed output file paths
    """
    if not effects_configs:
        # No effects, just return input files
        return input_files

    click.echo(
        f"🎛️  {green('applying effects')} ➡️ {blue(len(effects_configs))} effects, "
        f"{blue(len(input_files))} files",
        err=True,
    )

    # Process files sequentially (faster than multiprocessing overhead)
    results = []
    for input_file, output_file in zip(input_files, output_files):
        result = process_file_with_effects(
            input_file, output_file, effects_configs, vst_paths
        )
        results.append(result)

    return results
