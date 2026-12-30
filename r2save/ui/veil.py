"""A picture of a part of the window that lies over it and fades away: the old page dissolves into the new one.

Tk has no transparency for widgets, so on Windows this is a small layered window of its own. It takes no clicks and no
focus. Elsewhere, or if anything goes wrong, there is simply no fade."""
import ctypes
import sys

STYLE_EX = 0x00080000 | 0x00000020 | 0x08000000 | 0x00000080    # layered, click-through, never active, no taskbar
WS_POPUP, SW_SHOWNOACTIVATE, SRCCOPY, ULW_ALPHA = 0x80000000, 4, 0x00CC0020, 2


class _Point(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class _Blend(ctypes.Structure):
    _fields_ = [("op", ctypes.c_ubyte), ("flags", ctypes.c_ubyte), ("alpha", ctypes.c_ubyte), ("format", ctypes.c_ubyte)]


_api = None


def _load():
    global _api
    if _api is None:
        u, g = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")       # own copies: the types below stay in here
        p, i, d = ctypes.c_void_p, ctypes.c_int, ctypes.c_uint32
        for f, res, args in ((u.GetDC, p, [p]), (u.ReleaseDC, i, [p, p]), (u.DestroyWindow, i, [p]), (u.ShowWindow, i, [p, i]),
                             (u.GetAncestor, p, [p, d]), (u.CreateWindowExW, p, [
                                 d, ctypes.c_wchar_p, ctypes.c_wchar_p, d, i, i, i, i, p, p, p, p]),
                             (u.UpdateLayeredWindow, i, [p, p, p, p, p, p, d, p, d]),
                             (g.CreateCompatibleDC, p, [p]), (g.CreateCompatibleBitmap, p, [p, i, i]),
                             (g.SelectObject, p, [p, p]), (g.DeleteObject, i, [p]), (g.DeleteDC, i, [p]),
                             (g.BitBlt, i, [p, i, i, i, i, p, i, i, d])):
            f.restype, f.argtypes = res, args
        _api = u, g
    return _api


class Veil:
    """Covers `widget` with what is on the screen there now. Raises OSError when that does not work."""

    def __init__(self, widget):
        if sys.platform != "win32":
            raise OSError("only on Windows")
        self.window = self.dc = self.bitmap = self._old = None
        u, g = self.u, self.g = _load()
        w, h = widget.winfo_width(), widget.winfo_height()
        x, y = widget.winfo_rootx(), widget.winfo_rooty()
        self.size, self.zero = _Point(w, h), _Point(0, 0)
        screen = u.GetDC(None)
        try:
            self.dc, self.bitmap = g.CreateCompatibleDC(screen), g.CreateCompatibleBitmap(screen, w, h)
            self._old = g.SelectObject(self.dc, self.bitmap)
            # from the screen and not from the window: also right in the middle of another fade
            if not self.bitmap or not g.BitBlt(self.dc, 0, 0, w, h, screen, x, y, SRCCOPY):
                raise OSError("no picture")
            owner = u.GetAncestor(widget.winfo_id(), 2)                 # stays above it and goes with it
            self.window = u.CreateWindowExW(STYLE_EX, "Static", None, WS_POPUP, x, y, w, h, owner, None, None, None)
            if not self.window or not self.fade(1.0):
                raise OSError("no window")
            u.ShowWindow(self.window, SW_SHOWNOACTIVATE)
        except OSError:
            self.close()
            raise
        finally:
            u.ReleaseDC(None, screen)

    def fade(self, opacity):
        if self.window is None:
            return 0
        blend = _Blend(0, 0, int(round(255 * min(1.0, max(0.0, opacity)))), 0)
        return self.u.UpdateLayeredWindow(self.window, None, None, ctypes.byref(self.size), self.dc,
                                          ctypes.byref(self.zero), 0, ctypes.byref(blend), ULW_ALPHA)

    def close(self):
        if self.window:
            self.u.DestroyWindow(self.window)
        if self.dc:
            self.g.SelectObject(self.dc, self._old)
            self.g.DeleteDC(self.dc)
        if self.bitmap:
            self.g.DeleteObject(self.bitmap)
        self.window = self.dc = self.bitmap = None
