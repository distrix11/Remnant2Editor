"""Edit test on a COPY of profile.sav: apply edits, write, re-read, check values and
that nothing else in the tree changed. usage: edit_test.py profile.sav workdir"""
import os
import shutil
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from r2save.core import SaveFile  # noqa: E402
from r2save.nav import walk, fmt_value  # noqa: E402
from r2save.profile import Profile, CURRENCIES  # noqa: E402
from r2save.storage import safe_write  # noqa: E402


def snapshot(sf):
    return [(path, p.type.name, fmt_value(p.value)) for path, p, _, _ in walk(sf)]


src, work = sys.argv[1], sys.argv[2]
os.makedirs(work, exist_ok=True)
path = os.path.join(work, "profile_test.sav")
shutil.copy2(src, path)

before = snapshot(SaveFile.load(path))
prof = Profile.load(path)
ch = prof.active_character()
print(ch, "XP", ch.experience, "TP", ch.trait_points)

scrap = ch.find_item(CURRENCIES[0][1])
old_scrap = scrap.quantity
scrap.set_quantity(old_scrap + 1)

missing = [(n, p) for n, p in CURRENCIES if ch.find_item(p) is None]
added = None
if missing:
    added = missing[0]
    ch.set_currency(added[1], 5)
    print("added", added[0])

no_qty = next(i for i in ch.items() if i.instance_type == "ItemInstanceData" and not i.has_quantity_field
              and i.category == "Materials")
no_qty.set_quantity(3)
print("qty field inserted on", no_qty.name)

weapon = next(i for i in ch.items() if i.instance_type == "RangedWeaponInstanceData" and i._iprop("Level") is None)
weapon.set_level(2)
print("level inserted on", weapon.name)

arch = min(ch.archetypes(), key=lambda a: a.xp or 0)      # a finished character has none without XP
arch.set_xp(1000)
print("xp on", arch.name)

deletable = [i for i in ch.items() if not ch.delete_blockers(i) and i.category == "Rings"]
victim = deletable[0] if deletable else None
if victim is not None:
    victim_path = victim.path
    ch.remove_item(victim)
    print("deleted", victim.name)
equipped = next(i for i in ch.items() if i.entry["EquipmentSlotIndex"].value != -1)
try:
    ch.remove_item(equipped)
    raise AssertionError("equipped item must not be deletable")
except ValueError:
    print("equipped item refused:", equipped.name)
spent, avail = ch.trait_budget()
ch.set_trait_points(max(spent, 120))
assert ch.trait_budget() == (spent, max(spent, 120))
for bad in (spent - 1, 10000):
    try:
        ch.set_trait_points(bad)
        raise SystemExit("trait points %d were accepted" % bad)
    except ValueError:
        pass
ch.set_trait_points(avail)
print("trait budget", spent, "/", avail)

# weapons: one of each shape the character does not own yet (melee, plain ranged, ranged with a built-in mod)
from r2save.itemdb import db  # noqa: E402
owned = {(i.path or "").lower() for i in ch.items()}
free = [e for e in db().entries if e.get("Type") == "weapon" and e["ProfileId"].lower() not in owned]
picks = {}
for e in free:
    kind = "melee" if e.get("Subtype") == "Melee Weapon" else ("builtin" if e.get("WeaponOrMod") else "ranged")
    picks.setdefault(kind, e)
new_mod = next((e for e in db().entries if e.get("Type") == "mod" and e["ProfileId"].lower() not in owned), None)
if new_mod is not None:
    ch.add_item(new_mod["ProfileId"], None, "EquipmentModInstanceData")
    print("added mod: %s" % new_mod["Id"])
new_fr = next((e for e in db().catalog() if e["Type"] == "fragment" and e["ProfileId"].lower() not in owned), None)
if new_fr is not None:
    best = ch.best_fragment_level()
    ch.add_item(new_fr["ProfileId"], None, "ItemInstanceData")     # wrong kind on purpose, as for weapons
    print("added fragment: %s level %d" % (new_fr["Id"], best))
new_weapons = {}
for kind, e in picks.items():
    it = ch.add_item(e["ProfileId"], None, "EquipmentInstanceData")   # wrong kind on purpose: weapons get their own shape
    new_weapons[kind] = e
    print("added weapon (%s): %s" % (kind, it.name))
try:
    ch.add_weapon(next(iter(picks.values()))["ProfileId"])
    raise AssertionError("a weapon was added twice")
except ValueError:
    pass

bak = safe_write(prof.sf, path, check_game=False)
print("backup", bak)

prof2 = Profile.load(path)
ch2 = prof2.active_character()
assert ch2.find_item(CURRENCIES[0][1]).quantity == old_scrap + 1
if added:
    it = ch2.find_item(added[1])
    assert it.quantity == 5 and it.instance_type == "ItemInstanceData", it
assert ch2.find_item(no_qty.path).quantity == 3
assert ch2.find_item(weapon.path).level == 2
assert [a for a in ch2.archetypes() if a.path == arch.path][0].xp == 1000
if victim is not None:
    assert ch2.find_item(victim_path) is None
if new_fr is not None:
    m = ch2.find_item(new_fr["ProfileId"])
    assert m.instance_type == "EquipmentModInstanceData" and m.level == best and m.max_level == 31
    assert [(p.name.name, p.type.name) for p in m.instance.props] == [("Level", "ByteProperty")]
if new_mod is not None:
    m = ch2.find_item(new_mod["ProfileId"])
    assert m is not None and m.instance_type == "EquipmentModInstanceData" and not m.instance.props.props
    assert m.entry["EquipmentSlotIndex"].value == -1 and not m.levelable
for kind, e in new_weapons.items():
    it = ch2.find_item(e["ProfileId"])
    props = [p.name.name for p in it.instance.props]
    if kind == "melee":
        assert it.instance_type == "EquipmentInstanceData" and props == [], (it, props)
    else:
        assert it.instance_type == "RangedWeaponInstanceData", it
        assert props == (["AmmoInClip", "Mods"] if kind == "builtin" else ["AmmoInClip"]), props
        assert it._iprop("AmmoInClip").value == ch2.FULL_CLIP
    if kind == "builtin":
        el = it._iprop("Mods").value.value["Mods"].value.items[0]
        assert el["ModItemID"].value == -1 and el["ModLevel"].value.value == 1 and el["ModSlot"].value.value == 0
        mod = db().by_id_ci(e["WeaponOrMod"])
        assert el["Mod"].value.path == mod["ProfileId"], (el["Mod"].value.path, mod["ProfileId"])
    assert it.level == 0 and it.entry["EquipmentSlotIndex"].value == -1

after = snapshot(prof2.sf)
bset, aset = set(before), set(after)
print("tree lines before %d after %d" % (len(before), len(after)))
print("removed:")
for x in sorted(bset - aset, key=str)[:30]:
    print("  -", x)
print("added:")
for x in sorted(aset - bset, key=str)[:40]:
    print("  +", x)
print("ALL ASSERTS PASSED")
