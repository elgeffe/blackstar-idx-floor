# Blackstar ID:X Floor for Claude

A Claude plugin that lets Claude read and change the sound on a USB-connected Blackstar ID:X Floor, instead of clicking around in Architect. It also includes a reference skill for the ID:X Floor One and Artist FR Special.

Ask for things like "make this patch tighter for metal", "what's in slot 4?" or "back up my patches".

## Install

In Claude Code:

```
/plugin marketplace add elgeffe/blackstar-idx-floor
/plugin install blackstar-idx-floor-setup@blackstar-idx-floor
```

You need Python 3.9 or newer (no extra packages) and an ID:X Floor connected by USB.

| System | Status |
|---|---|
| Windows | Tested with a real ID:X Floor, firmware 1.2.2 |
| Linux | Tested against a virtual unit through the kernel's HID driver. Not yet tried with a real unit |
| macOS | Code loads and searches for the unit on macOS. Talking to a real unit is **untested** |

If you try it on macOS or Linux, please open an issue saying how it went.

**Linux only:** allow access to the unit, then unplug and reconnect it:

```
sudo cp udev/70-blackstar-idx.rules /etc/udev/rules.d/
sudo udevadm control --reload
```

**macOS only:** if `python3` is missing, run `xcode-select --install`.

## What it does

- Reads the live sound and all 99 stored patches
- Switches patches and backs them all up to a file
- Changes voice, EQ, gate, effects, delay time and CabRig live, then reads back to confirm
- Refuses invalid values, and gain or volume rises over 20 unless forced
- Saves the live sound to a slot. You must name the patch being replaced, and it is backed up first
- Restores patches from a backup

It does not touch Master or firmware, and cannot choose or save TONE3000/NAM captures.

## Use without Claude

```
cd skills/blackstar-idx-floor-setup/scripts
python idx.py info
```

Use `python3` on macOS and Linux. Run `python idx.py` alone to see every command.

## Tests

`python -m unittest discover tests` (no amp needed). The USB protocol is described in [usb-protocol.md](skills/blackstar-idx-floor-setup/references/usb-protocol.md).

## Disclaimer

Unofficial, and not affiliated with or endorsed by Blackstar Amplification. The USB protocol was worked out by observation; use at your own risk and take a backup first. Product names belong to their owners.
