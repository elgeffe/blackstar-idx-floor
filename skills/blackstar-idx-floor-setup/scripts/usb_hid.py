"""USB HID access to the Blackstar ID:X Floor on Windows, macOS and Linux. Standard library only.

Each platform module provides Device with read(timeout) -> 64 bytes or None, write(payload) and close().
"""
import sys
import time

VID, PID = 0x27D4, 0x00E2
NOT_FOUND = "ID:X Floor not found. Is it powered on and connected by USB?"
LOST = "Lost connection to the ID:X Floor"


class Transport:
    def request(self, payload, match, timeout=1.0):
        """Send, then return the first report starting with `match`."""
        while self.read(0):
            pass
        self.write(payload)
        end = time.time() + timeout
        while time.time() < end:
            r = self.read(end - time.time())
            if r and r.startswith(bytes(match)):
                return r
        raise TimeoutError(f"no reply to {bytes(payload).hex(' ')}")

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


def open_device():
    if sys.platform == "win32":
        from hid_windows import Device
    elif sys.platform == "darwin":
        from hid_macos import Device
    elif sys.platform.startswith("linux"):
        from hid_linux import Device
    else:
        raise RuntimeError(f"unsupported system: {sys.platform}")
    return Device()
