"""What a character wears, and changing it the way the game stores it.

* An inventory entry carries EquipmentSlotIndex: the slot it is worn in, -1 otherwise.
* A mod, mutator or fragment is linked from both sides. Its own data name the host (EquippedModItemID,
  EquippedModSlotID; slot 0 is left out), and the host lists it in Mods (ModSlot, Mod, ModItemID, ModLevel...).
  Nothing attached = no such properties at all.
* A boss weapon has its mod built in (ModItemID -1), so that slot is fixed.

* An archetype in use is recorded in five places: the engram slot, the skill slot, SlotIndex of its Archetype_X trait
  entry (0 primary, 1 secondary, else -1), the character's Archetype / SecondaryArchetype path, and the perks of the
  two archetypes, listed among the traits as Transient (the game's own mark for entries it adds itself).

The prism is shown but not changed."""
import re

from .build import SLOT_KEYS, SLOT_TYPES
from .core import ObjectRef, Property, PropertyBag
from .itemdb import db
from .icons import kind_of

RINGS = (12, 13, 14, 15)
KINDS = {0: "long_gun", 1: "hand_gun", 3: "melee", 5: "head", 7: "body", 8: "gloves", 9: "legs"}
REMOVABLE = (5, 7, 8, 9, 6) + RINGS          # weapons and the relic can only be replaced
EDITABLE = (0, 1, 3, 10) + REMOVABLE
SKILL_OF = {21: 17, 22: 18}                  # engram slot -> skill slot
PRISM_SLOT = 3


def entry_of(item):
    return db().by_path.get((item.path or "").lower()) if item is not None else None


def _int(v, default=0):
    v = getattr(v, "value", v)
    return v if isinstance(v, int) else default


def arch_of(path):
    """'Hunter' for anything in the folder of an archetype, else None."""
    m = re.search(r"/Archetypes/([A-Za-z]+)/", path or "")
    return m.group(1) if m else None


class NotReadyError(ValueError):
    """The archetype was not levelled in the game yet (see Loadout.ready)."""


class Sub:
    """A place for a mod, mutator, fragment or prism on a host item."""
    __slots__ = ("host", "n", "type", "item", "entry", "fixed")

    def __init__(self, host, n, type_, item=None, entry=None, fixed=False):
        self.host, self.n, self.type, self.item, self.entry, self.fixed = host, n, type_, item, entry, fixed


