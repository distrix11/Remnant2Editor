"""The desktop shortcut: created in a temporary folder and read back (Windows only)."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from r2save import shortcut  # noqa: E402

exe, args, start_in, icon = shortcut.target()
assert os.path.exists(exe) and os.path.exists(args.strip('"')) and os.path.isdir(start_in) and os.path.exists(icon)
if shortcut.SUPPORTED:
    def holds(data, text):
        return text.encode("utf-16-le") in data or text.encode("mbcs", "replace") in data
    assert os.path.isdir(shortcut.desktop())
    with tempfile.TemporaryDirectory() as tmp:
        folder = os.path.join(tmp, "Рабочий стол")
        os.mkdir(folder)
        for _ in range(2):                              # the second time it is replaced
            path = shortcut.create(folder)
        assert os.listdir(folder) == [shortcut.NAME + ".lnk"] == [os.path.basename(path)]
        with open(path, "rb") as f:
            data = f.read()
        assert data[:4] == b"L\0\0\0"
        for text in (os.path.basename(exe), args, start_in, icon):
            assert holds(data, text), text
        # what a packaged build would point to
        sys.frozen, old, sys.executable = True, sys.executable, os.path.join(tmp, "Remnant2SaveEditor.exe")
        try:
            assert shortcut.target() == (sys.executable, "", tmp, sys.executable)
        finally:
            sys.executable = old
            del sys.frozen
        try:
            shortcut.create(os.path.join(tmp, "missing", "folder"))
            raise SystemExit("no error for a folder that does not exist")
        except OSError:
            pass
print("shortcut OK")
