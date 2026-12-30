---
name: blackstar-idx-floor-setup
description: "Blackstar ID:X Floor One amp modeller paired with Artist FR Special (100W) FRFR active cabinet — covers setup, tone-dialling, effects, CabRig configuration, TONE3000 / NAM A2 captures, MIDI control, USB recording, patch management, and Architect software. Trigger whenever the user mentions Blackstar, ID:X Floor, Artist FR, CabRig, ISF, Ampton voices, TONE3000 or NAM captures on their modeller, FRFR cabinet, Architect software, saving/recalling patches, factory reset, noise gate, connecting a modeller to an FRFR cab, XLR routing, USB audio recording, MIDI program/control change, or firmware updates, or asks to read, change, dial in, save or back up sounds on the connected unit. Also trigger on casual references like \"my Blackstar floor unit\", \"my FRFR cab\", or \"how do I connect my modeller to my cab\"."
---

# Blackstar ID:X Floor One & Artist FR Special — Complete Reference Skill

This skill contains condensed, accurate reference knowledge for the **Blackstar ID:X Floor One** digital amp modeller and the **Blackstar Artist FR Special** (100W) FRFR active cabinet, plus the **Blackstar Architect** desktop software. Core information is sourced from the official owner's manuals. The USB control section and items marked *firmware 1.2.2* come from testing a real unit. The TONE3000 / NAM section covers the November 2026 firmware update, which the manuals predate; it is sourced from TONE3000's announcement and Sweetwater's ID:X Floor guide (checked December 2026).

> **Scope note:** This skill covers the ID:X Floor **One** only (no expression pedal, no FX loop, no MIDI Thru — those are Floor Two/Three features). The FRFR cabinet covered is the Artist FR **Special** (100W) only, not the 50W Standard.

---

## Live Control Over USB (use this before Architect)

You (any AI agent with these tools or a shell) can read and change a connected ID:X Floor directly. Do not drive Architect's window by clicking. Architect can stay open.
Needs Python 3 (use `python3` on macOS and Linux). Tested on an ID:X Floor with firmware 1.2.2 on Windows; see the README for macOS and Linux status.
If Linux reports no permission, the user needs the udev rule from the README.

Use the `idx-floor` MCP tools if present (`get_state`, `list_patches`, `read_patch`, `load_patch`, `set_sound`, `save_patch`, `copy_patch`, `rename_patch`, `restore_patch`, `list_captures`, `backup_patches`, `list_options`, `list_sounds`, `apply_sound`, `listen`). Otherwise run the same thing from this skill's `scripts/` folder:

```
python idx.py info                 # live sound
python idx.py patches              # all 99 names
python idx.py show 4               # read a stored patch without switching
python idx.py load 4               # switch patch (slot = (bank-1)*3 + channel)
python idx.py options              # valid voices, effects, parameters, cabs
python idx.py backup               # save all 99 patches to a file
python idx.py listen 12            # measure the amp while the user plays (Windows)
python idx.py set '{"voice":"Plexi","gain":60,"reverb":{"on":true,"type":"Plate","mix":20}}'
```

**Working method for tone requests**
1. Read the live state first, and tell the user if loading a patch would discard unsaved edits.
2. Change a few things at a time. Send only the settings that change. Values are 0-100.
3. Check `verified` is true in the reply, then ask how it sounds. You can measure the amp with `listen` when the user asks you to start, but the user judges the tone.
4. Gain or volume rises over 20 are refused. Only use force after the user confirms their speaker or headphone level is safe.
5. `set` changes are live only until saved. Save only when the user asks, and only to a slot they agreed to: tell them the name of the patch it will replace first.
   `python idx.py save 84 "NEW NAME" --replacing "AC SIM STUDIO"` stores the live sound. The old patch is backed up to `idx-floor-backups` in the user's home folder.
   `python idx.py restore FILE 84 --replacing "NEW NAME"` puts it back.
6. Take a full `backup` before the first save of a session.
7. Writing to the slot that is currently loaded makes the amp reload it. The tool puts unsaved live changes back and says so in `live_sound`. If it returns a `warning` instead (NAM captures), tell the user what was lost.
8. To put a default patch back, use `restore` with `patches/default-fw1.2.2.json` (all 99 patches from a Floor One on firmware 1.2.2, apparently factory). It does not include global settings.

**Preload effects in every new sound:** set a modulation, a delay and a reverb that suit the sound, not whatever the last patch left behind. Leave modulation and delay off, and reverb off too unless it is part of the sound, so the player can switch each one on from the amp and try it. Do this before saving, and tell the player what is loaded.

**Tuning together:** when the player wants to adjust the knobs themselves, is unsure what they hear, or is building a sound from scratch, follow `references/tuning-by-ear.md` one step at a time. It also covers making a repeatable test line for each instrument and sound.

