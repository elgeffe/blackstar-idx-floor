"""MCP server (stdio, standard library only) exposing the ID:X Floor to Claude."""
import json
import sys

import amp
import idx

OBJ = {"type": "object"}
SLOT = {"type": "object", "properties": {"slot": {"type": "integer", "minimum": 1, "maximum": 99}}, "required": ["slot"]}
TOOLS = {
    "get_state": ("Read firmware version and the live sound.", OBJ, lambda x, a: x.info()),
    "list_patches": ("List the names of all 99 stored patches.", OBJ, lambda x, a: x.patches()),
    "read_patch": ("Read a stored patch without switching to it.", SLOT,
                   lambda x, a: (lambda r: {"name": r[0], **amp.decode(r[1])})(x.patch(a["slot"]))),
    "load_patch": ("Switch the amp to a stored patch. Unsaved live edits are lost.", SLOT, lambda x, a: x.load(a["slot"])),
    "set_sound": ("Change the live sound; stored patches are not touched. Use the same shape get_state returns, with only "
                  "the settings to change. Call list_options for valid names. Gain/volume rises over 20 need force.",
                  {"type": "object", "properties": {"settings": OBJ, "force": {"type": "boolean"}}, "required": ["settings"]},
                  lambda x, a: x.set(a["settings"], a.get("force", False))),
    "save_patch": ("Store the live sound in a slot, overwriting it. Only when the user asked to save to that slot. 'replacing' must be "
                   "the name of the patch there now (read_patch). The old patch is backed up first.",
                   {"type": "object", "properties": {"slot": SLOT["properties"]["slot"], "name": {"type": "string", "maxLength": 20},
                                                     "replacing": {"type": "string"}}, "required": ["slot", "name", "replacing"]},
                   lambda x, a: x.save(a["slot"], a["name"], a["replacing"])),
    "restore_patch": ("Overwrite a slot with its copy from a backup file. Same rules as save_patch.",
                      {"type": "object", "properties": {"path": {"type": "string"}, "slot": SLOT["properties"]["slot"],
                                                        "replacing": {"type": "string"}}, "required": ["path", "slot", "replacing"]},
                      lambda x, a: x.restore(a["path"], a["slot"], a["replacing"])),
    "backup_patches": ("Save all 99 patches to a JSON file on this computer.", OBJ, lambda x, a: x.backup()),
    "list_options": ("List valid voices, effects, parameters, cabs and mics.", OBJ, None),
}


def handle(m):
    if m["method"] == "initialize":
        return {"protocolVersion": m["params"]["protocolVersion"], "capabilities": {"tools": {}},
                "serverInfo": {"name": "idx-floor", "version": "0.3.0"}}
    if m["method"] == "tools/list":
        return {"tools": [{"name": n, "description": d, "inputSchema": s} for n, (d, s, _) in TOOLS.items()]}
    if m["method"] == "tools/call":
        try:
            fn, args = TOOLS[m["params"]["name"]][2], m["params"].get("arguments") or {}
            if fn is None:
                res = idx.options()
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
