"""Linux HID transport, using the kernel's hidraw interface."""
import os
import pathlib
import select

from usb_hid import LOST, NOT_FOUND, PID, VID, Transport


def find_paths(vid=VID, pid=PID, sysfs="/sys/class/hidraw"):
    want = f":{vid:08X}:{pid:08X}"
    out = []
    for d in sorted(pathlib.Path(sysfs).glob("hidraw*")):
        try:
            info = (d / "device/uevent").read_text()
        except OSError:
            continue
        if any(x.startswith("HID_ID=") and x.upper().endswith(want) for x in info.splitlines()):
            out.append(f"/dev/{d.name}")
    return out


class Device(Transport):
    def __init__(self):
        self.fd = None
        paths = find_paths()
        if not paths:
            raise RuntimeError(NOT_FOUND)
        try:
            self.fd = os.open(paths[0], os.O_RDWR | os.O_NONBLOCK)
        except PermissionError:
            raise RuntimeError(f"No permission to open {paths[0]}. Install the udev rule from the README, "
                               "then unplug and reconnect the unit.") from None

    def read(self, timeout=0.3):
        if not select.select([self.fd], [], [], max(0, timeout))[0]:
            return None
        try:
            return os.read(self.fd, 64)
        except BlockingIOError:
            return None
        except OSError:
            raise RuntimeError(LOST) from None

    def write(self, payload):
        if len(payload) > 64:
            raise ValueError("report too long")
        try:
            os.write(self.fd, b"\0" + bytes(payload).ljust(64, b"\0"))
        except OSError as e:
            raise RuntimeError(f"USB write failed: {e}") from None

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None