**Instrument library:** `instruments/` holds tuned sounds per instrument, one file each. Check it (`list_sounds`, or `python idx.py sounds`) before building a sound from scratch. To use one:
1. If it has a capture, the user loads that exact version in Architect.
2. Run `apply_sound` (`python idx.py apply ibanez-artcore-expressionist-af95/warm-jazz`). A refused volume rise needs the user's go-ahead, as above.
3. Have the user play its test line with its `instrument_settings`, then save as usual, passing the capture's `model_id`.

After saving or retuning a sound, offer to update its file. `instruments/README.md` describes the format.

**Listening** (`listen`, or `analyze FILE.wav` for a recording made elsewhere)
- **Never start a recording unless the user asks you to start it.** One request covers one recording, not later takes. After changing a setting, say what to play and ask them to tell you when to start. Never leave a recording waiting in the background.
- It records only the amp's USB input and keeps nothing unless given `--save`. It does not switch patches.
- `loudness_over_dry_db` is how loud the patch is compared with the guitar signal. Use it to compare patches, but only when `dry_guitar_lufs` is within a few dB: distortion makes quiet playing look louder.
- `dynamics_kept`: near 1 means picking strength comes through, near 0 means heavily compressed or distorted. It is missing if the playing did not vary enough.
- `tone_db` is the balance of the finished sound, `tone_change_db` what the patch did to the guitar. Both depend on what was played, so use the same riff to compare.
- `quietest_dbfs` is noise only if the user stopped playing for a moment.
- If there is a `note` or `warning`, ask for another take instead of drawing conclusions.
- To even out two patches, change `volume` in small steps and measure again. How many dB one step gives is not known.

If CabRig is in Global mode, the live cab settings differ from the ones stored in the patch, and changing the cab changes it for every patch. `set` warns when that happens and returns the previous values: tell the user, and offer to set them back.

**TONE3000 / NAM captures** (tested on *firmware 1.2.2*)
- `python idx.py captures` lists the capture IDs in use and their slots. Names are only visible in Architect.
- Patches with a capture can be loaded, renamed, and changed live (tone, EQ, effects). CabRig does not apply.
- New captures come from Architect: the user signs in, picks one and loads it.
- The amp only attaches a capture to a patch if Architect sent it since power-on, and always the last one sent. `save` is meant for right after loading a capture in Architect. If the wrong capture or none is attached, it puts the old patch back and reports an error.
- The live `capture_id` belongs to the last capture patch loaded, not to a capture Architect sent afterwards. If a save stops because of that, find the model ID it names in the TONE3000 page source, next to the version's name. If it is the version the user loaded, save again with `--capture ID`. Never pass an ID you have not confirmed.
- So a stored capture patch cannot be copied, or restored from a backup, unless its capture was the last one sent. Overwriting one is refused without `--discard-capture`: ask first, it cannot be undone.
- To change a stored capture patch for good: load it, `set` the changes, then ask the user to save with Manual + Shift. Check the result, because this has not been tested.
- If the live capture is not saved in any patch, warn before loading another patch or changing voice.
Not controllable here: Master, firmware, CabRig Global/Patch mode, tuner, downloading or sending NAM captures. Protocol details: `references/usb-protocol.md`.

---

## Quick-Reference: Hardware Covered

| Product | Key Specs |
|---|---|
| **ID:X Floor One** | Digital amp modeller, 12 guitar + 3 bass + 3 acoustic voices, up to 24 stored NAM A2-Lite captures via TONE3000 (firmware 1.2.1+), 4 effect blocks, 99 patches (33 banks × 3 channels), OLED display, USB-C audio, XLR stereo out, MIDI In, CabRig IR-based cab sim, 9V DC 500mA, 1.33 kg, 215×68×155 mm |
| **Artist FR Special** | 100W FRFR active cabinet, custom guitar-voiced speaker, active 3-band EQ + Presence, XLR DI output (buffered, pre-EQ), Combi-jack input (¼″ or XLR), kickstand, 13.50 kg, 525×447×245 mm |

---

## ID:X Floor One — Controls & Signal Flow

### Front Panel

1. **Voice Selector** — rotary knob selecting one of 6 voices within the active Voice Mode group
2. **Gain** — preamp overdrive (Amps 1/2/Bass); clean level (Acoustic, no saturation)
3. **Volume** — preamp output level; high settings introduce power-amp-style compression depending on Response setting. Acoustic voices: clean level, no saturation
4. **Bass** — low-frequency EQ, tailored per voice
5. **Middle** — midrange EQ; controls body/scoop
6. **Treble** — high-frequency EQ
7. **ISF** — (Amps 1 only) Blackstar's patented tonal signature control. Fully CCW = American (tight low-end, aggressive mids); fully CW = British (woody, less aggressive). For Bass/Acoustic voices this becomes a Frequency selector for the Middle control
8. **Master** — global output level for ¼″ and XLR outputs. **Not saved in patches**
9. **Gate** (Shift function) — noise gate threshold. Access: press Shift, then turn Gain knob. Saved in patch
10. **Resonance** (Shift function, Amps 1 & 2 only) — low-end character of Response. Access: Shift + Bass knob. Saved in patch
11. **Presence** (Shift function, Amps 1 & 2 only) — high-frequency character of Response. Access: Shift + Treble knob. Saved in patch
12. **Response** (Amps 1, 2, Bass only) — 3-way valve emulation switch:
    - Amps 1 & 2: EL84 (bright, vintage) · EL34 (rich mids, warm) · 6L6 (bold, deep, more headroom)
    - Bass: LINEAR (transparent) · 6550 (punchy, tight) · 6L6 (warm, classic growl)
