"""ID:X Floor control: named parameters on top of the raw USB protocol. See references/usb-protocol.md."""
import json
import pathlib
import time

from usb_hid import open_device

HELLO = [0x81, 0, 0, 4, 3, 6, 2, 0x7A]

VOICES = ["St. James 6L6", "Artisan 30", "St. James EL34", "HT Club 50", "Series One 100", "St. James 100",
          "Ampton Twin", "Ampton Ace30", "Ampton Plexi", "Ampton 800", "Ampton Rec", "Ampton 6L6",
          "Acoustic 1", "Acoustic 2", "Acoustic Sim", "Bass Classic", "Bass Modern", "Bass Flat"]
PRE = {"Valve Boost": "boost tone", "Red Drive": "gain level tone", "TS Drive": "drive level tone",
       "K Drive": "gain level treble", "Blue Drive": "gain level tone", "Yellow Drive": "drive level tone",
       "OG Dist": "dist level tone", "Rodent": "dist level tone", "Pie Fuzz": "fuzz level tone",
       "Smile Fuzz": "fuzz level", "Octave Fuzz": "boost level", "Compressor": "sustain",
       "Red Squash": "amount level", "Env Filter": "gain peak mode", "Auto Wah": "peak sens", "OG Fuzz": "fuzz level"}
MOD = {"Chorus": "rate depth wide", "Flanger": "speed depth width range", "Eclipse Flanger": "rate range color",
       "Phaser": "speed depth width res", "Vintage Phase": "speed", "Vibe": "speed depth level mode",
       "Bias Tremolo": "speed depth width", "Harmonic Tremolo": "speed depth xover wide",
       "Opto Tremolo": "speed depth width", "Vibrato": "speed depth"}
# The delay's TIME knob is param 3; the real time is delay_ms, so param 3 is not offered.
DLY = {"Analog Delay": "mix feedback - tone", "Digital Delay": "mix feedback - pong", "Tape Echo": "mix feedback - age",
       "Multi-Tap Delay": "mix feedback - pong", "Shimmer Delay": "mix feedback - shimmer"}
REV = {"Hall": "size mix tone wide", "Plate": "size mix tone wide", "Spring": "decay mix tone drip",
       "Chamber": "size mix tone wide", "Cathedral": "size mix tone wide"}
BLOCKS = {"pre": (12, PRE), "mod": (20, MOD), "delay": (28, DLY), "reverb": (36, REV)}
CABS = ["DI", "HT 40 1x12", "St. James 1x12", "Artisan 30 2x12", "St. James 2x12", "Artisan 4x12A", "Series One Pro 4x12"]
CABS_BY_FAMILY = {"amp": CABS, "acoustic": ["DI", "DI + Room"], "bass": ["DI", "Bass 2x10", "Bass 4x10"]}
CAPTURE = 127  # seen with every tone control at 50; most likely a TONE3000/NAM capture
MICS = ["In The Room", "Dynamic 57", "Condenser 67", "Ribbon 121"]
AMP = {"gain": 1, "volume": 2, "bass": 3, "middle": 4, "treble": 5, "isf": 6, "gate_level": 8,
       "resonance": 10, "presence": 11}
SWITCH = {("mod", "wide"), ("delay", "pong"), ("reverb", "wide")}
BACKUPS = pathlib.Path.home() / "idx-floor-backups"
MAX_JUMP = 20  # biggest rise in gain/volume allowed in one go unless force=True


def _pick(options, value, what):
    options = list(options)
    v = str(value).strip().lower()
    hits = [i for i, o in enumerate(options) if o.lower() == v] or \
           [i for i, o in enumerate(options) if v and v in o.lower()]
    if len(hits) != 1:
        raise ValueError(f"{what} {value!r} " + ("is ambiguous" if hits else "is unknown") + "; options: " + ", ".join(options))
    return hits[0]


def _num(value, lo, hi, what):
    if isinstance(value, bool) or int(value) != float(value) or not lo <= int(value) <= hi:
        raise ValueError(f"{what} must be a whole number {lo}-{hi}, got {value!r}")
    return int(value)


def _bool(value, what):
    if isinstance(value, bool):
        return int(value)
    s = str(value).lower()
    if s in ("on", "true", "1", "yes"):
        return 1
    if s in ("off", "false", "0", "no"):
        return 0
    raise ValueError(f"{what} must be on or off, got {value!r}")


def _family(voice):
    return "acoustic" if 12 <= voice < 15 else "bass" if 15 <= voice < 18 else "amp"


def _responses(voice):
    return ["LINEAR", "6550", "6L6"] if _family(voice) == "bass" else ["EL84", "EL34", "6L6"]


