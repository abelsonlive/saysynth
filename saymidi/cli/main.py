import os
import sys

import click
from midi_utils import midi_to_note, note_to_midi, midi_scale

from .. import say
from .. import utils
from ..constants import (
    SAY_ALL_PHONEMES,
    SAY_EMPHASIS_VELOCITY_STEPS,
    SAY_PHONEME_MAX_DURATION,
    SAY_TUNED_VOICES,
    SAY_PHONEME_CLASSES,
    SAY_TUNE_TAG,
)


@click.group()
def cli():
    pass


# # # ##
# Midi #
# # # ##


@cli.command()
@click.argument("midi_file", required=True)
@click.argument(
    "output_file",
    required=False,
)
@click.option(
    "-p",
    "--phoneme",
    default="m",
    help="The phoneme to use.",
    show_default=True,
    type=click.Choice(SAY_ALL_PHONEMES),
)
@click.option(
    "-rp",
    "--randomize-phoneme",
    show_default=True,
    help=(
        "Randomize the phoneme for every note. "
        "If `all` is passed, all phonemes will be used. "
        "Alternatively pass a voice and style, eg: Fred:drone. "
        f"Valid voices include: {', '.join(SAY_TUNED_VOICES)}. "
        f"Valid styles include: {', '.join(SAY_PHONEME_CLASSES)}."
    ),
)
@click.option(
    "-pd",
    "--max-phoneme-duration",
    default=SAY_PHONEME_MAX_DURATION,
    show_default=True,
    type=int,
    help="The max duration (in milliseconds) of an individual phoneme",
)
@click.option(
    "-l",
    "--loops",
    default=1,
    show_default=True,
    type=int,
    help="The number of times to loop the midi file",
)
@click.option(
    "-o",
    "--octave",
    type=int,
    help="The number of octaves to adjust the pitch up or down (eg: -o 1 or -o -1)",
)
@click.option(
    "-v",
    "--velocity-steps",
    type=int,
    nargs=2,
    show_default=True,
    default=SAY_EMPHASIS_VELOCITY_STEPS,
    help="The midi velocity values at which to add emphasis to a phoneme",
)
@click.option(
    "-rv",
    "--randomize-velocity",
    type=int,
    nargs=2,
    help="Randomize a phoneme's emphasis by supplying a min and max midi velocity (eg: -rv 40 120)",
)
def mid(**kwargs):
    """
    Given a midi file, generate a text-file (or stdout stream) of phonemes with pitch information for input to say
    """
    text = say.phoneme_text_from_midi(**kwargs)
    output_file = kwargs.get("output_file")
    if output_file:
        with open(output_file, "w") as f:
            f.write(text)
    else:
        sys.stdout.write(text)


# # # # #
# Drone #
# # # # #


@cli.command()
@click.argument("note", required=True)
@click.option(
    "-p",
    "--phoneme",
    default="m",
    help="The phoneme to use.",
    show_default=True,
    type=click.Choice(SAY_ALL_PHONEMES),
)
@click.option(
    "-rp",
    "--randomize-phoneme",
    show_default=True,
    help=(
        "Randomize the phoneme for every note. "
        "If `all` is passed, all phonemes will be used. "
        "Alternatively pass a voice and style, eg: Fred:drone. "
        f"Valid voices include: {', '.join(SAY_TUNED_VOICES)}. "
        f"Valid styles include: {', '.join(SAY_PHONEME_CLASSES)}."
    ),
)
@click.option(
    "-d",
    "--max-duration",
    default=1_000_000,
    type=int,
    help="The duration of the drone in milliseconds.",
)
@click.option(
    "-pd",
    "--max-phoneme-duration",
    default=SAY_PHONEME_MAX_DURATION,
    show_default=True,
    type=int,
    help="The max duration (in milliseconds) of an individual phoneme",
)
@click.option(
    "-pl",
    "--phoneme-loops",
    default=None,
    type=int,
    help="The number of times to loop an individual phoneme. If not provided, the drone will continue indefinitely.",
)
@click.option(
    "-v",
    "--velocity",
    type=int,
    show_default=True,
    default=100,
    help="The midi velocity value to use for the drone.",
)
@click.option(
    "-vs",
    "--velocity-steps",
    type=int,
    nargs=2,
    show_default=True,
    default=SAY_EMPHASIS_VELOCITY_STEPS,
    help="The midi velocity values at which to add emphasis to a phoneme",
)
@click.option(
    "-rv",
    "--randomize-velocity",
    type=int,
    nargs=2,
    help="Randomize a phoneme's emphasis by supplying a min and max midi velocity (eg: -rv 40 120)",
)
def drone(**kwargs):
    """
    Given a note name (or midi note number), stream text required to generate a continuous drone for input to say
    """
    phoneme_loops = kwargs.pop("phoneme_loops", None)
    max_duration = kwargs.pop("max_duration", None)

    # set the phonemes duration to the max phoneme duration
    kwargs["duration"] = kwargs["max_phoneme_duration"]
    # add note type to simplify function call
    kwargs["type"] = "note"

    loops = 0
    duration = 0
    sys.stdout.write(f"{SAY_TUNE_TAG}\n")
    while True:
        text = say.phoneme_text_from_note(**kwargs)
        sys.stdout.write(f"{text}\n")

        # check for max loops
        if phoneme_loops:
            loops += 1
            if loops >= phoneme_loops:
                break

        # check for max duration
        if max_duration:
            duration += kwargs["duration"]
            if duration >= max_duration:
                break


