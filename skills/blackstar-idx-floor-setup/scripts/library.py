"""Instrument library: one folder per instrument, one JSON file per sound. See instruments/README.md."""
import json
import pathlib
import re

import amp

ROOT = pathlib.Path(__file__).resolve().parents[1] / "instruments"


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sounds(root=ROOT):
    """Every instrument with its sounds, in bank order."""
    out = {}
    for f in sorted(root.glob("*/metadata.json")):
        info = _read(f)
        bank = {}
        for s in info["bank"]:
            d = _read(f.parent / f"{s}.json")
            bank[f"{f.parent.name}/{s}"] = {"sound": d["sound"], "patch_name": d["patch_name"],
                                            "capture": d.get("capture", {}).get("title")}
        out[info["name"]] = bank
    return out


def sound(ref, root=ROOT):
    """One sound, by 'instrument/sound'."""
    if not re.fullmatch(r"[a-z0-9-]+/[a-z0-9-]+", str(ref)) or not (root / f"{ref}.json").is_file() or ref.endswith("/metadata"):
        known = [r for bank in sounds(root).values() for r in bank]
        raise ValueError(f"no sound {ref!r}; available: " + ", ".join(known))
    return _read(root / f"{ref}.json")


def apply(x, ref, force=False, root=ROOT):
    """Put a sound's settings on the live sound. Stored patches are not touched."""
    s = sound(ref, root)
    cap = s.get("capture")
    if cap and x.live()[0] != amp.CAPTURE:
        raise ValueError(f"load the capture in Architect first: {cap['title']} by {cap['creator']}, version {cap['version']} ({cap['url']})")
    out = {**x.set(s["settings"], force), "patch_name": s["patch_name"], "instrument_settings": s["instrument_settings"]}
    if cap:
        out["check_capture"] = (f"the amp does not say which capture is live. This sound needs {cap['title']}, {cap['version']}, "
                                f"model ID {cap['model_id']}; pass that ID when saving")
    return out
