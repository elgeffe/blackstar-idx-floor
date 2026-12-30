# Instructions for AI agents

**Helping someone use their ID:X Floor:** read [SKILL.md](skills/blackstar-idx-floor-setup/SKILL.md) first, especially "Live Control Over USB". Use the `idx-floor` MCP tools if you have them. Otherwise run `python idx.py` in `skills/blackstar-idx-floor-setup/scripts` (`python3` on macOS and Linux).

**Recording:** never start `listen` unless the user asks you to start. One request covers one recording.

**Changing this code**
- Standard library only, Python 3.9 or newer, on Windows, macOS and Linux.
- Run `python -m unittest discover tests`. It never writes to a unit or records.
- Only send USB commands listed in [usb-protocol.md](skills/blackstar-idx-floor-setup/references/usb-protocol.md). Test stores on a slot the user agrees to, after a full backup.
