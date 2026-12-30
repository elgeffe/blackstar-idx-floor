"""Command line for the ID:X Floor.
  python idx.py info | patches | captures | show SLOT | load SLOT | backup | options
  python idx.py set '{"gain": 40, "reverb": {"on": true, "type": "Plate", "mix": 20}}' [--force]
  python idx.py save SLOT "NEW NAME" --replacing "CURRENT NAME"
  python idx.py copy FROM_SLOT TO_SLOT "NEW NAME" --replacing "CURRENT NAME"
  python idx.py rename SLOT "NEW NAME" --replacing "CURRENT NAME"
  python idx.py restore BACKUP_FILE SLOT --replacing "CURRENT NAME"
Add --discard-capture to save, copy or restore over a patch that uses a NAM capture. That cannot be undone.
"""
import json
import sys

import amp


def options():
    return {"voice": amp.VOICES, "0-100": list(amp.AMP), "gate": "on/off", "response": "EL84/EL34/6L6 (bass: LINEAR/6550/6L6)",
            **{b: {t: [p for p in ps.split() if p != "-"] for t, ps in types.items()} for b, (_, types) in amp.BLOCKS.items()},
            "delay ms": "50-2000", "cab": amp.CABS_BY_FAMILY, "mic": amp.MICS, "cabrig": "cab mic room_level room_size room_width"}


def main(a):
    if not a:
        sys.exit(__doc__)
    if a[0] == "options":
        return options()
    with amp.Amp() as x:
        if a[0] == "info":
            return x.info()
        if a[0] == "patches":
            return x.patches()
        if a[0] == "captures":
            return x.captures()
        if a[0] == "show":
            n, v = x.patch(a[1])
            return {"name": n, **amp.decode(v)}
        if a[0] == "load":
            return x.load(a[1])
        if a[0] == "backup":
            return x.backup()
        lose = "--discard-capture" in a
        a = [v for v in a if v != "--discard-capture"]
        if len(a) > 3 and a[-2] == "--replacing":
            args = a[1:-2] + a[-1:]
            if a[0] in ("save", "copy", "restore") and len(args) == {"save": 3, "copy": 4, "restore": 3}[a[0]]:
                return getattr(x, a[0])(*args, discard_capture=lose)
            if a[0] == "rename" and len(args) == 3:
                return x.rename(*args)
        if a[0] == "set":
            return x.set(json.loads(a[1]), force="--force" in a)
    sys.exit(__doc__)


if __name__ == "__main__":
    try:
        print(json.dumps(main(sys.argv[1:]), indent=1))
    except (ValueError, RuntimeError, OSError) as e:
        sys.exit(f"error: {e}")
