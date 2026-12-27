"""High level editing API for profile.sav (characters, inventory, archetypes)."""
import re

from .nav import walk, _walk_bag
from .core import (SaveFile, SaveData, UObject, PropertyBag, Property, FName, ObjectRef,
                   ByteProp, StructProp, ArrayStructProp, SaveFormatError)

SCRIPT = "/Script/GunfireRuntime."

# Known currencies / materials (path -> display name). Shown in the "Materials" view
# even when the character does not own them yet.
CURRENCIES = [
    ("Scrap", "/Game/World_Base/Items/Materials/Scraps/Material_Scraps.Material_Scraps_C"),
    ("Lumenite Crystal", "/Game/World_Base/Items/Materials/LumeniteCrystal/Material_LumeniteCrystal.Material_LumeniteCrystal_C"),
    ("Corrupted Lumenite Crystal", "/Game/World_Base/Items/Materials/LumeniteCrystal/Material_LumeniteCorrupted.Material_LumeniteCorrupted_C"),
    ("Corrupted Shard (max 10)", "/Game/World_Base/Items/Materials/LumeniteCrystal/Material_CorruptedShard.Material_CorruptedShard_C"),
    ("Relic Dust", "/Game/World_Base/Items/Materials/GemFragments/Material_RelicDust.Material_RelicDust_C"),
    ("Simulacrum", "/Game/World_Base/Items/Materials/Simulacrum/Material_Simulacrum.Material_Simulacrum_C"),
    ("Iron", "/Game/World_Base/Items/Materials/Irons/01_Iron/Material_Iron.Material_Iron_C"),
    ("Forged Iron", "/Game/World_Base/Items/Materials/Irons/02_ForgedIron/Material_ForgedIron.Material_ForgedIron_C"),
    ("Galvanized Iron", "/Game/World_Base/Items/Materials/Irons/03_GalvanizedIron/Material_GalvanizedIron.Material_GalvanizedIron_C"),
    ("Hardened Iron", "/Game/World_Base/Items/Materials/Irons/04_HardenedIron/Material_HardenedIron.Material_HardenedIron_C"),
    ("Blood Moon Essence", "/Game/World_Jungle/Items/Materials/World/BloodMoonEssence/Material_BloodMoonEssence.Material_BloodMoonEssence_C"),
    ("Alien Alloy (DLC3)", "/Game/World_DLC3/Items/Special/AlienAlloy/Material_AlienAlloy.Material_AlienAlloy_C"),
    ("Mythril Alloy (DLC3)", "/Game/World_DLC3/Items/Special/MythrilAlloy/Material_MythrilAlloy.Material_MythrilAlloy_C"),
    ("Ancient Alloy (DLC3)", "/Game/World_DLC3/Items/Special/AncientAlloy/Material_AncientAlloy.Material_AncientAlloy_C"),
]
CURRENCY_NAMES = {p: n for n, p in CURRENCIES}

# Total XP an archetype needs for each level 0..10 (Remnant 2 wiki, "Archetypes"; level 10 = 117125 matches real
# saves, and archetype levels in real saves fall between these thresholds). The game caps XP at level 10.
ARCHETYPE_LEVEL_XP = (0, 5000, 10750, 17565, 25640, 35205, 46545, 59980, 75900, 94770, 117125)
ARCHETYPE_MAX_XP = ARCHETYPE_LEVEL_XP[-1]


def archetype_level_for_xp(xp):
    """Archetype level (0..10) for a total XP value."""
    v = max(0, int(xp or 0))
    return max(i for i, need in enumerate(ARCHETYPE_LEVEL_XP) if v >= need)


def archetype_xp_for_level(level):
    """Smallest total XP that gives `level` (0..10)."""
    return ARCHETYPE_LEVEL_XP[max(0, min(10, int(level)))]

_PREFIXES = ("Material_", "Consumable_", "Ring_", "Amulet_", "Weapon_", "Armor_", "Relic_",
             "RelicFragment_", "Mod_", "Gem_", "Trait_", "Archetype_", "Engram_", "Quest_Item_",
             "Quest_Hidden_Item_", "Item_HiddenContainer_", "Item_", "MetaGem_", "Talisman_", "Perk_", "SkillTrait_", "Skill_", "Head_", "Body_", "Legs_", "Gloves_")


