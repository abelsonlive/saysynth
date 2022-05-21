import click
import os

COMMAND_METHOD = 'exec'
COMMANDS_FOLDER = os.path.join(os.path.dirname(__file__), 'commands')

class MyCLI(click.MultiCommand):

    def list_commands(self, ctx):
        rv = []
        for filename in os.listdir(COMMANDS_FOLDER):
            if filename.endswith('.py') and not filename.startswith('__'):
                rv.append(filename[:-3])
        rv.sort()
        print(rv)
        return rv

    def get_command(self, ctx, name):
        print(name)
        ns = {}
        fn = os.path.join(COMMANDS_FOLDER, name + '.py')
        with open(fn) as f:
            code = compile(f.read(), fn, COMMAND_METHOD)
            eval(code, ns, ns)
        return ns[COMMAND_METHOD]

cli = MyCLI(help='Make the `say` command a synthesizer')

if __name__ == '__main__':
    cli()
