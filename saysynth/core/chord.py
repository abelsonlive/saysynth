"""
The Chord class creates a list of `Note` which can
be played in parallel, producing polyphonic sounds.
"""
from functools import cached_property
from typing import Any, Dict, List

from midi_utils import midi_chord, note_to_midi

from ..cli.options import prepare_options_for_say
from ..lib import say
from .note import Note


class Chord(object):
    """
    The Chord class creates a list of `Note` which can
    be played in parallel, producing polyphonic sounds.
    """

    def __init__(self, **kwargs):
        og_note = kwargs.pop("note", "A1")
        self.root = kwargs.pop("root", og_note)  # root == note
        self.root_midi = note_to_midi(self.root)
        self.chord_notes = kwargs.pop("chord_notes", [])

        # all other kwargs are note-specific options
        self._note_options = kwargs

    def _get_kwargs(self, **kwargs) -> Dict[str, Any]:
        """
        get kwargs + update with new ones
        used for mapping similar kwards over different notes
        """
        d = dict(self._note_options.items())
        d.update(kwargs)
        return d

    @cached_property
    def midi_notes(self) -> List[int]:
        # check for arbitrary notes
        if len(self.chord_notes):
            return [self.root_midi + n for n in self.chord_notes]
        return midi_chord(root=self.root, **self._note_options)

    @cached_property
    def notes(self) -> List[Note]:
        """
        The generated list of `Note` in the Chord.
        """
        _notes = []
        for n in self.midi_notes:
            _notes.append(Note(**self._get_kwargs(note=n)))
        return _notes

    def write(self, output_file: str) -> None:
        """
        Write each Note in the Chord to an output file,
        adding the note name to the provided filepath.
        """
        for note in self.notes:
            fn = ".".join(output_file.split(".")[:-1])
            ext = "txt" if "." not in output_file else output_file.split(".")[-1]
            note_output_file = f"{fn}-{note.note}.{ext}"
            with open(note_output_file, "w") as f:
                f.write(note.to_say_text())

    def play(self) -> None:
        """
        Play each Note in the Chord in parallel.
        """
        # generate a command for each note in the chord
        commands = []
        for note in self.notes:
            cmd_kwargs = prepare_options_for_say(
                input_text=note.to_say_text(),
                **self._get_kwargs(note=note.note, type="note"),
            )
            audio_output_file = cmd_kwargs.get("audio_output_file", None)
            if audio_output_file:
                fn = ".".join(audio_output_file.split(".")[:-1])
                ext = (
                    "aiff"
                    if "." not in audio_output_file
                    else audio_output_file.split(".")[-1]
                )
                cmd_kwargs["audio_output_file"] = f"{fn}-{note.name}.{ext}"
            commands.append(cmd_kwargs)
        say.spawn(commands)

    def cli(self, **kwargs) -> None:
        """
        Handle the execution of this Chord
        within the context of the CLI.
        """
        this = self.__init__(**kwargs)
        output_file = kwargs.get("output_file")
        if output_file:
            this.write(output_file)
        else:
            this.play(**kwargs)
