# Tuning by Ear, Step by Step

A method for a player and an agent to tune one sound together. The player turns the knobs and decides. The agent guides, reads the settings and keeps track. No experience needed.

## Rules for the agent

- One knob at a time. Give one step, then wait for the player to say they are done.
- After each step, read the live settings (`get_state` or `python idx.py info`). Tell the player where the knob was and where it is now.
- Note the settings at the start, so everything can be put back.
- Do not change a knob the player is working on, and do not correct their choice. If a number looks unusual, say what to listen for.
- "I can't tell" is a fine answer. Offer two extremes of the same knob, or keep the setting and move on.
- Never record unless the player asks to start.
- Save only when the player agrees, to a slot they agreed to.

## Before starting

1. Pick the guitar's pickup, volume and tone, and leave them alone until the end.
2. Set the speaker or headphones to a normal playing level.
3. Preload modulation, delay and reverb (see below), then switch them off while tuning.
4. Agree on a test line for this instrument and sound (see below), and use it for every step.

## Preload the effects

Give every new sound a modulation, a delay and a reverb that suit it, even if the player did not ask. The patch stores effects that are off, so the player can switch them on from the amp at any time.

1. Set the type and parameters of all three with `"on": false`. Keep the mix and depth modest. Reverb can stay on, low, when it is part of the sound, as with a spring reverb on a Fender amp.
2. Tell the player what each one is, its settings, and which to turn down if it is too much.
3. Let the player try them one at a time, and leave them on or off as they like.
4. Before saving, check which are on, because the patch stores that too.

Example for slap bass: `{"mod": {"on": false, "type": "Chorus", "rate": 8, "depth": 30}, "delay": {"on": false, "type": "Digital Delay", "mix": 12, "feedback": 15, "ms": 375}, "reverb": {"on": false, "type": "Plate", "size": 25, "mix": 12, "tone": 35}}`

## How to turn each knob

1. Play the part for that step over and over.
2. Turn the knob all the way down and notice what disappears.
3. Turn it up slowly until it is clearly too much.
4. Go back until it stops bothering you. Stop there.

The sound may not change until the knob passes the stored setting. Keep turning.

## The steps

Em, Gm7 and the low E below come from the example line. Use the matching part of the player's own line.

| # | Knob | Play | Too low | Too high | Stop when |
|---|---|---|---|---|---|
| 1 | Gain | Em, soft then hard | Weak, lifeless | Fuzzy, chords blur | Hard strums have the amount of dirt you want |
| 2 | Bass | Em, then the open low E | Thin, no weight | Boomy, low notes cover the rest | The low E is full but the chord stays clear |
| 3 | Middle | Em, then Gm7 | Hollow, far away | Nasal, honky | The chord sounds full and close |
| 4 | Treble | Single strings, low to high | Dull, muffled | Sharp, clicky | Every note is clear and none stings |
| 5 | Bass again | Low E, then the whole riff | | | It still sounds right after the other changes |
| 6 | Reverb mix (the agent can set it) | One Em, let it ring | Dry, stops dead | Washy, notes smear | You miss it when it is off, but do not notice it when it is on |
| 7 | Noise gate (Shift + Gain) | A soft chord, let it fade | Hiss between notes | The fade is cut off | Notes die away naturally |
| 8 | Volume | The riff, then another patch | Drops out | Jumps out | Both patches feel equally loud |

Volume comes last because louder nearly always sounds better, which hides what the other knobs do.

Hollow-body guitars: expect lower bass settings, and check for howling at playing volume. If a note howls, mute the strings and turn Bass down.

## Make a test line together

Each instrument and sound gets its own line, because a jazz box, a metal guitar and a bass show different problems. The agent drafts it and the player changes it until it is comfortable.

1. Ask what instrument it is, what the sound is for, and which chords or riffs the player already knows.
2. Draft about 15 seconds: 4 bars at 64 BPM, or 5 bars at 80 BPM.
3. Include these four parts, in the style of the sound:
   - **Soft:** a chord or phrase played gently
   - **Medium:** a different chord, or higher up the neck
   - **Single notes:** low to high, across the strings
   - **Hard, then ring out:** one strong hit, left alone until the end
4. Show it as a tab with bar labels and fingerings. Check that the frets match the chord names.
5. Let the player change anything. If they stumble, make it easier: a line they can repeat beats a clever one.
6. Once agreed, stop changing it. Takes with different lines cannot be compared.

| Sound | Good things to include |
|---|---|
| Jazz or clean, hollow body | Chords left to ring, open low strings (boom, feedback) |
| Funk or bright clean | Short muted strums, high chord stabs |
| Blues or edge of breakup | The same phrase soft then hard, one held bend |
| Metal or high gain | Palm-muted low string, fast stops (noise, tightness), a power chord |
| Lead | A long held note high up, then a run down |
| Bass | Lowest open string, an octave, one hard pluck or slap |
| Acoustic | Fingerpicked pattern, then full strums |

To match loudness across a bank, also play one shared line on every sound, because different lines give different loudness.

Keep agreed lines in `idx-floor-backups/test-lines.md` in the player's home folder, with the instrument, pickup, guitar volume, tempo, tab and patch. Read that file at the start of a tuning session.

## Example line: hollow-body guitar, warm jazz, 64 BPM, 4 bars, 15 seconds

```
   1: SOFT strums       2: MEDIUM strums    3: one string at a time   4: HARD, let ring
   Em      Em           Gm7     Gm7         1 & 2 & 3 &               Em
e|--0-------0------|--3-------3------|-----------0-----|--0--------------|
B|--0-------0------|--3-------3------|---------0-------|--0--------------|
G|--0-------0------|--3-------3------|-------0---------|--0--------------|
D|--2-------2------|--3-------3------|-----0-----------|--2--------------|
A|--2-------2------|--5-------5------|---0-------------|--2--------------|
E|--0-------0------|--3-------3------|-0---------------|--0--------------|
```

## Finishing

1. Take a five minute break, then play the riff once. Change only what bothers you straight away.
2. If the player asks to start a recording, measure one take and compare it with an earlier take of the same riff.
3. Show the start and end settings side by side, then offer to save.
4. After saving, offer to add the sound to the [instrument library](../instruments/README.md).
