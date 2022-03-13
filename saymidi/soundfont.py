"""
This is a script for generating soundfonts via the say command.
"""
import subprocess
import os

import click

from . import say
from midi_utils import midi_to_note


def _generate_file(dir, midi, rate, voice, text):
    note_name = midi_to_note(midi)
    out_file = os.path.join(dir, f"{midi:02d}-{note_name}-{voice.lower()}-{rate}.aiff")
    cmd = say.cmd(
        text=f"'[[rset 0]] [[pbas {midi}]] {text}'",
        voice=voice,
        rate=rate,
        output_file=out_file,
    )
    click.echo(f'Executing: {" ".join([str(p) for p in cmd])}')
    say.run(cmd)
    if not os.path.exists(out_file):
        raise RuntimeError(f"File {out_file} was not successfully created")


@click.command()
@click.option("-s", "--start-at", type=int, default=24, help="Note number to start at")
@click.option("-e", "--end-at", type=int, default=84, help="Note number to end at")
@click.option("-r", "--rate", type=int, default=70, help="Rate to speak at")
@click.option("-v", "--voice", type=str, default="Victoria", help="Voice to use")
@click.option("-d", "--dir", required=True, type=str, help="Directory to write to")
@click.argument("text")
def cli(text, dir, voice, rate, end_at, start_at):
    print(end_at, start_at)
    for midi in range(start_at, end_at + 1):
        _generate_file(dir, midi, rate, voice, text)
