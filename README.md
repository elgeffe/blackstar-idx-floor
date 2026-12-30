# Blackstar ID:X Floor control for AI agents

Lets an AI agent read and change the sound on a USB-connected Blackstar ID:X Floor, instead of clicking around in Architect. It works with Claude, Codex, Gemini CLI and other tools that support MCP servers, or from a plain terminal with no AI at all. It also includes a reference guide for the ID:X Floor One and Artist FR Special.

Ask for things like "make this patch tighter for metal", "what's in slot 4?" or "back up my patches".

## Install

You need Python 3.9 or newer (no extra packages) and an ID:X Floor connected by USB. No account is needed for the tool itself.

**Claude Code** (plugin, includes the guide)

```
/plugin marketplace add elgeffe/blackstar-idx-floor
/plugin install blackstar-idx-floor-setup@blackstar-idx-floor
```

**Everything else:** download the repo first.

```
git clone https://github.com/elgeffe/blackstar-idx-floor
```

Then register the MCP server, using the full path to `skills/blackstar-idx-floor-setup/scripts/mcp_server.py`. On macOS and Linux write `python3` instead of `python`.

Codex:

```
codex mcp add idx-floor -- python /full/path/to/mcp_server.py
```

Gemini CLI:

```
gemini mcp add idx-floor python /full/path/to/mcp_server.py
```

Other MCP clients usually take this in their settings file:

```json
{
  "mcpServers": {
    "idx-floor": {
      "command": "python",
      "args": ["/full/path/to/mcp_server.py"]
    }
  }
}
```

Agents without MCP can run the terminal commands below. Point them at [AGENTS.md](AGENTS.md), which leads to the guide.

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
- Switches, renames, copies, saves and restores patches, and backs them all up to a file
- Changes voice, EQ, gate, effects, delay time and CabRig live, then reads back to confirm
- Refuses invalid values, and gain or volume rises over 20 unless forced
- Never overwrites a patch unless you name the one being replaced, and backs it up first
- Listens to the amp over USB while you play, and measures loudness, tone balance, dynamics and clipping
- Guides you through [tuning a sound by ear](skills/blackstar-idx-floor-setup/references/tuning-by-ear.md), one knob at a time, with a test line made for your instrument and sound
- Keeps an [instrument library](skills/blackstar-idx-floor-setup/instruments/README.md): tuned sounds for specific instruments, one file each
- Shows which patches use a TONE3000/NAM capture, and changes their tone live

**Capture limits.** Architect is still needed to pick a capture and send it to the unit. The unit only attaches a capture to a patch if it was the last one sent since power-on, so capture patches cannot be freely copied or restored from a backup. The tool checks this and puts the old patch back if the wrong capture lands.

**Listening.** `python idx.py listen` records only the amp's own USB input, never a microphone. AI agents are told to start it only when you ask, once per request. It keeps no audio unless you add `--save FILE.wav`. Recording works on Windows with Blackstar's audio driver. On macOS and Linux, record the amp's four USB inputs to a 48 kHz WAV and run `python idx.py analyze FILE.wav`.

It does not touch Master or firmware.

## Use from a terminal

```
cd skills/blackstar-idx-floor-setup/scripts
python idx.py info
```

Run `python idx.py` alone to see every command.

## Default patches

[default-fw1.2.2.json](skills/blackstar-idx-floor-setup/patches/default-fw1.2.2.json) holds all 99 patches read from an ID:X Floor One on firmware 1.2.2 before this tool saved anything to it. They appear to be the factory patches, but were not compared with a factory-reset unit. Global settings are not included.

To put one back, for example slot 84, run this from the `scripts` folder:

```
python idx.py restore ../patches/default-fw1.2.2.json 84 --replacing "NAME THERE NOW"
```

This overwrites one slot at a time and backs up what was there first.

## Tests

`python -m unittest discover tests` (no amp needed). The USB protocol is described in [usb-protocol.md](skills/blackstar-idx-floor-setup/references/usb-protocol.md).

## Disclaimer

Unofficial, and not affiliated with or endorsed by Blackstar Amplification. The USB protocol was worked out by observation; use at your own risk and take a backup first. Product names belong to their owners.