class Loadout:
    def __init__(self, char):
        self.char = char
        self.reload()

    def reload(self):
        self.items = self.char.items()
        self.by_id = {i.id: i for i in self.items}
        self.worn = {}
        for i in self.items:
            slot = i.entry["EquipmentSlotIndex"].value
            if slot in SLOT_KEYS:
                self.worn[slot] = i

    # --- reading -------------------------------------------------------------------------------------------------

    def subs(self, host):
        """[Sub] of a weapon or relic, in slot order."""
        e = entry_of(host)
        if e is None or e["Type"] not in ("weapon", "relic"):
            return []
        if e["Type"] == "relic":
            places = [(0, "fragment"), (1, "fragment"), (2, "fragment"), (PRISM_SLOT, "prism")]
        elif e.get("Subtype") == "Melee Weapon":
            places = [(0, "mutator")]
        else:
            places = [(0, "mod"), (1, "mutator")]
        out = []
        for n, type_ in places:
            item, sub, built_in = None, None, False
            for b in self._mods(host):
                if _int(b["ModSlot"].value) != n:
                    continue
                item = self.by_id.get(_int(b["ModItemID"].value, -1)) if b.get("ModItemID") else None
                sub = entry_of(item) or db().by_path.get((b["Mod"].value.path or "").lower())
                built_in = item is None
            if type_ == "mod" and e.get("WeaponOrMod"):
                built_in, sub = True, sub or db().by_id_ci(e["WeaponOrMod"])
            out.append(Sub(host, n, type_, item, sub, built_in or type_ == "prism"))
        return out

    @staticmethod
    def _mods(host):
        p = host._iprop("Mods")
        inner = p.value.value.get("Mods") if p is not None else None
        return inner.value.items if inner is not None else []

    def fits(self, slot):
        """Owned items that can be worn in a slot, by name."""
        out = []
        for i in self.items:
            e = entry_of(i)
            if e is None or e.get("Type") != SLOT_TYPES.get(slot):
                continue
            if slot in KINDS and kind_of(e) != KINDS[slot]:
                continue
            out.append(i)
        return sorted(out, key=lambda i: db().item_name(entry_of(i)).lower())

    def sub_fits(self, sub):
        """Owned items that can go into a Sub, by name."""
        if sub.fixed:
            return []
        want = None
        if sub.type == "mutator":
            want = "Melee" if entry_of(sub.host).get("Subtype") == "Melee Weapon" else "Ranged"
        out = []
        for i in self.items:
            e = entry_of(i)
            if e is not None and e.get("Type") == sub.type and (want is None or e.get("Subtype") == want):
                out.append(i)
        return sorted(out, key=lambda i: db().item_name(entry_of(i)).lower())

    def attached(self, host):
        """The mods, mutators or fragments in a host (None for one that is not in the inventory). Not a built-in mod."""
        ids = [_int(b["ModItemID"].value, -1) for b in self._mods(host) if b.get("ModItemID")]
        return [self.by_id.get(i) for i in ids if i != -1]

    def host_of(self, item):
        """The item a mod, mutator or fragment is attached to, or None."""
        p = item._iprop("EquippedModItemID")
        return self.by_id.get(_int(p.value, -1)) if p is not None else None

    def skills(self, archetype):
        """Owned skills of an archetype, the first unlocked one first."""
        return sorted((i for i in self.items if (entry_of(i) or {}).get("Type") == "skill"
                       and arch_of(i.path) == archetype), key=lambda i: i.id)

    def skill_fits(self, slot):
        engram = self.worn.get(slot + 4)
        return self.skills(arch_of(engram.path)) if engram is not None else []

    def ready(self, archetype):
        """Can be put on: level 1 or more and a skill unlocked. One that was never started has nothing to put into the
        skill slot, so it has to be started in the game."""
        entry = self._trait_of(archetype)
        return entry is not None and entry["Level"].value >= 1 and bool(self.skills(archetype))

    def _trait_of(self, archetype):
        return next((e for e in self.char._trait_entries()
                     if (e["TraitBP"].value.path or "").endswith(".Archetype_%s_C" % archetype)), None)

    # --- changing ------------------------------------------------------------------------------------------------

    def equip(self, slot, item):
        """Wear an owned item (None = take off). Worn in another ring slot already: the two swap places."""
        if slot not in EDITABLE:
            raise ValueError("this slot cannot be changed")
        old = self.worn.get(slot)
        if item is None:
            if slot not in REMOVABLE:
                raise ValueError("this slot cannot be empty")
            if old is not None:
                old.entry["EquipmentSlotIndex"].value = -1
            return self.reload()
        item = self.by_id.get(item.id)
        if item is None or not any(i.id == item.id for i in self.fits(slot)):
            raise ValueError("this item does not fit the slot")
        if old is not None and old.id == item.id:
            return None
        was = item.entry["EquipmentSlotIndex"].value
        if old is not None:
            old.entry["EquipmentSlotIndex"].value = was
        item.entry["EquipmentSlotIndex"].value = slot
        if slot == 10 and old is not None and not self._mods(item):
            self._move_mods(old, item)
        return self.reload()

    def set_skill(self, slot, item):
        if slot not in SKILL_OF.values() or not any(i.id == item.id for i in self.skill_fits(slot)):
            raise ValueError("this skill does not belong to the archetype")
        self._put(slot, self.by_id[item.id])
        return self.reload()

    def _put(self, slot, item):
        old = self.worn.get(slot)
        if old is not None:
            old.entry["EquipmentSlotIndex"].value = -1
        item.entry["EquipmentSlotIndex"].value = slot
        self.reload()

    def set_archetype(self, slot, engram):
        """Use another owned archetype. The one of the other slot: the two change places, skills included."""
        engram = self.by_id.get(engram.id)
        if slot not in SKILL_OF or engram is None or engram.id not in [i.id for i in self.fits(slot)]:
            raise ValueError("this is not an archetype")
        other = 43 - slot
        now, second = self.worn.get(slot), self.worn.get(other)
        if now is None:
            raise ValueError("this slot is empty")      # the second one opens during the story
        if now.id == engram.id:
            return None
        if second is not None and second.id == engram.id:
            skills = self.worn.get(SKILL_OF[slot]), self.worn.get(SKILL_OF[other])
            pairs = [(slot, second, skills[1]), (other, now, skills[0])]
        else:
            skills = self.skills(arch_of(engram.path))
            if not self.ready(arch_of(engram.path)):
                raise NotReadyError("this archetype was not used in the game yet")
            pairs = [(slot, engram, skills[0])]
        plan = []
        for s, e, skill in pairs:
            entry = self._trait_of(arch_of(e.path))
            field = self.char.obj.props.get("Archetype" if s == 21 else "SecondaryArchetype")
            if entry is None or field is None or skill is None:
                raise ValueError("this archetype was never used by the character")
            plan.append((s, e, skill, entry, field))
        gone = {arch_of(self.worn[s].path) for s, *_ in plan} | {arch_of(e.path) for _s, e, *_ in plan}
        for s, *_ in plan:
            old_tr = self._trait_of(arch_of(self.worn[s].path))
            if old_tr is not None:
                old_tr["SlotIndex"].value = -1
            for k in (s, SKILL_OF[s]):
                if self.worn.get(k) is not None:
                    self.worn[k].entry["EquipmentSlotIndex"].value = -1
        for s, e, skill, entry, field in plan:
            e.entry["EquipmentSlotIndex"].value = s
            skill.entry["EquipmentSlotIndex"].value = SKILL_OF[s]
            entry["SlotIndex"].value = s - 21
            name = arch_of(e.path)
            field.value = "%s/Archetype_%s_UI.Archetype_%s_UI_C" % (
                entry["TraitBP"].value.path.rsplit("/", 1)[0], name, name)
        # perks of the archetypes that changed: the game adds the right ones for the new pair
        traits = self.char._trait_entries()
        traits[:] = [t for t in traits if not (t.get("Transient") and t["Transient"].value
                                               and arch_of(t["TraitBP"].value.path) in gone)]
        return self.reload()

    def _move_mods(self, old, new):
        """Fragments and prism go over to the new relic, so changing it never leaves the character without them."""
        p = old._iprop("Mods")
        if p is None:
            return
        old.instance.props.props.remove(p)
        self._insert(new, p)
        for i in self.items:
            q = i._iprop("EquippedModItemID")
            if q is not None and q.value == old.id:
                q.value = new.id

    def attach(self, sub, item):
        """Put an owned mod, mutator or fragment into a place (None = take it out). It leaves its previous host."""
        host, n = self.by_id[sub.host.id], sub.n
        now = next((s for s in self.subs(host) if s.n == n), None)
        if now is None or now.fixed:
            raise ValueError("this slot cannot be changed")
        if item is not None:
            item = self.by_id.get(item.id)
            if item is None or not any(i.id == item.id for i in self.sub_fits(now)):
                raise ValueError("this item does not fit the slot")
            if now.item is not None and now.item.id == item.id:
                return None
        swap = None
        if item is not None and self.host_of(item) is not None and self.host_of(item).id == host.id:
            swap = _int(item._iprop("EquippedModSlotID").value) if item._iprop("EquippedModSlotID") else 0
        if now.item is not None:
            self._detach(now.item)
        if item is not None:
            self._detach(item)
            self._link(host, n, item)
            if swap is not None and now.item is not None:          # two fragments of one relic change places
                self._link(host, swap, now.item)
        return self.reload()

    def _detach(self, item):
        for host in self.items:
            mods = self._mods(host)
            for b in [b for b in mods if b.get("ModItemID") and _int(b["ModItemID"].value, -1) == item.id]:
                mods.remove(b)
                if not mods:
                    host.instance.props.props.remove(host._iprop("Mods"))
        for key in ("EquippedModItemID", "EquippedModSlotID"):
            p = item._iprop(key)
            if p is not None:
                item.instance.props.props.remove(p)

    def _link(self, host, n, item):
        c = self.char
        self._bag(item)
        props = [c.make_int("EquippedModItemID", host.id)] + ([c.make_byte("EquippedModSlotID", n)] if n else [])
        level = item._iprop("Level")
        at = item.instance.props.props.index(level) if level is not None else len(item.instance.props.props)
        item.instance.props.props[at:at] = props
        sd = c.sd
        none = Property(sd.fname("InstanceData"), sd.fname("ObjectProperty"), ObjectRef(-1, sd.objects), size=4,
                        index=0, pg=b"\0")
        elem = PropertyBag([c.make_byte("ModSlot", n), c.make_ref("Mod", item.entry["ItemBP"].value.index),
                            c.make_int("ModItemID", item.id), c.make_byte("ModLevel", item.level or 0),
                            c.make_bool("HasSavedInstanceData", False), none], terminator=sd.fname("None"))
        if host._iprop("Mods") is None:
            p = c._builtin_mods_prop(item.path)              # the same container, with our element in it
            p.value.value["Mods"].value.items = [elem]
            self._bag(host)
            self._insert(host, p)
        else:
            self._mods(host).append(elem)

    def _bag(self, item):
        o = item.instance
        if o.props is None:
            o.props = PropertyBag(terminator=self.char.sd.fname("None"))
            o.extra = o.extra or b"\0\0\0\0"

    def _insert(self, host, mods):
        """The game keeps Mods right before Level."""
        self._bag(host)
        props, level = host.instance.props.props, host._iprop("Level")
        props.insert(props.index(level) if level is not None else len(props), mods)


