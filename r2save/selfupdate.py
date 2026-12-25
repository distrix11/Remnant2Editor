"""One-click update of the .exe folder build (exe + _internal) from the project's GitHub releases.

Only the user starts it. The archive comes from a fixed address of this project, never from one in a response, and has
to match the SHA-256 that GitHub lists for the file. Everything is downloaded, checked and unpacked first; only then
are the files swapped, which takes a moment and is undone if anything fails.

Windows does not let a program overwrite its own running exe, but it does let it rename it. So the old files move into
the folder _update and the new ones take their place: no helper program and no scripts. The new version deletes
_update when it starts. This file is not part of the script package (Nexus Mods does not allow self-updating files)."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile

from . import __version__

REPO = "distrix11/Remnant2Editor"
TOP, EXE, LIBS = "Remnant2SaveEditor", "Remnant2SaveEditor.exe", "_internal"
DONE = "done"                           # marks a finished swap: only then the old files may go
WORK = "_update"                        # inside the program's folder, so that moving files is only a rename
MAX_ZIP, MAX_FILES, MAX_UNPACKED = 120 * 2 ** 20, 6000, 500 * 2 ** 20
_TAG = re.compile(r"v\d{1,4}(\.\d{1,4}){1,3}")


class UpdateError(Exception):
    """`code`: what went wrong ("network", "asset", "hash", "archive", "swap", "broken", "cancelled")."""

    def __init__(self, code, detail=""):
        super().__init__("%s: %s" % (code, detail) if detail else code)
        self.code, self.detail = code, detail


def install_dir():
    """The folder of the running .exe folder build, or None (Python sources, one-file build)."""
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        return None
    here = os.path.dirname(os.path.abspath(sys.executable))
    if os.path.basename(sys.executable).lower() != EXE.lower() or not os.path.isdir(os.path.join(here, LIBS)):
        return None
    return here


def available():
    """This copy can update itself: a folder build in a place it may write to."""
    here = install_dir()
    if here is None:
        return False
    probe = os.path.join(here, "_write_test.tmp")
    try:
        with open(probe, "wb"):
            pass
        os.remove(probe)
        return True
    except OSError:
        return False


# --- download ----------------------------------------------------------------------------------------------------

def _open(url, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": "Remnant2SaveEditor/%s" % __version__})
    r = urllib.request.urlopen(req, timeout=timeout)
    if not r.geturl().startswith("https://"):       # also after redirects
        r.close()
        raise UpdateError("network", "not a secure address")
    return r


def find_asset(tag, timeout=10):
    """(url, sha256, size) of the Windows archive of a release."""
    if not _TAG.fullmatch(tag or ""):
        raise UpdateError("asset", "unexpected version %r" % (tag,))
    name = "Remnant2SaveEditor-%s-win64.zip" % tag
    try:
        with _open("https://api.github.com/repos/%s/releases/tags/%s" % (REPO, tag), timeout) as r:
            data = json.loads(r.read(1024 * 1024).decode("utf-8"))
    except (OSError, ValueError) as e:
        raise UpdateError("network", str(e))
    assets = data.get("assets") if isinstance(data, dict) else None
    for a in assets if isinstance(assets, list) else ():
        if isinstance(a, dict) and a.get("name") == name:
            m = re.match(r"sha256:([0-9a-f]{64})$", str(a.get("digest")))
            size = a.get("size")
            if m is None or not isinstance(size, int) or not 0 < size <= MAX_ZIP:
                break
            return "https://github.com/%s/releases/download/%s/%s" % (REPO, tag, name), m.group(1), size
    raise UpdateError("asset", name)


def download(asset, path, progress=None, cancelled=None):
    """Fetch the archive to `path` and compare its SHA-256. progress(done, total); cancelled() -> True stops it."""
    url, sha, size = asset
    h, done = hashlib.sha256(), 0
    try:
        with _open(url, 20) as r, open(path, "wb") as f:
            while True:
                if cancelled is not None and cancelled():
                    raise UpdateError("cancelled")
                block = r.read(128 * 1024)
                if not block:
                    break
                done += len(block)
                if done > size:
                    raise UpdateError("hash", "the file is larger than announced")
                h.update(block)
                f.write(block)
                if progress is not None:
                    progress(done, size)
    except OSError as e:
        raise UpdateError("network", str(e))
    if done != size or h.hexdigest() != sha:
        raise UpdateError("hash", "%d of %d bytes" % (done, size))


def unpack(path, dest):
    """Unpack the archive into `dest` without its top folder; refuses anything that is not this program's archive."""
    try:
        with zipfile.ZipFile(path) as z:
            infos = [i for i in z.infolist() if not i.is_dir()]
            if len(infos) > MAX_FILES or sum(i.file_size for i in infos) > MAX_UNPACKED:
                raise UpdateError("archive", "too large")
            for i in infos:
                parts = i.filename.replace("\\", "/").split("/")
                if parts[0] != TOP or len(parts) < 2 or any(p in ("", ".", "..") or ":" in p for p in parts) or \
                        parts[1] == WORK:
                    raise UpdateError("archive", i.filename)
                out = os.path.join(dest, *parts[1:])
                os.makedirs(os.path.dirname(out), exist_ok=True)
                with z.open(i) as src, open(out, "wb") as f:
                    shutil.copyfileobj(src, f, 256 * 1024)
    except (OSError, zipfile.BadZipFile, zipfile.LargeZipFile, RuntimeError, NotImplementedError) as e:
        raise UpdateError("archive", str(e))
    if not os.path.isfile(os.path.join(dest, EXE)) or not os.path.isdir(os.path.join(dest, LIBS)):
        raise UpdateError("archive", "%s is missing" % EXE)


