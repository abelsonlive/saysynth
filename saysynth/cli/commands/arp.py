"""
Generate an arpeggiated melody.
"""
import os

import click
from midi_utils import note_to_midi

from saysynth import Arp, controller
from saysynth.cli.options import (adsr_opts, arp_opts, chord_opts,
                                  duration_opts, output_file_opt, phoneme_opts,
                                  randomize_velocity_opt, say_opts,
                                  segment_opts, show_volume_opts, start_opts,
                                  text_opt, velocity_emphasis_opt,
                                  volume_range_opt)


def run(**kwargs):
    """
    Generate an arpeggiated melody.
    """
    arp = Arp(**kwargs)
    arp.cli(**kwargs)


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
@text_opt
@segment_opts
@adsr_opts
@output_file_opt
@say_opts
def cli(**kwargs):
    """
    Generate an arpeggiated melody
    """
    parent_pid = os.getpid()
    ad = kwargs.get('audio_device', '')
    controller.add_parent_pid('__sy__', 'arp', ad, parent_pid)
    kwargs['parent_pid'] = parent_pid
    click.echo(f'Starting `arp` with pid: {parent_pid}')
    return run(**kwargs)