13. **Voice Mode** — cycles between Amps 1 / Amps 2 / Acoustic-Bass groups
14. **Manual** — enters "what you see is what you get" mode; physical knob positions = sound
15. **Shift** — hold while turning a shift-function knob to access Gate, Resonance, or Presence
16. **CabRig** — press to focus CabRig on screen for editing; press-and-hold to toggle Patch vs Global CabRig mode

**Effects switches (17–20):** PRE FX · MOD · DLY · REV — press to toggle on/off and focus for editing

**Encoders:** Type (21) — press to browse types, turn to scroll/audition; Page (22) — press for more parameters

**Footswitches:** Patch Up/Down (25) — navigate patches 01-1 through 33-3; hold to scroll fast

**TAP (28):** tap rhythm to set delay time or mod speed (applies to whichever block is focused); hold to enter Tuner (press any switch to exit)

### Rear Panel (Floor One)

| # | Connection | Notes |
|---|---|---|
| 1 | ¼″ Input | Guitar/bass/acoustic in |
| 3 | To Amp output | CabRig-bypassed signal for external power amp + real cab. **No built-in power amp** — will produce no sound into a cab alone. Do NOT connect to FRFR/PA (wrong sound without CabRig) |
| 4 | USB-C | Digital audio (4 out / 2 in) + Architect software connection. Windows needs driver from blackstaramps.com |
| 5 | ¼″ Headphone/Line Out | Stereo, for headphones or FRFR/mixer |
| 6 | XLR L/Mono + R | Stereo balanced outputs for PA/mixer/recording |
| 7 | Line In / Streaming (3.5mm) | Aux input for backing tracks; TRRS cable records to phone |
| 8 | MIDI In | 5-pin DIN, receives PC and CC messages |
| 11 | Power | 9V DC 500mA centre-negative |

**Note:** The Floor One does NOT have: expression pedal, FX loop, or MIDI Thru (those are Floor Two/Three features).

### USB Audio Channels

**Device → Computer (4 channels):**
- Input 1: CabRig L (full processed + cab sim, left)
- Input 2: CabRig R (full processed + cab sim, right)
- Input 3: Dry Guitar (unprocessed, for re-amping)
- Input 4: Preamp Out (voice + EQ only, no power amp/effects/CabRig — for external plugins)

**Computer → Device (2 channels):** Left + Right playback/monitoring through the unit.

**Tip:** Pan Input 1 hard left and Input 2 hard right in your DAW for true stereo.

---

## Voice Selection Table

### Amps 1 (Blackstar Originals)
| Position | Voice | Character |
|---|---|---|
| Clean Warm | St. James 6L6 | Smooth, open clean with full lows |
| Clean Bright | Artisan 30 | Chimey, clear, natural breakup |
| Crunch | St. James EL34 | Edgy vintage drive, punchy mids |
| Super Crunch | HT Club 50 | Thick powerful overdrive, tight attack |
| OD1 | Series One 100 | Saturated high-gain, warm mids, singing sustain |
| OD2 | St. James 100 | Crushing distortion, aggressive low-end |

### Amps 2 (Ampton Series — Classic Amp Recreations)
| Position | Voice | Based On |
|---|---|---|
| Clean Warm | Ampton Twin | 1969 Twin Reverb AB763 circuit |
| Clean Bright | Ampton ACE30 | Rare pre-production Vox AC30 handwired |
| Crunch | Ampton Plexi | Late-1960s Marshall Super Lead 1959 |
| Super Crunch | Ampton 800 | Vintage Marshall JCM800 2203 |
| OD1 | Ampton Rec | Mesa Boogie Dual Rectifier "Red Channel" |
| OD2 | Ampton 6L6 | 1992 Peavey 5150 "block letter" |

### Acoustic / Bass
| Position | Voice | Character |
|---|---|---|
| Clean Warm | Acoustic 1 | Natural, balanced acoustic tone |
| Clean Bright | Acoustic 2 | Bright and detailed acoustic |
| Crunch | Acoustic Sim | Electric → acoustic conversion |
| Super Crunch | Bass Classic | Warm vintage bass with grit |
| OD1 | Bass Modern | Punchy, clear, precise modern bass |
| OD2 | Bass Flat | Clean, neutral, transparent bass |

---

## Quick Start: Dial In Your First Great Tone

New to the ID:X Floor One? Follow this recipe to get a great sound in minutes:

