"""Reading a gamepad while the game is in front (Windows): Xbox pads through XInput, PlayStation pads through the
joystick functions of Windows. It only looks: nothing is sent to the pad or the game, and the game sees every press too.
That is why each command starts with holding the left stick down (L3), which does no harm in the game."""
import sys
import threading
import time

HOLD = 0.5                      # seconds L3 + R3 have to be held to open or close the window
FIRST, NEXT = 0.35, 0.12        # holding the stick up or down scrolls
ON, OFF = 0.6, 0.4              # how far the stick has to be tilted, and to come back
SCAN = 3                        # seconds between looking for a new pad
SONY = 0x054C


class Moves:
    """step(time, L3, R3, right stick x, y) -> commands: toggle, mark, up, down, left, right. y points down."""

    def __init__(self):
        self._armed = False                     # buttons that were down from the start do not count
        self._both = self._r3 = None            # since when L3 + R3 and R3 are held
        self._dir, self._again = None, 0

    def step(self, now, l3, r3, x, y):
        if not self._armed:
            self._armed = not l3 and not r3
            return []
        if not l3:
            self._both = self._r3 = self._dir = None
            return []
        if r3:
            self._dir = None                    # pressing the stick always tilts it a little
            self._r3 = self._r3 or now
            self._both = self._both or now
            if now - self._both >= HOLD:
                self._armed, self._both, self._r3 = False, None, None
                return ["toggle"]
            return []
        if self._r3 is not None:
            self._both = self._r3 = None
            self._dir = "wait"                  # and it is still tilted when it is let go
            return ["mark"]
        far = max(abs(x), abs(y))
        if far < OFF:
            self._dir = None
            return []
        if self._dir == "wait" or far < ON:
            return []
        want = ("down" if y > 0 else "up") if abs(y) >= abs(x) else ("right" if x > 0 else "left")
        if want != self._dir:
            self._dir, self._again = want, now + FIRST
            return [want]
        if want in ("up", "down") and now >= self._again:
            self._again = now + NEXT
            return [want]
        return []


class Pads:
    """read() -> [(L3, R3, right stick x, y)] of the connected pads."""

    def __init__(self):
        import ctypes
        from ctypes import wintypes as w
        self._c = ctypes

        class Pos(ctypes.Structure):
            _fields_ = [(n, w.DWORD) for n in ("size", "flags", "x", "y", "z", "r", "u", "v", "buttons", "number",
                                               "pov", "res1", "res2")]

        class XState(ctypes.Structure):
            _fields_ = [("packet", w.DWORD), ("buttons", w.WORD), ("lt", ctypes.c_ubyte), ("rt", ctypes.c_ubyte),
                        ("lx", ctypes.c_short), ("ly", ctypes.c_short), ("rx", ctypes.c_short), ("ry", ctypes.c_short)]
        self._Pos, self._XState = Pos, XState
        self._mm, self._xi = ctypes.WinDLL("winmm"), None
        for name in ("xinput1_4", "xinput9_1_0"):
            try:
                self._xi = ctypes.WinDLL(name)
                break
            except OSError:
                pass
        self._joy, self._x, self._next = [], [], 0

    def _scan(self):
        c = self._c
        if self._xi is not None:
            s = self._XState()
            self._x = [i for i in range(4) if self._xi.XInputGetState(i, c.byref(s)) == 0]
        if not self._joy:
            caps = (c.c_ushort * 364)()                         # JOYCAPSW: the first two words are maker and product
            for i in range(self._mm.joyGetNumDevs()):
                if self._mm.joyGetDevCapsW(i, caps, c.sizeof(caps)) == 0 and caps[0] == SONY and self._sony(i):
                    self._joy.append(i)

    def _sony(self, i):
        s = self._Pos(self._c.sizeof(self._Pos), 0xFF)
        if self._mm.joyGetPosEx(i, self._c.byref(s)) != 0:
            return None
        return bool(s.buttons & 0x400), bool(s.buttons & 0x800), s.z / 32767.5 - 1, s.r / 32767.5 - 1

    def _xbox(self, i):
        s = self._XState()
        if self._xi.XInputGetState(i, self._c.byref(s)) != 0:
            return None
        return bool(s.buttons & 0x40), bool(s.buttons & 0x80), s.rx / 32768, -s.ry / 32768

    def read(self):
        now = time.monotonic()
        if now >= self._next:
            self._scan()
            self._next = time.monotonic() + SCAN
        out = []
        for ids, get in ((self._joy, self._sony), (self._x, self._xbox)):
            for i in list(ids):
                got = get(i)
                if got is None:
                    ids.remove(i)                               # unplugged
                else:
                    out.append(got)
        return out


def connected():
    """Is there a pad we can read right now?"""
    try:
        return sys.platform == "win32" and bool(Pads().read())
    except (OSError, AttributeError):
        return False


class PadKeys:
    """start(), stop(), take() -> the commands since the last call."""

    def __init__(self, pads=Pads):
        self._pads, self._thread, self._stop, self._got, self._lock = pads, None, None, [], threading.Lock()

    @property
    def running(self):
        return self._thread is not None

    def start(self):
        if self.running or sys.platform != "win32":
            return
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, args=(self._stop,), daemon=True)
        self._thread.start()

    def _run(self, stop):
        try:
            pads, moves = self._pads(), Moves()
            while not stop.wait(0.016):
                states = pads.read()
                # Steam can show one pad twice, as itself and as an Xbox pad: take them together
                l3, r3 = any(s[0] for s in states), any(s[1] for s in states)
                x, y = (max((s[n] for s in states), key=abs, default=0) for n in (2, 3))
                got = moves.step(time.monotonic(), l3, r3, x, y)
                if got and not stop.is_set():
                    with self._lock:
                        self._got += got
        except (OSError, AttributeError):                       # no such function in this Windows
            pass

    def stop(self):
        if self.running:
            self._stop.set()
            self._thread = None
        self.take()

    def take(self):
        with self._lock:
            got, self._got = self._got, []
        return got