def pretty_name(path, use_db=True):
    if not path:
        return "?"
    if use_db:
        from .itemdb import db
        name = db().name_for_path(path)
        if name:
            return name
    if path in CURRENCY_NAMES:
        return CURRENCY_NAMES[path]
    leaf =path.rsplit("/", 1)[-1].split(".", 1)[0]
    stripped = True
    while stripped:
        stripped = False
        for p in _PREFIXES:
            if leaf.startswith(p) and len(leaf) > len(p):
                leaf = leaf[len(p):]
                stripped = True
                break
    leaf = leaf.replace("_", " ")
    leaf = re.sub(r"(?<=[a-z])(?=[A-Z0-9])|(?<=[A-Z])(?=[A-Z][a-z])", " ", leaf)
    return re.sub(r"\s+", " ", leaf).strip()


def category(path):
    if not path:
        return "?"
    if "/Items/" in path:
        rest = path.split("/Items/", 1)[1]
        c = rest.split("/", 1)[0]
        if "/" not in rest:
            # the asset sits directly in /Items/ ('Quest_Hidden_Item_X.Quest_Hidden_Item_X_C'): no folder to name it
            c = "Quest" if rest.startswith("Quest") else "Other"
    else:
        c = "Other"
    if c == "Trinkets":
        c = "Amulets" if "/Amulets/" in path else "Rings" if "/Rings/" in path else c
    if c == "Weapons":
        if "/Melee/" in path:
            c = "Melee"
    return c


