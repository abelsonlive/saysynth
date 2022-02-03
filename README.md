# say-gen

A small utility for generating pitched sound fonts with `say`

## installation

* clone this repo
* create a virtualenv: `python -m venv .venv`
* activate it `source .venv/bin/activate`
* install the lib `pip install -e . `

## usage 

running `say-gen` will dump a bunch of `.aiff` files generated from `say` into a configurable directory. each file will have a specific pitch. you can use these files to create a soundfont in ableton or another DAW

```
say-gen 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' --dir tmp/
```

You can also specify different voices and speech rates. NOTE: Only a few voices actually support pitch modulation.

```
Usage: say-gen [OPTIONS] TEXT

Options:
  -s, --start-at INTEGER  Note number to start at
  -e, --end-at INTEGER    Note number to end at
  -r, --rate INTEGER      Rate to speak at
  -v, --voice TEXT        Voice to use
  -d, --dir TEXT          Directory to write to  [required]
  --help                  Show this message and exit.
  ```

## references
docs on advanced say usage:
- https://developer.apple.com/library/archive/documentation/UserExperience/Conceptual/SpeechSynthesisProgrammingGuide/FineTuning/FineTuning.html#//apple_ref/doc/uid/TP40004365-CH5-SW3

