"""Small persisted settings (settings.json): language, backups to keep, update check.

Location: next to the editor when run from source; %APPDATA%\\Remnant2SaveEditor when packaged as .exe
(a PyInstaller one-file build unpacks itself into a temporary folder that is deleted on exit).
"""
import json
import os
import sys
import time

DEFAULTS = {
    "language": "en",
    "backups_keep": 20,      # editor backups kept per save file; 0 = keep everything
    "check_updates": True,   # ask GitHub once a day whether a newer release exists (notify only)
    "last_update_check": 0,
    "mini_key": "F8",        # shows and hides the window above the game; "" = no key
    "mini_arrows": True,     # arrow keys and End work in that window while the game is in front
    "mini_size": "normal",   # how large that window and the messages are: normal, large, huge
    "popups": True,          # short messages in the game: which key to press, zone, new roll, found item
    "goals": [],             # challenges the player follows (keys of challenges.Goal)
    "theme": "",             # winter, dark or light; "" = not chosen yet, see theme.chosen()
    "skipped_version": "",   # a release the user already declined, so we do not ask again
}


def app_dir():
    if getattr(sys, "frozen", False):
        base = os.path.join(os.environ.get("APPDATA") or os.path.dirname(sys.executable), "Remnant2SaveEditor")
        try:
            os.makedirs(base, exist_ok=True)
        except OSError:
            base = os.path.dirname(sys.executable)
        return base
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


PATH = os.path.join(app_dir(), "settings.json")
_cache = None
_cache_path = None
_HOME = "_settings_of"      # in the fallback file: the settings.json it stands in for


def _fallback():
    """Where the settings go when the editor's own folder is not writable (e.g. Program Files). Not the file of the
    .exe build, which lives in the same folder."""
    base = os.environ.get("APPDATA")
    if getattr(sys, "frozen", False) or not base:
        return None
    return os.path.join(base, "Remnant2SaveEditor", "settings-script.json")


def _load(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def _mtime(path):
    try:
        return os.path.getmtime(path)
    except OSError:
        return -1.0


def _read():
    global _cache, _cache_path
    if _cache is not None and _cache_path == PATH:
        return _cache
    data, fb = _load(PATH), _fallback()
    if fb is not None and _mtime(fb) > _mtime(PATH):
        other = _load(fb)
        if other is not None and other.pop(_HOME, None) == os.path.abspath(PATH):    # written by this very copy
            data = other
    _cache = data or {}
    _cache_path = PATH
    return _cache


def get(key):
    return _read().get(key, DEFAULTS.get(key))


def set(key, value):  # noqa: A001 - mirrors get()
    global _cache, _cache_path
    data = dict(_read())
    data[key] = value
    _cache, _cache_path = data, PATH
    fb = _fallback()
    for target, content in ((PATH, data), (fb, dict(data, **{_HOME: os.path.abspath(PATH)}))):
        if target is not None and _write(target, content):
            return


def data_file(name):
    """Path of a file with the player's own data (builds, wish list). In %APPDATA% and not beside the editor, so a new
    version unpacked elsewhere finds it too."""
    base = os.environ.get("APPDATA")
    return os.path.join(os.path.join(base, "Remnant2SaveEditor") if base else os.path.dirname(PATH), name)


def put_aside(target):
    """A damaged file is renamed, not overwritten by the next save."""
    try:
        os.replace(target, "%s.%s.bad" % (target, time.strftime("%Y%m%d-%H%M%S")))
    except OSError:
        pass


def _write(target, data):
    """Write through a temporary file, so a crash never leaves half a settings file. False if the folder says no."""
    tmp = target + ".tmp"
    try:
        os.makedirs(os.path.dirname(os.path.abspath(target)), exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp, target)
        return True
    except OSError:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass
        return False
