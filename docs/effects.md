# Effects Processing with Pedalboard

saysynth now supports audio effects processing using Spotify's Pedalboard library! Apply professional audio effects to your sequences and audio files with built-in effects or VST plugins.

## Features

- **Built-in Effects**: Reverb, Delay, Compressor, Distortion, Chorus, Phaser, Limiter, and more
- **VST Plugin Support**: Load VST3 plugins from configurable paths
- **Dry/Wet Mixing**: Control the blend between original and processed audio (0.0 = dry, 1.0 = wet)
- **Fast Sequential Processing**: Optimized sequential processing (0.002-0.003s per file)
- **CLI Integration**: Works with both `sy play` and `sy seq` commands

## Quick Start

### Play Audio with Effects

```bash
# Apply reverb to an audio file
sy play audio.aiff --effects '[{"type": "reverb", "params": {"room_size": 0.8}, "dry_wet": 0.5}]'

# Apply multiple effects (reverb + delay)
sy play audio.aiff --effects '[
  {"type": "reverb", "params": {"room_size": 0.5}, "dry_wet": 0.3},
  {"type": "delay", "params": {"delay_seconds": 0.3, "feedback": 0.5}, "dry_wet": 0.4}
]'
```

### Use with Sequences

Effects can be defined in your YAML sequence files:

```yaml
# Global effects applied to all tracks
effects:
  - type: reverb
    params:
      room_size: 0.8
    dry_wet: 0.5

tracks:
  - name: melody
    # Track-specific effects (applied first, then global)
    effects:
      - type: compressor
        params:
          threshold_db: -10
        dry_wet: 1.0
    # ... track configuration ...
```

## Available Built-in Effects

- **reverb**: Room and hall reverberation
- **delay**: Echo/delay effect
- **compressor**: Dynamic range compression
- **distortion**: Overdrive and distortion
- **chorus**: Chorus effect
- **phaser**: Phasing effect
- **limiter**: Peak limiting
- **gain**: Gain adjustment
- **highpass**: High-pass filter
- **lowpass**: Low-pass filter
- **bitcrush**: Bit reduction effect
- **clipping**: Clipping distortion
- **noisegate**: Noise gate
- **peakfilter**: Peak EQ filter
- **highshelf**: High-shelf EQ filter
- **lowshelf**: Low-shelf EQ filter
- **pitchshift**: Pitch shifting

## Using VST Plugins

Load VST3 plugins from your system:

```bash
# Set VST search paths (or use SAYSYNTH_VST_PATH env var)
export SAYSYNTH_VST_PATH="/Library/Audio/Plug-Ins/VST3:/Library/Audio/Plug-Ins/VST"

# Load a VST plugin
sy play audio.aiff --effects '[
  {"type": "vst", "vst_path": "MyPlugin.vst3", "params": {"param1": 0.5}, "dry_wet": 0.7}
]'
```

## Effect Configuration

Each effect is configured with:

- **type**: Effect name (built-in) or "vst" for VST plugins
- **params**: Dict of effect-specific parameters (optional)
- **dry_wet**: Mix ratio (0.0 = original, 1.0 = fully processed, default: 1.0)
- **vst_path**: Path to VST plugin file (required if type="vst")

### Example Effect Configurations

#### Reverb
```json
{
  "type": "reverb",
  "params": {
    "room_size": 0.8,      // 0.0 to 1.0
    "damping": 0.5,         // 0.0 to 1.0
    "wet_level": 0.33,      // 0.0 to 1.0
    "dry_level": 0.4,       // 0.0 to 1.0
    "width": 1.0            // 0.0 to 1.0
  },
  "dry_wet": 0.5
}
```

#### Delay
```json
{
  "type": "delay",
  "params": {
    "delay_seconds": 0.5,   // Delay time in seconds
    "feedback": 0.5,        // 0.0 to 1.0
    "mix": 0.5              // 0.0 to 1.0
  },
  "dry_wet": 0.4
}
```

#### Compressor
```json
{
  "type": "compressor",
  "params": {
    "threshold_db": -10.0,  // Threshold in dB
    "ratio": 4.0,           // Compression ratio
    "attack_ms": 5.0,       // Attack time in ms
    "release_ms": 50.0      // Release time in ms
  },
  "dry_wet": 1.0
}
```

## Implementation Details

### Module: `saysynth.lib.effects`

#### EffectsChain Class

The main class for building and applying effects chains:

