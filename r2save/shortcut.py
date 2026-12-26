"""A shortcut to the editor on the desktop (Windows). Made through the shell's own IShellLink interface: no helper
script and no other program is started."""
import os
import sys

NAME = "Remnant 2 Save Editor"
SUPPORTED = sys.platform == "win32"


def target():
    """(program, arguments, folder to start in, icon) that start this copy of the editor."""
    if getattr(sys, "frozen", False):
        exe = os.path.abspath(sys.executable)
        return exe, "", os.path.dirname(exe), exe
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    # the Python running now, as it is known to work; the one without a console window
    exe = os.path.abspath(sys.executable)
    quiet = os.path.join(os.path.dirname(exe), "pythonw.exe")
    return (quiet if os.path.exists(quiet) else exe, '"%s"' % os.path.join(root, "Remnant2SaveEditor.pyw"), root,
            os.path.join(root, "r2save", "assets", "icon.ico"))


def _guid(text):
    import ctypes
    import uuid
    return (ctypes.c_ubyte * 16).from_buffer_copy(uuid.UUID(text).bytes_le)


def desktop():
    """The desktop folder of the user, wherever it is (OneDrive moves it)."""
    import ctypes
    out = ctypes.c_wchar_p()
    get = ctypes.windll.shell32.SHGetKnownFolderPath
    get.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
    get.restype = ctypes.HRESULT                    # raises OSError when it fails
    get(_guid("B4BFCC3A-DB2C-424C-B029-7FE99A87C641"), 0, None, ctypes.byref(out))
    try:
        return out.value
    finally:
        ctypes.windll.ole32.CoTaskMemFree(out)


def _call(obj, n, types=(), *args):
    """Call method number n of a COM object."""
    import ctypes
    table = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    return ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *types)(table[n])(obj, *args)


def _release(obj):
    import ctypes
    table = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(table[2])(obj)


def create(folder=None):
    """Create the shortcut, or bring the existing one up to date. Returns its path; raises OSError."""
    import ctypes
    exe, args, start_in, icon = target()
    path = os.path.join(folder or desktop(), NAME + ".lnk")
    ole, text = ctypes.windll.ole32, ctypes.c_wchar_p
    make = ole.CoCreateInstance
    make.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
    make.restype = ctypes.HRESULT
    started = ole.CoInitialize(None) >= 0           # fails when the thread uses COM in another way, which is fine too
    link, file = ctypes.c_void_p(), ctypes.c_void_p()
    try:
        make(_guid("00021401-0000-0000-C000-000000000046"), None, 1, _guid("000214F9-0000-0000-C000-000000000046"),
             ctypes.byref(link))
        _call(link, 20, (text,), exe)
        _call(link, 11, (text,), args)
        _call(link, 9, (text,), start_in)
        _call(link, 7, (text,), NAME)
        _call(link, 17, (text, ctypes.c_int), icon, 0)
        _call(link, 0, (ctypes.c_void_p, ctypes.c_void_p), _guid("0000010B-0000-0000-C000-000000000046"),
              ctypes.byref(file))
        _call(file, 6, (text, ctypes.c_int), path, 1)
    finally:
        for obj in (file, link):
            if obj:
                _release(obj)
        if started:
            ole.CoUninitialize()
    return path
