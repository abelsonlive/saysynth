from email.policy import default
import click

from .. import say
from ..constants import SAY_PHONEME_MAX_DURATION


@click.group()
def cli():
    pass


@cli.command()  # @cli, not @click!
@click.argument("midi_file", required=True)
@click.argument("output_file", required=False)
@click.option(
    "-f",
    "--output-file",
    help="The output file to write to. If none is provided `gen` writes to stdout",
)
@click.option("-p", "--phoneme", default="m", help="The phoneme to use")
@click.option(
    "-d",
    "--max-duration",
    default=SAY_PHONEME_MAX_DURATION,
    type=int,
    help="The phoneme to use",
)
@click.option(
    "-l",
    "--loops",
    default=1,
    type=int,
    help="The number of times to loop the midi file",
)
@click.option(
    "-o",
    "--octave",
    type=int,
    help="The number of octaves to adjust the pitch up or down",
)
def gen(midi_file, output_file, phoneme, max_duration, loops, octave):
    """
    Generate a text-file for input to saymidi play (or to pipe into say)
    """
    text = say.text_from_midi(midi_file, phoneme, max_duration, loops, octave)
    if output_file:
        with open(output_file, "w") as f:
            f.write(text)
    else:
        click.echo(text)
