"""The wish list file: adding, removing, damage, ids of a newer version."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
TMP = tempfile.mkdtemp()
os.environ["APPDATA"] = TMP
from r2save import settings, wishlist  # noqa: E402
from r2save.itemdb import db  # noqa: E402

settings.PATH = os.path.join(TMP, "settings.json")
assert wishlist.path() == os.path.join(TMP, "Remnant2SaveEditor", "wishlist.json")
ring, trait, gun = (db().by_id[i]["ProfileId"] for i in ("Ring_BlackCatBand", "Trait_Leech", "Weapon_Aphelion"))
assert wishlist.paths() == set()
wishlist.change([ring, trait, ring], True)
wishlist.change([gun.upper(), ring], True)
assert wishlist.paths() == {ring.lower(), trait.lower(), gun.lower()}
raw = json.load(open(wishlist.path(), encoding="utf-8"))
assert len(raw["items"]) == 3 and all(not i.startswith("/") for i in raw["items"])

raw["items"][1:1] = ["Ring_FromTheFuture", 5, None]
json.dump(raw, open(wishlist.path(), "w"))
wishlist.change([ring, "/Game/Nothing"], False)
assert wishlist.paths() == {trait.lower(), gun.lower()}
assert "Ring_FromTheFuture" in json.load(open(wishlist.path(), encoding="utf-8"))["items"], "a newer id is kept"
wishlist.change(["/Game/Nothing", None], True)
assert len(wishlist.paths()) == 2

for junk in ("{", "[]", '{"items": 5}', "\x00"):
    open(wishlist.path(), "w").write(junk)
    assert wishlist.paths() == set() and not os.path.exists(wishlist.path())
assert any(n.endswith(".bad") for n in os.listdir(os.path.dirname(wishlist.path())))
open(settings.PATH, "w").write("{}")
wishlist.PATH = os.path.join(TMP, "settings.json", "x", "wishlist.json")
try:
    wishlist.change([ring], True)
    raise SystemExit("no error for a folder that cannot be written")
except OSError:
    pass

# every item of the Collection can be put on the list and found again
wishlist.PATH = os.path.join(TMP, "all.json")
every = {e["ProfileId"].lower() for e in db().entries if e.get("ProfileId") and e.get("Type") in ("ring", "weapon", "armor", "mod", "trait")}
wishlist.change(every, True)
assert wishlist.paths() == every, sorted(every ^ wishlist.paths())[:5]
# World analysis lists trait books: a trait the character has must not count as missing (it did in 1.10.0)
from r2save.ui.tab_inventory import InventoryTab  # noqa: E402


class Thing:
    def __init__(self, path):
        self.path = path


class Char:
    items = staticmethod(lambda: [Thing(ring), Thing(None)])
    traits = staticmethod(lambda: [Thing(trait)])


assert InventoryTab._owned_paths(type("App", (), {"char": Char})) == {ring.lower(), trait.lower()}
print("wishlist OK")
