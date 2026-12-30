# ID:X Floor USB protocol (unofficial)

Worked out on one ID:X Floor, firmware 1.2.2, December 2026. USB `27D4:00E2`, HID interface 3, 64-byte reports, report id 0.
Header is `<opcode> <id> <x> <count>`, then values. Bytes past the count are leftovers: ignore them.

## Requests (all tested)

| Purpose | Send | Reply |
|---|---|---|
| Read state | `81 00 00 04 03 06 02 7A` | `07 ..` firmware, `08 00 00 2A` globals, `03 00 00 3C` + 60 live values |
| Read patch name | `02 14 <slot> 00` | `02 14 <slot> 15 <name, NUL-terminated>` |
| Read patch settings | `02 15 <slot> 00` | `02 15 <slot> 3C` + 60 values |
| Load patch | `02 11 <slot> 00` | `02 16 <slot> 3C` + 60 values |
| Store patch name | `02 12 <slot> 15` + 21 bytes, NUL-padded | none; read back to confirm |
| Store patch settings | `02 13 <slot> 3C` + 60 values | none; read back to confirm |
| Set live value | `03 <id> 00 <n> <n values>` | read state again to confirm |

Slot is 1-99. The name in the state reply is whichever name was read last, not always the current patch.
The two store commands act at once and separately, and overwrite without asking. Writing the settings of the slot that is currently loaded makes the unit reload it, dropping unsaved live changes. Writing any other slot leaves the live sound alone.
In the live state, ids 50-54 follow the global CabRig when Global mode is on, and ids 55-59 read `0 0 0 100 100` where stored patches hold zeros. Meaning unknown.

## Value ids (same in live state and patches; 0-100 unless noted)

| id | Setting | id | Setting |
|---|---|---|---|
| 0 | Voice 0-17; 127 is a NAM capture | 12, 13 | Pre FX on, type |
| 1 | Gain | 14-19 | Pre FX params 1-6 |
| 2 | Volume | 20, 21 | Mod on, type |
| 3, 4, 5 | Bass, Middle, Treble | 22-27 | Mod params |
| 6 | ISF | 28, 29 | Delay on, type |
| 7, 8 | Gate on, level | 30-35 | Delay params |
| 9 | Response 0-2 | 36, 37 | Reverb on, type |
| 10, 11 | Resonance, Presence | 38-43 | Reverb params |
| 44, 45 | Delay time ms, low byte first | 46-49 | Unknown |
| 50, 51 | Cab, mic | 52, 53, 54 | Room level, size, width |

Type, voice and cab names are in `scripts/amp.py`, in firmware order.

**Confidence.** Reads, loading, and writes to a sample of settings in each block were confirmed by read-back on the unit.
The meaning of each id comes from comparing 99 patches with the name tables in Architect, not from checking every one on the amp's screen.
On/off knobs (Wide, Pong) sometimes hold leftover values above 1; these are shown as on, which is an assumption.

## NAM captures

With voice 127, stored ids 50-59 hold a capture reference instead of cab settings: `01 00`, then the TONE3000 model ID (32-bit, low byte first), then zeros.
After loading such a patch the live state shows the same bytes. Straight after Architect sends a capture, the live bytes do not change: they still hold old cab settings, or the ID of the last capture patch that was loaded.

When storing (`02 13`) with voice 127, the unit **ignores** ids 50-59. It writes the ID of the last model sent over USB since power-on, or all zeros if there was none. Loading a patch does not change that.

While Architect sends a model the unit answers `10 02` (start), `10 03` for each of about 125 packets, and `10 05` (end). The sending side has not been worked out.

## Global CabRig

Globals (`08`) ids 36-40 hold cab, mic, room level, size and width for the amp voices. Write with `08 <id> 00 01 <value>`. In Global mode, writing live ids 50-54 with an amp voice changes these too. Writing the old global value back does not change the live cab, so the two can differ. Changing voice can also change the live cab without changing the global one.

## Credit

The ID:Core V4 notes in aravindachar/Hendrifs, Smarsav/BlackstarIDCoreV4AmpController and degD/blackstarlinux gave the starting point.
