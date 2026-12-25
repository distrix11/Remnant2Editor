"""Saved builds: the file, names, damage; spreading trait points as in a build (fake character)."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from r2save import build, mybuilds, settings
from r2save.build import Build, Part
from r2save.itemdb import db
from r2save.loadout import LESS, NOT_OPEN, spread_traits
from r2save.profile import Character

TMP = tempfile.mkdtemp()
settings.PATH = os.path.join(TMP, "settings.json")
os.environ["APPDATA"] = TMP
assert mybuilds.path() == os.path.join(TMP, "Remnant2SaveEditor", "builds.json")

assert mybuilds.load() == []
a = Build({12: Part("Ring_DenseSiliconRing")}, [Part("Trait_Vigor", 8)])
mybuilds.store([mybuilds.Saved("Танк", a), mybuilds.Saved("Second", Build(a.items, []))])
got = mybuilds.load()
assert [s.name for s in got] == ["Танк", "Second"] and got[0].build == a and a.name == "Танк"
assert build.parse(got[0].build.code()).name == "Танк", "a shared code carries the name"
assert mybuilds.find(got, " танк ") == 0 and mybuilds.find(got, "nope") is None

# an entry of a newer version or a broken one does not hide the others and is not lost
raw = json.load(open(mybuilds.path(), encoding="utf-8"))
raw["builds"].insert(1, {"name": "Future", "code": "R2BUILD9:AAAAAAAAAAAA.00000000"})
json.dump(raw, open(mybuilds.path(), "w"))
got = mybuilds.load()
assert len(got) == 2
mybuilds.store(got[:1])
raw = json.load(open(mybuilds.path(), encoding="utf-8"))
assert sorted(r["name"] for r in raw["builds"]) == ["Future", "Танк"]

# a damaged file is put aside, not overwritten
for junk in ("{", "[]", '{"builds": 5}', "\x00"):
    open(mybuilds.path(), "w").write(junk)
    assert mybuilds.load() == [] and not os.path.exists(mybuilds.path())
assert any(n.endswith(".bad") for n in os.listdir(os.path.dirname(mybuilds.path())))
mybuilds.PATH = os.path.join(TMP, "settings.json", "x", "builds.json")
open(settings.PATH, "w").write("{}")
try:
    mybuilds.store(got)
    raise SystemExit("no error for a folder that cannot be written")
except OSError:
    pass


# --- traits ---
class Tr:
    def __init__(self, id_, kind, level):
        self.path = next(e["ProfileId"] for e in db().entries if e["Id"] == id_)
        self.id, self.kind, self.level = id_, kind, level

    def set_level(self, v):
        assert 0 <= v <= 10
        self.level = v


class Char:
    SPENDABLE_KINDS = Character.SPENDABLE_KINDS
    archetype, secondary = "Gunslinger", "Challenger"
    trait_gift, trait_cap, trait_budget = Character.trait_gift, Character.trait_cap, Character.trait_budget
    trait_rank = None

    def __init__(self, points):
        self.trait_points = points
        self.all = [Tr("Trait_Vigor", "core", 8), Tr("Trait_Spirit", "core", 3), Tr("Trait_Leech", "trait", 10),
                    Tr("Trait_StrongBack", "archetype_trait", 0)]

    def traits(self):
        return self.all

    def archetypes(self):
        return [type("A", (), {"name": "Challenger", "level": 8})()]

    def levels(self):
        return [x.level for x in self.all]


want = Build({}, [Part("Trait_Vigor", 10), Part("Trait_Spirit", 10), Part("Trait_StrongBack", 5), Part("Trait_Glutton", 4)])
c = Char(85)
n, left = spread_traits(want, c)
assert c.levels() == [8, 10, 0, 0] and n == 2, (c.levels(), n)          # Vigor: two more come from Gunslinger
assert [(p.id, w) for p, w in left] == [("Trait_Vigor", LESS), ("Trait_StrongBack", LESS), ("Trait_Glutton", NOT_OPEN)]
c = Char(11)
spread_traits(want, c)
assert c.levels() == [8, 3, 0, 0], "never more points than there are"
c = Char(None)
spread_traits(want, c)
assert c.levels() == [8, 10, 0, 0]
c = Char(85)
assert spread_traits(Build(a.items, []), c) == (0, []) and c.levels() == [8, 3, 10, 0], "no traits in it: hands off"
print("mybuilds OK")
