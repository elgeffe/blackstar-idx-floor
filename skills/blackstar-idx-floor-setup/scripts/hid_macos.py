"""macOS HID transport, using IOKit through ctypes."""
import collections
import ctypes as C
import time

from usb_hid import LOST, NOT_FOUND, PID, VID, Transport

_cf = C.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
_io = C.CDLL("/System/Library/Frameworks/IOKit.framework/IOKit")
_ptr, _idx = C.c_void_p, C.c_long
_CALLBACK = C.CFUNCTYPE(None, _ptr, C.c_int32, _ptr, C.c_uint32, C.c_uint32, C.POINTER(C.c_uint8), _idx)


def _sig(lib, name, res, *args):
    f = getattr(lib, name)
    f.restype, f.argtypes = res, list(args)
    return f


_release = _sig(_cf, "CFRelease", None, _ptr)
_string = _sig(_cf, "CFStringCreateWithCString", _ptr, _ptr, C.c_char_p, C.c_uint32)
_set_count = _sig(_cf, "CFSetGetCount", _idx, _ptr)
_set_values = _sig(_cf, "CFSetGetValues", None, _ptr, C.POINTER(_ptr))
_number = _sig(_cf, "CFNumberGetValue", C.c_ubyte, _ptr, _idx, _ptr)
_loop = _sig(_cf, "CFRunLoopGetCurrent", _ptr)
_run = _sig(_cf, "CFRunLoopRunInMode", C.c_int32, _ptr, C.c_double, C.c_ubyte)
_mgr_create = _sig(_io, "IOHIDManagerCreate", _ptr, _ptr, C.c_uint32)
_mgr_match = _sig(_io, "IOHIDManagerSetDeviceMatching", None, _ptr, _ptr)
_mgr_devices = _sig(_io, "IOHIDManagerCopyDevices", _ptr, _ptr)
_property = _sig(_io, "IOHIDDeviceGetProperty", _ptr, _ptr, _ptr)
_open = _sig(_io, "IOHIDDeviceOpen", C.c_int32, _ptr, C.c_uint32)
_close = _sig(_io, "IOHIDDeviceClose", C.c_int32, _ptr, C.c_uint32)
_schedule = _sig(_io, "IOHIDDeviceScheduleWithRunLoop", None, _ptr, _ptr, _ptr)
_unschedule = _sig(_io, "IOHIDDeviceUnscheduleFromRunLoop", None, _ptr, _ptr, _ptr)
_on_report = _sig(_io, "IOHIDDeviceRegisterInputReportCallback", None, _ptr, _ptr, _idx, _ptr, _ptr)
_send = _sig(_io, "IOHIDDeviceSetReport", C.c_int32, _ptr, C.c_uint32, _idx, C.c_char_p, _idx)
_MODE = _ptr.in_dll(_cf, "kCFRunLoopDefaultMode")


def _int_property(dev, name):
    key = _string(None, name, 0x08000100)
    try:
        ref, value = _property(dev, key), C.c_int32(-1)
        if ref:
            _number(ref, 3, C.byref(value))
        return value.value
    finally:
        _release(key)


def devices(manager):
    """-> (CFSet or None, [(device, vid, pid)]). The caller releases the set."""
    _mgr_match(manager, None)
    found = _mgr_devices(manager)
    if not found:
        return None, []
    refs = (_ptr * _set_count(found))()
    _set_values(found, refs)
    return found, [(d, _int_property(d, b"VendorID"), _int_property(d, b"ProductID")) for d in refs]


class Device(Transport):
    def __init__(self):
        self.dev, self.set = None, None
        self.manager = _mgr_create(None, 0)
        self.set, found = devices(self.manager)
        dev = next((d for d, v, p in found if (v, p) == (VID, PID)), None)
        if dev is None:
            self.close()
            raise RuntimeError(NOT_FOUND)
        err = _open(dev, 0)
        if err:
            self.close()
            raise RuntimeError(f"macOS refused to open the ID:X Floor (IOKit error {err & 0xFFFFFFFF:#x})")
        self.dev = dev
        self.queue = collections.deque()
        self.buf = (C.c_uint8 * 64)()
        # Keep a reference: ctypes callbacks are freed when collected
        self.callback = _CALLBACK(lambda ctx, res, sender, kind, rid, data, n: self.queue.append(bytes(data[:n])))
        self.loop = _loop()
        _on_report(dev, self.buf, 64, C.cast(self.callback, _ptr), None)
        _schedule(dev, self.loop, _MODE)

    def read(self, timeout=0.3):
        end = time.monotonic() + max(0, timeout)
        while not self.queue:
            left = max(0, end - time.monotonic())
            if _run(_MODE, left, 1) == 1:  # no sources left: the unit was unplugged
                raise RuntimeError(LOST)
            if not self.queue and time.monotonic() >= end:
                return None
        return self.queue.popleft()

    def write(self, payload):
        if len(payload) > 64:
            raise ValueError("report too long")
        err = _send(self.dev, 1, 0, bytes(payload).ljust(64, b"\0"), 64)
        if err:
            raise RuntimeError(f"USB write failed (IOKit error {err & 0xFFFFFFFF:#x})")

    def close(self):
        if self.dev:
            _on_report(self.dev, self.buf, 64, None, None)
            _unschedule(self.dev, self.loop, _MODE)
            _close(self.dev, 0)
            self.dev = None
        for name in ("set", "manager"):
            if getattr(self, name, None):
                _release(getattr(self, name))
                setattr(self, name, None)
