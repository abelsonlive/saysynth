"""
Generate an arpeggiated melody.
"""
import sys

import click
from midi_utils import note_to_midi

from saysynth import Arp, say
from saysynth.cli.options import (
    adsr_opts,
    arp_opts,
    chord_opts,
    duration_opts,
    phoneme_opts,
    prepare_options_for_say,
    randomize_velocity_opt,
    say_opts,
    segment_opts,
    show_volume_opts,
    start_opts,
    velocity_emphasis_opt,
    volume_range_opt,
)
from saysynth.lib import say


def run(**kwargs):
    """
    Given a note name (or midi note number), stream text required to generate a continuous drone for input to say
    """
    kwargs["start_duration"] = kwargs.get("start", 0)
    text = Arp(**kwargs).to_say_text()

    # handle writing text to file
    output_file = kwargs.get("output_file")
    if output_file:
        with open(output_file, "w") as f:
            f.write(text)

    # if we're not executing say, write text to stdout
    elif not kwargs.get("exec", False):
        sys.stdout.write(text)

    else:
        say.run(**prepare_options_for_say(text, **kwargs))


@click.command()
@click.argument("root", type=note_to_midi, default="A2")
@arp_opts
@chord_opts
@velocity_emphasis_opt
@volume_range_opt
@randomize_velocity_opt
@show_volume_opts
@start_opts
@duration_opts
@phoneme_opts
@click.option(
    "-tx",
    "--text",
    type=str,
    default=None,
    help="Text to 'sing', e.g. to use when selecting phonemes.",
)
@segment_opts
@adsr_opts
@click.option(
    "-o",
    "--output-file",
    type=str,
    help="A filepath to write the generated text to",
)
@say_opts
def cli(**kwargs):
    """
    Generate an arpeggiated melody.
    """
    return run(**kwargs)