# Versions 1.7.0 to 1.11.0 added these with a wrong path to their built-in mod (an error in the item database): the game
# leaves the mod slot empty then, and lets the player put another mod in.
LOST_MODS = ("Weapon_Genesis", "Weapon_Monorail", "Weapon_Redeemer")


def _own_mod(weapon):
    return db().by_id_ci(entry_of(weapon)["WeaponOrMod"])["ProfileId"]


def _mod_id(b):
    return _int(b["ModItemID"].value, -1) if b.get("ModItemID") else -1


def without_own_mod(char):
    """Weapons of LOST_MODS that do not have their built-in mod."""
    out = []
    for i in char.items():
        if (entry_of(i) or {}).get("Id") in LOST_MODS:
            first = [b for b in Loadout._mods(i) if _int(b["ModSlot"].value) == 0]
            if len(first) != 1 or _mod_id(first[0]) != -1 \
                    or (first[0]["Mod"].value.path or "").lower() != _own_mod(i).lower():
                out.append(i)
    return out


def restore_own_mods(char):
    """Give those weapons their mod back. A mod that was put there instead goes back to the inventory, the mutator
    stays. Returns the weapons."""
    todo = without_own_mod(char)
    for weapon in todo:
        lo = Loadout(char)
        weapon = lo.by_id[weapon.id]
        for b in [b for b in lo._mods(weapon) if _int(b["ModSlot"].value) == 0]:
            other = lo.by_id.get(_mod_id(b))
            if other is not None:
                lo._detach(other)
        new = char._builtin_mods_prop(_own_mod(weapon))
        if weapon._iprop("Mods") is None:
            lo._insert(weapon, new)
            continue
        mods = lo._mods(weapon)
        mods[:] = new.value.value["Mods"].value.items + [b for b in mods if _int(b["ModSlot"].value) != 0]
    return todo


