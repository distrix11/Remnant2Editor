"""Self-update on fake folders and a fake server (no network): checks, swap, roll back, clean up."""
import hashlib, io, json, os, shutil, sys, tempfile, zipfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from r2save import selfupdate as su

TMP = tempfile.mkdtemp()
TAG = "v9.9.9"
URL = "https://github.com/%s/releases/download/%s/Remnant2SaveEditor-%s-win64.zip" % (su.REPO, TAG, TAG)


def write(root, files):
    for name, text in files.items():
        p = os.path.join(root, *name.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            f.write(text)


def read(root):
    return {os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/"): open(os.path.join(d, f)).read()
            for d, _x, names in os.walk(root) for f in names}


def archive(files, top=su.TOP + "/"):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        for n, text in files.items():
            z.writestr(top + n, text)
    return b.getvalue()


OLD = {su.EXE: "old exe", "LICENSE": "old", "my notes.txt": "mine", "_internal/a.dll": "old a", "_internal/gone.pyd": "x",
       "_internal/r2save/data/db.json": "old db"}
NEW = {su.EXE: "new exe", "LICENSE": "new", "_internal/a.dll": "new a", "_internal/r2save/data/db.json": "new db",
       "_internal/added/b.dll": "new b"}
AFTER = dict(NEW, **{"my notes.txt": "mine"})


class Reply(io.BytesIO):
    def __init__(self, data, url):
        super().__init__(data)
        self.url = url

    def geturl(self):
        return self.url


def serve(data, digest=None, size=None, name=None, final="https://cdn.example/x"):
    """GitHub with one release whose archive is `data`."""
    asset = {"name": name or URL.rsplit("/", 1)[1], "size": len(data) if size is None else size,
             "digest": digest or "sha256:" + hashlib.sha256(data).hexdigest(),
             "browser_download_url": "https://evil.example/x.zip"}
    asked = []

    def urlopen(req, timeout=0):
        asked.append(req.full_url)
        return Reply(json.dumps({"assets": [asset]}).encode(), req.full_url) if "api.github.com" in req.full_url \
            else Reply(data, final)
    su.urllib.request.urlopen = urlopen
    return asked


def fresh(name):
    here = os.path.join(TMP, name)
    write(here, OLD)
    return here


def refused(code, here, tag=TAG, **kw):
    try:
        su.Update(tag, here).fetch(**kw)
    except su.UpdateError as e:
        assert e.code == code, (e.code, code, e.detail)
        assert read(here) == OLD, "a refused update must leave nothing behind"
        return
    raise SystemExit("accepted: " + code)


assert su.install_dir() is None and not su.available(), "sources never update themselves"

# the whole way
here = fresh("ok")
asked = serve(archive(NEW))
seen = []
up = su.Update(TAG, here)
up.fetch(lambda d, n: seen.append((d, n)))
assert asked[1] == URL, "the address must not come from the response"
assert seen[-1][0] == seen[-1][1] and {k: v for k, v in read(here).items() if not k.startswith("_update")} == OLD
if sys.platform == "win32":                 # another copy that starts now must not clean up
    assert not su.clean_up(here, tries=1, wait=0) and os.path.isdir(up.new)
up.install()
assert {k: v for k, v in read(here).items() if not k.startswith("_update")} == AFTER
up._release()
assert su.clean_up(here, tries=1) and read(here) == AFTER and su.clean_up(here)

# things that must be refused
here = fresh("bad")
good = archive(NEW)
serve(good, digest="sha256:" + "0" * 64); refused("hash", here)
serve(good, size=len(good) - 5); refused("hash", here)
serve(good, size=len(good) + 5); refused("hash", here)
serve(good, digest="md5:1"); refused("asset", here)
serve(good, size=su.MAX_ZIP + 1); refused("asset", here)
serve(good, name="other.zip"); refused("asset", here)
serve(good, final="http://cdn.example/x"); refused("network", here)
serve(good); refused("cancelled", here, cancelled=lambda: True)
for tag in ("9.9.9", "v9", "v1.2.3/../../x", "", None, "v1.2.3\n"):
    serve(good)
    refused("asset", here, tag=tag)
for bad in ({"../evil.txt": "x"}, {"_internal/../../evil": "x"}, {"C:/evil": "x"}, {"_update/busy": "x"}, {"a//b": "x"}):
    serve(archive(dict(NEW, **bad))); refused("archive", here)
serve(archive(NEW, top="Other/")); refused("archive", here)
serve(archive({"LICENSE": "x"})); refused("archive", here)
serve(b"not a zip"); refused("archive", here)
assert not os.path.exists(os.path.join(TMP, "evil.txt"))

# a file that cannot be moved: everything goes back
rename = os.rename
for victim in ("a.dll", su.EXE, "b.dll", "LICENSE"):
    here = fresh("back-" + victim)
    serve(archive(NEW))
    up = su.Update(TAG, here)
    up.fetch()

    def stubborn(a, b, victim=victim):
        if a.endswith(victim) and ("new" in a.split(os.sep)) == (victim == "b.dll"):
            raise PermissionError("in use")
        return rename(a, b)
    su.os.rename, sleep, su.time.sleep = stubborn, su.time.sleep, lambda s: None
    try:
        up.install()
        raise SystemExit("installed over a locked file")
    except su.UpdateError as e:
        assert e.code == "swap", e.code
    finally:
        su.os.rename, su.time.sleep = rename, sleep
    assert read(here) == OLD, victim

# broken off half way (power cut): the old files are the only copy, so they stay
here = fresh("cut")
write(os.path.join(here, su.WORK, "old"), {"_internal/a.dll": "old a"})
assert not su.clean_up(here, tries=1) and os.path.exists(os.path.join(here, su.WORK, "old", "_internal", "a.dll"))

# the package for Nexus Mods has no self-update
import importlib.util
spec = importlib.util.spec_from_file_location("msp", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                                                                 "tools", "make_script_package.py"))
msp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(msp)
names = list(msp.files())
assert "r2save/updates.py" in names and not any("selfupdate" in n for n in names)
shutil.rmtree(TMP, ignore_errors=True)
print("selfupdate OK")
