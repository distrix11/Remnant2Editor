"""What a character wears, and changing it the way the game stores it.

* An inventory entry carries EquipmentSlotIndex: the slot it is worn in, -1 otherwise.
* A mod, mutator or fragment is linked from both sides. Its own data name the host (EquippedModItemID,
  EquippedModSlotID; slot 0 is left out), and the host lists it in Mods (ModSlot, Mod, ModItemID, ModLevel...).
  Nothing attached = no such properties at all.
* A boss weapon has its mod built in (ModItemID -1), so that slot is fixed.

Archetypes, skills and the prism are shown but not changed: they are tied to traits and to data of their own."""
from .build import SLOT_KEYS, SLOT_TYPES
from .core import ObjectRef, Property, PropertyBag
from .itemdb import db
from .icons import kind_of

RINGS = (12, 13, 14, 15)
KINDS = {0: "long_gun", 1: "hand_gun", 3: "melee", 5: "head", 7: "body", 8: "gloves", 9: "legs"}
REMOVABLE = (5, 7, 8, 9, 6) + RINGS          # weapons and the relic can only be replaced
EDITABLE = (0, 1, 3, 10) + REMOVABLE
PRISM_SLOT = 3


def entry_of(item):
    return db().by_path.get((item.path or "").lower()) if item is not None else None


def _int(v, default=0):
    v = getattr(v, "value", v)
    return v if isinstance(v, int) else default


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

    def host_of(self, item):
        """The item a mod, mutator or fragment is attached to, or None."""
        p = item._iprop("EquippedModItemID")
        return self.by_id.get(_int(p.value, -1)) if p is not None else None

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


def problems(char):
    """Broken links between items and what is attached to them, and slots worn twice (for the tests)."""
    lo, out = Loadout(char), []
    seen = {}
    for i in lo.items:
        s = i.entry["EquipmentSlotIndex"].value
        if s != -1 and seen.setdefault(s, i.id) != i.id:
            out.append("slot %d worn twice" % s)
        slots = [(_int(b["ModSlot"].value), _int(b["ModItemID"].value)) for b in lo._mods(i)]
        for n, k in slots:
            if k == -1:
                continue
            m = lo.by_id.get(k)
            q = m._iprop("EquippedModSlotID") if m is not None else None
            if m is None or lo.host_of(m) is None or lo.host_of(m).id != i.id or (_int(q.value) if q else 0) != n:
                out.append("%d lists %d in slot %d, which does not point back" % (i.id, k, n))
        used = [n for n, k in slots if k != -1]
        if len(set(used)) != len(used):
            out.append("%d has two things in one slot" % i.id)
        h = lo.host_of(i)
        if h is not None and i.id not in [k for _n, k in slots_of(lo, h)]:
            out.append("%d is not listed by %d" % (i.id, h.id))
    return out


def slots_of(lo, host):
    return [(_int(b["ModSlot"].value), _int(b["ModItemID"].value)) for b in lo._mods(host)]