MISSING, NOT_USED, NO_PLACE, NOT_OPEN, LESS, NOT_MADE = "missing", "arch", "place", "closed", "less", "prism"


def wear(build, char):
    """Wear everything of a build the character owns. Traits stay as they are, and so do slots the build leaves out.
    Returns (number of changes, [(Part, why it was left out)])."""
    lo, left, n = Loadout(char), [], 0

    def owned(part):
        e = part.entry
        path = ((e or {}).get("ProfileId") or "?").lower()
        return max((i for i in lo.items if (i.path or "").lower() == path), key=lambda i: i.level or 0, default=None)

    def same(a, b):
        return a is not None and a.id == b.id
    for slot in (21, 22):                                   # in this order: the first may move the second one over
        part = build.items.get(slot)
        item = owned(part) if part else None
        if part is None or same(lo.worn.get(slot), item or part):
            continue
        if item is None:
            left.append((part, MISSING))
            continue
        try:
            lo.set_archetype(slot, item)
            n += 1
        except NotReadyError:
            left.append((part, NOT_USED))
        except ValueError:
            left.append((part, NO_PLACE))
    for slot in SLOT_KEYS:
        part = build.items.get(slot)
        if part is None or slot in SKILL_OF:
            continue
        item = owned(part)
        fits = lo.skill_fits(slot) if slot in SKILL_OF.values() else lo.fits(slot)
        if item is None:
            left += [(p, MISSING) for p in [part] + part.parts]
            continue
        if not any(i.id == item.id for i in fits):          # a skill whose archetype could not be set
            left.append((part, NO_PLACE))
            continue
        if not same(lo.worn.get(slot), item):
            lo.set_skill(slot, item) if slot in SKILL_OF.values() else lo.equip(slot, item)
            n += 1
        taken = set()
        for p in part.parts:
            if (p.entry or {}).get("Type") == "prism":      # tied to the relic, never changed here
                now = next((s.entry for s in lo.subs(lo.worn[slot]) if s.type == "prism"), None)
                if now is None or now["Id"] != p.entry["Id"]:
                    left.append((p, NO_PLACE))
                continue
            sub_item = owned(p)
            if sub_item is None:
                left.append((p, MISSING))
                continue
            place = next((s for s in lo.subs(lo.worn[slot]) if s.n not in taken
                          and any(i.id == sub_item.id for i in lo.sub_fits(s))), None)
            if place is None:
                left.append((p, NO_PLACE))
                continue
            taken.add(place.n)
            if not same(place.item, sub_item):
                lo.attach(place, sub_item)
                n += 1
    return n, left


