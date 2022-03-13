import os
import math

from .constants import NOTE_TO_MIDI, MIDI_TO_NOTE, MIDI_TO_FREQ, NOTE_TO_FREQ

# midi / note / freq lookup


def midi_to_note(midi_note_num: int) -> str:
    try:
        return MIDI_TO_NOTE[midi_note_num]
    except KeyError:
        raise ValueError(f"Invalid midi note num: {midi_note_num}")


def midi_to_freq(midi_note_num: int) -> float:
    try:
        return MIDI_TO_FREQ[midi_note_num]
    except KeyError:
        raise ValueError(f"Invalid midi note num: {midi_note_num}")


def note_to_midi(note_name: str) -> int:
    try:
        return NOTE_TO_MIDI[note_name]
    except KeyError:
        raise ValueError(f"Invalid note name: {note_name}")


def note_to_freq(note_name: str) -> int:
    try:
        return NOTE_TO_FREQ[note_name]
    except KeyError:
        raise ValueError(f"Invalid note name: {note_name}")

def freq_to_octave(freq: float, octave: int) -> float:
    """
    Adjust a frequency up or down by octaves
    """
    if octave < 0:
        return freq * (1.0 / (abs(octave)*2.0))
    return freq * (octave * 2.0)


def frange(start, stop, by, sig_digits = 5):
    """
    Generate a range of float values.
    """
    div = math.pow(10, sig_digits)
    for value in range(int(start * div), int(stop * div), int(by * div)):
        yield value / div

def here(f, *args):
    return os.path.join(os.path.dirname(os.path.abspath(f)), *args)

