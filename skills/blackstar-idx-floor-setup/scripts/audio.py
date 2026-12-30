"""Record the ID:X Floor's own USB audio and measure it. Standard library only.

Channels: finished sound left, finished sound right, dry guitar, preamp.
"""
import array
import cmath
import ctypes as C
import math
import pathlib
import sys
import time
import wave

import amp

RATE, CHANNELS, FULL = 48000, 4, 2.0 ** 31
WEAK = -50  # dry guitar loudness below this is too little playing to judge a patch by
START = 10 ** (-45 / 20)  # a peak above this counts as playing
BANDS = {"sub_40_120": (40, 120), "bass_120_250": (120, 250), "low_mid_250_500": (250, 500), "mid_500_1k": (500, 1000),
         "upper_mid_1k_2k": (1000, 2000), "presence_2k_4k": (2000, 4000), "treble_4k_8k": (4000, 8000), "air_8k_16k": (8000, 16000)}


def _db(x):
    return 10 * math.log10(max(x, 1e-12))


def record(seconds=12, wait=30):
    """Wait for playing, then return `seconds` of samples as one array per channel. Only opens the ID:X Floor's input."""
    if sys.platform != "win32":
        raise RuntimeError("recording is only built for Windows so far; record the unit's 4 USB inputs to a 48 kHz WAV and analyze that")
    if not 3 <= seconds <= 30 or not 0 <= wait <= 60:
        raise ValueError("seconds must be 3-30 and wait 0-60")
    from ctypes import wintypes as W
    mm = C.WinDLL("winmm")

    class Caps(C.Structure):
        _pack_ = 1
        _fields_ = [("mid", W.WORD), ("pid", W.WORD), ("ver", W.UINT), ("name", C.c_wchar * 32), ("formats", W.DWORD),
                    ("channels", W.WORD), ("reserved", W.WORD)]

    class Format(C.Structure):
        _pack_ = 1
        _fields_ = [("tag", W.WORD), ("channels", W.WORD), ("rate", W.DWORD), ("bytes", W.DWORD), ("align", W.WORD), ("bits", W.WORD),
                    ("extra", W.WORD), ("valid", W.WORD), ("mask", W.DWORD), ("kind", C.c_ubyte * 16)]

    class Header(C.Structure):
        _fields_ = [("data", C.c_void_p), ("size", W.DWORD), ("got", W.DWORD), ("user", C.c_size_t), ("flags", W.DWORD),
                    ("loops", W.DWORD), ("next", C.c_void_p), ("reserved", C.c_size_t)]

    mm.waveInGetDevCapsW.argtypes = [C.c_size_t, C.c_void_p, W.UINT]
    mm.waveInOpen.argtypes = [C.c_void_p, W.UINT, C.c_void_p, C.c_void_p, C.c_void_p, W.DWORD]
    for f in ("waveInPrepareHeader", "waveInUnprepareHeader", "waveInAddBuffer"):
        getattr(mm, f).argtypes = [C.c_void_p, C.c_void_p, W.UINT]
    for f in ("waveInStart", "waveInReset", "waveInClose"):
        getattr(mm, f).argtypes = [C.c_void_p]

    found = []
    for i in range(mm.waveInGetNumDevs()):
        caps = Caps()
        if not mm.waveInGetDevCapsW(i, C.byref(caps), C.sizeof(caps)) and "ID:X" in caps.name:
            found.append(i)
    if len(found) != 1:
        raise RuntimeError(f"found {len(found)} ID:X audio inputs, need exactly 1; check USB and the Blackstar audio driver")
    pcm = (C.c_ubyte * 16)(*bytes.fromhex("0100000000001000800000aa00389b71"))
    align = CHANNELS * 4
    fmt, handle = Format(0xFFFE, CHANNELS, RATE, RATE * align, align, 32, 22, 32, 0, pcm), C.c_void_p()
    err = mm.waveInOpen(C.byref(handle), found[0], C.byref(fmt), None, None, 8)  # 8: no format conversion, so 4 real channels
    if err:
        raise RuntimeError(f"could not open the ID:X audio input (error {err}); another program may be using it")
    size, bufs, got, before, i = RATE // 10 * align, [], [], None, 0
    try:
        for _ in range(20):
            data = C.create_string_buffer(size)
            head = Header(C.cast(data, C.c_void_p), size)
            mm.waveInPrepareHeader(handle, C.byref(head), C.sizeof(head))
            mm.waveInAddBuffer(handle, C.byref(head), C.sizeof(head))
            bufs.append((data, head))
        mm.waveInStart(handle)
        deadline = time.time() + wait
        while len(got) < seconds * 10:
            data, head = bufs[i]
            if not head.flags & 1:
                if time.time() > deadline + seconds + 5:
                    raise RuntimeError("the ID:X audio input stopped delivering sound")
                time.sleep(0.01)
                continue
            block = array.array("i", data.raw[:head.got])
            head.flags &= ~1
            head.got = 0
            mm.waveInAddBuffer(handle, C.byref(head), C.sizeof(head))
            i = (i + 1) % len(bufs)
            if got:
                got.append(block)
            elif max(max(block), -min(block)) > START * FULL:
                got = [before, block] if before else [block]
            elif time.time() > deadline:
                raise RuntimeError(f"no playing heard within {wait} seconds")
            before = block
    finally:
        mm.waveInReset(handle)
        for data, head in bufs:
            mm.waveInUnprepareHeader(handle, C.byref(head), C.sizeof(head))
        mm.waveInClose(handle)
    whole = array.array("i")
    for block in got:
        whole.extend(block)
    return [[v / FULL for v in whole[c::CHANNELS]] for c in range(CHANNELS)]