```python
from saysynth.lib.effects import EffectsChain

# Create chain
chain = EffectsChain(vst_paths=["/Library/Audio/Plug-Ins/VST3"])

# Add effects
chain.add_effect(
    effect_type="reverb",
    params={"room_size": 0.8},
    dry_wet=0.5
)

# Process audio file
chain.process_file("input.wav", "output.wav")

# Or process numpy array
processed = chain.process(audio_data, sample_rate)
```

#### Sequential Processing

Process multiple files:

```python
from saysynth.lib.effects import process_files_parallel

effects_configs = [
    {"type": "reverb", "params": {"room_size": 0.8}, "dry_wet": 0.5}
]

# Despite the name, processes sequentially for optimal performance
results = process_files_parallel(
    input_files=["track1.wav", "track2.wav"],
    output_files=["track1_fx.wav", "track2_fx.wav"],
    effects_configs=effects_configs
)
```

### Integration with Player

The `Player` class in `saysynth.core.play` automatically handles effects processing:

```python
from saysynth.core.play import play_files

effects_config = [
    {"type": "reverb", "params": {"room_size": 0.8}, "dry_wet": 0.5}
]

play_files(
    file_paths=["audio.aiff"],
    effects_config=effects_config,
    vst_paths=["/Library/Audio/Plug-Ins/VST3"]
)
```

Effects are processed before playback:
1. Temporary directory created for processed files
2. Effects applied in parallel
3. Processed files loaded and played
4. Temporary files cleaned up after playback

## Environment Variables

- **SAYSYNTH_VST_PATH**: Colon-separated list of VST plugin search paths
  - Default: `/Library/Audio/Plug-Ins/VST3:/Library/Audio/Plug-Ins/VST`
  - Supports wildcards for recursive search

## CLI Options

### `sy play` Command

```
--effects TEXT          Effects configuration as JSON/YAML string
--vst-path TEXT         Directories to search for VST plugins (multiple allowed)
--keep-temp             Keep temporary files after playback (for debugging)
```

### Examples

```bash
# Single reverb effect
sy play audio.aiff --effects '{"type": "reverb", "params": {"room_size": 0.8}, "dry_wet": 0.5}'

# Multiple effects as JSON array
sy play audio.aiff --effects '[
  {"type": "reverb", "params": {"room_size": 0.5}, "dry_wet": 0.3},
  {"type": "delay", "params": {"delay_seconds": 0.3}, "dry_wet": 0.4}
]'

# Custom VST path
sy play audio.aiff --vst-path ~/VST --effects '[{"type": "vst", "vst_path": "MyPlugin.vst3"}]'

# Keep processed files for inspection
sy play audio.aiff --effects '[...]' --keep-temp
```

## Testing

Test effects processing:

```python
# Test basic effects processing
python -c "
from saysynth.lib.effects import EffectsChain
import soundfile as sf
import numpy as np

# Create test audio
sr = 44100
audio = np.sin(2*np.pi*440*np.linspace(0,1,sr)).astype(np.float32)
sf.write('test.wav', audio, sr)

# Apply reverb
chain = EffectsChain()
chain.add_effect('reverb', params={'room_size': 0.8}, dry_wet=0.5)
chain.process_file('test.wav', 'test_reverb.wav')
print('✓ Effects processing successful')
"
```

## Performance Notes

- Effects are pre-rendered before playback (not real-time)
- Sequential processing is extremely fast (0.002-0.003s per file)
- Multiprocessing removed to avoid overhead (was slower)
- Each effect is processed sequentially in the chain
- Dry/wet mixing happens per effect, not globally
- VST plugins may have higher CPU requirements
- Typical 1-second audio with 2 effects: ~0.002-0.005s total processing time

## Troubleshooting

### "VST plugin not found" Error

Make sure the VST plugin path is correct and accessible:
```bash
# Check VST paths
export SAYSYNTH_VST_PATH="/Library/Audio/Plug-Ins/VST3"

# Use absolute path
sy play audio.aiff --effects '[{"type": "vst", "vst_path": "/path/to/plugin.vst3"}]'
```

### Effects Not Applied

Check that:
1. Effects config is valid JSON/YAML
2. Parameter names match effect requirements
3. dry_wet is not 0.0 (which skips the effect)
4. pedalboard is installed: `uv pip list | grep pedalboard`

### Slow Processing

- Reduce number of effects
- Lower buffer_size parameter (if using API directly)
- Use dry_wet < 1.0 for lighter processing
- Check VST plugin CPU usage

## Future Enhancements

- [ ] Real-time effects processing during playback
- [ ] Effects presets library
- [ ] Visual effects parameter editor
- [ ] MIDI-controlled effect parameters
- [ ] Effect automation over time
- [ ] Audio analysis and automatic effect suggestions
