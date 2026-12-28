"""Changing equipment on a COPY of a real profile.sav: usage: loadout_test.py profile.sav
Random changes keep every link intact, survive writing and reading, and putting everything back restores the values."""
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from r2save.core import SaveFile  # noqa: E402
from r2save.loadout import EDITABLE, REMOVABLE, Loadout, NotReadyError, entry_of, problems  # noqa: E402
from r2save.profile import Profile  # noqa: E402


def state(ch):
    lo = Loadout(ch)
    return ({i.id: i.entry["EquipmentSlotIndex"].value for i in lo.items},
            {(i.id, s.n): (s.item.id if s.item else None, (s.entry or {}).get("Id")) for i in lo.items
             for s in lo.subs(i)})


sf = SaveFile.load(sys.argv[1])
ch = Profile(sf).active_character()
assert problems(ch) == [], problems(ch)
if any(a.level < 1 for a in ch.archetypes() if a.slot in (0, 1)):
    sys.exit("pick a save where both archetypes are level 1 or more")
names = {k: ch._p(k) for k in ("Archetype", "SecondaryArchetype")}
start, rnd = state(ch), random.Random(7)
changes = {"wear": 0, "take off": 0, "attach": 0, "detach": 0, "archetype": 0, "skill": 0}
for step in range(600):
    lo = Loadout(ch)
    roll = rnd.random()
    if roll < .15:
        slot = rnd.choice((21, 22))
        try:
            lo.set_archetype(slot, rnd.choice(lo.fits(slot)))
            changes["archetype"] += 1
            assert all(a.level >= 1 for a in ch.archetypes() if a.slot in (0, 1)), "a level 0 archetype was put on"
        except NotReadyError:
            pass
        assert problems(ch) == [], (step, problems(ch))
    elif roll < .25:
        slot = rnd.choice((17, 18))
        lo.set_skill(slot, rnd.choice(lo.skill_fits(slot)))
        changes["skill"] += 1
    elif roll < .6:
        slot = rnd.choice(EDITABLE)
        off = slot in REMOVABLE and rnd.random() < .2
        fit = lo.fits(slot)
        if not off and not fit:
            continue
        lo.equip(slot, None if off else rnd.choice(fit))
        changes["take off" if off else "wear"] += 1
    else:
        # the editor shows the worn relic only: fragments always travel with it
        hosts = [i for i in lo.items if (entry_of(i) or {}).get("Type") == "weapon"] + [lo.worn[10]] * 9
        subs = [s for s in lo.subs(rnd.choice(hosts)) if not s.fixed]
        if not subs:
            continue
        sub = rnd.choice(subs)
        off, fit = rnd.random() < .2, lo.sub_fits(sub)
        if not off and not fit:
            continue
        lo.attach(sub, None if off else rnd.choice(fit))
        changes["detach" if off else "attach"] += 1
    if step % 20 == 0:
        assert problems(ch) == [], (step, problems(ch))
assert problems(ch) == [], problems(ch)
prisms = [s for i in Loadout(ch).items for s in Loadout(ch).subs(i) if s.type == "prism" and s.item]
print("changes", changes, "prisms worn", len(prisms))

import tempfile  # noqa: E402
with tempfile.TemporaryDirectory() as tmp:
    p = os.path.join(tmp, "profile.sav")
    with open(p, "wb") as f:
        f.write(sf.to_bytes())
    again, exact = SaveFile.load_checked(p)
assert exact
again = Profile(again)
c2 = again.active_character()
assert state(c2) == state(ch) and problems(c2) == []

lo = Loadout(c2)                                              # back to how it was
for slot in (21, 22, 21):
    lo.set_archetype(slot, next(i for i in lo.items if start[0][i.id] == slot))
for slot in (17, 18):
    lo.set_skill(slot, next(i for i in lo.items if start[0][i.id] == slot))
for slot in EDITABLE:
    want = next((i for i in lo.items if start[0][i.id] == slot), None)
    if want is not None or slot in REMOVABLE:
        lo.equip(slot, want)
for (host, n), (item, _e) in start[1].items():
    sub = next(s for s in lo.subs(lo.by_id[host]) if s.n == n)
    if not sub.fixed:
        lo.attach(sub, lo.by_id.get(item))
assert problems(c2) == [], problems(c2)
end = state(c2)
diff = [(k, start[n][k], end[n].get(k)) for n in (0, 1) for k in start[n] if start[n][k] != end[n].get(k)]
assert all(c2._p(k) == names[k] for k in names), "archetype paths"
assert not diff and end == start, "not the same after putting everything back: %s" % diff
def kinds(ch, *types):
    return [i for i in ch.items() if (entry_of(i) or {}).get("Type") in types]


