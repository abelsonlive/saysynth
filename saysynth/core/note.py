"""
The Note class creates a list of `Segment` with configurable
duration, pitch, phonemes, and volume envelope.
"""
import copy
import random
from functools import cached_property
from typing import Any, Dict, List, Optional, Tuple, Union

from midi_utils import ADSR, midi_to_note, note_to_midi

from ..constants import (SAY_ALL_PHONEMES, SAY_PHONEME_CLASSES,
                         SAY_PHONEME_VOICE_CLASSES, SAY_SEGMENT_MAX_DURATION,
                         SAY_SEGMENT_SILENCE_DURATION, SAY_TUNED_VOICES)
from ..utils import bpm_to_time, frange
from .base import SayObject
from .lyrics import Lyrics
from .segment import Segment


class Note(SayObject):
    def __init__(
        self,
        note: Union[int, str] = "A3",
        phoneme: List[str] = ["m"],
        text: Optional[str] = None,
        # start position
        start: Optional[int] = 0,
        start_bpm: Optional[Union[float, int]] = 120,
        start_count: Union[str, float, int] = 0,
        start_time_sig: str = "4/4",
        # envelope
        velocity: int = 127,
        show_volume_per_segment: int = 3,
        show_volume: bool = True,
        attack: Union[float, int] = 0,
        decay: Union[float, int] = 0,
        sustain: Union[float, int] = 1,
        release: Union[float, int] = 0,
        # length
        duration: Optional[Union[float, int]] = None,
        duration_bpm: Optional[Union[float, int]] = 120,
        duration_count: Union[str, float, int] = 1,
        duration_time_sig: str = "4/4",
        # segmentation
        segment_duration: Optional[int] = None,
        segment_bpm: Optional[float] = 120,
        segment_count: Optional[Union[str, float, int]] = 1.0 / 8.0,
        segment_time_sig: Optional[str] = "4/4",
        # randomization
        randomize_phoneme: Optional[str] = None,
        randomize_velocity: Optional[Tuple[int, int]] = None,
        randomize_octave: Optional[List[int]] = [],
        randomize_segments: Optional[List[str]] = [],
        randomize_start: Optional[Tuple[int, int]] = None,
        **segment_options,
    ):
        """
        Generate say text for a collection of phonemes with adsr, pitch modulation, and more.
        Args:
            note: TODO: see CLI docs via sy note --help
            phoneme: TODO: see CLI docs via sy note --help
            text: TODO: see CLI docs via sy note --help
            # start position
            start: TODO: see CLI docs via sy note --help
            start_bpm: TODO: see CLI docs via sy note --help
            start_count: TODO: see CLI docs via sy note --help
            start_time_sig: TODO: see CLI docs via sy note --help
            # envelope
            velocity: TODO: see CLI docs via sy note --help
            show_volume_per_segment: TODO: see CLI docs via sy note --help
            show_volume: TODO: see CLI docs via sy note --help
            attack: TODO: see CLI docs via sy note --help
            decay: TODO: see CLI docs via sy note --help
            sustain: TODO: see CLI docs via sy note --help
            release: TODO: see CLI docs via sy note --help
            # length
            duration: TODO: see CLI docs via sy note --help
            duration_bpm: TODO: see CLI docs via sy note --help
            duration_count: TODO: see CLI docs via sy note --help
            duration_time_sig: TODO: see CLI docs via sy note --help
            # segmentation
            segment_duration: TODO: see CLI docs via sy note --help
            segment_bpm: TODO: see CLI docs via sy note --help
            segment_count: TODO: see CLI docs via sy note --help
            segment_time_sig: TODO: see CLI docs via sy note --help
            # randomization
            randomize_phoneme: TODO: see CLI docs via sy note --help
            randomize_velocity: TODO: see CLI docs via sy note --help
            randomize_octave: TODO: see CLI docs via sy note --help
            randomize_segments: TODO: see CLI docs via sy note --help
            randomize_start: TODO: see CLI docs via sy note --help
        """

        self.segment_options = segment_options
        root = segment_options.pop("root", None)

        if root or note:
            self.note = note_to_midi(root or note)  # root == note
            self.name = midi_to_note(self.note)
        else:
            self.note = 0
            self.name = "silence"

        # phoneme
        self.phoneme = phoneme
        if isinstance(self.phoneme, str):
            self.phoneme = [phoneme]

        # text / lyrics
        self.lyrics = None
        if text:
            self.lyrics = Lyrics(text)

        # start position
        self.start = start
        if not self.start:
            self.start = bpm_to_time(start_bpm, start_count, start_time_sig)
        if randomize_start:
            self.start = random.choice(
                range(self.randomize_start[0], self.randomize_start[1] + 1)
            )

        # duration
        self.duration = duration
        if not self.duration:
            self.duration = bpm_to_time(duration_bpm, duration_count, duration_time_sig)

        # velocity
        self.velocity = velocity
        self.show_volume_per_segment = show_volume_per_segment
        self.show_volume = show_volume

        # segmentation
        self.segment_duration = segment_duration
        if not self.segment_duration:
            self.segment_duration = bpm_to_time(
                segment_bpm, segment_count, segment_time_sig
            )
        self.segment_duration = min(SAY_SEGMENT_MAX_DURATION, self.segment_duration)
        self.segment_count = int(self.duration / self.segment_duration) + 1

        # adsr
        self.adsr = ADSR(attack, decay, sustain, release, samples=self.segment_count)

        # randomization
        self.randomize_phoneme = randomize_phoneme
        self.randomize_velocity = randomize_velocity
        self.randomize_octave = randomize_octave
        self.randomize_segments = randomize_segments
        self.randomize_start = randomize_start

    def _get_random_phoneme(self, index: int) -> str:
        if self.randomize_phoneme == "all":
            return random.choice(SAY_ALL_PHONEMES)
        elif ":" in self.randomize_phoneme:
            voice, style = self.randomize_phoneme.split(":")
            voice = voice.title()  # allow for lowercase
            try:
                return random.choice(SAY_PHONEME_VOICE_CLASSES[voice][style])
            except KeyError:
                raise ValueError(
                    f"Invalid `voice` '{voice}' or `style` '{style}'. "
                    f"`voice` must be one of: {', '.join(SAY_TUNED_VOICES)}. "
                    f"`style` must be one of: {', '.join(SAY_PHONEME_CLASSES)}"
                )
        else:
            return random.choice([c.strip() for c in self.randomize_phoneme.split(",")])

    def _get_phoneme(self, index: int) -> str:
        # handle phoneme randomization
        if self.randomize_phoneme:
            return self._get_random_phoneme(index)

        if self.lyrics:
            return self.lyrics.get_phoneme_for_index(index)

        return self.phoneme[index % len(self.phoneme)]

    def _get_note(self) -> int:
        if self.randomize_octave:
            return (random.choice(self.randomize_octave) * 12) + note_to_midi(self.note)
        return self.note

    def _get_velocity(self) -> int:
        if self.randomize_velocity:
            return random.choice(
                range(self.randomize_velocity[0], self.randomize_velocity[1] + 1)
            )
        return self.velocity

    def _get_segment_kwargs(self, **kwargs) -> Dict[str, Any]:
        opts = copy.copy(self.segment_options)
        opts.update(kwargs)
        return opts

    def _get_segment(
        self,
        index=0,
        note=None,
        velocity=0,
        duration=None,
        **kwargs,
    ) -> Segment:
        # optionally randomize every segment.
        if "note" in self.randomize_segments and self.randomize_velocity:
            note = self._get_note()
        if "velocity" in self.randomize_segments and self.randomize_velocity:
            velocity = self._get_velocity()

        return Segment(
            note=note,
            velocity=velocity * self.adsr.get_value(index),
            phoneme=self._get_phoneme(index),
            duration=duration or self.segment_duration,
            show_volume=self.show_volume and index % self.show_volume_per_segment == 0,
            **self._get_segment_kwargs(**kwargs),
        )

    @cached_property
    def segments(self) -> List[Segment]:
        """
        The generated list of `Segment` within the Note.
        """
        _segments = []
        # get initial value of note + velocity + phoneme
        note = self._get_note()
        velocity = self._get_velocity()

        if self.start and self.start > 0:
            # create multiple silent phonemes which add up to the desired start position
            start_breaks = list(
                frange(0.0, self.start, SAY_SEGMENT_SILENCE_DURATION, 10)
            )
            for index, total_start_time in enumerate(start_breaks[1:]):
                segment = self._get_segment(index, type="silence", velocity=0)
                _segments.append(segment)

            if total_start_time < self.start:
                # add final step of silence
                _segments.append(
                    self._get_segment(index + 1, type="silence", velocity=0)
                )

        # create multiple phonemes which add up to the phoneme_duration
        segment_breaks = list(frange(0.0, self.duration, self.segment_duration, 10))
        total_time = 0
        index = 0
        for index, total_time in enumerate(segment_breaks[1:]):
            segment = self._get_segment(
                index,
                note,
                velocity,
                type=self.segment_options.get("type", "note"),
            )
            _segments.append(segment)

        if total_time < self.duration and len(_segments) < self.segment_count:

            # add final step
            _segments.append(
                self._get_segment(
                    index + 1,
                    note,
                    velocity,
                    duration=self.duration - total_time,
                    type=self.segment_options.get("type", "note"),
                )
            )
        return _segments

    @property
    def n_segments(self):
        """
        The number of Segments in the Note.
        """
        return len(self.segments)

    def to_text(self) -> str:
        """
        Render this Note as Apple SpeechSynthesis DSL text.
        """
        return "\n".join([s.to_text() for s in self.segments])
