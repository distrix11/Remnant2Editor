"""PlayStation pads read straight from the device (Windows). Opened for reading only and shared, so the game and Steam
keep working with the pad; nothing is ever sent to it."""
import re

DUALSENSE, DUALSHOCK = (0x0CE6, 0x0DF2), (0x05C4, 0x09CC)
_ID = re.compile(r"vid(?:_|&0002)054c[&_]pid[&_]([0-9a-f]{4})")      # by cable, by Bluetooth
PENDING = 997


def sony_id(path):
    """The product number of a pad we know in the name of a device, or None."""
    m = _ID.search(path.lower())
    pid = int(m.group(1), 16) if m else None
    return pid if pid in DUALSENSE + DUALSHOCK else None


def decode(pid, r):
    """(L3, R3, right stick x, y) of one report, None if it is not about the sticks and buttons."""
    if len(r) < 10:
        return None
    if r[0] == 0x01:                            # by cable, or the short report by Bluetooth
        sticks, buttons = 1, 9 if pid in DUALSENSE and len(r) == 64 else 6
    elif r[0] == 0x31 and pid in DUALSENSE:     # the long reports by Bluetooth
        sticks, buttons = 2, 10
    elif r[0] == 0x11 and pid in DUALSHOCK:
        sticks, buttons = 3, 8
    else:
        return None
    if len(r) <= buttons:
        return None
    b = r[buttons]
    return bool(b & 0x40), bool(b & 0x80), r[sticks + 2] / 127.5 - 1, r[sticks + 3] / 127.5 - 1


def _api():
    import ctypes
    from ctypes import wintypes as w
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    H, P = ctypes.c_void_p, ctypes.c_void_p
    k.CreateFileW.argtypes, k.CreateFileW.restype = [w.LPCWSTR, w.DWORD, w.DWORD, P, w.DWORD, w.DWORD, H], H
    k.CreateEventW.argtypes, k.CreateEventW.restype = [P, w.BOOL, w.BOOL, w.LPCWSTR], H
    k.ReadFile.argtypes = [H, P, w.DWORD, P, P]
    k.GetOverlappedResult.argtypes = [H, P, P, w.BOOL]
    k.CancelIoEx.argtypes, k.CloseHandle.argtypes = [H, P], [H]
    return ctypes, w, k


def find():
    """[(path, product number)] of the connected pads."""
    ctypes, w, _k = _api()
    hid, sa = ctypes.WinDLL("hid"), ctypes.WinDLL("setupapi")

    class Guid(ctypes.Structure):
        _fields_ = [("a", w.DWORD), ("b", w.WORD), ("c", w.WORD), ("d", ctypes.c_ubyte * 8)]

    class Interface(ctypes.Structure):
        _fields_ = [("size", w.DWORD), ("guid", Guid), ("flags", w.DWORD), ("reserved", ctypes.c_void_p)]

    class Detail(ctypes.Structure):
        _fields_ = [("size", w.DWORD), ("path", w.WCHAR * 1024)]
    P = ctypes.c_void_p
    sa.SetupDiGetClassDevsW.argtypes, sa.SetupDiGetClassDevsW.restype = [P, P, P, w.DWORD], P
    sa.SetupDiEnumDeviceInterfaces.argtypes = [P, P, P, w.DWORD, P]
    sa.SetupDiGetDeviceInterfaceDetailW.argtypes = [P, P, P, w.DWORD, P, P]
    sa.SetupDiDestroyDeviceInfoList.argtypes = [P]
    guid, out, n = Guid(), [], 0
    hid.HidD_GetHidGuid(ctypes.byref(guid))
    devices = sa.SetupDiGetClassDevsW(ctypes.byref(guid), None, None, 0x12)     # present, with an interface
    if devices in (None, P(-1).value):
        return []
    try:
        one = Interface(ctypes.sizeof(Interface))
        while sa.SetupDiEnumDeviceInterfaces(devices, None, ctypes.byref(guid), n, ctypes.byref(one)):
            n += 1
            d = Detail(8 if ctypes.sizeof(P) == 8 else 6)
            if sa.SetupDiGetDeviceInterfaceDetailW(devices, ctypes.byref(one), ctypes.byref(d), ctypes.sizeof(d),
                                                   None, None) and sony_id(d.path):
                out.append((d.path, sony_id(d.path)))
    finally:
        sa.SetupDiDestroyDeviceInfoList(devices)
    return out


class HidPad:
    """read() -> the newest state, None when the pad is gone. Never waits for the pad."""

    def __init__(self, path, pid):
        ctypes, w, k = self._ctypes, _w, self._k = _api()
        P = ctypes.c_void_p

        class Overlapped(ctypes.Structure):
            _fields_ = [("a", P), ("b", P), ("offset", w.DWORD), ("high", w.DWORD), ("event", P)]
        self.path, self._pid, self._state, self._waiting = path, pid, (False, False, 0.0, 0.0), False
        self._event, self._n = None, w.DWORD()
        # reading, shared with everyone, without waiting
        self._h = k.CreateFileW(path, 0x80000000, 3, None, 3, 0x40000000, None)
        if self._h in (None, P(-1).value):
            self._h = None
            raise OSError("cannot open the gamepad")
        self._size = self._report_size(w)
        if not self._size:
            self.close()
            raise OSError("not a gamepad")
        self._event = k.CreateEventW(None, True, False, None)
        self._buf, self._ov = (ctypes.c_ubyte * self._size)(), Overlapped()

    def _report_size(self, w):
        ctypes = self._ctypes
        hid, data, caps = ctypes.WinDLL("hid"), ctypes.c_void_p(), (w.USHORT * 64)()
        hid.HidD_GetPreparsedData.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        hid.HidP_GetCaps.argtypes = hid.HidD_GetPreparsedData.argtypes
        hid.HidD_FreePreparsedData.argtypes = [ctypes.c_void_p]
        hid.HidD_SetNumInputBuffers.argtypes = [ctypes.c_void_p, w.ULONG]
        if not hid.HidD_GetPreparsedData(self._h, ctypes.byref(data)):
            return 0
        hid.HidP_GetCaps(data, caps)
        hid.HidD_FreePreparsedData(data)
        hid.HidD_SetNumInputBuffers(self._h, 2)                 # only the newest reports are of interest
        return caps[2] if (caps[1], caps[0]) == (1, 5) else 0   # usage page 1, usage 5: a gamepad

    def read(self):
        c, k = self._ctypes, self._k
        for _ in range(8):
            if not self._waiting:
                self._ov.event = self._event
                if not k.ReadFile(self._h, self._buf, self._size, None, c.byref(self._ov)) and \
                        c.get_last_error() != PENDING:
                    return None
                self._waiting = True
            if not k.GetOverlappedResult(self._h, c.byref(self._ov), c.byref(self._n), False):
                return self._state if c.get_last_error() == 996 else None       # 996: nothing new yet
            self._waiting = False
            self._state = decode(self._pid, bytes(self._buf[:self._n.value])) or self._state
        return self._state

    def close(self):
        c, k = self._ctypes, self._k
        if self._h is None:
            return
        if self._waiting:                                       # Windows must not write into freed memory
            k.CancelIoEx(self._h, c.byref(self._ov))
            k.GetOverlappedResult(self._h, c.byref(self._ov), c.byref(self._n), True)
            self._waiting = False
        k.CloseHandle(self._h)
        if self._event:
            k.CloseHandle(self._event)
        self._h = None