1. **Start in Manual Mode** — press Manual (14). This gives you WYSIWYG: knob positions = your sound
2. **Pick a Voice Mode** — press Voice Mode (13) to choose Amps 1 (Blackstar originals), Amps 2 (classic amp recreations), or Acoustic/Bass
3. **Select a voice** — turn the Voice Selector (1). For a versatile starting point, try Amps 1 → Clean Bright (Artisan 30) or Crunch (St. James EL34)
4. **Set your EQ flat** — Bass, Middle, Treble all at 12 o'clock. ISF at 12 o'clock
5. **Set Gain and Volume** — Gain around 10–11 o'clock for clean, 1–2 o'clock for crunch. Volume around 12 o'clock
6. **Choose a Response** — try EL34 for a warm, mid-rich feel; EL84 for brighter vintage character; 6L6 for more headroom and clarity
7. **Adjust ISF** — slowly sweep CCW (American, tighter) to CW (British, woodier) until it sits right
8. **Add effects** — press PRE FX, MOD, DLY, or REV to engage. Use Type encoder to browse, Page encoder for parameters
9. **Set the Gate** — if you're on a high-gain voice, press Shift + turn Gain to set a noise gate threshold. Start low and raise until hiss disappears between notes
10. **Save it** — press Manual + Shift together, navigate to a slot, press Manual + Shift again to confirm

**Tip:** The factory presets are well-crafted starting points — reviewers note they're good enough to encourage playing over tweaking. Browse them first before building from scratch.

---

## CabRig (IR-Based Speaker Simulation)

CabRig includes Blackstar's **ITR™ (In The Room)** algorithm for a natural amp-in-the-room feel.

### Parameters by Voice Group

**Amps 1 & 2:** Cab Type (DI, HT 40 1x12, St. James 1x12, Artisan 30 2x12, St. James 2x12, Artisan 4x12A, Series One Pro 4x12 — names and order per *firmware 1.2.2*) · Microphone (ITR™, Dynamic 57, Condenser 67, Ribbon 121) · Room Level (0–10) · Room Size (Small/Medium/Large) · Room Width (Close/Spaced/Wide)

**Acoustic:** Cab Type (DI, DI + Room) · Room Level (0–10) · Room Size · Room Width

**Bass:** Cab Type (Unity Elite 210C, Unity Elite 410C) · Room Level (0–10) · Room Size · Room Width

