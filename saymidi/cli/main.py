import sys

import click

from .. import say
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
    help="The max duration of the drone in milliseconds.",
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
    help="The number of times to loop an individual phoneme. If note provided, the drone will continue indefinitely.",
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
