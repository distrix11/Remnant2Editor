"""Locating saves, backups and safe writing."""
import glob
import os
import shutil
import subprocess
import sys
import time

from .core import SaveFile, compress, decompress

GAME_EXES = ("Remnant2-Win64-Shipping.exe", "Remnant2-WinGDK-Shipping.exe")
GAME_EXE = GAME_EXES[0]


def default_save_dirs():
    """All Steam save folders: %USERPROFILE%/Saved Games/Remnant2/Steam/<id>."""
    home = os.environ.get("USERPROFILE") or os.path.expanduser("~")
    base = os.path.join(home, "Saved Games", "Remnant2")
    out = []
    for store in ("Steam", "EOS"):
        out += [d for d in glob.glob(os.path.join(base, store, "*")) if os.path.isdir(d)]
    # Epic / Game Pass layouts differ; the user can always pick the folder manually.
    return sorted(out)


def _is_in_tasklist(output, exe=None):
    """True if any Remnant 2 executable (Steam/Epic Win64 or Game Pass WinGDK) appears in `tasklist` output.

    Default table `tasklist` cuts image names to 25 characters ("Remnant2-Win64-Shipping.e"), so comparing the
    25-character prefix works for both table and CSV output.
    """
    low = (output or "").lower()
    exes = (exe,) if exe else GAME_EXES
    return any(e[:25].lower() in low for e in exes)


STEAM_APP_ID = 1282100


def launch_game():
    """Start Remnant 2 through Steam. Raises OSError when Steam links can't be opened."""
    url = "steam://rungameid/%d" % STEAM_APP_ID
    if sys.platform == "win32":
        os.startfile(url)
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", url])


