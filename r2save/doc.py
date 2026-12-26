"""An open save file with undo history and on-disk change detection."""
import os

from .core import SaveFile
from .storage import safe_write


class UnknownFormatError(RuntimeError):
    """The file contains something the parser does not reproduce exactly; saving could lose data."""


class StaleFileError(RuntimeError):
    """The file on disk changed after we loaded it (the game saved in the meantime)."""


def file_stamp(path):
    try:
        st = os.stat(path)
        return (st.st_mtime_ns, st.st_size)
    except OSError:
        return None


MAX_HISTORY = 100


class Doc:
    def __init__(self, path):
        self.path = path
        self.sf = None
        self.stamp = None
        self.history = []          # [(description, buffer before the change)]
        self.redo_stack = []       # [(description, buffer after the change)]
        self.merged = 1            # changes held by history[0], see push()
        self.reload()

    @property
    def name(self):
        return os.path.basename(self.path)

    def reload(self):
        stamp = file_stamp(self.path)       # taken first: a write while we read then counts as a change
        self.sf, self.exact = SaveFile.load_checked(self.path)
        self.stamp = stamp
        self.history = []
        self.redo_stack = []

    @property
    def read_only(self):
        """The editor does not fully understand this file (see SaveFile.load_checked): never write it."""
        return not self.exact

    @property
    def dirty(self):
        return bool(self.history)

    @property
    def can_redo(self):
        return bool(self.redo_stack)

    def changed_on_disk(self):
        return file_stamp(self.path) != self.stamp

    def snapshot(self):
        return self.sf.to_buffer()

    def push(self, desc, before):
        """Remember a change. Past MAX_HISTORY the two oldest steps become one, so undoing everything always ends at
        the file on disk and `dirty` stays right. Returns how many changes the oldest step now holds, or 0."""
        if not self.history:
            self.merged = 1
        self.history.append((desc, before))
        self.redo_stack.clear()
        if len(self.history) <= MAX_HISTORY:
            return 0
        del self.history[1]
        self.merged += 1
        return self.merged

    def rename_oldest(self, desc):
        self.history[0] = (desc, self.history[0][1])

    def restore(self, buf):
        self.sf = SaveFile.from_buffer(buf)

    def undo(self):
        desc, buf = self.history.pop()
        self.redo_stack.append((desc, self.snapshot()))
        if len(self.redo_stack) > MAX_HISTORY:
            del self.redo_stack[:-MAX_HISTORY]
        self.sf = SaveFile.from_buffer(buf)
        return desc

    def redo(self):
        desc, buf = self.redo_stack.pop()
        self.history.append((desc, self.snapshot()))
        self.sf = SaveFile.from_buffer(buf)
        return desc

    def save(self, check_game=True):
        if self.read_only:
            raise UnknownFormatError(self.name)
        if self.changed_on_disk():
            raise StaleFileError(self.name)
        bak = safe_write(self.sf, self.path, make_backup=True, check_game=check_game, verified_disk=True)
        self.stamp = file_stamp(self.path)
        self.history = []
        self.redo_stack = []
        return bak
