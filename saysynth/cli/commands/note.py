"""
Synthesize an individual note.
"""

import click
from midi_utils import note_to_midi

from saysynth.cli.options import (
    adsr_opts,
    duration_opts,
    log_configurations,
    output_file_opt,
    phoneme_opts,
    say_opts,
    segment_opts,
    start_opts,
    text_opt,
    velocity_opts,
    volume_level_per_segment_opt,
)
from saysynth.core import Note, controller
from saysynth.utils import is_freq


def note_or_freq_to_value(value):
    """Convert note name, MIDI number, or frequency to appropriate type."""
    if is_freq(value):
        return float(value)
    return note_to_midi(value)


def run(**kwargs):
    note = Note(**kwargs)
    note.cli(**kwargs)


@click.command()
@click.argument("root", type=note_or_freq_to_value, default="A2")
@text_opt
@start_opts
@duration_opts
@phoneme_opts
@velocity_opts
@volume_level_per_segment_opt
@adsr_opts
@segment_opts
@output_file_opt
@say_opts
def cli(**kwargs):
    """
    Generate an individual note.
    """
    if kwargs["yaml"]:
        return log_configurations("note", **kwargs)
    kwargs = controller.handle_cli_options("note", **kwargs)
    return run(**kwargs)