# --- swap --------------------------------------------------------------------------------------------------------

def _files(root):
    return sorted(os.path.relpath(os.path.join(d, f), root) for d, _dirs, names in os.walk(root) for f in names)


def _move(src, dst):
    """Rename, patient with an antivirus that is still looking at the file."""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    for wait in (0.05, 0.1, 0.2, 0.4, 0.8, None):
        try:
            return os.rename(src, dst)          # unlike replace(), never overwrites
        except PermissionError:
            if wait is None:
                raise
            time.sleep(wait)


def swap(here, new, old):
    """Put the files of `new` into `here`, the ones they replace into `old`. All of _internal belongs to the program;
    beside the exe only files with the same name are touched, so anything the user keeps there stays."""
    fresh = _files(new)
    stale = [os.path.join(LIBS, f) for f in _files(os.path.join(here, LIBS))]
    stale += [f for f in fresh if os.sep not in f and os.path.exists(os.path.join(here, f))]
    done = []
    try:
        for src, dst, names in ((here, old, stale), (new, here, fresh)):
            for f in names:
                a, b = os.path.join(src, f), os.path.join(dst, f)
                _move(a, b)
                done.append((a, b))
    except OSError as e:
        stuck = []
        for a, b in reversed(done):
            try:
                _move(b, a)
            except OSError:
                stuck.append(b)
        raise UpdateError("broken" if stuck else "swap", str(e))


class Update:
    """The steps of one update. fetch() runs in a background thread; install() and restart() after it on the main one."""

    def __init__(self, tag, here=None):
        self.tag, self.here = tag, here or install_dir()
        self.work = os.path.join(self.here, WORK)
        self.new, self.old = os.path.join(self.work, "new"), os.path.join(self.work, "old")
        self._lock = None

    def fetch(self, progress=None, cancelled=None):
        try:
            self._clear()
            os.makedirs(self.new)
            # an open file cannot be deleted: another copy that starts now leaves this folder alone
            self._lock = open(os.path.join(self.work, "busy"), "wb")
        except OSError as e:
            raise UpdateError("swap", str(e))
        try:
            path = os.path.join(self.work, "update.zip")
            download(find_asset(self.tag), path, progress, cancelled)
            unpack(path, self.new)
            os.remove(path)
        except BaseException:
            self.discard()
            raise

    def install(self):
        """Swap the files. After this the program must restart at once: it loads parts of itself from its exe."""
        try:
            swap(self.here, self.new, self.old)
            with open(os.path.join(self.work, DONE), "wb"):
                pass
        except UpdateError as e:
            if e.code != "broken":              # else the old files in there are the only copy
                self.discard()
            raise

    def restart(self):
        env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")       # or the new exe takes itself for a child
        self._release()
        subprocess.Popen([os.path.join(self.here, EXE)], cwd=self.here, env=env, close_fds=True)

    def discard(self):
        self._release()
        try:
            self._clear()
        except OSError:
            pass                                # the next start tries again

    def _release(self):
        if self._lock is not None:
            self._lock.close()
            self._lock = None

    def _clear(self):
        if os.path.isdir(self.work):
            busy = os.path.join(self.work, "busy")
            if os.path.exists(busy):
                os.remove(busy)                 # fails while another copy is updating
            shutil.rmtree(self.work)


def clean_up(here=None, tries=10, wait=1.0):
    """Delete what an update left behind (runs in a background thread after every start). The previous version may need
    a moment to close. Returns True when nothing is left."""
    here = here or install_dir()
    if here is None or not os.path.isdir(os.path.join(here, WORK)):
        return True
    up = Update("", here)
    if os.path.isdir(up.old) and not os.path.exists(os.path.join(up.work, DONE)):
        return False                            # interrupted half way: keep what is there
    for _ in range(tries):
        try:
            up._clear()
            return True
        except OSError:
            time.sleep(wait)
    return False
