# ID:X Floor One — Complete Effects Parameter Reference

## Pre FX Effects

| Effect | Description | Param 1 | Param 2 | Param 3 | Param 4 |
|---|---|---|---|---|---|
| **Valve Boost** | Based on Blackstar Dept. 10 Valve Boost; harmonically rich | BOOST (clean boost level) | TONE (brightness) | — | — |
| **Red Drive** | Based on Dept. 10 Dual Drive crunch channel | GAIN (overdrive) | LEVEL (output) | TONE (brightness) | — |
| **TS Drive** | Classic green box overdrive | DRIVE (overdrive) | LEVEL (output) | TONE (brightness) | — |
| **K Drive** | Most famous/sought-after drive pedal | GAIN (overdrive) | LEVEL (output) | TREBLE (brightness) | — |
| **Blue Drive** | Compact blues overdrive | GAIN (overdrive) | LEVEL (output) | TONE (brightness) | — |
| **Yellow Drive** | Classic yellow overdrive | DRIVE (overdrive) | LEVEL (output) | TONE (brightness) | — |
| **OG Dist** | Original orange distortion pedal (1970s) | DIST (distortion) | LEVEL (output) | TONE (brightness) | — |
| **Rodent** | Classic 90s grunge-era distortion | DIST (distortion) | LEVEL (output) | TONE (brightness) | — |
| **Pie Fuzz** | Classic 70s big box fuzz | FUZZ (saturation) | LEVEL (output) | TONE (brightness) | — |
| **Smile Fuzz** | Big round blue fuzz | FUZZ (saturation) | LEVEL (output) | — | — |
| **Octave Fuzz** | Octave-up fuzz (seen in firmware 1.2.2) | BOOST | LEVEL (output) | — | — |
| **OG Fuzz** | First-ever fuzz pedal ("Satisfaction") | FUZZ (saturation) | LEVEL (output) | — | — |
| **Compressor** | Based on Blackstar St. James Plugin Compressor | SUSTAIN (compression intensity) | — | — | — |
| **Red Squash** | Infamous two-knob red compressor; great for sustain and funk | AMT (compression) | LEVEL (output) | — | — |
| **Env Filter** | Adaptive envelope filter, reacts to playing | GAIN (input sensitivity) | PEAK (peak frequency) | TYPE (LP/BP/HP) | — |
| **Auto Wah** | Adaptive auto-wah, reacts to playing | RANGE (filter sweep width) | SENS (sensitivity) | Q (filter sharpness) | — |

---

## Modulation Effects

| Effect | Description | Param 1 | Param 2 | Param 3 | Param 4 |
|---|---|---|---|---|---|
| **Chorus** | Classic compact triangle-wave analogue chorus | RATE (speed) | DEPTH (intensity) | WIDE (stereo width) | — |
| **Flanger** | Based on St. James Plugin Flanger | SPEED | DEPTH | WIDTH (stereo spread) | RANGE (delay time mod range) |
| **Eclipse Flanger** | Legendary 70s flanger | RATE | RANGE | COLOR (intensity) | — |
| **Phaser** | Based on St. James Plugin Phaser | SPEED | DEPTH | PHASER (stereo spread) | RES (feedback/resonance) |
| **Vintage Phase** | Classic analogue phase shifter | SPEED | — | — | — |
| **Vibe** | 60s photocell phase/vibe circuit | SPEED | DEPTH | LEVEL (output) | TYPE (Chorus or Vibrato) |
| **Bias Tremolo** | Classic bias-shifting amp tremolo; sharp volume swells | SPEED | DEPTH | WIDTH (stereo spread) | — |
| **Harmonic Tremolo** | USA "brown" era amp phase-shifting tremolo | SPEED | DEPTH | XOVER (crossover frequency) | WIDE (stereo spread) |
| **Opto Tremolo** | Classic opto amp tremolo; smooth sinewave swells | SPEED | DEPTH | WIDTH (stereo spread) | — |
| **Vibrato** | Famous analogue Japanese vibrato pedal | SPEED | DEPTH | — | — |

---

## Delay Effects

| Effect | Description | Param 1 | Param 2 | Param 3 | Param 4 |
|---|---|---|---|---|---|
| **Analog Delay** | Japanese analogue delay with mod circuit | MIX (wet/dry) | FDBK (repeats) | TIME | TONE (brightness) |
| **Digital Delay** | Classic white digital delay pedal | MIX | FDBK | TIME | PONG (L/R panning) |
| **Tape Echo** | Vintage tape echo; characterful modulating repeats | MIX | FDBK | TIME | AGE (tape age: New ↔ Old) |
| **Multi-Tap Delay** | Otherworldly green echo delay | MIX | FDBK | TIME | PONG (L/R panning) |
| **Shimmer Delay** | Pitch-shifting delay with sparkling high octave | MIX | FDBK | TIME | SHIM (shimmer amount) |

---

## Reverb Effects

| Effect | Description | Param 1 | Param 2 | Param 3 | Param 4 |
|---|---|---|---|---|---|
| **Hall** | Classic concert hall | SIZE (space/decay) | MIX (wet/dry) | TONE (brightness) | WIDE (stereo width) |
| **Plate** | Vintage electromechanical plate reverb | SIZE | MIX | TONE | WIDE |
| **Spring** | Valve reverb tank from early 1960s | DECAY | MIX | TONE | DRIP (spring transients) |
| **Chamber** | Based on Capitol Studios LA chamber | SIZE | MIX | TONE | WIDE |
| **Cathedral** | Ambience of a historic cathedral | SIZE | MIX | TONE | WIDE |

---

## Notes

- All effect parameters are saved when storing a patch
- TAP button sets tempo for the currently focused time-based block (Delay or Modulation); each block stores its own tempo independently
- Delay time can be displayed in BPM or MS (changeable in Architect)
- Delay trails and reverb tails are ON by default (natural fade-out when bypassed); can be set to instant cut-off in Architect
- On the Floor Three, holding MOD/DLY/REV footswitches temporarily ramps up effect parameters — this feature is NOT available on the Floor One
