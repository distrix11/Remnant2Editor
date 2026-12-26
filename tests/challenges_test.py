"""Challenges: every objective of the item database has a text and a target, and progress is counted right."""
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from r2save import challenges as ch, i18n  # noqa: E402
from r2save.itemdb import db  # noqa: E402


class V:
    def __init__(self, value):
        self.value = value


class Bag(dict):
    pass


class Obj:
    def __init__(self, **kw):
        self.__dict__.update(kw)


def fake(progress, awards=()):
    """A character and a profile with these counters ({id: n}) and account awards."""
    items = [Bag(ObjectiveID=V(V(struct.pack("<4I", *(int(x, 16) for x in i.split("-"))))), Progress=V(n))
             for i, n in progress.items()]
    comp = Obj(props=Bag(ObjectiveProgressList=V(Obj(items=items))))
    refs = [Obj(path="/Game/X/%s.%s_C" % (a, a)) for a in awards]
    root = Obj(props=Bag(AccountAwards=V(Obj(items=refs))))
    return Obj(components={"Challenge": comp}), Obj(sf=Obj(data=Obj(objects=[root])))


entries = {e["Id"]: e for e in db().entries if e["Type"] in ("challenge", "achievement")}
assert len(entries) > 140
none = ch.build(Obj(components={}), fake({})[1])
shown = {s.e["Id"] for g in none for s in g.steps}
assert sorted(e["Name"].split(" - ")[0] for i, e in entries.items() if i not in shown) == sorted(ch.UNKNOWN)
assert not any(g.have or g.done or g.share for g in none) and len({g.key for g in none}) == len(none)
for e in entries.values():                      # the targets agree with the counts the database does have
    if e.get("ChallengeCount"):
        g = next(g for g in none if any(s.e is e for s in g.steps))
        assert g.target == int(e["ChallengeCount"]), (g.key, g.target)
for lang in i18n.LANGS:
    i18n.set_lang(lang)
    for g in ch.build(*fake({})):
        assert g.text and g.english and g.target > 0 and all(s.name for s in g.steps), g.key

goals = {g.key: g for g in none}
bosses = goals["AccountAward_DefeatAllBosses"]
assert len(bosses.steps) == bosses.target == 20 and bosses.rewards
flop = goals["AccountAward_FlopDodge"].steps[0].e["Id"]
got = {g.key: g for g in ch.build(*fake({flop: 40, bosses.steps[0].e["Id"]: 1, bosses.steps[1].e["Id"]: 3}))}
assert (got["AccountAward_FlopDodge"].have, got["AccountAward_FlopDodge"].share) == (40, 0.4)
assert got["AccountAward_DefeatAllBosses"].have == 2 and not got["AccountAward_DefeatAllBosses"].done
over = next(g for g in ch.build(*fake({flop: 1000})) if g.key == "AccountAward_FlopDodge")
assert over.done and over.have == over.target == 100
acc = next(g for g in ch.build(*fake({flop: 5}, ["AccountAward_FlopDodge"])) if g.key == "AccountAward_FlopDodge")
assert acc.done and acc.account and acc.have == 5, "earned with another character"
order = ch.build(*fake({flop: 99}))
assert order[0].key == "AccountAward_FlopDodge" and [g.done for g in order] == sorted(g.done for g in order)
print("challenges OK (%d)" % len(none))
