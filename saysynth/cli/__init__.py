"""
The `saysynth.cli` module contains submodules for all `saysynth` subcommands, including any shared `options`.

<center><img src="/assets/img/sun-wavy.png"></img></center>
"""

import os
import click

COMMAND_METHOD = "cli"


class SaySynthCLI(click.Group):
    """
    The SaySynthCLI dynamically loads functions from the
    `saysynth.cli.commands` module.
    """

    def list_commands(self, ctx):
        commands_folder = os.path.join(os.path.dirname(__file__), "commands")
        try:
            command_names = [
                filename[:-3]
                for filename in os.listdir(commands_folder)
                if filename.endswith(".py") and not filename.startswith("__")
            ]
            return sorted(command_names)
        except OSError:
            return []

    def get_command(self, ctx, name):
        commands_folder = os.path.join(os.path.dirname(__file__), "commands")
        command_file = os.path.join(commands_folder, name + ".py")
        
        if not os.path.exists(command_file):
            return None
            
        try:
            ns = {}
            with open(command_file) as f:
                code = compile(f.read(), command_file, "exec")
                eval(code, ns, ns)
            return ns.get(COMMAND_METHOD)
        except Exception as e:
            click.echo(f"Error loading command '{name}': {e}", err=True)
            return None


main = SaySynthCLI(help="Make music with Mac's say command.")

if __name__ == "__main__":
    main()
