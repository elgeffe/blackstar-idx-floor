# Instrument library

One folder per instrument, one file per sound. Add, change or remove one without touching the others.

```
instruments/
  ibanez-artcore-expressionist-af95/
    metadata.json       what it is, and which sounds make up its bank, in channel order
    warm-jazz.json      one sound
    bright-clean.json
```

Use lowercase letters, numbers and hyphens for folder and file names. A sound is then called `ibanez-artcore-expressionist-af95/warm-jazz`.

## metadata.json

Use the instrument's full name for `name` and the folder. `name`, `make`, `model`, `kind` and `bank` are required. The rest helps choose captures and starting points: series, variant, year, country, body, neck, strings, tuning, scale, pickups, controls and tips. Use `null` for anything not confirmed on the actual instrument, rather than guessing. `source` links to where the specifications came from.

## A sound file

| Field | Meaning |
|---|---|
| `sound` | What it is for, in plain words |
| `patch_name` | Name to save it under on the amp, up to 21 characters |
| `capture` | TONE3000 capture: `title`, `creator`, `version`, `model_id`, `url`. Leave out for a built-in voice |
| `instrument_settings` | Pickup, volume and tone on the instrument itself |
| `settings` | Amp settings, in the shape `idx.py set` takes. With a built-in voice, include `voice` and `cabrig`. Effects with `"on": false` are preloaded: off, but ready to switch on from the amp |
| `test_line` | `bpm` and `tab`, played the same way every time the sound is tuned |
| `notes` | Anything else |

Slots are not stored here, because everyone's amp is laid out differently. The capture itself is not stored either: load it from TONE3000 in Architect.

## Adding one

1. Tune the sound and save it on the amp ([tuning by ear](../references/tuning-by-ear.md)).
2. Read it back with `python idx.py show SLOT` and copy the settings into a new file. Do not copy `name`, `capture_id`, or a `voice` or `cabrig` that belongs to a capture.
3. Add the file's name to `bank` in `metadata.json`.
4. Run `python -m unittest discover tests`, which checks every file here.

This repo is public. Use make and model for instruments, and keep serial numbers and personal notes out.