class Item:
    """One inventory entry."""

    def __init__(self, char, entry):
        self.char = char
        self.entry = entry  # PropertyBag of the InventoryItem struct

    @property
    def id(self):
        return self.entry["ID"].value

    @property
    def path(self):
        return self.entry["ItemBP"].value.path

    @property
    def name(self):
        return pretty_name(self.path)

    @property
    def category(self):
        return category(self.path)

    @property
    def instance(self):
        ref = self.entry.get("InstanceData")
        return ref.value.obj if ref is not None else None

    @property
    def instance_type(self):
        o = self.instance
        return o.path.replace(SCRIPT, "") if o is not None else None

    def _iprop(self, key):
        o = self.instance
        if o is None or o.props is None:
            return None
        return o.props.get(key)

    @property
    def quantity(self):
        p = self._iprop("Quantity")
        if p is not None:
            return p.value
        return 1 if self.instance_type in ("ItemInstanceData",) or self.has_quantity_field else None

    @property
    def has_quantity_field(self):
        return self._iprop("Quantity") is not None

    @property
    def stackable(self):
        """True for items whose count is meaningful (materials, consumables)."""
        if self.has_quantity_field:
            return True
        c = self.category
        return self.instance_type == "ItemInstanceData" and c in ("Materials", "CraftingMaterial", "Consumables")

    @property
    def level(self):
        p = self._iprop("Level")
        if p is None:
            return 0 if self.levelable else None
        v = p.value
        return v.value if isinstance(v, ByteProp) else v

    @property
    def levelable(self):
        t = self.instance_type
        if "/Items/Mods/" in (self.path or ""):       # weapon mods have no level in the game
            return False
        from .itemdb import db
        e = db().by_path.get((self.path or "").lower())
        if e is not None:
            return e.get("Type") in ("weapon", "mutator", "fragment")
        return t in ("RangedWeaponInstanceData", "EquipmentModInstanceData") or (
            t == "EquipmentInstanceData" and self.category in ("Weapons", "Melee"))

    @property
    def max_level(self):
        """10 for special (boss) weapons and mutators, 20 for standard weapons, 31 for relic fragments, None if unknown."""
        from .itemdb import max_level_for
        return max_level_for(self.path)

    @property
    def is_special_weapon(self):
        from .itemdb import MAX_LEVEL_SPECIAL, db
        e = db().by_path.get((self.path or "").lower())
        return bool(e) and e.get("Type") == "weapon" and self.max_level == MAX_LEVEL_SPECIAL

    def set_quantity(self, qty):
        qty = int(qty)
        if not (0 < qty <= 2147483647):
            raise ValueError("quantity must be 1..2147483647")
        o = self.instance
        if o is None:
            raise SaveFormatError("item has no instance data")
        p = self._iprop("Quantity")
        if p is not None:
            p.value = qty
            return
        if o.props is None:
            o.props = PropertyBag(terminator=self.char.sd.fname("None"))
            if not o.extra:
                o.extra = b"\0\0\0\0"
        o.props.props.append(self.char.make_int("Quantity", qty))

    def _sync_host_mod_level(self, level):
        """When an attached mutator or relic fragment is upgraded, keep ModLevel in its host's Mods array in sync."""
        item_id = self.id
        for other in self.char.items():
            mods_prop = other._iprop("Mods")
            if mods_prop is None:
                continue
            inner = mods_prop.value.value.get("Mods")
            if inner is None:
                continue
            for bag in inner.value.items:
                mid = bag.get("ModItemID")
                if mid is not None and mid.value == item_id:
                    ml = bag.get("ModLevel")
                    if ml is not None:
                        if isinstance(ml.value, ByteProp):
                            ml.value.value = level
                        else:
                            ml.value = level

    def set_level(self, level, allow_over_max=False):
        level = int(level)
        if not (0 <= level <= 255):
            raise ValueError("level must be 0..255")
        mx = self.max_level
        if mx is not None and level > mx and not allow_over_max:
            raise ValueError("%s can be upgraded to +%d at most%s" % (
                self.name, mx, " (special / boss weapon)" if self.is_special_weapon else ""))
        o = self.instance
        p = self._iprop("Level")
        if p is not None:
            if isinstance(p.value, ByteProp):
                p.value.value = level
            else:
                p.value = level
            self._sync_host_mod_level(level)
            return
        if level == 0:
            self._sync_host_mod_level(level)
            return
        if o is None:
            raise SaveFormatError("item has no instance data")
        if o.props is None:
            o.props = PropertyBag(terminator=self.char.sd.fname("None"))
            if not o.extra:
                o.extra = b"\0\0\0\0"
        o.props.props.append(self.char.make_byte("Level", level))
        self._sync_host_mod_level(level)

    def __repr__(self):
        return "Item(%d %s q=%s l=%s)" % (self.id, self.name, self.quantity, self.level)


class Archetype:
    def __init__(self, char, entry):
        self.char = char
        self.entry = entry

    @property
    def path(self):
        return self.entry["TraitBP"].value.path

    @property
    def name(self):
        return pretty_name(self.path)

    @property
    def level(self):
        return self.entry["Level"].value

    @property
    def xp(self):
        p = self.entry.get("InstanceData")
        return p.value if p is not None else 0

    @property
    def slot(self):
        return self.entry["SlotIndex"].value

    def set_xp(self, xp):
        xp = int(xp)
        if not (0 <= xp <= ARCHETYPE_MAX_XP):
            raise ValueError("XP must be 0..%d" % ARCHETYPE_MAX_XP)
        p = self.entry.get("InstanceData")
        if p is None:
            raise SaveFormatError("archetype entry has no XP field")
        p.value = xp


# The four traits every character has from the start. The game keeps many ordinary traits (Bloodstream, Leech...)
# in the same Traits/Core folder, so the folder alone does not make a trait "core".
CORE_TRAITS = ("Trait_Vigor", "Trait_Endurance", "Trait_Spirit", "Trait_Expertise")
TRAIT_MAX = 10
# The primary archetype puts five points of its own into the base traits, in the order of CORE_TRAITS. They are not in
# the save. A trait stops at 10 together with them, and the game hands back every point above that.
# From remnant2.wiki.gg (Core Trait Allocation); Gunslinger and Medic also seen on a real character.
CORE_GIFTS = {
    "alchemist": (1, 0, 2, 2), "archon": (1, 1, 3, 0), "challenger": (3, 2, 0, 0), "engineer": (2, 3, 0, 0),
    "explorer": (0, 2, 2, 1), "gunslinger": (2, 1, 0, 2), "handler": (1, 1, 0, 3), "hunter": (1, 2, 0, 2),
    "invader": (0, 4, 1, 0), "invoker": (2, 0, 0, 3), "medic": (2, 0, 1, 2), "ritualist": (0, 0, 3, 2),
    "summoner": (1, 0, 3, 1), "warden": (0, 1, 2, 2),
}