def listen(unit, seconds=12, wait=30, save=None):
    """Record the unit while someone plays and measure it. Nothing is kept unless `save` names a new WAV file."""
    if save and pathlib.Path(save).exists():
        raise ValueError(f"{save} already exists")
    before = unit.live()
    channels = record(seconds, wait)
    changed = unit.live() != before
    if save:
        write_wav(save, channels)
    out = {**analyze(channels), "sound": amp.decode(before, stored=False)}
    if changed:
        out["warning"] = "the sound was changed during the recording, so these numbers mix two sounds"
    return out


def write_wav(path, channels):
    ints = array.array("i", bytes(4 * len(channels) * len(channels[0])))
    for c, x in enumerate(channels):
        ints[c::len(channels)] = array.array("i", [max(-2 ** 31, min(2 ** 31 - 1, int(v * FULL))) for v in x])
    with wave.open(str(path), "wb") as w:
        w.setnchannels(len(channels))
        w.setsampwidth(4)
        w.setframerate(RATE)
        w.writeframes(ints.tobytes())


def read_wav(path):
    with wave.open(str(path), "rb") as w:
        n, width, rate = w.getnchannels(), w.getsampwidth(), w.getframerate()
        if rate != RATE or n not in (2, 4) or width not in (2, 3, 4):
            raise ValueError("need a 48 kHz WAV, 16, 24 or 32 bit, with 2 channels (finished sound) or all 4")
        if w.getnframes() > 120 * RATE:
            raise ValueError("the recording is over 2 minutes; cut it down first")
        raw = w.readframes(w.getnframes())
    if width == 3:
        wide = bytearray(len(raw) // 3 * 4)
        for b in range(3):
            wide[b + 1::4] = raw[b::3]
        raw, width = bytes(wide), 4
    ints = array.array("h" if width == 2 else "i", raw)
    full = 2.0 ** (8 * width - 1)
    return [[v / full for v in ints[c::n]] for c in range(n)]


def _weighted(x):
    """ITU-R BS.1770 K-weighting at 48 kHz."""
    for b0, b1, b2, a1, a2 in ((1.53512485958697, -2.69169618940638, 1.19839281085285, -1.69065929318241, 0.73248077421585),
                               (1.0, -2.0, 1.0, -1.99004745483398, 0.99007225036621)):
        out, s1, s2 = [], 0.0, 0.0
        for v in x:
            y = b0 * v + s1
            s1 = b1 * v - a1 * y + s2
            s2 = b2 * v - a2 * y
            out.append(y)
        x = out
    return x


def _powers(x, step=RATE // 10):
    return [sum(v * v for v in x[i:i + step]) / step for i in range(0, len(x) - step + 1, step)]


def _windows(p):  # 400 ms windows, 100 ms apart
    return [sum(p[i:i + 4]) / 4 for i in range(len(p) - 3)]


def _gate(windows):
    """Which windows count towards BS.1770 integrated loudness."""
    loud = [w for w in windows if _db(w) - 0.691 > -70]
    if not loud:
        return []
    floor = sum(loud) / len(loud) / 10
    return [i for i, w in enumerate(windows) if w > floor and _db(w) - 0.691 > -70]


def _loudness(windows, keep):
    return _db(sum(windows[i] for i in keep) / len(keep)) - 0.691


def _fft(x):
    n = len(x)
    if n == 1:
        return x
    even, odd = _fft(x[::2]), _fft(x[1::2])
    turned = [cmath.rect(1, -2 * math.pi * k / n) * odd[k] for k in range(n // 2)] if n not in _TWIDDLES else \
        [t * o for t, o in zip(_TWIDDLES[n], odd)]
    return [a + b for a, b in zip(even, turned)] + [a - b for a, b in zip(even, turned)]


_TWIDDLES = {2 ** p: [cmath.rect(1, -2 * math.pi * k / 2 ** p) for k in range(2 ** p // 2)] for p in range(1, 13)}


def _tone(x, y, frames=80, n=4096):
    """Band shares in dB for two signals, using one complex FFT for both."""
    window = [0.5 - 0.5 * math.cos(2 * math.pi * k / n) for k in range(n)]
    step = max(n // 2, (len(x) - n) // frames)
    px, py = [0.0] * (n // 2), [0.0] * (n // 2)
    for s in range(0, len(x) - n + 1, step):
        f = _fft([complex(a, b) * w for a, b, w in zip(x[s:s + n], y[s:s + n], window)])
        for k in range(1, n // 2):
            p, q = f[k], f[n - k].conjugate()
            px[k] += abs(p + q) ** 2
            py[k] += abs(p - q) ** 2
    out = []
    for power in (px, py):
        parts = {b: sum(power[math.ceil(lo * n / RATE):math.ceil(hi * n / RATE)]) for b, (lo, hi) in BANDS.items()}
        total = sum(parts.values()) or 1
        out.append({b: round(max(-90.0, _db(v / total)), 1) for b, v in parts.items()})
    return out


def analyze(channels):
    """Measure a recording. With all 4 channels, also compare the finished sound with the dry guitar."""
    left, right = channels[:2]
    if len(left) < 3 * RATE:
        raise ValueError("need at least 3 seconds")
    powers = [a + b for a, b in zip(_powers(_weighted(left)), _powers(_weighted(right)))]
    out_w = _windows(powers)
    keep = _gate(out_w)
    if not keep:
        raise ValueError("the recording is silent")
    peak = max(max(max(c), -min(c)) for c in (left, right))
    plain = sorted(a + b for a, b in zip(_powers(left), _powers(right)))
    lr, ll, rr = (sum(a * b for a, b in zip(p, q)) for p, q in ((left, right), (left, left), (right, right)))
    out = {"seconds": round(len(left) / RATE, 1), "loudness_lufs": round(_loudness(out_w, keep), 1), "peak_dbfs": round(2 * _db(peak), 1),
           "clipping": peak >= 0.999, "quietest_dbfs": round(_db(plain[len(plain) // 20] / 2), 1),
           "stereo_correlation": round(lr / math.sqrt(ll * rr), 3) if ll and rr else None}
    dry = channels[2] if len(channels) == 4 else [0.0] * len(left)
    tone, dry_tone = _tone([(a + b) / 2 for a, b in zip(left, right)], dry)
    out["tone_db"] = tone
    if len(channels) == 4:
        dry_w = _windows(_powers(_weighted(dry)))
        dry_keep = _gate(dry_w)
        if not dry_keep:
            out["note"] = "no dry guitar signal, so nothing to compare with"
            return out
        level = _loudness(dry_w, dry_keep)
        out["dry_guitar_lufs"] = round(level, 1)
        if level < WEAK:
            out["note"] = "very quiet or sparse playing; record again before drawing conclusions"
        out["loudness_over_dry_db"] = round(out["loudness_lufs"] - level, 1)
        out["tone_change_db"] = {b: round(tone[b] - dry_tone[b], 1) for b in BANDS}
        pairs = [(_db(dry_w[i]), _db(out_w[i])) for i in dry_keep if i < len(out_w)]
        mx, my = (sum(p[k] for p in pairs) / len(pairs) for k in (0, 1))
        spread = sum((a - mx) ** 2 for a, _ in pairs)
        if len(pairs) >= 20 and math.sqrt(spread / len(pairs)) >= 2:  # needs both soft and hard playing
            out["dynamics_kept"] = round(sum((a - mx) * (b - my) for a, b in pairs) / spread, 2)
    return out