# deleting weapons, mods and mutators, whatever is attached to what
ch3 = Profile(SaveFile.load(sys.argv[1])).active_character()
taken = 0
for _ in range(60):
    free = [i for i in kinds(ch3, "weapon", "mod", "mutator") if not ch3.delete_blockers(i)]
    if not free:
        break
    it = rnd.choice(free)
    host, inside = ch3.delete_links(it)
    ids = {i.id for i in ch3.items()}
    ch3.remove_item(it)
    taken += bool(host or inside)
    lo3 = Loadout(ch3)
    assert {i.id for i in ch3.items()} == ids - {it.id} and problems(ch3) == [], (it.name, problems(ch3))
    assert all(lo3.host_of(lo3.by_id[p.id]) is None for p in inside), "what was in it is free again"
    assert host is None or it.id not in [p.id for p in lo3.attached(lo3.by_id[host.id])]
for it in kinds(ch3, "weapon"):
    if it.entry["EquipmentSlotIndex"].value != -1:
        try:
            ch3.remove_item(it)
            raise SystemExit("a worn weapon was deleted")
        except ValueError:
            pass
buf = ch3.profile.sf.to_buffer()
assert SaveFile.from_buffer(buf).to_buffer() == buf
print("deleted weapons and mods, taken apart:", taken)

from r2save.build import Build, Part, capture, parse  # noqa: E402
from r2save.loadout import wear  # noqa: E402
want = capture(c2)
assert wear(want, c2) == (0, []), "a build that is on already changes nothing"
hist = [want]
for _ in range(12):                                           # mix the gear up, then put on earlier builds by their code
    lo = Loadout(c2)
    for slot in EDITABLE:
        lo.equip(slot, rnd.choice(lo.fits(slot)))
    for slot in (0, 1, 3, 10):
        for s in lo.subs(lo.worn[slot]):
            if not s.fixed:
                lo.attach(s, rnd.choice(lo.sub_fits(s)))
    for slot in (21, 22):
        try:
            lo.set_archetype(slot, rnd.choice(lo.fits(slot)))
        except NotReadyError:
            pass
    hist.append(capture(c2))
    target = parse(rnd.choice(hist).code())
    n, left = wear(target, c2)
    assert not left and problems(c2) == [], (left, problems(c2))
    got = capture(c2)
    for slot, p in target.items.items():
        q = got.items[slot]
        assert q.id == p.id and {x.id for x in p.parts} <= {x.id for x in q.parts}, (slot, p.id, q.id)
odd = Build({12: Part("Ring_FromTheFuture"), 13: Part(want.items[12].id), 14: Part(want.items[12].id)})
n, left = wear(odd, c2)                                        # unknown ring, and one ring asked for twice
assert [(p.id, w) for p, w in left] == [("Ring_FromTheFuture", "missing")] and problems(c2) == []

# the prism of a build: only on demand, whole or not at all, and the save stays sound
from r2save.build import worn_prism  # noqa: E402
from r2save.loadout import set_prism  # noqa: E402
FIVE = [("ArmorFlat", 10), ("MovementSpeedEvadeSpeed", 10), ("HealthPercent", 10), ("CastSpeed", 10), ("ModDamage", 10)]
pr = worn_prism(c2)
if pr is not None:
    was, xp = pr.bonuses, pr.xp
    assert capture(c2).rolls == was
    full = parse(Build(want.items, want.traits, "", FIVE + [("Outlaw", 1)]).code())
    wear(full, c2)
    assert worn_prism(c2).bonuses == was, "wearing a build alone leaves the prism alone"
    assert set_prism(full, c2) == (1, []) and set_prism(full, c2) == (0, []) and problems(c2) == []
    assert worn_prism(c2).bonuses == full.rolls and worn_prism(c2).xp == xp
    for rolls in (FIVE[:4] + [("ModDamage", 1000)], FIVE + [("SwapSpeed", 1)], [("Outlaw", 1)], [("FromAMod", 1)],
                  [("ArmorFlat", 0)], [("ArmorFlat", 5)] * 2):
        n, left = set_prism(Build(want.items, [], "", rolls), c2)
        assert n == 0 and [w for _p, w in left] == ["prism"] and worn_prism(c2).bonuses == full.rolls, rolls
    assert set_prism(Build(want.items), c2) == (0, [])
    buf = again.sf.to_buffer()
    assert SaveFile.from_buffer(buf).to_buffer() == buf
print("loadout OK")
