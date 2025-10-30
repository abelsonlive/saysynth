"""
Play a built-in demo.
"""

import os
from importlib import resources

import click

from saysynth.cli.commands.seq import run as run_sequence
from saysynth.cli.options import (seq_command_arg, seq_opts,
                                  set_config_overrides_opt)

# Use importlib.resources instead of pkg_resources
try:
    demo_files = resources.files("saysynth") / "cli" / "commands" / "demos"
    DEMO_DIR = str(demo_files)
except AttributeError:
    # Fallback for older Python versions
    import pkg_resources
    DEMO_DIR = pkg_resources.resource_filename("saysynth", "cli/commands/demos/")
DEMO_NAMES = {
    f.split("/")[-1]
    .split(".yml")[0][2:]
    .strip(): f.split("/")[-1]
    .split(".yml")[0]
    .split("-")[0]
    .strip()
    for f in os.listdir(DEMO_DIR)
}


def run(**kwargs):
    name = kwargs.pop("name")
    num = DEMO_NAMES.get(name)
    kwargs["base_config"] = open(
        os.path.join(DEMO_DIR, f"{num}-{name}.yml"), "r"
    )
    run_sequence(**kwargs)


@click.command(
    context_settings=dict(
        ignore_unknown_options=True,
        allow_extra_args=True,
    )
)
@seq_command_arg
@click.argument(
    "name", type=click.Choice(list(DEMO_NAMES.keys())), default=None
)
@seq_opts
@click.pass_context
def cli(context, **kwargs):
    """
    Play a built-in demo.
    """
    return run(**set_config_overrides_opt(context, **kwargs))
