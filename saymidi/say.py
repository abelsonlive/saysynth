from multiprocessing.sharedctypes import Value
import os
import subprocess
import random
from typing import Optional, List, Union, Tuple

from midi_utils import midi_to_freq, note_to_midi, freq_to_octave

from . import midi
from .utils import frange
from .constants import (
    SAY_MAX_SAMPLE_RATE,
    SAY_PHONEME_SILENCE,
    SAY_SAMPLE_SIZES,
    SAY_DATA_TYPES,
    SAY_ENDIANESS,
    SAY_EXECUTABLE,
    SAY_COLORS,
    SAY_PHONEME_MAX_DURATION,
    SAY_EMPHASIS_VELOCITY_STEPS,
    SAY_PHONEME_CLASSES,
    SAY_ALL_PHONEMES,
    SAY_TUNED_VOICES,
    SAY_TUNE_TAG,
    SAY_PHONEME_VOICE_CLASSES,
)


def _gen_data_format_arg(
    endianess: str, data_type: str, sample_size: int, sample_rate: int
):
    """
    Generate a string to pass to --data-format
    """
    if endianess not in SAY_ENDIANESS:
        raise ValueError(
            "Invalid `endianess`. Choose from: LE (little endlian) or BE (big endian)"
        )
    if data_type not in SAY_DATA_TYPES:
        raise ValueError(
            "Invalid `data_type`. Choose from: F (float), I (integer), UI (unsigned integer)"
        )
    if sample_size not in SAY_SAMPLE_SIZES:
        raise ValueError(
            f'Invalid `sample_size`. Choose from: {", ".join(SAY_SAMPLE_SIZES)}'
        )

    # allow pass passing sample rate as small number (eg: 24 -> 24000)
    if sample_rate < 1000:
        sample_rate *= 1000

    # don't allow a sample rate greater than the maximum
    if sample_rate > SAY_MAX_SAMPLE_RATE:
        sample_rate = SAY_MAX_SAMPLE_RATE

    return f"{endianess}{data_type}{sample_size}@{int(sample_rate)}"


def _gen_interactive_arg(interactive: bool, text_color: str, bg_color: str):
    """
    Generate a string to pass to --interactive
    """
    if bg_color and not text_color:
        text_color = "white"  # default text color if only background is supplied

    # if both bg_color and text are supplied, assume interactivity
    if text_color and bg_color:
        if text_color not in SAY_COLORS:
            raise ValueError(
                f'Invalid `text_color`, choose from: {", ".join(SAY_COLORS)}'
            )
        if bg_color not in SAY_COLORS:
            raise ValueError(
                f'Invalid `bg_color`, choose from: {", ".join(SAY_COLORS)}'
            )
        return "--interactive={text_color}/{bg_color}"
    if interactive:
        return "--interactive"


