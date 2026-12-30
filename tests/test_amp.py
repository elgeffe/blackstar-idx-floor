import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/blackstar-idx-floor-setup/scripts"))
import amp


class FakeDevice:
    """Behaves like the unit for state reads and live writes."""

    def __init__(self):
        self.v, self.q, self.slots = [0] * 58 + [100, 100], [], {7: ["OLD", [9] * 60]}

    def request(self, payload, match):
        if payload[0] == 2:
            name, vals = self.slots[payload[2]]
            body = name.encode().ljust(21, b"\0") if payload[1] == 0x14 else bytes(vals)
            return bytes([2, payload[1], payload[2], len(body)]) + body
        self.q = [bytes([3, 0, 0, 60, *self.v])]
        return bytes([7, 0, 0, 3, 1, 2, 2])

    def read(self, timeout=0):
        return self.q.pop(0) if self.q else None

    def write(self, p):
        if p[0] == 2:
            data = bytes(p[4:4 + p[3]])
            self.slots[p[2]][p[1] - 0x12] = data.split(b"\0")[0].decode() if p[1] == 0x12 else list(data)
            return
        self.v[p[1]:p[1] + p[3]] = p[4:4 + p[3]]


class AmpTest(unittest.TestCase):
    def setUp(self):
        self.dev = FakeDevice()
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
                self.amp.save(7, "NEW", "WRONG", tmp)
            self.assertEqual(self.dev.slots[7], ["OLD", [9] * 60])
            self.dev.v[5] = 42
            r = self.amp.save(7, "NEW", "OLD", tmp)
            self.assertEqual(self.dev.slots[7], ["NEW", self.dev.v[:55] + [0] * 5])
            self.amp.restore(r["old_patch_backup"], 7, "NEW", tmp)
            self.assertEqual(self.dev.slots[7], ["OLD", [9] * 60])

    def test_refuses_to_save_possible_capture(self):
        for i, value in ((0, amp.CAPTURE), (55, 1)):
            self.dev.v = [0] * 58 + [100, 100]
            self.dev.v[i] = value
            with self.assertRaises(ValueError):
                self.amp.save(7, "NEW", "OLD")
        self.assertEqual(amp.decode([amp.CAPTURE] + [0] * 59)["voice"], "NAM capture (probable)")
        self.assertEqual(self.dev.slots[7][0], "OLD")


if __name__ == "__main__":
    unittest.main()
