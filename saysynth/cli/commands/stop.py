"""
Stop all currently running `say` processes.
"""
import click

from saysynth import controller


@click.command()
@click.option(
    "-p",
    "--pids",
    "parent_pid",
    type=lambda x: [int(t.strip()) for t in x.split(",") if t.strip()],
    help="Stop currently running `saysynth` processes by passing in the parent `pids`",
    default=None,
)
@click.option(
    "-s",
    "--sequences",
    "seq",
    type=lambda x: [t.strip() for t in x.split(",") if t.strip()],
    help="Stop currently running `saysynth` processes by passing in the `seq ` for all processes.",
    default=None,
)
@click.option(
    "-ad",
    "--audio-devices",
    "ad",
    type=lambda x: [t.strip() for t in x.split(",") if t.strip()],
    help="Stop currently running `saysynth` processes by passing in the `seq ` for all processes.",
    default=None,
)
@click.option(
    "-t",
    "--tracks",
    "track",
    type=lambda x: [t.strip() for t in x.split(",") if t.strip()],
    help="Stop currently running `saysynth` processes by passing in the `seq ` for all processes.",
    default=None,
)
def cli(**kwargs):
    """ """
    for key in ["seq", "track", "ad", "parent_pid"]:
        vals = kwargs.get(key, None)
        if not vals:
            continue
        for val in vals:
            click.echo(f"Stopping {key}:{val}")
            controller.stop_child_pids(**{key: val})
            if key == "parent_pid":
                controller.rm_parent_pid(parent_pid=val)