def cmd(
    text: Optional[str] = None,
    voice: Optional[str] = None,
    rate: Optional[int] = None,
    input_file: Optional[str] = None,
    output_file: Optional[str] = None,
    service_name: Optional[str] = None,
    network_send: Optional[str] = None,
    audio_device: Optional[str] = None,
    stereo: bool = False,  # whether or not
    endianness: str = "LE",  # LE/BE
    data_type: str = "F",  # F/I/U
    sample_size: Optional[int] = 32,
    sample_rate: Optional[int] = 22050,
    quality: int = 127,
    progress: bool = False,
    interactive: bool = False,
    text_color: Optional[str] = None,
    bg_color: Optional[str] = None,
    executable: str = SAY_EXECUTABLE,
) -> List:
    """
    A python wrapper around the say command.
    OPTIONS
        string
            Specify the text to speak on the command line. This can consist of multiple arguments, which are considered to be separated
            by spaces.

        -f file, --input-file=file
            Specify a file to be spoken. If file is - or neither this parameter nor a message is specified, read from standard input.

        -v voice, --voice=voice
            Specify the voice to be used. Default is the voice selected in System Preferences. To obtain a list of voices installed in
            the system, specify '?' as the voice name.

        -r rate, --rate=rate
            Speech rate to be used, in words per minute.

        -o out.aiff, --output-file=file
            Specify the path for an audio file to be written. AIFF is the default and should be supported for most voices, but some
            voices support many more file formats.

        -n name, --network-send=name
        -n name:port, --network-send=name:port
        -n :port, --network-send=:port
        -n :, --network-send=:
            Specify a service name (default "AUNetSend") and/or IP port to be used for redirecting the speech output through AUNetSend.

        -a ID, --audio-device=ID
        -a name, --audio-device=name
            Specify, by ID or name prefix, an audio device to be used to play the audio. To obtain a list of audio output devices,
            specify '?' as the device name.

        --progress
            Display a progress meter during synthesis.

        -i, --interactive, --interactive=markup
            Print the text line by line during synthesis, highlighting words as they are spoken. Markup can be one of

            o   A terminfo capability as described in terminfo(5), e.g. bold, smul, setaf 1.

            o   A color name, one of black, red, green, yellow, blue, magenta, cyan, or white.

            o   A foreground and background color from the above list, separated by a slash, e.g. green/black. If the foreground color
                is omitted, only the background color is set.

            If markup is not specified, it defaults to smso, i.e. reverse video.

        If the input is a TTY, text is spoken line by line, and the output file, if specified, will only contain audio for the last line
        of the input.  Otherwise, text is spoken all at once.

    AUDIO FORMATS
        Starting in MacOS X 10.6, file formats other than AIFF may be specified, although not all third party synthesizers may initially support them. In simple cases, the
        file format can be inferred from the extension, although generally some of the options below are required for finer grained control:

        --file-format=format
            The format of the file to write (AIFF, caff, m4af, WAVE). Generally, it's easier to specify a suitable file extension for the output file. To obtain a list of
            writable file formats, specify '?' as the format name.

        --data-format=format
            The format of the audio data to be stored. Formats other than linear PCM are specified by giving their format identifiers (aac, alac). Linear PCM formats are
            specified as a sequence of:

            Endianness (optional)
                One of BE (big endian) or LE (little endian). Default is native endianness.

            Data type
                One of F (float), I (integer), or, rarely, UI (unsigned integer).

            Sample size
                One of 8, 16, 24, 32, 64.

            Most available file formats only support a subset of these sample formats.

            To obtain a list of audio data formats for a file format specified explicitly or by file name, specify '?' as the format name.

            The format identifier optionally can be followed by @samplerate and /hexflags for the format.

        --channels=channels
            The number of channels. This will generally be of limited use, as most speech synthesizers produce mono audio only.

        --bit-rate=rate
            The bit rate for formats like AAC. To obtain a list of valid bit rates, specify '?' as the rate. In practice, not all of these bit rates will be available for a
            given format.

        --quality=quality
            The audio converter quality level between 0 (lowest) and 127 (highest).

    """
    # validate input
    if not text and not input_file:
        raise ValueError("Must provide an input `string` or `input_file`")

    # override text if input file is provided
    elif input_file:
        text = None
        # verify that input file exists
        if not os.path.exists(input_file):
            raise ValueError("`input_file`: {input_file} does not exist!")

    # verify file_format:
    if output_file:
        if not (
            output_file.lower().endswith(".wav")
            or output_file.lower().endswith(".aiff")
        ):
            raise ValueError("`output_file` must be of type .wav or .aiff")

    # verify quality
    if quality < 0 or quality > 127:
        raise ValueError("`quality` must be between 0 and 127")

    # construct base command
    cmd = [executable]
    if text:
        cmd.append(text)
    elif input_file:
        cmd.extend(["-f", input_file])
    if voice:
        cmd.extend(["-v", voice])
    if rate:
        cmd.extend(["-r", rate])

    # output_file specific params
    if output_file:
        cmd.extend(["-o", output_file])
        # # always specify data format
        # cmd.append(
        #     f"--data-format={_gen_data_format_arg(endianness, data_type, sample_size, sample_rate)}"
        # )
        # cmd.append(f"--quality={quality}")
        if stereo:
            cmd.append(f"--channels=2")
    else:
        # handle network output if output file is not specified
        if service_name:
            cmd.extend(["-n", service_name])
        if network_send:
            cmd.extend(f"--network-send={network_send}")
        if audio_device:
            cmd.extend(["-a", audio_device])

    # progress bar
    if progress:
        cmd.append("--progress")

    # interactivity
    interactive_arg = _gen_interactive_arg(interactive, text_color, bg_color)
    if interactive_arg:
        cmd.append(interactive_arg)
    return cmd


def run(args: Optional[List] = None, **kwargs):
    """
    Execute a command given a list of arguments () outputted by `cmd`
    or by supplying the kwargs that `cmd` accepts
    """
    if not args:
        args = cmd(**kwargs)
    # TODO: handle logging / errors
    subprocess.run([str(a) for a in args])


def phoneme_emphasis_from_velocity(
    velocity: Optional[int],
    velocity_steps: Tuple[int, int] = SAY_EMPHASIS_VELOCITY_STEPS,
) -> str:
    """
    Translate a midi velocity value (0-127) into a phoneme emphasis value ("", "1", or "2")
    when provided with a tuple of steps (step_1, step_2) eg: (75, 100)
    """
    if not velocity:
        return ""
    if velocity > velocity_steps[1]:
        return "2"
    if velocity > velocity_steps[0]:
        return "1"
    return ""


def phoneme_format(
    phoneme: str,
    duration: float,
    frequency: float,
    emphasis: int,
    is_silence: bool,
):
    """
    Format note text.
    TODO: Handle intra-note modulation? Use volm tag for velocity?
    """
    if is_silence:
        return f"{SAY_PHONEME_SILENCE} {{D {duration}}}\n"
    return f"{emphasis}{phoneme} {{D {duration}; P {frequency}:0 {frequency}:100}}\n"


