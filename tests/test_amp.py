import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/blackstar-idx-floor-setup/scripts"))
import amp


class FakeDevice:
    """Behaves like the unit for state reads and live writes."""

    def __init__(self):
        self.v, self.q, self.slots = [0] * 58 + [100, 100], [], {s: ["OLD", [9] * 60] for s in range(1, 100)}
        self.sent = 0

    def request(self, payload, match):
        if payload[0] == 2:
            name, vals = self.slots[payload[2]]
            body = name.encode().ljust(21, b"\0") if payload[1] == 0x14 else bytes(vals)
            return bytes([2, payload[1], payload[2], len(body)]) + body
        self.q = [bytes([3, 0, 0, 60, *self.v])]
        if match[0] == 8:
            return bytes([8, 0, 0, 42]) + bytes(36) + bytes(self.v[50:55]) + bytes(1)
        return bytes([7, 0, 0, 3, 1, 2, 2])

    def read(self, timeout=0):
        return self.q.pop(0) if self.q else None

    def write(self, p):
        if p[0] == 2:
            data = bytes(p[4:4 + p[3]])
            if p[1] == 0x13 and data[0] == amp.CAPTURE:  # attaches the last capture sent, not the one asked for
                data = data[:50] + (bytes([1, 0]) + self.sent.to_bytes(4, "little") + bytes(4) if self.sent else bytes(10))
            self.slots[p[2]][p[1] - 0x12] = data.split(b"\0")[0].decode() if p[1] == 0x12 else list(data)
            return
        self.v[p[1]:p[1] + p[3]] = p[4:4 + p[3]]


class AmpTest(unittest.TestCase):
    def setUp(self):
        self.dev = FakeDevice()
        quick = mock.patch("amp.time.sleep")  # the fake unit needs no settling time
        quick.start()
        self.addCleanup(quick.stop)
        self.amp = amp.Amp(self.dev)

    def test_set_and_read_back(self):
        r = self.amp.set({"voice": "Plexi", "treble": 55, "response": "EL34",
                          "mod": {"type": "Vibe", "mode": 1}, "delay": {"ms": 380}})
        self.assertTrue(r["verified"])
        self.assertEqual(r["live"]["voice"], "Ampton Plexi")
        self.assertEqual(r["live"]["mod"]["type"], "Vibe")
        self.assertEqual(r["live"]["delay"]["ms"], 380)
        self.assertEqual(self.dev.v[44:46], [380 & 255, 380 >> 8])

    def test_bad_input_sends_nothing(self):
        for bad in ({"treble": 101}, {"treble": True}, {"voice": "nope"}, {"master": 5}, {"volume": 60},
                    {"treble": 40, "reverb": {"shimmer": 3}}):
            with self.assertRaises(ValueError):
                self.amp.set(bad)
        self.assertEqual(self.dev.v[:55], [0] * 55)

    def test_force_allows_volume_jump(self):
        self.assertTrue(self.amp.set({"volume": 60}, force=True)["verified"])

    def test_save_and_restore(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                self.amp.save(7, "NEW", "WRONG", folder=tmp)
            self.assertEqual(self.dev.slots[7], ["OLD", [9] * 60])
            self.dev.v[5] = 42
            r = self.amp.save(7, "NEW", "OLD", folder=tmp)
            self.assertEqual(self.dev.slots[7], ["NEW", self.dev.v[:55] + [0] * 5])
            self.amp.restore(r["old_patch_backup"], 7, "NEW", tmp)
            self.assertEqual(self.dev.slots[7], ["OLD", [9] * 60])

    def test_captures(self):
        nam = [amp.CAPTURE] + [50] * 49 + [1, 0, 0x5C, 0xCB, 5, 0, 0, 0, 0, 0]
        slots = self.dev.slots
        slots[8] = ["NAM", list(nam)]
        self.assertEqual(amp.decode(nam)["capture_id"], 379740)
        self.assertEqual(self.amp.captures(), {379740: [8]})
        self.dev.v = list(nam)
        with self.assertRaises(ValueError):
            self.amp.set({"cabrig": {"cab": "DI"}})
        with tempfile.TemporaryDirectory() as tmp:
            for self.dev.sent in (0, 748130):  # none sent, or a different one: must undo itself
                for write in (lambda: self.amp.save(7, "NEW", "OLD", folder=tmp), lambda: self.amp.copy(8, 7, "NEW", "OLD", folder=tmp)):
                    with self.assertRaisesRegex(RuntimeError, "put back"):
                        write()
                    self.assertEqual(slots[7], ["OLD", [9] * 60])
            self.dev.sent = 379740
            self.assertEqual(self.amp.copy(8, 7, "NEW", "OLD", folder=tmp)["capture_id"], 379740)
            self.dev.sent, self.dev.v[50:] = 748130, [1, 0, 25, 2, 1, 0, 0, 0, 100, 100]  # fresh from Architect
            self.assertEqual(self.amp.save(6, "FRESH", "OLD", folder=tmp)["capture_id"], 748130)
            for write in (lambda: self.amp.copy(5, 8, "NEW", "NAM", folder=tmp),  # would lose the capture
                          lambda: self.amp.save(8, "NEW", "NAM", discard_capture=True, folder=tmp)):
                with self.assertRaises(ValueError):
                    write()
            self.assertEqual(slots[8], ["NAM", nam])
            self.assertTrue(self.amp.rename(8, "RENAMED", "NAM")["verified"])
            self.assertEqual(slots[8], ["RENAMED", nam])
            self.amp.copy(5, 8, "GONE", "RENAMED", discard_capture=True, folder=tmp)
            self.assertEqual(slots[8], ["GONE", [9] * 60])

    def test_default_patches_restore(self):
        path = pathlib.Path(amp.__file__).parent.parent / "patches" / "default-fw1.2.2.json"
        rows = json.loads(path.read_text())["patches"]
        self.assertEqual([p["slot"] for p in rows], list(range(1, 100)))
        with tempfile.TemporaryDirectory() as tmp:
            for p in rows:
                self.assertEqual(amp.decode(list(bytes.fromhex(p["raw"]))), p["settings"])
                self.amp.restore(path, p["slot"], "OLD", folder=tmp)
                self.assertEqual(self.dev.slots[p["slot"]], [p["name"], list(bytes.fromhex(p["raw"]))])

    def test_warns_when_global_cabrig_changes(self):
        self.assertNotIn("warning", self.amp.set({"treble": 10}))
        r = self.amp.set({"cabrig": {"cab": "Artisan 4x12A"}})
        self.assertEqual(r["previous_global_cabrig"]["cab"], "DI")


if __name__ == "__main__":
    unittest.main()
