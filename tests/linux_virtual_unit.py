"""Run as root on Linux: a virtual ID:X Floor through the kernel's uhid driver, driven by the real tool."""
import os
import pathlib
import struct
import sys
import tempfile
import threading
import time

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/blackstar-idx-floor-setup/scripts"))
import amp
import hid_linux

DESC = bytes([
    0x06, 0x00, 0xFF, 0x09, 0x01, 0xA1, 0x01, 0x15, 0x00, 0x26, 0xFF, 0x00, 0x75, 0x08, 0x95, 0x40,
    0x09, 0x02, 0x81, 0x02, 0x09, 0x03, 0x91, 0x02, 0xC0])


class VirtualUnit(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.live = [0] * 58 + [100, 100]
        self.slots = {s: [f"PATCH {s}".encode().ljust(21, b"\0"), bytes(60)] for s in range(1, 100)}
        self.fd = os.open("/dev/uhid", os.O_RDWR)
        os.write(self.fd, struct.pack("<I128s64s64sHHIIII4096s", 11, b"ID:X Floor", b"", b"", len(DESC), 3,
                                      0x27D4, 0x00E2, 0, 0, DESC))

    def reply(self, head, body=b""):
        data = (bytes(head) + bytes(body)).ljust(64, b"\0")
        os.write(self.fd, struct.pack("<IH4096s", 12, 64, data))

    def run(self):
        while True:
            ev = os.read(self.fd, 4380)
            if struct.unpack_from("<I", ev)[0] != 6:  # UHID_OUTPUT
                continue
            size = struct.unpack_from("<H", ev, 4100)[0]
            p = ev[4:4 + size]
            assert size == 65 and p[0] == 0, f"unexpected report: {size} bytes"
            p = p[1:]
            if p[0] == 0x81:
                self.reply([7, 0, 0, 3, 1, 2, 2])
                self.reply([8, 0, 0, 42], bytes(42))
                self.reply([3, 0, 0, 60], bytes(self.live))
            elif p[0] == 3:
                self.live[p[1]:p[1] + p[3]] = p[4:4 + p[3]]
                self.reply(p)
            elif p[0] == 2 and p[1] in (0x14, 0x15):
                body = self.slots[p[2]][p[1] - 0x14]
                self.reply([2, p[1], p[2], len(body)], body)
            elif p[0] == 2 and p[1] in (0x12, 0x13):
                self.slots[p[2]][p[1] - 0x12] = p[4:4 + p[3]]
            elif p[0] == 2 and p[1] == 0x11:
                self.live[:55] = self.slots[p[2]][1][:55]
                self.reply([2, 0x16, p[2], 60], self.slots[p[2]][1])


unit = VirtualUnit()
unit.start()
for _ in range(50):
    if hid_linux.find_paths():
        break
    time.sleep(0.1)
time.sleep(0.3)
with amp.Amp() as a, tempfile.TemporaryDirectory() as tmp:
    assert a.info()["firmware"] == "1.2.2"
    assert len(a.patches()) == 99
    assert a.set({"voice": "Plexi", "treble": 55, "delay": {"ms": 380}})["verified"]
    saved = a.save(84, "CI TEST", "PATCH 84", folder=tmp)
    assert a.load(1)["name"] == "PATCH 1" and a.live()[5] == 0
    assert a.load(84)["name"] == "CI TEST" and a.live()[5] == 55
    a.restore(saved["old_patch_backup"], 84, "CI TEST", folder=tmp)
    assert a.patch(84) == ("PATCH 84", [0] * 60)
print("virtual unit: read, set, save, load and restore all passed")
