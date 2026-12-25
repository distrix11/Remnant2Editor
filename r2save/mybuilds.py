"""The player's own saved builds: a name and a build code each, in one small file.

The file lives in %APPDATA% and not beside the editor, so a new version unpacked elsewhere finds it too."""
import json
import os
import time

from . import build, settings

PATH = None                 # another place for the tests
MAX_BUILDS = 300


def path():
    if PATH is not None:
        return PATH
    base = os.environ.get("APPDATA")
    folder = os.path.join(base, "Remnant2SaveEditor") if base else os.path.dirname(settings.PATH)
    return os.path.join(folder, "builds.json")


class Saved:
    __slots__ = ("name", "build")

    def __init__(self, name, b):
        self.name, self.build = name, b


def _read():
    """([Saved], [entries this version cannot read])."""
    try:
        with open(path(), "r", encoding="utf-8") as f:
            rows = json.load(f)["builds"]
        if not isinstance(rows, list):
            raise ValueError
    except FileNotFoundError:
        return [], []
    except (ValueError, KeyError, TypeError):
        _keep_broken()
        return [], []
    good, strange = [], []
    for r in rows:
        try:
            b = build.parse(r["code"])
            good.append(Saved(build.clean_name(r["name"]) or b.name or "?", b))
        except (build.BuildError, KeyError, TypeError):
            strange.append(r)
    return good, strange


def load():
    """[Saved] in the order they were saved."""
    try:
        return _read()[0]
    except OSError:
        return []


def store(saved):
    """Write the list. Raises OSError if it cannot be written. Entries of a newer version stay in the file."""
    rows = _read()[1]
    for s in saved:
        s.build.name = s.name                   # a code shared from here carries its name
        rows.append({"name": s.name, "code": s.build.code()})
    if not settings._write(path(), {"builds": rows}):
        raise OSError("cannot write %s" % path())


def _keep_broken():
    """A damaged file is put aside, not overwritten by the next save."""
    try:
        os.replace(path(), "%s.%s.bad" % (path(), time.strftime("%Y%m%d-%H%M%S")))
    except OSError:
        pass


def find(saved, name):
    """Index of the build with this name (letter case does not matter), or None."""
    low = build.clean_name(name).lower()
    return next((i for i, s in enumerate(saved) if s.name.lower() == low), None)
