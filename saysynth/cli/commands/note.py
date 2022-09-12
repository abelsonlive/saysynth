"""
Generate an individual note.
"""

import os

import click
from midi_utils import note_to_midi

from saysynth import Note, controller
from saysynth.cli.options import (adsr_opts, duration_opts, output_file_opt,
                                  phoneme_opts, say_opts, segment_opts,
                                  show_volume_per_segment_opt, start_opts,
                                  text_opt, velocity_opts)


def run(**kwargs):
    note = Note(**kwargs)
    note.cli(**kwargs)


@click.command()
@click.argument("root", type=note_to_midi, default="A2")
@text_opt
@start_opts
@duration_opts
@phoneme_opts
@velocity_opts
@show_volume_per_segment_opt
@adsr_opts
@segment_opts
@output_file_opt
@say_opts
def cli(**kwargs):
    """
    Generate an individual note.
    """
    parent_pid = os.getpid()
    ad = kwargs.get('audio_device', '')
    controller.add_parent_pid('__sy__', 'note', ad, parent_pid)
    kwargs['parent_pid'] = parent_pid
    click.echo(f'Starting `note` with pid: {parent_pid}')
    return run(**kwargs)
