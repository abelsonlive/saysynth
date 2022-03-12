from .constants import NOTE_TO_MIDI, MIDI_TO_NOTE, MIDI_TO_FREQ, NOTE_TO_FREQ


def midi_to_note(m: int) -> str:
    try:
        return MIDI_TO_NOTE[m]
    except KeyError:
        raise ValueError(f"Invalid midi note: {m}")


def note_to_midi(n: str) -> int:
    try:
        return NOTE_TO_MIDI[n]
    except KeyError:
        raise ValueError(f"Invalid note name: {n}")


def midi_to_freq(m: str) -> float:
    try:
        return MIDI_TO_FREQ[m]
    except KeyError:
        raise ValueError(f"Invalid note name: {n}")


def note_to_midi(n: str) -> int:
    try:
        return NOTE_TO_MIDI[n]
    except KeyError:
        raise ValueError(f"Invalid note name: {n}")
