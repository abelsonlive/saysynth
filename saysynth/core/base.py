
"""
The `SayObject` class provides standard runtime
functionality to monotonic features like `arp`,
`note`, and `midi_track`.
"""
import sys

from ..cli.options import prepare_options_for_say
from ..constants import SAY_TUNE_TAG
from ..lib import say


class SayObject(object):

    def klass_name(self):
        return self.__class__.__name__.title()

    def to_text(self):
        raise NotImplementedError

    def to_say_text(self):
        f"""
        Render this {self.klass_name} as Apple SpeechSynthesis DSL text,
        including the initial tag: {SAY_TUNE_TAG}
        """
        return SAY_TUNE_TAG + "\n" + self.to_text()

    def write(self, output_file) -> None:
        """
        Render this Arp as Apple SpeechSynthesis DSL text,
        and write it to an output file
        """
        with open(output_file, "w") as f:
            f.write(self.to_say_text())

    def play(self, **say_options) -> None:
        f"""
        Play this {self.klass_name} and pass in additional options to `say.run`
        """
        text = self.to_say_text()
        options = prepare_options_for_say(text, **say_options)
        say.run(**options)

    @classmethod
    def new(cls, **kwargs):
        return cls(**kwargs)

    def cli(self, **kwargs) -> None:
        f"""
        Handle the execution of this {self.klass_name}
        within the context of the CLI.
        """
        klass = self.new(**kwargs)
        output_file = kwargs.get("output_file")
        if output_file:
            klass.write(output_file)
        elif not kwargs.get("exec", False):
            sys.stdout.write(klass.to_say_text())
        else:
            klass.play(**kwargs)
