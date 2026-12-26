"""One system-wide key (Windows): pressing it counts even while the game is in front.

RegisterHotKey asks Windows to report this single key. No keyboard hook is installed and no other key is ever seen."""
import sys
import threading

# F10 opens menus and F12 belongs to debuggers and Steam screenshots
KEYS = {"F6": 0x75, "F7": 0x76, "F8": 0x77, "F9": 0x78, "F11": 0x7A, "Insert": 0x2D}
WM_HOTKEY, WM_QUIT, MOD_NOREPEAT = 0x312, 0x12, 0x4000


class HotKey:
    """start(code) -> True if Windows gave us the key; take() -> how often it was pressed since the last call."""

    def __init__(self):
        self.code, self._thread, self._tid, self._n, self._lock = None, None, None, 0, threading.Lock()

    def start(self, code):
        self.stop()
        if sys.platform != "win32":
            return False
        ready, ok = threading.Event(), []
        self._thread = threading.Thread(target=self._run, args=(code, ready, ok), daemon=True)
        self._thread.start()
        ready.wait(2)
        if ok:
            self.code = code
        return bool(ok)

    def _run(self, code, ready, ok):
        import ctypes
        from ctypes import wintypes
        u, msg = ctypes.windll.user32, wintypes.MSG()
        u.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)            # gives this thread its message queue
        self._tid = ctypes.windll.kernel32.GetCurrentThreadId()
        got = u.RegisterHotKey(None, 1, MOD_NOREPEAT, code)
        if got:
            ok.append(True)
        ready.set()
        if not got:
            return
        while u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == WM_HOTKEY:
                with self._lock:
                    self._n += 1
        u.UnregisterHotKey(None, 1)

    def stop(self):
        if self.code is not None:
            import ctypes
            ctypes.windll.user32.PostThreadMessageW(self._tid, WM_QUIT, 0, 0)
            self._thread.join(2)
        self.code = self._thread = self._tid = None
        self.take()

    def take(self):
        with self._lock:
            n, self._n = self._n, 0
        return n
