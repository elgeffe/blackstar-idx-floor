"""MCP server (stdio, standard library only) for the ID:X Floor. Works with any MCP client."""
import json
import sys

import amp
import audio
import idx
import library

OBJ = {"type": "object", "properties": {}}
SLOT = {"type": "object", "properties": {"slot": {"type": "integer", "minimum": 1, "maximum": 99}}, "required": ["slot"]}
LEVEL, SWITCH, TEXT = {"type": "integer", "minimum": 0, "maximum": 100}, {"type": "boolean"}, {"type": "string"}


def _settings_schema():
    """Spell everything out: some clients reject objects without listed properties."""
    props = {"voice": TEXT, "response": TEXT, "gate": SWITCH, **{k: LEVEL for k in amp.AMP}}
    for b, (_, types) in amp.BLOCKS.items():
        names = sorted({p for ps in types.values() for p in ps.split()} - {"-"})
        props[b] = {"type": "object", "properties": {"on": SWITCH, "type": {"type": "string", "enum": list(types)},
                                                      **{n: SWITCH if (b, n) in amp.SWITCH else LEVEL for n in names}}}
    props["delay"]["properties"]["ms"] = {"type": "integer", "minimum": 50, "maximum": 2000}
    props["cabrig"] = {"type": "object", "properties": {"cab": TEXT, "mic": TEXT, "room_level": LEVEL, "room_size": TEXT,
                                                         "room_width": TEXT}}
    return {"type": "object", "properties": props}


RULES = ("Only when the user asked to write to that slot. 'replacing' must be the name of the patch there now (read_patch). The old "
         "patch is backed up first. A NAM capture is only attached if Architect sent it since power-on; otherwise this undoes itself.")


def _write_schema(names, can_discard=True):
    slot, text = SLOT["properties"]["slot"], {"type": "string"}
    kinds = {"slot": slot, "source": slot, "name": {"type": "string", "maxLength": 21}, "replacing": text, "path": text}
    props = {n: kinds[n] for n in names}
    if can_discard:
        if "source" not in names and "path" not in names:
            props["capture"] = {"type": "integer", "description": "TONE3000 model ID that must end up in the patch. Use it when a new "
                                                                  "capture was loaded in Architect while a capture patch was selected."}
        props["discard_capture"] = {"type": "boolean", "description": "Allow overwriting a patch that uses a NAM capture. Cannot be "
                                                                      "undone: ask the user first."}
    return {"type": "object", "properties": props, "required": names}


TOOLS = {
    "get_state": ("Read firmware version and the live sound.", OBJ, lambda x, a: x.info()),
    "list_patches": ("List the names of all 99 stored patches.", OBJ, lambda x, a: x.patches()),
    "read_patch": ("Read a stored patch without switching to it.", SLOT,
                   lambda x, a: (lambda r: {"name": r[0], **amp.decode(r[1])})(x.patch(a["slot"]))),
    "load_patch": ("Switch the amp to a stored patch. Unsaved live edits are lost.", SLOT, lambda x, a: x.load(a["slot"])),
    "set_sound": ("Change the live sound; stored patches are not touched. Use the same shape get_state returns, with only "
                  "the settings to change. Call list_options for valid names. Gain/volume rises over 20 need force.",
                  {"type": "object", "properties": {"settings": _settings_schema(), "force": {"type": "boolean"}}, "required": ["settings"]},
                  lambda x, a: x.set(a["settings"], a.get("force", False))),
    "save_patch": ("Store the live sound in a slot, overwriting it. " + RULES, _write_schema(["slot", "name", "replacing"]),
                   lambda x, a: x.save(a["slot"], a["name"], a["replacing"], a.get("discard_capture", False),
                                       capture=a.get("capture"))),
    "copy_patch": ("Copy a stored patch over another slot. " + RULES, _write_schema(["source", "slot", "name", "replacing"]),
                   lambda x, a: x.copy(a["source"], a["slot"], a["name"], a["replacing"], a.get("discard_capture", False))),
    "restore_patch": ("Overwrite a slot with its copy from a backup file. " + RULES, _write_schema(["path", "slot", "replacing"]),
                      lambda x, a: x.restore(a["path"], a["slot"], a["replacing"], a.get("discard_capture", False))),
    "rename_patch": ("Change only a patch's name. Works for NAM capture patches too.", _write_schema(["slot", "name", "replacing"], False),
                     lambda x, a: x.rename(a["slot"], a["name"], a["replacing"])),
    "list_captures": ("List TONE3000/NAM capture IDs used by stored patches, and which slots use them.", OBJ, lambda x, a: x.captures()),
    "backup_patches": ("Save all 99 patches to a JSON file on this computer.", OBJ, lambda x, a: x.backup()),
    "listen": ("ONLY call when the user has just asked to start recording; one request covers one recording. Record the amp's own USB audio while the user plays, and measure loudness, tone balance, dynamics and noise. Tell the "
               "user to play BEFORE calling: it waits up to 30 seconds for sound. Nothing is kept. Windows only.",
               {"type": "object", "properties": {"seconds": {"type": "integer", "minimum": 3, "maximum": 20}}},
               lambda x, a: audio.listen(x, min(a.get("seconds", 12), 20))),
    "list_options": ("List valid voices, effects, parameters, cabs and mics.", OBJ, lambda x, a: idx.options()),
    "list_sounds": ("List the instrument library: tuned sounds for specific instruments. Give 'sound' to read one in full, with its "
                    "capture, settings and test line.", {"type": "object", "properties": {"sound": TEXT}},
                    lambda x, a: library.sound(a["sound"]) if a.get("sound") else library.sounds()),
    "apply_sound": ("Put a library sound's settings on the live sound; stored patches are not touched. If it uses a capture, the user "
                    "must load that capture in Architect first. Gain/volume rises over 20 need force.",
                    {"type": "object", "properties": {"sound": TEXT, "force": SWITCH}, "required": ["sound"]},
                    lambda x, a: library.apply(x, a["sound"], a.get("force", False))),
}
NO_AMP = {"list_options", "list_sounds"}


VERSIONS = ("2024-11-05", "2025-03-26", "2025-06-18")


def handle(m):
    if m["method"] == "initialize":
        asked = m["params"].get("protocolVersion")
        return {"protocolVersion": asked if asked in VERSIONS else VERSIONS[-1], "capabilities": {"tools": {}},
                "serverInfo": {"name": "idx-floor", "version": "0.6.0"}}
    if m["method"] == "tools/list":
        return {"tools": [{"name": n, "description": d, "inputSchema": s} for n, (d, s, _) in TOOLS.items()]}
    if m["method"] == "tools/call":
        try:
            name, args = m["params"]["name"], m["params"].get("arguments") or {}
            fn = TOOLS[name][2]
            if name in NO_AMP:
                res = fn(None, args)
            else:
                with amp.Amp() as x:
                    res = fn(x, args)
            return {"content": [{"type": "text", "text": json.dumps(res)}]}
        except Exception as e:
            return {"content": [{"type": "text", "text": f"{type(e).__name__}: {e}"}], "isError": True}
    if m["method"] == "ping":
        return {}
    return None


for line in sys.stdin:
    if not line.strip():
        continue
    msg = json.loads(line)
    if "id" not in msg:
        continue
    r = handle(msg)
    body = {"result": r} if r is not None else {"error": {"code": -32601, "message": "method not found"}}
    print(json.dumps({"jsonrpc": "2.0", "id": msg["id"], **body}), flush=True)