def trait_kind(path):
    """'archetype' (the archetype itself, holds its XP), 'core' (the four base traits), 'perk' (perks and skill
    traits of an archetype), 'archetype_trait' (unlocked by an archetype at level 10, e.g. Fortify) or 'trait'.

    Folders are misleading: Gifted and Barrier sit under /Archetypes/, Amplitude under /Traits/Archetype/ although
    it is found in the Labyrinth, Leech under /Traits/Core/. The item database says how each trait is unlocked."""
    p = path or ""
    leaf = p.rsplit("/", 1)[-1].split(".", 1)[0]
    if leaf.startswith("Archetype_"):
        return "archetype"
    if leaf in CORE_TRAITS:
        return "core"
    if leaf.startswith(("Perk_", "SkillTrait_")):
        return "perk"
    if archetype_trait_of(path) is not None:
        return "archetype_trait"
    return "trait"


def archetype_trait_of(path):
    """Archetype name ('Engineer') whose level 10 unlocks this trait, or None."""
    from .itemdb import db
    e = db().by_path.get((path or "").lower())
    m = re.match(r"Reach (\w+) level 10", (e or {}).get("Note") or "")
    return m.group(1) if m else None


class Trait:
    def __init__(self, char, entry):
        self.char = char
        self.entry = entry

    @property
    def path(self):
        return self.entry["TraitBP"].value.path

    @property
    def name(self):
        return pretty_name(self.path)

    @property
    def level(self):
        return self.entry["Level"].value

    @property
    def kind(self):
        return trait_kind(self.path)

    def set_level(self, lvl):
        lvl = int(lvl)
        if not (0 <= lvl <= 10):
            raise ValueError("trait level must be 0..10")
        self.entry["Level"].value = lvl


