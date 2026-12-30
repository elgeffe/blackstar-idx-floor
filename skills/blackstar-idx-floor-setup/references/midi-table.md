# ID:X Floor One — Complete MIDI Reference

## Program Change (PC) Messages

| PC # | Function |
|---|---|
| 0 | Manual Mode |
| 1 | Bank 01 Channel 1 |
| 2 | Bank 01 Channel 2 |
| 3 | Bank 01 Channel 3 |
| 4 | Bank 02 Channel 1 |
| ... | ... |
| 99 | Bank 33 Channel 3 |
| 100–127 | Ignored |

**Formula:** PC = (Bank - 1) × 3 + Channel

---

## Control Change (CC) Messages — Complete Table

### Voice Selection (value ≥64 = select)

| CC# | Function |
|---|---|
| 1 | Clean Warm (Amps 1: St. James 6L6) |
| 2 | Clean Bright (Amps 1: Artisan 30) |
| 3 | Crunch (Amps 1: St. James EL34) |
| 4 | Super Crunch (Amps 1: HT Club 50) |
| 5 | OD1 (Amps 1: Series One 100) |
| 6 | OD2 (Amps 1: St. James 100) |
| 8 | Ampton Twin |
| 9 | Ampton ACE30 |
| 10 | Ampton Plexi |
| 11 | Ampton 800 |
| 12 | Ampton 6L6 |
| 13 | Ampton Rec |
| 14 | Acoustic 1 |
| 15 | Acoustic 2 |
| 16 | Acoustic Sim |
| 17 | Bass Classic |
| 18 | Bass Modern |
| 19 | Bass Flat |

### Amp Controls (value 0–127)

| CC# | Function |
|---|---|
| 21 | Gain |
| 22 | Volume |
| 23 | Bass |
| 24 | Middle |
| 25 | Treble |
| 26 | ISF |
| 7 | Master (output level) |

### Response Controls

| CC# | Function | Value |
|---|---|---|
| 27 | Resonance | 0–127 |
| 28 | Presence | 0–127 |
| 29 | EL84 | ≥64 = select |
| 30 | EL34 | ≥64 = select |
| 31 | 6L6 | ≥64 = select |

### Pre FX

| CC# | Function | Value |
|---|---|---|
| 40 | On / Off | 0–63 = Off, 64–127 = On |
| 49 | Type | 0–127 |
| 41 | Param 1 | 0–127 |
| 42 | Param 2 | 0–127 |
| 43 | Param 3 | 0–127 |
| 44 | Param 4 | 0–127 |

### Modulation

| CC# | Function | Value |
|---|---|---|
| 50 | On / Off | 0–63 = Off, 64–127 = On |
| 59 | Type | 0–127 |
| 51 | Param 1 | 0–127 |
| 52 | Param 2 | 0–127 |
| 53 | Param 3 | 0–127 |
| 54 | Param 4 | 0–127 |

### Delay

| CC# | Function | Value |
|---|---|---|
| 70 | On / Off | 0–63 = Off, 64–127 = On |
| 79 | Type | 0–127 |
| 71 | Param 1 | 0–127 |
| 72 | Param 2 | 0–127 |
| 73 | Param 3 | 0–127 |
| 74 | Param 4 | 0–127 |

### Reverb

| CC# | Function | Value |
|---|---|---|
| 80 | On / Off | 0–63 = Off, 64–127 = On |
| 89 | Type | 0–127 |
| 81 | Param 1 | 0–127 |
| 82 | Param 2 | 0–127 |
| 83 | Param 3 | 0–127 |
| 84 | Param 4 | 0–127 |

### Gate

| CC# | Function | Value |
|---|---|---|
| 90 | On / Off | 0–63 = Off, 64–127 = On |
| 91 | Gate threshold | 0–127 |

### Utilities

| CC# | Function | Value |
|---|---|---|
| 100 | All FX On/Off (currently enabled effects only) | 0–63 = Off, 64–127 = On |
| 101 | Reverb Tails On/Off | 0–63 = Off, 64–127 = On |
| 102 | Delay Trails On/Off | 0–63 = Off, 64–127 = On |
| 103 | Tap Delay | 127 = Trigger tap |
| 104 | Tap Modulation | 127 = Trigger tap |
| 105 | Tuner | 0–63 = Close, 64–127 = Open |
| 32 | Patch Change | 0–99 (0 = Manual Mode, 1 = Bank01Ch1 ... 99 = Bank33Ch3) |

### CabRig

| CC# | Function | Value |
|---|---|---|
| 111 | CabRig Global Mode | ≥64 = On |
| 112 | CabRig Patch Mode | ≥64 = On |

---

## Patch Naming Convention in MIDI Table

Bank/Channel references use this format:
- 01A = Bank 01 Channel 1
- 01B = Bank 01 Channel 2
- 01C = Bank 01 Channel 3
- 02A = Bank 02 Channel 1
- etc.

## Notes

- The Floor One receives MIDI on all channels by default
- The Floor One has MIDI In only (no MIDI Thru — that's Floor Three only)
- CC 7 (Note: this is a standard MIDI volume CC) is mapped to the Master control
- Voice selection CCs are non-standard — note the gap (CC 7 is Master, not a voice)
