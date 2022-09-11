import click

from saysynth import VERSION

@click.command()
def cli():
    click.echo(f'saysynth (sy) version {VERSION}')