def _name(options, i):
    options = list(options)
    return options[i] if i < len(options) else f"unknown ({i})"


def decode(v):
    """60 raw values -> readable settings."""
    voice = v[0]
    out = {"voice": "NAM capture (probable)" if voice == CAPTURE else _name(VOICES, voice), **{k: v[i] for k, i in AMP.items()}, "gate": bool(v[7]),
           "response": _name(_responses(voice), v[9])}
    for b, (base, types) in BLOCKS.items():
        t = _name(types, v[base + 1])
        block = {"on": bool(v[base]), "type": t}
        for i, p in enumerate(types.get(t, "").split()):
            if p != "-":
                block[p] = bool(v[base + 2 + i]) if (b, p) in SWITCH else v[base + 2 + i]
        out[b] = block
    out["delay"]["ms"] = v[44] | v[45] << 8
    fam = _family(voice)
    out["cabrig"] = {"cab": _name(CABS_BY_FAMILY[fam], v[50]),
                     "mic": _name(MICS, v[51]) if fam == "amp" else None,
                     "room_level": v[52], "room_size": _name(["Small", "Medium", "Large"], v[53]),
                     "room_width": _name(["Close", "Spaced", "Wide"], v[54])}
    return out


def encode(settings, live):
    """Readable changes -> ordered [(id, [bytes])]. Raises before anything is sent if any value is wrong."""
    first, rest = [], []
    s = dict(settings)
    voice = live[0]
    if "voice" in s:
        voice = _pick(VOICES, s.pop("voice"), "voice")
        first.append((0, [voice]))
    if "response" in s:
        rest.append((9, [_pick(_responses(voice), s.pop("response"), "response")]))
    if "gate" in s:
        rest.append((7, [_bool(s.pop("gate"), "gate")]))
    for k in [k for k in s if k in AMP]:
        rest.append((AMP[k], [_num(s.pop(k), 0, 100, k)]))
    for b, (base, types) in BLOCKS.items():
        c = dict(s.pop(b, {}))
        t = live[base + 1]
        if "type" in c:
            t = _pick(types, c.pop("type"), f"{b} type")
            first.append((base + 1, [t]))
        if b == "delay" and "ms" in c:
            ms = _num(c.pop("ms"), 50, 2000, "delay ms")
            rest.append((44, [ms & 255, ms >> 8]))
        names = _name(types.values(), t).split()
        on = c.pop("on", None)
        for k, val in c.items():
            if k not in names or k == "-":
                raise ValueError(f"{b} type {_name(types, t)!r} has no {k!r}; it has: " + ", ".join(n for n in names if n != "-"))
            val = _bool(val, f"{b} {k}") if (b, k) in SWITCH else _num(val, 0, 100, f"{b} {k}")
            rest.append((base + 2 + names.index(k), [val]))
        if on is not None:
            rest.append((base, [_bool(on, f"{b} on")]))
    c = dict(s.pop("cabrig", {}))
    if "cab" in c:
        rest.append((50, [_pick(CABS_BY_FAMILY[_family(voice)], c.pop("cab"), "cab")]))
    if c.get("mic", "") is None:
        c.pop("mic")
    if "mic" in c:
        rest.append((51, [_pick(MICS, c.pop("mic"), "mic")]))
    if "room_level" in c:
        rest.append((52, [_num(c.pop("room_level"), 0, 100, "room_level")]))
    if "room_size" in c:
        rest.append((53, [_pick(["Small", "Medium", "Large"], c.pop("room_size"), "room_size")]))
    if "room_width" in c:
        rest.append((54, [_pick(["Close", "Spaced", "Wide"], c.pop("room_width"), "room_width")]))
    unknown = list(s) + [f"cabrig {k}" for k in c]
    if unknown:
        raise ValueError("unknown setting(s): " + ", ".join(unknown))
    return first + rest