@cli.command()
@click.option(
    "-s", "--start-at", type=str, default="C3", help="Note name/number to start at"
)
@click.option(
    "-e",
    "--end-at",
    type=str,
    default="G5",
    show_default=True,
    help="Note name/number to end at",
)
@click.option(
    "-c",
    "--scale",
    type=str,
    default="minor",
    show_default=True,
    help="Scale name to use",
)
@click.option(
    "-t", "--root", type=str, default="C", show_default=True, help="Root note of scale"
)
@click.option(
    "-r", "--rate", type=int, default=70, show_default=True, help="Rate to speak at"
)
@click.option(
    "-v",
    "--voice",
    type=str,
    default="Victoria",
    show_default=True,
    help="Voice to use",
)
@click.option(
    "-o",
    "--output-dir",
    default="./",
    type=str,
    show_default=True,
    help="Directory to write to",
)
@click.option(
    "-f",
    "--format",
    type=click.Choice(["wav", "aiff"]),
    default="aiff",
    show_default=True,
    help="Format of each note's file.",
)
@click.option(
    "-p",
    "--phoneme",
    default="m",
    help="The phoneme to use.",
    show_default=True,
    type=click.Choice(SAY_ALL_PHONEMES),
)
@click.option(
    "-rp",
    "--randomize-phoneme",
    show_default=True,
    help=(
        "Randomize the phoneme for every note. "
        "If `all` is passed, all phonemes will be used. "
        "Alternatively pass a voice and style, eg: Fred:drone. "
        f"Valid voices include: {', '.join(SAY_TUNED_VOICES)}. "
        f"Valid styles include: {', '.join(SAY_PHONEME_CLASSES)}."
    ),
)
@click.option(
    "-d",
    "--duration",
    default=1_000_000,
    type=int,
    help="The duration each note of the soundfont in milliseconds.",
)
@click.option(
    "-vl",
    "--velocity",
    type=int,
    show_default=True,
    default=100,
    help="The midi velocity value to use for each note.",
)
@click.option(
    "-vs",
    "--velocity-steps",
    type=int,
    nargs=2,
    show_default=True,
    default=SAY_EMPHASIS_VELOCITY_STEPS,
    help="The midi velocity values at which to add emphasis to a note",
)
@click.option(
    "-rv",
    "--randomize-velocity",
    type=int,
    nargs=2,
    help="Randomize a note's emphasis by supplying a min and max midi velocity (eg: -rv 40 120)",
)
@click.option(
    "-rs",
    "--randomize-segments",
    type=bool,
    default=False,
    help="Randomize every segment of a note. Only applies when --randomize-velocity and --randomize-phoneme are set.",
)
def soundfont(**kwargs):
    """
    Given a scale and other parameters, generate a soundfont of each note as an .aiff or .wav file.
    """
    # add note type to simplify function call
    kwargs["type"] = "note"

    # determine set of notes to generate
    start_at = note_to_midi(kwargs["start_at"])
    end_at = note_to_midi(kwargs["end_at"])
    scale = midi_scale(
        key=kwargs["root"], scale=kwargs["scale"], min_note=start_at, max_note=end_at
    )

    # generate files for each note in the scale
    for midi in scale:

        # add note type/midi not to simplify phoneme_text_from_note function call
        kwargs["type"] = "note"
        kwargs["midi"] = midi
        kwargs["note"] = midi_to_note(midi)

        # generate output file name
        output_file = os.path.join(
            kwargs["output_dir"],
            f"{midi:02d}-{kwargs['note']}-{kwargs['voice'].lower()}-{kwargs['rate']}.{kwargs['format']}",
        )
        # generate input file of text
        input_file_name = utils.make_tempfile()
        with open(input_file_name, "w") as f:
            f.write(f"{SAY_TUNE_TAG}\n{say.phoneme_text_from_note(**kwargs)}")
        cmd = say.cmd(
            input_file=input_file_name,
            voice=kwargs["voice"],
            rate=kwargs["rate"],
            output_file=output_file,
        )
        click.echo(f'Executing: {" ".join([str(p) for p in cmd])}')
        say.run(cmd)
        if not os.path.exists(output_file):
            raise RuntimeError(f"File {output_file} was not successfully created")
        # cleanup tempfile
        os.remove(input_file_name)
