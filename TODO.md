
## Todo
<hr/>

### v1
- [ ] (5) Write "How to make music with saysynth" blog post.
- [ ] (3) Render tracks to aiff
- [ ] (3) Load tracks into Ableton projects
- [ ] (6) Mix/sequence tracks
- [ ] (6) Make logo
- [ ] (5) Make record

### stretch
- [ ] (2) detect and enumerate multiple sequences of the same name in controller store

### out of scope
- [ ] (5) controls for intra-phoneme pitch modulation, eg: glide or portamento?
- [ ] (2) Refactor Sequence into a class.

### done
- [x] (3) Edit demos to have sane durations.
- [x] (4) Finish adding type hints throughout codebase
- [x] (4) Finish adding parameter documentation throughout codebase
- [x] (3) Calculate duration of each track and log it when starting the track.
- [x] (3) Figure out bug with duration of `sy arp` (it's probably in `midi-utils`)
- [x] (2) Add `wait` option.
- [x] (3) Fix off-by-one error in midi/arp (hack for now: add periods)
- [x] (2) colored logging
- [x] (2) what to log?
- [x] (2) sy list command
- [x] (5) Write New Readme
- [x] (4) Write Class and CLI Documentation
- [x] (3) Add stop functionality for all commands (namespace them under `arp` etc?)
- [x] (3) Documentation Site with CI
- [x] (4) Refactor core.py
- [x] (6) Add text-to-speech in arp and midi commands
- [x] (2) Add demo command with release.
- [x] (2) Improve soundfont to include all note params
- [x] (6) Shut down certain channels in sequences
- [x] (2) Add stop all command.
- [x] (3) Figure out tempfile weirdness with prepare_options_for_say
- [x] (3) Add `render` command to `seq` which writes all tracks (including chords) to files in a directory
- [x] (3) Figure out how to suppress this error: `ImportError: sys.meta_path is None, Python is likely shutting down`
- [x] (4) Figure out why notes drop out (it's because of too many `[[ volm ]]` tags; add an option which removes these )
- [x] (3) Basic text-to-speech via text_to_phonemes
- [x] (3) add individual track launching/config overrides in seq.yml
- [x] (2) add global configs to sequence file.
- [x] (1) add more pitches to midi utils
- [x] (6) word-to-phoneme conversion
- [x] (2) Add syllable counting.
- [x] (4) arpeggiation via `midi-utils` ?
- [x] (1) custom note list for a chord