class Amp:
    def __init__(self, dev=None):
        self.d = dev or open_device()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.d.close()

    def _hello(self):
        fw = self.d.request(HELLO, [7])
        end = time.time() + 1
        while time.time() < end:
            r = self.d.read(0.2)
            if r and r[0] == 3 and r[1] == 0 and r[3] == 0x3C:
                live = list(r[4:64])
                while self.d.read(0.05):  # let the rest of the reply drain
                    pass
                return ".".join(map(str, fw[4:7])), live
        raise TimeoutError("amp did not report its state")

    def live(self):
        return self._hello()[1]

    def info(self):
        fw, v = self._hello()
        return {"firmware": fw, "live": decode(v)}

    def patch(self, slot):
        slot = _num(slot, 1, 99, "slot")
        n = self.d.request([2, 0x14, slot, 0], [2, 0x14, slot])
        p = self.d.request([2, 0x15, slot, 0], [2, 0x15, slot, 0x3C])
        return n[4:4 + n[3]].split(b"\0")[0].decode("latin1"), list(p[4:64])

    def patches(self):
        return {s: self.patch(s)[0] for s in range(1, 100)}

    def load(self, slot):
        slot = _num(slot, 1, 99, "slot")
        self.d.request([2, 0x11, slot, 0], [2, 0x16, slot])
        while self.d.read(0.1):
            pass
        return {"slot": slot, "bank": f"{(slot - 1) // 3 + 1:02}-{(slot - 1) % 3 + 1}", "name": self.patch(slot)[0]}

    def set(self, settings, force=False):
        """Change the live sound only. Stored patches are not touched; see save()."""
        before = self.live()
        writes = encode(settings, before)
        for i, val in writes:
            if i in (1, 2) and val[0] - before[i] > MAX_JUMP and not force:
                raise ValueError(f"{'gain' if i == 1 else 'volume'} would jump {before[i]} -> {val[0]}; "
                                 f"rises over {MAX_JUMP} need force=true (check speaker/headphone level first)")
        for i, val in writes:
            self.d.write([3, i, 0, len(val), *val])
            time.sleep(0.02)
        time.sleep(0.15)
        after = self.live()
        bad = [i for i, val in writes if after[i:i + len(val)] != val]
        return {"verified": not bad, "mismatched_ids": bad, "live": decode(after)}

    def backup(self, slots=range(1, 100), folder=None):
        folder = pathlib.Path(folder or BACKUPS)
        folder.mkdir(parents=True, exist_ok=True)
        rows = []
        for s in slots:
            n, v = self.patch(s)
            rows.append({"slot": s, "name": n, "raw": bytes(v).hex(), "settings": decode(v)})
        tag = "all" if len(rows) > 1 else f"slot{rows[0]['slot']:02}"
        stem, i = f"{time.strftime('%Y-%m-%d-%H%M%S')}-{tag}", 0
        while (path := folder / f"{stem}{f'-{i}' if i else ''}.json").exists():
            i += 1
        path.write_text(json.dumps({"device": "ID:X Floor", "patches": rows}, indent=1))
        return str(path)

    def _store(self, slot, name, values, replacing, folder):
        """Overwrite one slot. `replacing` must be the name of the patch there now."""
        slot = _num(slot, 1, 99, "slot")
        if not isinstance(name, str) or not 1 <= len(name) <= 20 or not all(" " <= c <= "~" for c in name):
            raise ValueError("name must be 1-20 plain characters")
        if len(values) != 60 or not all(0 <= x <= 255 for x in values):
            raise ValueError("a patch must have 60 values")
        old = self.patch(slot)[0]
        if replacing != old:
            raise ValueError(f"slot {slot} holds {old!r}, not {replacing!r}; pass its current name to confirm overwriting it")
        backup = self.backup([slot], folder)
        self.d.write([2, 0x12, slot, 21, *name.encode("ascii").ljust(21, b"\0")])
        time.sleep(0.3)
        self.d.write([2, 0x13, slot, 60, *values])
        time.sleep(0.3)
        if self.patch(slot) != (name, list(values)):
            raise RuntimeError(f"slot {slot} did not read back correctly; the old patch is in {backup}")
        return {"verified": True, "slot": slot, "name": name, "replaced": old, "old_patch_backup": backup}

    def save(self, slot, name, replacing, folder=None):
        """Store the live sound, cab settings included."""
        live = self.live()
        # How NAM captures are stored is unknown. Built-in voices always read 0 0 0 100 100 live and zeros in patches.
        if live[0] >= len(VOICES) or live[55:] != [0, 0, 0, 100, 100]:
            raise ValueError("the live sound may use a TONE3000/NAM capture, which this tool cannot save; use Architect or Manual + Shift")
        return self._store(slot, name, live[:55] + [0] * 5, replacing, folder)

    def restore(self, path, slot, replacing, folder=None):
        """Put one patch from a backup file back in its slot."""
        slot = _num(slot, 1, 99, "slot")
        rows = [p for p in json.loads(pathlib.Path(path).read_text())["patches"] if p["slot"] == slot]
        if not rows:
            raise ValueError(f"slot {slot} is not in that backup")
        return self._store(slot, rows[0]["name"], list(bytes.fromhex(rows[0]["raw"])), replacing, folder)