def _randomize_phoneme_params(
    phoneme: str,
    randomize_phoneme: bool,
    velocity: int,
    randomize_velocity: bool,
    velocity_steps: Tuple[int, int],
) -> Tuple[str, int, int]:

    # handle phoneme randomization
    if randomize_phoneme:
        if randomize_phoneme == "all":
            phoneme = random_phoneme()
        else:
            voice, style = randomize_phoneme.split(":")
            phoneme = random_phoneme(voice, style)

    # handle velocity randomization
    if randomize_velocity:
        velocity = midi.random_velocity(*randomize_velocity)

    # generate emphasis
    emphasis = phoneme_emphasis_from_velocity(velocity, velocity_steps)
    return phoneme, velocity, emphasis


def phoneme_text_from_note(
    note: Union[int, str],  # accept a midi note or note name
    type: str,
    duration: float,
    velocity: int,
    phoneme: str,
    randomize_phoneme: Optional[str] = None,
    velocity_steps: Tuple[int, int] = SAY_EMPHASIS_VELOCITY_STEPS,
    randomize_velocity: Optional[Tuple[int, int]] = None,
    max_phoneme_duration: int = SAY_PHONEME_MAX_DURATION,
    octave: Optional[int] = None,
    sig_digits_duration: int = 2,
    randomize_segments: bool = False,
    **kwargs,
) -> str:
    """
    Generate say text for an individual note
    """
    is_silence = type == "silence"

    # lookup frequency
    if not is_silence:
        # allow note names
        frequency = midi_to_freq(note_to_midi(note))
        # octave adjustment
        if octave:
            frequency = freq_to_octave(frequency, octave)
    else:
        frequency = None

    phoneme, velocity, emphasis = _randomize_phoneme_params(
        phoneme, randomize_phoneme, velocity, randomize_velocity, velocity_steps
    )

    # return one note if the duration is short enough
    if duration <= max_phoneme_duration:
        return phoneme_format(phoneme, duration, frequency, emphasis, is_silence)

    # otherwise create multiple phonemes which add up to the max_phoneme_duration
    texts = []
    for dur_step in frange(
        max_phoneme_duration, duration, max_phoneme_duration, sig_digits_duration
    ):

        # optionally randomize every segment.
        if randomize_segments:
            phoneme, velocity, emphasis = _randomize_phoneme_params(
                phoneme, randomize_phoneme, velocity, randomize_velocity, velocity_steps
            )

        text = phoneme_format(
            phoneme, max_phoneme_duration, frequency, emphasis, is_silence
        )
        texts.append(text)

    # add final step and return
    text = phoneme_format(
        phoneme, (duration - dur_step), frequency, emphasis, is_silence
    )
    texts.append(text)
    return "".join(texts)


def phoneme_text_from_midi(
    midi_file: str,
    phoneme: Optional[str] = None,
    randomize_phoneme: Optional[str] = None,
    max_phoneme_duration: int = SAY_PHONEME_MAX_DURATION,
    loops: int = 1,
    octave: Optional[int] = None,
    velocity_steps: Tuple[int, int] = SAY_EMPHASIS_VELOCITY_STEPS,
    randomize_velocity: Optional[Tuple[int, int]] = None,
    randomize_segments: bool = False,
    sig_digits_duration: int = 5,
    **kwargs,
) -> str:
    """
    Generate a text blob for input to say from a midi file, optionally looping it.
    TODO: vary phonemes
    """
    text = f"{SAY_TUNE_TAG}\n"
    for _ in range(0, loops, 1):
        for note in midi.process(midi_file):
            text += phoneme_text_from_note(
                phoneme=phoneme,
                max_phoneme_duration=max_phoneme_duration,
                octave=octave,
                velocity_steps=velocity_steps,
                randomize_velocity=randomize_velocity,
                randomize_phoneme=randomize_phoneme,
                sig_digits_duration=sig_digits_duration,
                randomize_segments=randomize_segments**note,
            )
    return text


def random_phoneme(
    voice: Optional[str] = None,
    style: Optional[str] = None,
    choices: Optional[List[str]] = None,
) -> str:
    """
    Generate a random phoneme.
    Args:
        voice: Either Fred, Alex, or Veronica
        style: Either drone, noise, or note
        choices: A list of phonemes to choose from
    """
    if choices:
        return random.choice(choices)
    if (style and not voice) or (voice and not style):
        raise ValueError(
            "To use `style`/`voice` randomization, both parameters must be supplied."
        )
    if style and voice:
        voice = voice.title()  # allow for lowercase
        try:
            return random.choice(SAY_PHONEME_VOICE_CLASSES[voice][style])
        except KeyError:
            raise ValueError(
                f"Invalid `voice` '{voice}' or `style` '{style}'. "
                f"`voice` must be one of: {', '.join(SAY_TUNED_VOICES)}. "
                f"`style` must be one of: {', '.join(SAY_PHONEME_CLASSES)}"
            )
    return random.choice(SAY_ALL_PHONEMES)