def raise_levels(build, char, apply=True):
    """Upgrade what the character wears to the levels of the build, never lower and never above the game's maximum.
    Returns the number of items changed (apply=False: that would change)."""
    lo, n = Loadout(char), 0

    def up(item, part):
        want = min(part.level or 0, item.max_level or 0) if item is not None and item.levelable else 0
        if item is None or (item.path or "").lower() != ((part.entry or {}).get("ProfileId") or "?").lower() \
                or want <= (item.level or 0):
            return 0
        if apply:
            item.set_level(want)
        return 1
    for slot, part in build.items.items():
        host = lo.worn.get(slot)
        n += up(host, part)
        if host is None:
            continue
        on = [s.item for s in lo.subs(host) if s.item is not None and s.type != "prism"]
        for p in part.parts:
            path = ((p.entry or {}).get("ProfileId") or "?").lower()
            n += up(next((i for i in on if (i.path or "").lower() == path), None), p)
    return n


def set_prism(build, char):
    """Give the prism in the worn relic the bonuses of the build. Its experience stays. A build without a prism changes
    nothing. Returns (0 or 1, [(Part, why not)])."""
    from .build import Part, worn_prism
    from .prism import PrismError
    if not build.rolls:
        return 0, []
    relic = build.items.get(10)
    part = next((p for p in relic.parts if (p.entry or {}).get("Type") == "prism"), None) if relic else None
    part, pr = part or Part("Prism"), worn_prism(char)
    if pr is None:
        return 0, [(part, NO_PLACE)]
    if sorted(pr.bonuses) == sorted(build.rolls):
        return 0, []
    try:
        pr.set_bonuses(build.rolls)
    except PrismError:                                      # nothing was changed yet
        return 0, [(part, NOT_MADE)]
    return 1, []


