"""System-wide keys (Windows): pressing one counts even while the game is in front.

RegisterHotKey asks Windows to report exactly these keys. No keyboard hook is installed and no other key is ever seen."""
import sys
import threading

# F10 opens menus and F12 belongs to debuggers and Steam screenshots
KEYS = {"F6": 0x75, "F7": 0x76, "F8": 0x77, "F9": 0x78, "F11": 0x7A, "Insert": 0x2D}
LEFT, UP, RIGHT, DOWN, END = 0x25, 0x26, 0x27, 0x28, 0x23
WM_HOTKEY, WM_QUIT, MOD_NOREPEAT = 0x312, 0x12, 0x4000


class HotKeys:
    """start([codes]) -> the codes Windows gave us; take() -> the keys pressed since the last call, in order."""

    def __init__(self):
        self.codes, self._thread, self._tid, self._pressed, self._lock = (), None, None, [], threading.Lock()

    def start(self, codes):
        self.stop()
        if sys.platform != "win32" or not codes:
            return ()
        ready, got = threading.Event(), []
        self._thread = threading.Thread(target=self._run, args=(tuple(codes), ready, got), daemon=True)
        self._thread.start()
        ready.wait(2)
        self.codes = tuple(got)
        return self.codes

    def _run(self, codes, ready, got):
        import ctypes
        from ctypes import wintypes
        u, msg = ctypes.windll.user32, wintypes.MSG()
        u.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)            # gives this thread its message queue
        self._tid = ctypes.windll.kernel32.GetCurrentThreadId()
        # holding up or down scrolls, the others count once per press
        got += [c for c in codes if u.RegisterHotKey(None, c, 0 if c in (UP, DOWN) else MOD_NOREPEAT, c)]
        mine = tuple(got)
        ready.set()
        if not mine:
            return
        while u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == WM_HOTKEY:
                with self._lock:
                    self._pressed.append(int(msg.wParam))
        for c in mine:
            u.UnregisterHotKey(None, c)

    def stop(self):
        if self.codes:
            import ctypes
            ctypes.windll.user32.PostThreadMessageW(self._tid, WM_QUIT, 0, 0)
            self._thread.join(2)
        self.codes, self._thread, self._tid = (), None, None
        self.take()

    def take(self):
        with self._lock:
            pressed, self._pressed = self._pressed, []
        return pressed


class FrontProgram:
    """Is one of these programs in front? Asks Windows for the name again only when another window comes forward."""

    def __init__(self, exes):
        self._exes, self._hwnd, self._is = {e.lower() for e in exes}, None, False

    def __call__(self):
        if sys.platform != "win32":
            return False
        import ctypes
        u = ctypes.windll.user32
        u.GetForegroundWindow.restype = ctypes.c_void_p
        hwnd = u.GetForegroundWindow()
        if hwnd != self._hwnd:
            self._hwnd, self._is = hwnd, bool(hwnd) and self._name(hwnd).lower() in self._exes
        return self._is

    def rect(self):
        """(left, top, right, bottom) of the window in front."""
        import ctypes
        from ctypes import wintypes
        r = wintypes.RECT()
        ctypes.windll.user32.GetWindowRect(ctypes.c_void_p(self._hwnd), ctypes.byref(r))
        return r.left, r.top, r.right, r.bottom

    @staticmethod
    def _name(hwnd):
        import ctypes
        from ctypes import wintypes
        k = ctypes.windll.kernel32
        k.OpenProcess.restype = ctypes.c_void_p
        pid = wintypes.DWORD()
        ctypes.windll.user32.GetWindowThreadProcessId(ctypes.c_void_p(hwnd), ctypes.byref(pid))
        h = k.OpenProcess(0x1000, False, pid.value)                 # may ask for the name and nothing else
        if not h:
            return ""
        buf, n = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
        ok = k.QueryFullProcessImageNameW(ctypes.c_void_p(h), 0, buf, ctypes.byref(n))
        k.CloseHandle(ctypes.c_void_p(h))
        return buf.value.rsplit("\\", 1)[-1] if ok else ""
