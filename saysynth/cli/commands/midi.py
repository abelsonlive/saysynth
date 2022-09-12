"""
Generate a melody from a monophonic midi file.
"""

import sys

import click

from saysynth import MidiTrack
from saysynth.cli.options import (adsr_opts, group_options, phoneme_opts,
                                  randomize_velocity_opt, say_opts,
                                  segment_opts, show_volume_opts, start_opts,
                                  velocity_emphasis_opt, volume_range_opt)


def run(**kwargs):
    """
    Given a midi file, generate a text-file (or stdout stream) of
    phonemes with pitch information for input to say
    """

    # generate the text
    midi_track = MidiTrack(**kwargs)

    # handle writing text to file
    output_file = kwargs.get("output_file")
    if output_file:
        midi_track.write(output_file)

    # if we're not executing say, write text to stdout
    elif not kwargs.get("exec"):
        sys.stdout.write(midi_track.to_say_text())

    else:
        midi_track.play(**kwargs)


@click.command()
@click.argument("midi_file", required=True)
@click.option(
    "-l",
    "--loops",
    default=1,
    show_default=True,
    type=int,
    help="The number of times to loop the midi file",
)
@start_opts
@phoneme_opts
@click.option(
    "-tx",
    "--text",
    type=str,
    default=None,
    help="Text to 'sing', e.g. to use when selecting phonemes.",
)
@group_options(velocity_emphasis_opt, volume_range_opt, randomize_velocity_opt)
@show_volume_opts
@adsr_opts
@segment_opts
@click.option(
    "-o",
    "--output-file",
    type=str,
    help="A filepath to write the generated text to",
)
@say_opts
def cli(**kwargs):
    """
    Generate a melody from a monophonic midi file.
    """
    return run(**kwargs)