### CabRig Modes
- **Patch mode** — CabRig settings load from each patch
- **Global mode** — one CabRig setting stays constant across all patches (great when you've found your perfect cab). Toggle by press-and-holding the CabRig switch
- In Manual Mode, CabRig is always Global

### Editing CabRig
Press CabRig switch to focus it. Use Type encoder to browse cab types, Page encoder for additional parameters.

### CabRig Best Practices with the Artist FR Special

Since the Artist FR Special is an FRFR cabinet, it reproduces whatever signal you send it faithfully. This means CabRig configuration matters a lot:

- **Exception: NAM captures.** A TONE3000 Amp + Cab capture already contains the cab and mic, and the patch's CabRig selection is bypassed automatically. The CabRig advice below applies to the built-in voices only. See "TONE3000 & NAM Captures".
- **Always keep CabRig ON** when sending to the Artist FR. The FRFR needs the cab sim to sound like a guitar amp. Without it, you'll get a harsh, raw preamp tone.
- **ITR™ (In The Room)** is designed specifically for the "amp in the room" feel through FRFR cabs and headphones. It's a great default microphone choice for stage use — it feels more natural and immersive than traditional mic sims.
- **Dynamic 57 / Condenser 67 / Ribbon 121** mic sims sound more like a "mic'd cab in a studio". These are better for recording via USB or sending to FOH where you want a more produced, mix-ready tone.
- **DI mode** bypasses the cab/mic simulation entirely — useful if you plan to use third-party IRs in your DAW via USB Input 4 (Preamp Out).
- **Global CabRig mode** is your friend if you've found a cab/mic combo you love. It stays consistent across all patches, so you only dial it once. Toggle by holding the CabRig switch.
- **Room Level** adds ambience. Keep it low (1–3) for tight, focused tones; raise it (5–8) for more spacious, live-room character. At gig volume through the Artist FR, lower Room Level often works better to maintain clarity.

---

## TONE3000 & NAM Captures (firmware update, November 2026)

A free update adds native Neural Amp Modeler (NAM) playback to the ID:X Floor One, with the TONE3000 library built into Architect. Captures sit alongside the built-in Blackstar and Ampton voices; they do not replace them.

### Requirements
- **Architect 2.2.0 or higher** and **ID:X Floor firmware 1.2.1 or higher**
- USB-C connection to a Mac or PC for browsing and loading. No computer is needed to play a capture once it is saved in a patch
- A free TONE3000 account

### Key Facts and Limits

| Item | Detail |
|---|---|
| Format | NAM **A2-Lite**, run natively with no conversion |
| Capture type | **Amp + Cab only** (amp, cabinet and mic in one file) |
| Storage | Up to **24 captures** on the unit |
| Patches | A stored capture can be used across user patches. Announcements say "up to 100"; the unit has 99 numbered patch slots |
| Pre FX | **Disabled** while a capture is active |
| CabRig | The patch's CabRig selection is **bypassed** when a capture is selected |

### Loading a Capture
1. Back up your patches in Architect. The update should not erase them, but a backup is sensible
2. Connect the ID:X Floor One via USB-C, power it on and open Architect
3. Update Architect, then accept the firmware prompt. Do not unplug or power off during the update
4. In Architect's amp selection menu, choose **TONE3000**
5. Sign in or create a free account
6. Browse the Amp + Cab captures and pick one; it loads onto the unit
7. **Save it to a patch before disconnecting**, otherwise it will not stay on the unit

**Good first stop:** the official Blackstar verified profile on TONE3000 has free Amp + Cab captures of Blackstar's own amps.

### Working Without Pre FX
Onboard boosts, drives, fuzzes, compressors, envelope filter and auto wah are unavailable with a capture. Options:
- Choose a capture made at the gain level you need, or one recorded with a boost pedal in front
- Put a real drive, compressor or wah pedal between the guitar and the ID:X Floor input
- Use a built-in voice for any patch that depends on Pre FX

Before converting a gigging patch, save the capture version to a **separate slot** and compare the two.

### Using Captures with the Artist FR Special
- Connect as usual: XLR L/Mono or Headphone/Line Out into the Artist FR Combi-Jack
- The cab and mic sound is baked into the capture. To change it, choose a different capture; changing the CabRig cab, mic (including ITR) or room settings will not help
- Expect a "mic'd cab in a studio" character rather than ITR's amp-in-the-room feel. Use the Artist FR EQ and Presence for stage correction
- Capture loudness can vary, so compare capture patches with built-in-voice patches at playing volume and watch the Clip LED
- **Likely, not confirmed by Blackstar:** "To Amp" into a real cab may sound boxy or muffled with a capture, because bypassing CabRig cannot remove a cab recorded inside the capture. Prefer built-in voices for that output

### Capture or Built-In Voice?
- **Capture:** a specific real amp, cab and mic sound, usually a snapshot at fixed settings
- **Built-in voice:** full amp-style control (ISF, Response, Resonance, Presence), Pre FX and CabRig/ITR

### Not Documented in the Sources Checked
Do not state these as fact. Check current Blackstar documentation or have the user test on the unit:
- Exactly how Gain, Volume, EQ, ISF, Response, Resonance, Presence and Gate behave with a capture
- What USB Input 4 (Preamp Out) carries with a capture active
- Any MIDI CC for selecting a capture directly. Saving captures in patches and recalling them by Program Change is the approach to try first
- Support for amp-only captures, user IRs, or loading local .nam files
- How to delete or replace stored captures once all 24 slots are used

---

## Effects Engine

Four independent blocks running simultaneously: **Pre FX → Modulation → Delay → Reverb**

### Effect LED Status
- **White** = on and focused for editing (parameters shown on screen)
- **Red** = on but not focused
- **Off** = bypassed

### Pre FX Effects
**Note:** the whole Pre FX block is disabled while a NAM capture is active.

Valve Boost · Red Drive · TS Drive · K Drive · Blue Drive · Yellow Drive · OG Dist · Rodent · Pie Fuzz · Smile Fuzz · Octave Fuzz (*firmware 1.2.2*) · Compressor · Red Squash · Envelope Filter · Auto Wah · OG Fuzz

### Modulation Effects
Chorus · Flanger · Eclipse Flanger · Phaser · Vintage Phase · Vibe · Bias Tremolo · Harmonic Tremolo · Opto Tremolo · Vibrato

### Delay Effects
Analog Delay · Digital Delay · Tape Echo · Multi-Tap Delay · Shimmer Delay

### Reverb Effects
Hall · Plate · Spring · Chamber · Cathedral

### Delay Trails & Reverb Tails
By default, trails/tails continue to decay naturally when bypassed. Can be changed to instant cut-off in Architect (REV Tails / DLY Trails settings).

### Known Quirks
- **Modulation volume jump:** Some modulation effects can produce a noticeable increase in volume compared to other effect types. If a patch sounds louder with MOD engaged, lower the effect's depth or level parameter, or adjust patch volume to compensate.
- **Small OLED screen:** The display packs a lot of information into a tiny space. For heavy patch editing, naming, reordering, and deep parameter tweaking, use Architect software via USB — it's a much better experience than squinting at the screen.

For full parameter details per effect, read: `references/effects-detail.md`

---

## Patches

- **99 total** patches: 33 banks × 3 channels
- A patch can also use a NAM capture loaded from TONE3000 in place of a built-in voice (firmware 1.2.1+)
- A patch stores: Voice, Gain, Volume, Bass, Middle, Treble, ISF, Gate, Resonance, Presence, Response, CabRig settings (in Patch mode), all 4 effect blocks + parameters, expression pedal mode
- **Master volume is NOT saved** in patches (prevents sudden volume jumps)

### Navigating (Floor One)
Use Patch Up/Down footswitches. Hold to scroll fast.

### Saving a Patch
1. Press **Manual + Shift** simultaneously
2. LEDs flash, screen prompts for save location
3. Navigate to desired slot if needed
4. Press **Manual + Shift** again to confirm

### Recall Distance Ring
When loading a patch, knob positions may not match saved values. The OLED shows a ring with a tick mark at the saved value. Turn the knob until it passes the tick — then the knob takes over live. This prevents sudden tone jumps.

### Manual Mode
Press Manual (14) for WYSIWYG mode. Effects reset when entering. Save from Manual Mode the same way (patches are named "MANUAL MODE" + number; rename in Architect).

---

## Connecting to the Artist FR Special

The Artist FR Special is an FRFR cabinet purpose-built for guitar modellers. Here's how to connect and optimize:

### Connection Options
1. **XLR (recommended for live):** ID:X Floor One XLR L/Mono → Artist FR Special rear Combi-Jack Input. Balanced, low-noise, long cable runs.
2. **¼″ cable:** ID:X Floor One Headphone/Line Out → Artist FR Special Combi-Jack Input.
3. **Do NOT use the "To Amp" output** into the Artist FR — that output bypasses CabRig, and the FR needs a full CabRig signal to sound correct.

### Artist FR Special Controls

**Front panel:**
- **Volume** (0–10, fully CCW = off)
- **Bass** (+/−6dB @ 80Hz, centre detent = neutral)
- **Middle** (+/−9dB @ 850Hz, centre detent = neutral)
- **Treble** (+/−11dB @ 12kHz, centre detent = neutral)
- **Presence** — passive low-pass filter; fully CW = fully open
- **Clip LED** — if it lights, reduce incoming level from modeller or lower Volume
- **Power** switch

**Rear panel:**
- Mains Input (IEC, universal 100–240V AC 50/60Hz)
- XLR Output — buffered DI, pre-EQ/Volume, for sending to PA/mixer
- XLR Ground Lift — engage if hum occurs
- Kensington Lock
- Combi-Jack Input (¼″ TS/TRS or XLR)
- Kickstand (press locking pin, swing out, tilt back for monitor angle)

### About the Artist FR Special's Speaker Design

The Artist FR Special uses a single custom-designed flat-response 12″ speaker with a **whizzer cone** — a small rigid cone attached to the centre of the main speaker that extends high-frequency response. This is different from PA-style FRFR speakers that use a separate tweeter. The result is a more guitar-amp-like dispersion pattern and feel, without the harshness that a dedicated tweeter can sometimes introduce. A rear bass port keeps the low end full and defined. Blackstar hasn't published official frequency response or SPL specifications, but the active EQ gives you enough control to shape the response for your needs.

### Tips for Best Tone with ID:X Floor One + Artist FR Special
- Start with all Artist FR EQ controls at centre detent (neutral) and Presence fully open
- Dial your tone on the ID:X Floor One first, then use the Artist FR's EQ as a final room-correction tool
- Use CabRig on the ID:X Floor — the Artist FR is flat-response and will reproduce whatever you send it
- For live use: send the XLR DI Output from the Artist FR's rear to FOH; this passes the signal pre-EQ so the sound engineer gets your modeller tone uncoloured by your stage adjustments
- If the Clip LED lights, turn down the ID:X Floor's Master or the Artist FR's Volume

### Gain Staging Between ID:X Floor One and Artist FR Special

Getting the volume balance right between modeller and cab prevents clipping and ensures clean headroom:

1. **Set the Artist FR Volume to about 12 o'clock** as a starting point
2. **Adjust the ID:X Floor's Master** to a comfortable playing level
3. **Watch the Clip LED** on the Artist FR — if it lights up, your signal is too hot. Reduce the ID:X Floor's Master first, then the Artist FR Volume if needed
4. **Don't max the Master on the ID:X Floor** and then turn down the Artist FR Volume to compensate — this sends a very hot signal that's more likely to clip the Artist FR's preamp
5. **Patch-to-patch consistency:** since Master is not saved in patches, your volume stays consistent. But if individual patches have very different Volume (preamp) levels, some may clip while others don't. Use Architect to balance Volume levels across patches

### Using the Kickstand and Positioning

The Artist FR Special has a built-in kickstand that tilts the cabinet back into a monitor position. This matters more than you might think:

- **Floor-level, flat:** the speaker fires at your ankles. Fine for quiet practice, but at gig volume you won't hear yourself clearly and may crank the volume too high
- **Kickstand tilted back:** angles the speaker toward your ears. Much better for stage monitoring, rehearsal, and any situation where you're standing
- **Elevated on a chair/stand:** another option for rehearsal rooms. Gets the speaker closer to ear level without tilting

### Live Rig Setup Workflow

For gigging with the ID:X Floor One + Artist FR Special:

1. **ID:X Floor One XLR L/Mono out → Artist FR Special Combi-Jack input** (your stage monitor)
2. **Artist FR Special rear XLR Output → FOH mixer/stage box** (your DI to the PA). This output is buffered and pre-EQ, so the sound engineer gets your raw modeller tone
3. **Use the Artist FR's EQ to adjust for the room** — the FOH signal won't be affected, so you can tweak your stage sound freely
4. **Keep CabRig in Patch mode** if your patches have different cab settings for different songs, or **Global mode** if you want one consistent cab sound all night
5. **Tuner:** hold TAP to tune silently between songs (tuner mutes audio by default)

### The Bedroom-to-Stage Volume Trap

A common issue with FRFR setups: tones that sound amazing at bedroom volume can fall apart at band volume. Here's why and how to deal with it:

- **Bass gets boomy at volume** — at bedroom levels the bass feels rich and full, but at stage volume it becomes muddy. Solution: cut some bass on the Artist FR's EQ at gig volume (that's exactly what it's for)
- **High-gain patches lose definition** — increase the Gate threshold slightly for tighter playing at volume. Also consider backing off the Gain slightly and compensating with Volume for more power-amp-style drive
- **Midrange cuts through the band mix** — this is where the ISF control shines. If you're getting lost in the mix, try nudging ISF more toward the American (CCW) side for tighter, more aggressive mids
- **Build your patches at performance volume when possible** — even if you can't always rehearse at full volume, occasionally check your patches at louder levels to catch problems early

---

## MIDI Control (Floor One)

Connect a MIDI controller to the rear MIDI In (5-pin DIN). The Floor One receives on all channels by default.

### Program Change (PC)
- PC 0 = Manual Mode
- PC 1 = Bank 01 Ch 1
- PC 2 = Bank 01 Ch 2
- PC 3 = Bank 01 Ch 3
- ...
- PC 99 = Bank 33 Ch 3
- PC 100–127 = ignored

### Key Control Change (CC) Numbers

**Voice selection:** CC 1–6 (Amps 1 voices), CC 8–13 (Amps 2 voices), CC 14–19 (Acoustic/Bass voices). Value ≥64 = select.

**Amp controls:** CC 21 Gain · CC 22 Volume · CC 23 Bass · CC 24 Middle · CC 25 Treble · CC 26 ISF · CC 7 Master

**Response:** CC 27 Resonance · CC 28 Presence · CC 29 EL84 · CC 30 EL34 · CC 31 6L6

**Effects on/off:** CC 40 Pre FX · CC 50 MOD · CC 70 DLY · CC 80 REV (0–63 = off, 64–127 = on)

**Effect types:** CC 49 Pre FX type · CC 59 MOD type · CC 79 DLY type · CC 89 REV type

**Effect params (1–4):** Pre FX CC 41–44 · MOD CC 51–54 · DLY CC 71–74 · REV CC 81–84

**Gate:** CC 90 on/off · CC 91 threshold

**Utilities:** CC 100 All FX on/off · CC 101 REV Tails · CC 102 DLY Trails · CC 103 Tap DLY · CC 104 Tap MOD · CC 105 Tuner · CC 32 Patch Change (0–99)

**CabRig:** CC 111 Global mode · CC 112 Patch mode

For the complete MIDI table, see `references/midi-table.md`

---

## Recording via USB

The ID:X Floor One doubles as a 4-in/2-out USB audio interface. Here's how to get the most out of it:

### Basic Recording Setup
1. Connect ID:X Floor One to your computer via USB-C
2. Windows: install the Blackstar audio driver from blackstaramps.com/warranty/ (Mac works natively)
3. In your DAW, select the Blackstar device as your audio interface
4. Create tracks and assign inputs as needed

### Which USB Input to Use

- **Inputs 1+2 (CabRig L/R)** — your "finished" tone with all effects and cab simulation. Record these for the final mix, or for demos where you want to capture exactly what you hear. Pan L hard left, R hard right for true stereo.
- **Input 3 (Dry Guitar)** — completely unprocessed signal, straight from your pickups. Record this alongside your CabRig tracks for **re-amping** later. If you decide you want a different amp voice or effect setup, you can play this dry track back through the ID:X Floor (or any amp sim plugin) without re-recording.
- **Input 4 (Preamp Out)** — the amp voice and EQ only, no power amp modelling, no effects, no CabRig. Useful if you want to use third-party cab sim plugins (like external IRs) or amp-sim plugins that only need a preamp signal.

### Re-Amping Workflow
1. Record Input 3 (Dry Guitar) alongside your main CabRig tracks
2. Later, route the dry track back to the ID:X Floor via USB playback channels
3. Dial in a new tone on the ID:X Floor
4. Re-record the processed output from Inputs 1+2

### Playing Along with Computer Audio
The ID:X Floor receives stereo audio from your computer via USB (channels 1+2). This means you can play along with backing tracks, YouTube, or your DAW playback directly through your headphones or Artist FR — no separate mixer needed.

---

## Blackstar Architect Software

Architect is Blackstar's free desktop editor for deep patch editing, firmware updates, and CabRig configuration.

### Installation
- Download from https://architect.blackstaramps.com
- **Windows:** self-executable, no install needed. Save to Desktop or Documents (NOT Program Files) for auto-update to work. If Blackstar Insider is installed, uninstall it first.
- **Mac:** open DMG, drag to Applications folder. Always run from Applications.
- Connect amp via USB-C; Architect auto-detects the device.

### Key Features
1. **Amplifier section** — mirrors and extends front panel controls. Changes sync bidirectionally in real time.
2. **Effects Chain** — visual pedal-board layout with expanded parameters not available on the hardware.
3. **CabRig** — full cab/mic/room editing (if supported by connected amp).
4. **Patches Panel** — view/rename/reorder/backup/restore patches. Double-click to audition. Right-click for options.
5. **Save options:** Save Patch to Amp · Save Local Patch (in Architect) · Save Manual Mode Settings
6. **Dice icon** — randomises all parameters for inspiration
7. **Tuner** — graphical chromatic tuner
8. **Online Community** — share and download patches from other users (Architect Community 2.0)
9. **TONE3000** — browse and load NAM A2-Lite Amp + Cab captures from the amp selection menu (Architect 2.2.0+)

### Firmware Updates
Architect checks firmware automatically on launch when the amp is connected and powered on. If outdated, it prompts to update. **Do not disconnect or power off during firmware update.**

Blackstar actively develops new features and improvements via firmware. The biggest update so far is the November 2026 release, which added NAM A2-Lite captures and TONE3000 access (firmware 1.2.1+ with Architect 2.2.0+). Exclusive firmware releases have also added new Speaker Voices and patches through retail partnerships. It's worth checking for updates regularly — connect your ID:X Floor One via USB, launch Architect, and it'll tell you if there's anything new.

**Important:** Firmware and driver downloads require product registration at blackstaramps.com/warranty/. Register your ID:X Floor One when you first get it to ensure you have access to everything.

### Settings Available in Architect (not on hardware)
- Display BPM vs MS for delay time
- REV Tails on/off
- DLY Trails on/off
- Tuner mute on/off
- Retain Patch On Bank Change (Floor Three relevant, but also available)
- Manual Mode defaults for Gate, Resonance, Presence, Response
- Expression pedal calibration (Floor Two/Three)

---

## Factory Reset

Two methods:
1. **Hardware:** hold MOD + DLY + REV switches simultaneously while powering on. A countdown appears. Release any switch before countdown ends to cancel.
2. **Architect:** Settings → General → "Restore Patches and Settings"

**Warning:** This overwrites all user patches and settings.

---

## Troubleshooting Quick Reference

| Issue | Solution |
|---|---|
| No sound from Artist FR | Check: power on, volume up, input cable seated, modeller outputting signal |
| No sound from "To Amp" output | This output needs an external power amp — it has no built-in power amp |
| Harsh/wrong sound into Artist FR | Make sure you're NOT using the "To Amp" output; use XLR or Headphone/Line Out (these include CabRig) |
| Clip LED on Artist FR | Reduce ID:X Floor Master level or Artist FR Volume |
| Hum through XLR from Artist FR | Engage Ground Lift switch on Artist FR rear panel |
| USB not recognized (Windows) | Install the Blackstar audio driver from blackstaramps.com/warranty/ |
| Knob doesn't seem to do anything | Check the Recall Distance Ring — you may need to turn past the saved patch value (tick mark) before the knob takes over |
| Want to restore factory patches | Factory reset: hold MOD+DLY+REV while powering on, or use Architect |
| Tuner won't exit | Press TAP or any other switch/control |
| Effects reset when entering Manual Mode | This is expected behaviour; Manual Mode starts clean |
| Modulation effect sounds louder than expected | Known quirk — some MOD effects boost volume. Lower the effect's Depth or Level parameter |
| Tone sounds great at home but bad at gig volume | The bedroom-to-stage trap: cut bass on Artist FR EQ at louder volumes, and check patches at performance levels when possible |
| TONE3000 option missing in Architect | Update Architect to 2.2.0+, then accept the prompt to update the unit to firmware 1.2.1+ |
| Pre FX won't work on a patch | Check whether the patch uses a NAM capture; Pre FX is disabled with captures. Use an external pedal or a built-in voice |
| CabRig changes do nothing on a patch | Expected with a NAM capture: CabRig is bypassed because the cab is in the capture. Try a different capture |
| Capture gone after unplugging USB | It was not saved to a patch. Reload it in Architect and save before disconnecting |
| FRFR cab sounds harsh or too bright | If the patch uses a NAM capture, try another capture or the Artist FR EQ. Otherwise check CabRig is ON. Try the ITR™ microphone setting. Lower Presence on the Artist FR. Reduce Treble on the ID:X Floor |
| Can't hear myself on stage | Use the Artist FR kickstand to tilt the cab back toward your ears, or elevate it. Don't just crank volume — positioning helps more |
| Patches have different volumes (captures can also differ in loudness) | Master is global and not the issue — check per-patch Volume (preamp) levels in Architect and balance them |

---

## Reference Files

For detailed information beyond this main skill file, read these references:

- `references/effects-detail.md` — Full parameter descriptions for every effect in all 4 blocks
- `references/midi-table.md` — Complete MIDI CC and PC mapping table
- `references/usb-protocol.md` — USB protocol used by the live control scripts