def spread_traits(build, char):
    """Spend the trait points as in the build: its traits first, everything else back to 0. Never more than the
    character has, nor than fits beside the free points of the archetype. A build without traits changes nothing.
    Returns (number of traits changed, [(Part, why it is lower or left out)])."""
    if not build.traits:
        return 0, []
    mine = [tr for tr in char.traits() if tr.kind in char.SPENDABLE_KINDS]
    by_path = {(tr.path or "").lower(): i for i, tr in enumerate(mine)}
    points, levels, left = char.trait_budget()[1], [0] * len(mine), []
    for part in build.traits:
        i = by_path.get(((part.entry or {}).get("ProfileId") or "?").lower())
        if i is None:
            left.append((part, NOT_OPEN))
            continue
        levels[i] = min(part.level or 0, char.trait_cap(mine[i]))
        if points is not None:
            levels[i] = min(levels[i], max(0, points))
            points -= levels[i]
        if levels[i] < (part.level or 0):
            left.append((part, LESS))
    n = 0
    for tr, v in zip(mine, levels):
        if (tr.level or 0) != v:
            tr.set_level(v)
            n += 1
    return n, left


def problems(char):
    """Broken links between items and what is attached to them, and slots worn twice (for the tests)."""
    lo, out = Loadout(char), []
    seen = {}
    for slot, skill in SKILL_OF.items():
        e, k = lo.worn.get(slot), lo.worn.get(skill)
        if e is None:
            continue
        name = arch_of(e.path)
        entry = lo._trait_of(name)
        field = char._p("Archetype" if slot == 21 else "SecondaryArchetype") or ""
        if k is None or arch_of(k.path) != name or entry is None or entry["SlotIndex"].value != slot - 21 \
                or not field.endswith(".Archetype_%s_UI_C" % name):
            out.append("archetype %s is not set the same everywhere" % name)
    used = [t["SlotIndex"].value for t in char._trait_entries() if t["SlotIndex"].value != -1]
    if len(set(used)) != len(used):
        out.append("two archetypes in one place")
    for i in lo.items:
        s = i.entry["EquipmentSlotIndex"].value
        if s != -1 and seen.setdefault(s, i.id) != i.id:
            out.append("slot %d worn twice" % s)
        for b in lo._mods(i):
            n, k = _int(b["ModSlot"].value), _int(b["ModItemID"].value)
            if k == -1:
                continue
            m = lo.by_id.get(k)
            q = m._iprop("EquippedModSlotID") if m is not None else None
            if m is None or lo.host_of(m) is None or lo.host_of(m).id != i.id or (_int(q.value) if q else 0) != n:
                out.append("%d lists %d in slot %d, which does not point back" % (i.id, k, n))
            elif b.get("ModLevel") is not None and _int(b["ModLevel"].value) != (m.level or 0):
                out.append("%d ModLevel for %d (%d) differs from item level (%d)" % (
                    i.id, k, _int(b["ModLevel"].value), m.level or 0))
        slots = [(_int(b["ModSlot"].value), _int(b["ModItemID"].value)) for b in lo._mods(i)]
        used = [n for n, k in slots if k != -1]
        if len(set(used)) != len(used):
            out.append("%d has two things in one slot" % i.id)
        h = lo.host_of(i)
        if h is not None and i.id not in [k for _n, k in slots_of(lo, h)]:
            out.append("%d is not listed by %d" % (i.id, h.id))
    return out


def slots_of(lo, host):
    return [(_int(b["ModSlot"].value), _int(b["ModItemID"].value)) for b in lo._mods(host)]
