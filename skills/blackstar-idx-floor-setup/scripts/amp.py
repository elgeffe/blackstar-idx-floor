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
CAPTURE = 127  # voice number meaning "use a TONE3000/NAM capture"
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


def capture_id(v):
    """The model ID a stored patch points to (0 = none attached), or None for a built-in voice."""
    return int.from_bytes(bytes(v[52:56]), "little") if v[0] == CAPTURE else None


def _cabrig(v, fam):
    return {"cab": _name(CABS_BY_FAMILY[fam], v[0]), "mic": _name(MICS, v[1]) if fam == "amp" else None,
            "room_level": v[2], "room_size": _name(["Small", "Medium", "Large"], v[3]),
            "room_width": _name(["Close", "Spaced", "Wide"], v[4])}


def decode(v, stored=True):
    """60 raw values -> readable settings. Pass stored=False for the live sound."""
    voice = v[0]
    out = {"voice": "NAM capture" if voice == CAPTURE else _name(VOICES, voice), **{k: v[i] for k, i in AMP.items()}, "gate": bool(v[7]),
           "response": _name(_responses(voice), v[9])}
    for b, (base, types) in BLOCKS.items():
        t = _name(types, v[base + 1])
        block = {"on": bool(v[base]), "type": t}
        for i, p in enumerate(types.get(t, "").split()):
            if p != "-":
                block[p] = bool(v[base + 2 + i]) if (b, p) in SWITCH else v[base + 2 + i]
        out[b] = block
    out["delay"]["ms"] = v[44] | v[45] << 8
    if voice == CAPTURE:
        out["capture_id"] = capture_id(v) if stored else None
        out["cabrig"] = None  # the cab is part of the capture
    else:
        out["cabrig"] = _cabrig(v[50:55], _family(voice))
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
    c = dict(s.pop("cabrig", None) or {})
    if c and voice == CAPTURE:
        raise ValueError("a NAM capture includes its own cab, so CabRig settings do not apply")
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
        out = {"firmware": fw, "live": decode(v, stored=False)}
        if v[0] == CAPTURE:
            out["live"]["capture_id"] = self._live_capture(v) or "not one saved in a patch"
            out["live"]["capture_note"] = "capture_id is from the last patch loaded; it does not change when Architect sends a new capture"
        return out

    def _live_capture(self, live):
        """ID of the last capture patch loaded, if any. The amp does not update it when Architect sends a new capture."""
        i = capture_id(live)
        return i if i and i in self.captures() else None

    def _global_cabrig(self):
        g = self.d.request(HELLO, [8, 0, 0, 42])
        while self.d.read(0.05):
            pass
        return list(g[4 + 36:4 + 41])

    def captures(self):
        """Capture IDs used by stored patches -> the slots using them."""
        out = {}
        for s in range(1, 100):
            i = capture_id(self.patch(s)[1])
            if i is not None:
                out.setdefault(i, []).append(s)
        return out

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
        cab = self._global_cabrig() if settings.get("cabrig") else None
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
        out = {"verified": not bad, "mismatched_ids": bad, "live": decode(after, stored=False)}
        if cab and self._global_cabrig() != cab:
            out["warning"] = "this also changed the global CabRig, which affects every patch in Global mode"
            out["previous_global_cabrig"] = _cabrig(cab, "amp")
        return out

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

    def _write(self, slot, name, values):
        self.d.write([2, 0x12, slot, 21, *name.encode("latin1").ljust(21, b"\0")])
        time.sleep(0.3)
        self.d.write([2, 0x13, slot, 60, *values])
        time.sleep(0.6)
        return self.patch(slot)

    def _check(self, slot, name, replacing):
        slot = _num(slot, 1, 99, "slot")
        if not isinstance(name, str) or not 1 <= len(name) <= 21 or not all(" " <= c <= "~" for c in name):
            raise ValueError("name must be 1-21 plain characters")
        old = self.patch(slot)
        if replacing != old[0]:
            raise ValueError(f"slot {slot} holds {old[0]!r}, not {replacing!r}; pass its current name to confirm overwriting it")
        return slot, old

    def _store(self, slot, *args):
        """Overwrite one slot, keeping unsaved live changes. The amp reloads a slot that is written while it is loaded."""
        slot = _num(slot, 1, 99, "slot")
        old, before, cab = self.patch(slot)[1], self.live(), self._global_cabrig()
        try:
            out = self._overwrite(slot, *args)
        except RuntimeError as e:
            note = self._keep_live(slot, before, old, cab)
            raise RuntimeError(f"{e}. {json.dumps(note)}" if note else str(e)) from None
        return {**out, **self._keep_live(slot, before, old, cab)}

    def _keep_live(self, slot, before, old, cab):
        """Put back live changes that a reload dropped. A live sound that was just the old patch follows the new one."""
        after = self.live()
        end = 60 if before[0] == CAPTURE else 55
        if after[:end] == before[:end]:
            return {}
        # After a reload the live cab equals the stored one, unless CabRig is in Global mode. Then it is not a patch change.
        cab_is_global = after[50:55] != self.patch(slot)[1][50:55]
        if before[:50] == old[:50] and (cab_is_global or before[50:end] == old[50:end]):
            return {"live_sound": "this slot is loaded, so the amp now plays the new patch"}
        if before[0] != CAPTURE or before[50:] == after[50:]:  # a capture cannot be made live again by its ID
            for _ in range(3):
                for i in range(50 if before[0] == CAPTURE else 55):
                    if after[i] != before[i]:
                        self.d.write([3, i, 0, 1, before[i]])
                        time.sleep(0.02)
                    if i == 0:  # changing voice can change the cab
                        time.sleep(0.15)
                        after = self.live()
                time.sleep(0.15)
                # In Global mode, live cab writes also change the global cab. Undoing that leaves the live cab alone.
                for i, (now, was) in enumerate(zip(self._global_cabrig(), cab)):
                    if now != was:
                        self.d.write([8, 36 + i, 0, 1, was])
                        time.sleep(0.05)
                after = self.live()
                if after[:end] == before[:end] and self._global_cabrig() == cab:
                    return {"live_sound": "the amp reloaded this slot; your unsaved changes were put back"}
        return {"warning": "the amp reloaded this slot and unsaved live changes were lost; live_sound_before has the old settings",
                "live_sound_before": decode(before, stored=False)}

    def _overwrite(self, slot, name, values, replacing, discard_capture, folder, want=None):
        """Overwrite one slot. `replacing` must be the name of the patch there now.

        With the capture voice, the amp ignores the capture ID it is given. It attaches the last capture sent over USB
        since power-on, or none. `want` is the ID that must end up in the slot; None accepts whichever was sent last.
        """
        slot, (old_name, old) = self._check(slot, name, replacing)
        if len(values) != 60 or not all(0 <= x <= 255 for x in values):
            raise ValueError("a patch must have 60 values")
        uses = values[0] == CAPTURE
        if capture_id(old):
            if uses:
                raise ValueError(f"slot {slot} already uses a NAM capture; saving another over it could not be undone. "
                                 "Use Manual + Shift or Architect, or choose a different slot")
            if not discard_capture:
                raise ValueError(f"slot {slot} uses NAM capture {capture_id(old)}, which cannot be put back from a backup; "
                                 "set discard_capture only if the user agrees to lose that patch")
        backup = self.backup([slot], folder)
        got_name, got = self._write(slot, name, values)
        got_id = capture_id(got) if uses else None
        good = got_name == name and got[:50] == list(values[:50])
        good = good and ((got_id and want in (None, got_id)) if uses else got == list(values))
        if not good:
            undone = self._write(slot, old_name, old) == (old_name, old)
            why = (f"the amp attached {f'capture {got_id}' if got_id else 'no capture'} instead of {want or 'the live one'}. It only "
                   "attaches the last capture Architect sent since power-on, so load the capture in Architect, then save"
                   + (f". If {got_id} is the model ID of the capture just loaded in Architect, save again with capture {got_id}" if got_id else "")
                   if uses else "the patch did not read back correctly")
            raise RuntimeError(f"{why}. " + ("The old patch was put back." if undone else f"The old patch is in {backup}"))
        out = {"verified": True, "slot": slot, "name": name, "replaced": old_name, "old_patch_backup": backup}
        if uses:
            out["capture_id"] = got_id
        return out

    def save(self, slot, name, replacing, discard_capture=False, folder=None, capture=None):
        """Store the live sound, cab settings included. `capture` is the TONE3000 model ID that must end up in the slot."""
        capture = None if capture is None else _num(capture, 1, 2 ** 32 - 1, "capture")
        live = self.live()
        if capture and live[0] != CAPTURE:
            raise ValueError("the live sound does not use a NAM capture")
        if live[0] == CAPTURE:
            return self._store(slot, name, live[:50] + [0] * 10, replacing, discard_capture, folder, capture or self._live_capture(live))
        if live[0] >= len(VOICES):
            raise ValueError(f"unknown voice {live[0]}; not saving")
        return self._store(slot, name, live[:55] + [0] * 5, replacing, discard_capture, folder)

    def copy(self, source, slot, name, replacing, discard_capture=False, folder=None):
        """Copy a stored patch over another slot."""
        values = self.patch(source)[1]
        return self._store(slot, name, values, replacing, discard_capture, folder, capture_id(values))

    def rename(self, slot, name, replacing):
        """Change only a patch's name. Safe for patches that use a capture."""
        slot, (old_name, old) = self._check(slot, name, replacing)
        self.d.write([2, 0x12, slot, 21, *name.encode("ascii").ljust(21, b"\0")])
        time.sleep(0.3)
        if self.patch(slot) != (name, old):
            raise RuntimeError(f"slot {slot} did not read back correctly after renaming")
        return {"verified": True, "slot": slot, "name": name, "was": old_name}

    def restore(self, path, slot, replacing, discard_capture=False, folder=None):
        """Put one patch from a backup file back in its slot."""
        slot = _num(slot, 1, 99, "slot")
        rows = [p for p in json.loads(pathlib.Path(path).read_text())["patches"] if p["slot"] == slot]
        if not rows:
            raise ValueError(f"slot {slot} is not in that backup")
        values = list(bytes.fromhex(rows[0]["raw"]))
        return self._store(slot, rows[0]["name"], values, replacing, discard_capture, folder, capture_id(values))
