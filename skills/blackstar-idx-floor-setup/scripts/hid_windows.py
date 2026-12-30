"""Windows HID transport."""
import ctypes as C
import ctypes.wintypes as W
import re
import winreg

from usb_hid import LOST, NOT_FOUND, PID, VID, Transport

HID_GUID = "{4d1e55b2-f16f-11cf-88cb-001111000030}"
_k = C.WinDLL("kernel32", use_last_error=True)


class _OV(C.Structure):
    _fields_ = [("a", C.c_void_p), ("b", C.c_void_p), ("o", W.DWORD), ("oh", W.DWORD), ("hEvent", W.HANDLE)]


_k.CreateFileW.restype = W.HANDLE
_k.CreateFileW.argtypes = [W.LPCWSTR, W.DWORD, W.DWORD, C.c_void_p, W.DWORD, W.DWORD, W.HANDLE]
_k.CreateEventW.restype = W.HANDLE
_k.CreateEventW.argtypes = [C.c_void_p, W.BOOL, W.BOOL, W.LPCWSTR]
for _f in (_k.ReadFile, _k.WriteFile):
    _f.argtypes = [W.HANDLE, C.c_void_p, W.DWORD, C.c_void_p, C.POINTER(_OV)]
_k.GetOverlappedResult.argtypes = [W.HANDLE, C.POINTER(_OV), C.POINTER(W.DWORD), W.BOOL]
_k.WaitForSingleObject.argtypes = [W.HANDLE, W.DWORD]
_k.ResetEvent.argtypes = [W.HANDLE]
_k.CancelIoEx.argtypes = [W.HANDLE, C.c_void_p]
_k.CloseHandle.argtypes = [W.HANDLE]


def find_paths(vid=VID, pid=PID):
    want = f"vid_{vid:04x}&pid_{pid:04x}"
    base = rf"SYSTEM\CurrentControlSet\Control\DeviceClasses\{HID_GUID}"
    out = []
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base) as key:
        for i in range(winreg.QueryInfoKey(key)[0]):
            name = winreg.EnumKey(key, i)
            if want in name.lower():
                out.append("\\\\?\\" + re.sub(r"^##\?#", "", name))
    return out


class Device(Transport):
    """Shared-access handle, so Architect can stay open at the same time."""

    def __init__(self):
        self.h = None
        for p in find_paths():
            h = _k.CreateFileW(p, 0xC0000000, 3, None, 3, 0x40000000, None)
            if h not in (None, C.c_void_p(-1).value):
                self.h = h
                break
        if self.h is None:
            raise RuntimeError(NOT_FOUND)
        self.buf = C.create_string_buffer(65)
        self.rov = _OV()
        self.rov.hEvent = _k.CreateEventW(None, True, False, None)
        self._arm()

    def _arm(self):
        _k.ResetEvent(self.rov.hEvent)
        if not _k.ReadFile(self.h, self.buf, 65, None, C.byref(self.rov)) and C.get_last_error() != 997:
            raise RuntimeError(LOST)

    def read(self, timeout=0.3):
        if _k.WaitForSingleObject(self.rov.hEvent, max(0, int(timeout * 1000))) != 0:
            return None
        n = W.DWORD()
        if not _k.GetOverlappedResult(self.h, C.byref(self.rov), C.byref(n), False):
            raise RuntimeError(LOST)
        data = self.buf.raw[1:n.value]
        self._arm()
        return data

    def write(self, payload):
        if len(payload) > 64:
            raise ValueError("report too long")
        ov = _OV()
        ov.hEvent = _k.CreateEventW(None, True, False, None)
        try:
            n = W.DWORD()
            ok = _k.WriteFile(self.h, b"\0" + bytes(payload).ljust(64, b"\0"), 65, None, C.byref(ov))
            if not ok and C.get_last_error() != 997:
                raise RuntimeError(f"USB write failed: {C.WinError(C.get_last_error())}")
            if not _k.GetOverlappedResult(self.h, C.byref(ov), C.byref(n), True):
                raise RuntimeError(f"USB write failed: {C.WinError(C.get_last_error())}")
        finally:
            _k.CloseHandle(ov.hEvent)

    def close(self):
        if self.h:
            _k.CancelIoEx(self.h, None)
            _k.CloseHandle(self.h)
            _k.CloseHandle(self.rov.hEvent)
            self.h = None
