"""The wish list: items the player still wants, kept as database ids in one small file shared by all characters.

Nothing here touches a save. The file lives in %APPDATA% (settings.data_file), so a new version finds it too."""
import json

from . import settings
from .itemdb import db

PATH = None                 # another place for the tests


def path():
    return PATH or settings.data_file("wishlist.json")


def _read():
    """Item ids in the order they were added. Raises OSError if the file is there but cannot be opened."""
    try:
        with open(path(), "r", encoding="utf-8") as f:
            ids = json.load(f)["items"]
        if not isinstance(ids, list):
            raise ValueError
    except FileNotFoundError:
        return []
    except (ValueError, KeyError, TypeError):
        settings.put_aside(path())
        return []
    return list(dict.fromkeys(i for i in ids if isinstance(i, str)))


def paths():
    """{profile path, lower case} of everything on the list. Ids this version does not know stay in the file only."""
    try:
        entries = [db().by_id_ci(i) for i in _read()]
    except OSError:
        return set()
    return {e["ProfileId"].lower() for e in entries if e is not None and e.get("ProfileId")}


def change(item_paths, on):
    """Put items on the list or take them off. Raises OSError if the file cannot be written."""
    keys = {(p or "").lower() for p in item_paths}
    ids, have = _read(), paths()
    if on:
        ids += [db().by_path[k]["Id"] for k in sorted(keys - have) if k in db().by_path]
    else:
        def gone(i):
            e = db().by_id_ci(i)
            return e is not None and (e.get("ProfileId") or "").lower() in keys
        ids = [i for i in ids if not gone(i)]
    if not settings._write(path(), {"items": ids}):
        raise OSError("cannot write %s" % path())