class Character:
    def __init__(self, profile, slot, obj):
        self.profile = profile
        self.slot = slot
        self.obj = obj  # SavedCharacter UObject
        blob = obj.props["CharacterData"].value
        self.sd = blob.value  # nested SaveData
        if not isinstance(self.sd, SaveData):
            raise SaveFormatError("unexpected character data")
        self.master = self.sd.objects[0]
        self.components = {c.key: c for c in (self.master.components or [])}

    # -- summary --
    def _p(self, key, default=None):
        p = self.obj.props.get(key)
        return p.value if p is not None else default

    @property
    def archetype(self):
        return pretty_name(self._p("Archetype") or "").replace(" UI", "")

    @property
    def secondary(self):
        return pretty_name(self._p("SecondaryArchetype") or "").replace(" UI", "")

    @property
    def power_level(self):
        return self._p("PowerLevel")

    @property
    def item_level(self):
        return self._p("ItemLevel")

    @property
    def trait_rank(self):
        return self._p("TraitRank")

    def _comp_prop(self, comp, key):
        c = self.components.get(comp)
        if c is None or c.props is None:
            return None
        return c.props.get(key)

    @property
    def experience(self):
        p = self._comp_prop("Progression", "Experience")
        return p.value if p is not None else None

    @property
    def trait_points(self):
        p = self._comp_prop("Traits", "TraitPoints")
        return p.value if p is not None else None

    TRAIT_POINTS_MAX = 85               # what the game itself gives out

    def set_trait_points(self, n):
        """How many trait points the character has, spent ones included. More than TRAIT_POINTS_MAX is accepted by
        the game; fewer than spent is refused, because the game would take the traits apart."""
        n, p = int(n), self._comp_prop("Traits", "TraitPoints")
        if p is None:
            raise ValueError("no trait points in this save")
        if not self.trait_budget()[0] <= n <= 9999:
            raise ValueError("trait points must be between the spent ones and 9999")
        p.value = n

    # -- property builders (names go into this character's names table) --
    def make_int(self, name, value):
        sd = self.sd
        return Property(sd.fname(name), sd.fname("IntProperty"), int(value), size=4, index=0, pg=b"\0")

    def make_bool(self, name, value):
        sd = self.sd
        return Property(sd.fname(name), sd.fname("BoolProperty"), 1 if value else 0, size=0, index=0, pg=b"\0")

    def make_ref(self, name, index):
        sd = self.sd
        return Property(sd.fname(name), sd.fname("ObjectProperty"), ObjectRef(index, sd.objects),
                        size=4, index=0, pg=b"\0")

    def make_byte(self, name, value):
        sd = self.sd
        bp = ByteProp()
        bp.enum_name = sd.fname("None")
        bp.pg = b"\0"
        bp.value = int(value)
        return Property(sd.fname(name), sd.fname("ByteProperty"), bp, size=1, index=0, pg=None)

    # -- inventory --
    @property
    def _inv(self):
        c = self.components.get("Inventory")
        if c is None:
            raise SaveFormatError("character has no inventory")
        return c.props

    def items(self):
        return [Item(self, e) for e in self._inv["Items"].value.items]

    def find_item(self, path):
        low = (path or "").lower()
        for it in self.items():
            if (it.path or "").lower() == low:
                return it
        return None

    def _next_object_number(self):
        nums = [o.name.number for o in self.sd.objects
                if not o.was_loaded and o.name is not None and o.name.number is not None]
        return (min(nums) - 1) if nums else None

    def add_item(self, path, quantity=None, instance_type="ItemInstanceData"):
        """Add a brand-new inventory entry. For materials use ItemInstanceData + quantity,
        for rings/amulets EquipmentInstanceData without quantity. A weapon (by its path, or instance_type
        "weapon" from ADD_RULES) always gets the weapon shape from add_weapon, whatever instance_type says."""
        from .itemdb import db
        e = db().by_path.get((path or "").lower())
        if instance_type == "weapon" or (e is not None and e.get("Type") == "weapon"):
            return self.add_weapon(path)
        if instance_type == "fragment" or (e is not None and e.get("Type") == "fragment"):
            return self.add_fragment(path)
        return self._add_entry(path, quantity, instance_type)

    def _add_entry(self, path, quantity, instance_type):
        if self.find_item(path) is not None:
            raise ValueError("item already in inventory")
        if not path or not path.startswith("/Game/") or "." not in path:
            raise ValueError("item path must look like /Game/.../Name.Name_C")
        if quantity is not None:
            quantity = int(quantity)
            if not (0 < quantity <= 2147483647):
                raise ValueError("quantity must be 1..2147483647")
        sd = self.sd
        bp_index = self._bp_index(path)
        # InstanceData object
        inst = UObject()
        inst.was_loaded = 0
        inst.path = SCRIPT + instance_type
        inst.name = sd.fname(instance_type, self._next_object_number())
        inst.outer_id = 0
        inst.props = PropertyBag(terminator=sd.fname("None"))
        if quantity is not None:
            inst.props.props.append(self.make_int("Quantity", quantity))
        inst.extra = b"\0\0\0\0"
        inst.is_actor = 0
        inst_index = sd.add_object(inst)
        # inventory entry
        inv = self._inv
        items = inv["Items"].value
        idgen = inv.get("IDGen")
        max_id = max([e["ID"].value for e in items.items] or [0])
        new_id = max(max_id, idgen.value if idgen is not None else max_id) + 1
        if idgen is not None:
            idgen.value = new_id
        entry = PropertyBag([
            self.make_int("ID", new_id),
            self.make_ref("ItemBP", bp_index),
            self.make_bool("New", True),
            self.make_bool("Favorited", False),
            self.make_bool("Hidden", False),
            self.make_int("EquipmentSlotIndex", -1),
            self.make_ref("InstanceData", inst_index),
        ], terminator=sd.fname("None"))
        items.items.append(entry)
        return Item(self, entry)

    # Item kinds the editor lets you delete: plain equipment, weapons, mods and stackables. Relics, fragments,
    # archetype items, currencies and quest items carry links the game expects, so they stay.
    DELETABLE_TYPES = ("weapon", "mod", "mutator", "ring", "amulet", "armor", "consumable", "concoction", "material")

    def delete_blockers(self, item):
        """Reasons the item must not be deleted, as (code, detail) pairs; empty list = safe to delete.
        Codes: type, equipped, radial."""
        from .itemdb import db
        out = []
        low = (item.path or "").lower()
        e = db().by_path.get(low)
        kind = e.get("Type") if e else None
        if kind not in self.DELETABLE_TYPES or "/archetypes/" in low:
            out.append(("type", kind or "?"))
        slot = item.entry.get("EquipmentSlotIndex")
        if slot is not None and slot.value != -1:
            out.append(("equipped", slot.value))
        rs = self.components.get("RadialShortcuts")
        if rs is not None and rs.props is not None:
            for _, p, _b, _s in _walk_bag(rs.props, "", self.sd):
                if p.name.name == "ItemBP" and getattr(p.value, "path", None) == item.path:
                    out.append(("radial", ""))
                    break
        return out

    def delete_links(self, item):
        """(the weapon it is attached to or None, [mods and mutators in it]): remove_item() takes them apart, so the
        rest stays in the inventory."""
        from .loadout import Loadout
        lo = Loadout(self)
        item = lo.by_id.get(item.id)
        if item is None:
            return None, []
        hosts = [h for h in lo.items if any(i is not None and i.id == item.id for i in lo.attached(h))]
        return (hosts[0] if hosts else lo.host_of(item)), [i for i in lo.attached(item) if i is not None]

    def remove_item(self, item, force=False):
        """Remove one inventory entry, taking out of it what is attached. Raises ValueError when delete_blockers() objects (unless force).
        The entry's InstanceData object stays in the object table unreferenced: removing it would
        renumber every object reference in the save, and the game drops unreferenced objects on its
        next save anyway."""
        if not force:
            why = self.delete_blockers(item)
            if why:
                raise ValueError("cannot delete %s: %s" % (item.name, ", ".join(c for c, _ in why)))
        items = self._inv["Items"].value.items
        if any(e is item.entry for e in items):
            host, inside = self.delete_links(item)
            if host is not None or inside:
                from .loadout import Loadout
                lo = Loadout(self)
                for part in inside + ([lo.by_id[item.id]] if host is not None else []):
                    lo._detach(part)
        for i, e in enumerate(items):
            if e is item.entry:
                del items[i]
                return
        raise ValueError("item is not in this inventory")

    # Weapons are stored like the game stores a freshly crafted / picked up one (checked on real saves):
    #   melee:  EquipmentInstanceData with no properties
    #   ranged: RangedWeaponInstanceData with AmmoInClip = 10000 (the game's "full clip" value)
    #   ranged with a built-in mod (boss weapons, e.g. Nightfall): also Mods = [the built-in mod in slot 0,
    #   ModItemID -1, ModLevel 1], the mod being part of the weapon rather than a separate inventory item.
    FULL_CLIP = 10000

    def _bp_index(self, path):
        """Object-table index of a was-loaded reference to a blueprint path (added if missing)."""
        sd = self.sd
        idx = next((o.object_index for o in sd.objects if o.was_loaded and o.path == path), None)
        if idx is None:
            o = UObject()
            o.was_loaded = 1
            o.path = path
            idx = sd.add_object(o)
        return idx

    def _builtin_mods_prop(self, mod_path):
        sd = self.sd
        none = sd.fname("None")
        slot = self.make_byte("ModSlot", 0)
        level = self.make_byte("ModLevel", 1)
        empty = Property(sd.fname("InstanceData"), sd.fname("ObjectProperty"), ObjectRef(-1, sd.objects),
                         size=4, index=0, pg=b"\0")
        elem = PropertyBag([slot, self.make_ref("Mod", self._bp_index(mod_path)), self.make_int("ModItemID", -1),
                            level, self.make_bool("HasSavedInstanceData", False), empty], terminator=none)
        arr = ArrayStructProp()
        arr.outer_type = sd.fname("StructProperty")
        arr.pg = b"\0"
        arr.name_index = sd.fname("Mods").index
        arr.type_index = sd.fname("StructProperty").index
        arr.size = 0
        arr.index = 0
        arr.struct_type = sd.fname("EquipmentModData")
        arr.guid = b"\0" * 16
        arr.inner_pg = b"\0"
        arr.items = [elem]
        inner = PropertyBag([Property(sd.fname("Mods"), sd.fname("ArrayProperty"), arr, size=0, index=0, pg=None)],
                            terminator=none)
        sp = StructProp()
        sp.type = sd.fname("EquipmentMods")
        sp.guid = b"\0" * 16
        sp.pg = b"\0"
        sp.value = inner
        return Property(sd.fname("Mods"), sd.fname("StructProperty"), sp, size=0, index=0, pg=None)

    def add_weapon(self, path):
        """Add a weapon at +0, shaped like the game's own entries (see above). Returns the new Item."""
        from .itemdb import db
        d = db()
        e = d.by_path.get((path or "").lower())
        if e is None or e.get("Type") != "weapon":
            raise ValueError("not a known weapon: %s" % path)
        sub = e.get("Subtype")
        if sub == "Melee Weapon":
            return self._add_entry(e["ProfileId"], None, "EquipmentInstanceData")
        if sub not in ("Long Gun", "Hand Gun"):
            raise ValueError("unknown weapon kind %r" % sub)
        mod_path = None
        if e.get("WeaponOrMod"):
            m = d.by_id_ci(e["WeaponOrMod"])
            if m is None or not m.get("ProfileId"):
                raise ValueError("built-in mod %s of %s is not in the item database" % (e["WeaponOrMod"], e["Id"]))
            mod_path = m["ProfileId"]
        it = self._add_entry(e["ProfileId"], None, "RangedWeaponInstanceData")
        props = it.instance.props.props
        props.append(self.make_int("AmmoInClip", self.FULL_CLIP))
        if mod_path:
            props.append(self._builtin_mods_prop(mod_path))
        return it

    def best_fragment_level(self):
        """Highest level among the character's relic fragments (1 when there are none)."""
        from .itemdb import db
        kinds = db().by_path
        return max([it.level or 1 for it in self.items()
                    if (kinds.get((it.path or "").lower()) or {}).get("Type") == "fragment"] or [1])

    def add_fragment(self, path, level=None):
        """Add a relic fragment. The game always stores its level (which decides the rarity); a new one gets the
        level of the character's best fragment, so it is one the game has already given out."""
        from .itemdb import db
        e = db().by_path.get((path or "").lower())
        if e is None or e.get("Type") != "fragment" or e.get("Disabled"):
            raise ValueError("not a known relic fragment: %s" % path)
        level = self.best_fragment_level() if level is None else int(level)
        if not (1 <= level <= 255):
            raise ValueError("fragment level must be 1..255")
        it = self._add_entry(e["ProfileId"], None, "EquipmentModInstanceData")
        it.instance.props.props.append(self.make_byte("Level", level))
        return it

    def set_currency(self, path, qty):
        qty = int(qty)
        if not (0 < qty <= 2147483647):
            raise ValueError("quantity must be 1..2147483647")
        it = self.find_item(path)
        if it is None:
            return self.add_item(path, qty, "ItemInstanceData")
        it.set_quantity(qty)
        return it

    # -- traits / archetypes --
    def _trait_entries(self):
        p = self._comp_prop("Traits", "Traits")
        return p.value.items if p is not None else []

    def archetypes(self):
        return [Archetype(self, e) for e in self._trait_entries()
                if "/Archetypes/" in (e["TraitBP"].value.path or "")
                and e["TraitBP"].value.path.rsplit("/", 1)[-1].startswith("Archetype_")]

    def traits(self):
        return [Trait(self, e) for e in self._trait_entries()]

    SPENDABLE_KINDS = ("core", "trait", "archetype_trait")

    def trait_gift(self, trait):
        """(points, archetype) a worn archetype adds to this trait for free, (0, "") if none: the primary one to the
        base traits, both to the trait they unlock (as many as their level)."""
        worn = [self.archetype, self.secondary]
        if trait.kind == "core":
            leaf = (trait.path or "").rsplit("/", 1)[-1].split(".", 1)[0]
            gifts = CORE_GIFTS.get(worn[0].replace(" ", "").lower())
            n = gifts[CORE_TRAITS.index(leaf)] if gifts else 0
            return (n, worn[0]) if n else (0, "")
        if trait.kind == "archetype_trait":
            name = (archetype_trait_of(trait.path) or "").lower()
            for a in self.archetypes():
                if a.name.lower() == name and name in [w.lower() for w in worn]:
                    return min(TRAIT_MAX, a.level or 0), a.name
        return 0, ""

    def trait_cap(self, trait):
        """The highest level that own points can give this trait now. The trait of a worn archetype takes none."""
        n, name = self.trait_gift(trait)
        return 0 if name and trait.kind == "archetype_trait" else TRAIT_MAX - n

    def find_trait(self, path):
        low = (path or "").lower()
        return next((t for t in self.traits() if (t.path or "").lower() == low), None)

    def add_trait(self, path, level=0):
        """Unlock a trait: append an entry shaped exactly like the game's own (Transient, Level, SlotIndex,
        InstanceData, TraitBP, bNewTrait). Level 0 = unlocked with no points spent, as the game stores a freshly
        found trait; bNewTrait shows the "new" marker in the trait menu."""
        if self.find_trait(path) is not None:
            raise ValueError("trait already unlocked")
        if not path.startswith("/Game/") or "." not in path:
            raise ValueError("trait path must look like /Game/.../Trait_X.Trait_X_C")
        if trait_kind(path) in ("archetype", "perk", "core"):
            raise ValueError("archetypes, perks and the base traits are managed by the game")
        level = int(level)
        if not 0 <= level <= 10:
            raise ValueError("trait level must be 0..10")
        p = self._comp_prop("Traits", "Traits")
        if p is None:
            raise SaveFormatError("character has no trait list")
        sd = self.sd
        bp_index = self._bp_index(path)
        entry = PropertyBag([
            self.make_bool("Transient", False),
            self.make_int("Level", level),
            self.make_int("SlotIndex", -1),
            self.make_int("InstanceData", 0),
            self.make_ref("TraitBP", bp_index),
            self.make_bool("bNewTrait", True),
        ], terminator=sd.fname("None"))
        p.value.items.append(entry)
        return Trait(self, entry)

    def trait_budget(self):
        """(spent, available) trait points. Spent = levels of core, regular, and unlocked archetype traits
        (archetypes and perks are free); available = TraitPoints (falls back to TraitRank)."""
        spent = sum(t.level for t in self.traits() if t.kind in self.SPENDABLE_KINDS)
        avail = self.trait_points if self.trait_points is not None else self.trait_rank
        return spent, avail

    def __repr__(self):
        return "Character(%d %s/%s PL%s)" % (self.slot, self.archetype, self.secondary, self.power_level)


class Profile:
    def __init__(self, savefile):
        if not savefile.is_profile:
            raise SaveFormatError("not a profile.sav")
        self.sf = savefile

    @classmethod
    def load(cls, path):
        return cls(SaveFile.load(path))

    @property
    def root(self):
        return self.sf.data.objects[0]

    def characters(self):
        out = []
        chars = self.root.props["Characters"].value.items
        for slot, ref in enumerate(chars):
            if ref.index != -1 and ref.obj is not None:
                out.append(Character(self, slot, ref.obj))
        return out

    @property
    def active_slot(self):
        p = self.root.props.get("ActiveCharacterIndex")
        return p.value if p is not None else 0

    def active_character(self):
        chars = self.characters()
        for c in chars:
            if c.slot == self.active_slot:
                return c
        return chars[0] if chars else None