def game_running():
    if sys.platform != "win32":
        return False
    try:
        out = subprocess.run(["tasklist", "/FO", "CSV", "/NH"],
                             capture_output=True, timeout=10,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
        # Bytes, not text=True: a localised Windows answers in its OEM code page ("KB" is Cyrillic in Russian), which
        # Python 3.15 fails to decode as UTF-8, and the running game went unnoticed. The program name is ASCII.
        return _is_in_tasklist((out or b"").decode("ascii", "replace"))
    except Exception:
        return False


def backup(path, backup_dir=None, prune=True):
    """Copy path to <save dir>/_editor_backups/<name>.<timestamp>.sav. Returns the backup path."""
    d = backup_dir or os.path.join(os.path.dirname(os.path.abspath(path)), "_editor_backups")
    os.makedirs(d, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    base = os.path.splitext(os.path.basename(path))[0]
    dst = os.path.join(d, "%s.%s.sav" % (base, stamp))
    i = 1
    while os.path.exists(dst):
        dst = os.path.join(d, "%s.%s-%d.sav" % (base, stamp, i))
        i += 1
    shutil.copy2(path, dst)
    if prune:
        prune_backups(d, base)
    return dst


def _stamp_key(name):
    """Sort key for 'base.YYYYMMDD-HHMMSS[-n].sav' (creation order, unlike mtime which copy2 preserves)."""
    parts = name.split(".")
    stamp = parts[1] if len(parts) >= 3 else ""
    try:
        return (stamp[:15], int(stamp[16:]) if len(stamp) > 16 else 0)
    except ValueError:
        return (stamp, 0)


def prune_backups(backup_dir, base, keep=None):
    """Keep only the newest `keep` editor backups of one save (base = 'profile' / 'save_0').
    keep=None reads the setting; 0 keeps everything. Returns the removed paths."""
    if keep is None:
        from . import settings
        try:
            keep = int(settings.get("backups_keep"))
        except (TypeError, ValueError):
            keep = 20
    if keep <= 0 or not os.path.isdir(backup_dir):
        return []
    mine = [n for n in os.listdir(backup_dir)
            if n.endswith(".sav") and n.split(".", 1)[0] == base and n.count(".") >= 2]
    mine.sort(key=_stamp_key, reverse=True)
    removed = []
    for n in mine[keep:]:
        p = os.path.join(backup_dir, n)
        try:
            os.remove(p)
            removed.append(p)
        except OSError:
            pass
    return removed


def safe_write(sf, path, make_backup=True, check_game=True, verified_disk=False):
    """Serialize, verify by re-parsing, back up the original, then atomically replace it.
    Returns the backup path (or None)."""
    if check_game and game_running():
        raise RuntimeError("Remnant 2 is running. Close the game (fully, to the desktop) before saving.")
    if not verified_disk and os.path.exists(path) and not SaveFile.load_checked(path)[1]:
        raise RuntimeError("unknown save format: %s does not round-trip byte-exactly or has an untested file "
                           "format version (game update?). Saving is refused so nothing gets lost."
                           % os.path.basename(path))
    buf = sf.to_buffer()
    data = compress(buf)
    # verification: the compressed bytes must decompress to exactly what we serialized,
    # and that must parse again and serialize identically.
    if decompress(data) != buf:
        raise RuntimeError("verification failed: compression round-trip mismatch")
    if SaveFile.from_buffer(buf).to_buffer() != buf:
        raise RuntimeError("verification failed: re-parse mismatch")
    bak = backup(path, prune=False) if (make_backup and os.path.exists(path)) else None
    tmp = path + ".editor-tmp"
    try:
        with open(tmp, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        if check_game and game_running():
            raise RuntimeError("Remnant 2 is running. Close the game (fully, to the desktop) before saving.")
        os.replace(tmp, path)
    except Exception:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass
        raise
    if bak is not None:
        prune_backups(os.path.dirname(bak), os.path.splitext(os.path.basename(path))[0])
    return bak


# ----------------------------------------------------------------------------- backups

BACKUP_DIR = "_editor_backups"


def save_dir_of(path):
    """Save folder for a save, an editor backup or a game .bak file."""
    d = os.path.dirname(os.path.abspath(path))
    return os.path.dirname(d) if os.path.basename(d) == BACKUP_DIR else d


def backup_target(path):
    """'profile.20261105-184220.sav' / 'profile.bak2' / 'save_0.20261105-185600-1.sav' -> 'profile.sav' / 'save_0.sav'."""
    name = os.path.basename(path)
    base = name.split(".", 1)[0]
    if not base or not (base == "profile" or base.startswith("save_")):
        return None
    return base + ".sav"


def list_backups(save_dir):
    """Editor backups and the game's own .bak1-3, newest first.
    Each entry: dict(path, target, source ('editor'|'game'), mtime, size)."""
    out = []
    bdir = os.path.join(save_dir, BACKUP_DIR)
    if os.path.isdir(bdir):
        for n in os.listdir(bdir):
            if n.endswith(".sav") and backup_target(n):
                out.append(("editor", os.path.join(bdir, n)))
    for n in os.listdir(save_dir):
        if ".bak" in n and backup_target(n):
            out.append(("game", os.path.join(save_dir, n)))
    res = []
    for src, p in out:
        try:
            st = os.stat(p)
        except OSError:
            continue
        res.append({"path": p, "target": backup_target(p), "source": src, "mtime": st.st_mtime, "size": st.st_size})
    res.sort(key=lambda e: e["mtime"], reverse=True)
    return res


def restore(backup_path, check_game=True):
    """Replace the matching save with backup_path. The current file is backed up first.
    Returns (target path, backup of the replaced file or None)."""
    if check_game and game_running():
        raise RuntimeError("Remnant 2 is running. Close the game before restoring.")
    target_name = backup_target(backup_path)
    if target_name is None:
        raise ValueError("not a save backup: %s" % backup_path)
    target = os.path.join(save_dir_of(backup_path), target_name)
    if os.path.abspath(backup_path) == os.path.abspath(target):
        raise ValueError("backup path is the target save itself")
    sf_bak = SaveFile.load(backup_path)  # must be a valid save
    if target_name == "profile.sav" and not sf_bak.is_profile:
        raise ValueError("backup is not a profile save")
    if target_name.startswith("save_") and sf_bak.is_profile:
        raise ValueError("backup is a profile save, not a world save")
    safety = backup(target, prune=False) if os.path.exists(target) else None
    tmp = target + ".editor-tmp"
    try:
        with open(backup_path, "rb") as src, open(tmp, "wb") as dst:
            shutil.copyfileobj(src, dst)
            dst.flush()
            os.fsync(dst.fileno())
        os.replace(tmp, target)
    except Exception:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass
        raise
    if safety is not None:
        prune_backups(os.path.dirname(safety), os.path.splitext(target_name)[0])
    return target, safety
