
import sys

import click

from saymidi import say
from saymidi.constants import (
    SAY_ALL_PHONEMES,
    SAY_EMPHASIS_VELOCITY_STEPS,
    SAY_PHONEME_MAX_DURATION,
    SAY_TUNED_VOICES,
    SAY_PHONEME_CLASSES,
)


# # # ##
# Midi #
# # # ##


@click.command()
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
    default=None,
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
def exec(**kwargs):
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

