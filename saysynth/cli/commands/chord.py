"""
Generate a polyphonic chord.
"""

import os

import click
from midi_utils import note_to_midi

from saysynth import Chord, controller
from saysynth.cli.options import (adsr_opts, chord_opts, duration_opts,
                                  phoneme_opts, say_opts, segment_opts,
                                  show_volume_opts, start_opts, text_opt,
                                  velocity_opts)


def run(**kwargs):
    """
    Given a note name (or midi note number), stream text required to generate a continuous drone for input to say
    """
    # generate chord
    chord = Chord(**kwargs)
    chord.cli(**kwargs)


@click.command()
@click.argument("root", type=note_to_midi, default="A2")
@text_opt
@chord_opts
@start_opts
@duration_opts
@velocity_opts
@show_volume_opts
@adsr_opts
@phoneme_opts
@segment_opts
@click.option(
    "-o",
    "--output-file",
    type=str,
    help="A filepath to write the generated text to. This filepath will be used as a pattern to generate multiple text files, one per note in the chord.",
)
@say_opts
def cli(**kwargs):
    """
    Generate a polyphonic chord.
    """
    parent_pid = os.getpid()
    ad = kwargs.get('audio_device', '')
    controller.add_parent_pid('__sy__', 'chord', ad, parent_pid)
    kwargs['parent_pid'] = parent_pid
    click.echo(f'Starting `chord` with pid: {parent_pid}')
    return run(**kwargs)
