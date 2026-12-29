"""Game database: items, events (bosses, dungeons, ...) and where items drop.

data/db.json comes from lib.remnant2.analyzer by AndrewSav (MIT, see data/LICENSE-lib.remnant2.analyzer):
https://github.com/AndrewSav/lib.remnant2.analyzer
data/names.json (EN/RU names of items, bosses, locations) comes from RemnantOverseer by Angelore
(MIT, see data/LICENSE-RemnantOverseer): https://github.com/Angelore/remnant-two-overseer
"""
import json
import os
import re
from collections import defaultdict

_DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
_DB_PATH = os.path.join(_DATA, "db.json")
_NAMES_PATH = os.path.join(_DATA, "names.json")
_db = None
_names = None


def names():
    global _names
    if _names is None:
        try:
            with open(_NAMES_PATH, "r", encoding="utf-8") as f:
                _names = json.load(f)
        except Exception:
            import traceback
            traceback.print_exc()
            _names = {}
    return _names


def localized(key, fallback=None):
    """Name for a db Id / quest Id / location label in the current UI language."""
    if not key:
        return fallback
    from .i18n import get_lang, lang_file
    n = names()
    v = lang_file(".names").get(key)
    if v:
        return v
    if get_lang() == "ru":
        v = n.get("ru", {}).get(key)
        if v:
            return v
    v = n.get("en", {}).get(key)
    return v or fallback

# db type -> (instance data class, has quantity). Derived from how the game stores these
# item kinds in real inventories. Everything else (skills, archetypes,
# prisms...) needs extra data and is not offered for adding.
ADD_RULES = {
    "ring": ("EquipmentInstanceData", False),
    "amulet": ("EquipmentInstanceData", False),
    "armor": ("EquipmentInstanceData", False),
    "relic": ("EquipmentInstanceData", False),
    "engram": ("EquipmentInstanceData", False),
    "consumable": ("EquipmentInstanceData", True),
    "concoction": ("EquipmentInstanceData", True),
    "currency": ("ItemInstanceData", True),
    "material": ("ItemInstanceData", True),
    "mutator": ("EquipmentModInstanceData", False),
    "mod": ("EquipmentModInstanceData", False),      # empty until it is put on a weapon, like a mutator
    # weapons have their own shape (ammo, built-in mod): Character.add_item hands them to add_weapon
    "weapon": ("weapon", False),
    # relic fragments always carry a level: add_item hands them to add_fragment
    "fragment": ("fragment", False),
}

# Special / boss weapons: crafted from a boss material, upgraded with Lumenite + Simulacrum, max +10.
# The game keeps most of them under .../Special/...; the rest are recognised by their boss material,
# the Corrupted_ prefix or this list (checked against the Fextralife weapon list, Nov 2026).
SPECIAL_WEAPON_IDS = {"Weapon_AssassinsDagger", "Weapon_RitualistScythe", "Weapon_CrystalStaff", "Weapon_Polygun",
                      "Weapon_Genesis", "Weapon_Redeemer", "Weapon_HarvesterScythe"}
MAX_LEVEL_STANDARD = 20
MAX_LEVEL_SPECIAL = 10
MAX_LEVEL_MUTATOR = 10


def is_special_weapon(entry):
    p = (entry.get("ProfileId") or "").lower()
    return ("/special/" in p or bool(entry.get("Material")) or entry["Id"].startswith("Weapon_Corrupted")
            or entry["Id"] in SPECIAL_WEAPON_IDS)


def max_level_for(path):
    """Highest upgrade level the game allows for an item path: 10 for special (boss) weapons and mutators,
    20 for standard weapons, None when unknown."""
    e = db().by_path.get((path or "").lower())
    if e is None:
        return None
    if e.get("Type") == "weapon":
        return MAX_LEVEL_SPECIAL if is_special_weapon(e) else MAX_LEVEL_STANDARD
    if e.get("Type") == "mutator":
        return MAX_LEVEL_MUTATOR
    if e.get("Type") == "fragment":
        return MAX_LEVEL_FRAGMENT
    return None


# Relic fragment level -> the rarity in its name: five steps per rarity (+0..+4), then Mythic.
# Seen in game: level 21 is "Regal" without a plus, level 31 is "Mythic" with the full bonus.
FRAGMENT_RANKS = ("Cracked", "Ordinary", "Solid", "Polished", "Regal", "Flawless", "Mythic")
MAX_LEVEL_FRAGMENT = 31


def fragment_rank(level):
    """'Regal' for 21, 'Solid +3' for 14, 'Mythic' from 31."""
    level = max(1, int(level or 1))
    if level >= MAX_LEVEL_FRAGMENT:
        return FRAGMENT_RANKS[-1]
    tier, plus = divmod(level - 1, 5)
    return FRAGMENT_RANKS[tier] + (" +%d" % plus if plus else "")


def is_fragment(path):
    return (db().by_path.get((path or "").lower()) or {}).get("Type") == "fragment"


LOOT_TYPES = {"ring", "amulet", "armor", "relic", "engram", "consumable", "concoction", "material",
              "mutator", "weapon", "mod", "fragment", "trait", "armorspecial", "specialmod", "prism", "dream"}

WORLD_NAMES = {
    "World_Base": "Ward 13 / Base", "World_Jungle": "Yaesha", "World_Fae": "Losomn", "World_Nerud": "N'Erud",
    "World_Root": "Root Earth", "World_Labyrinth": "Labyrinth", "World_City": "City",
    "World_DLC1": "DLC1 · Awakened King", "World_DLC2": "DLC2 · Forgotten Kingdom",
    "World_DLC3": "DLC3 · Dark Horizon",
}


class DB:
    def __init__(self, entries):
        self.entries = entries
        self.by_id = {}
        self.by_path = {}
        self.drops = defaultdict(list)      # DropReference -> [item entries]
        for e in entries:
            self.by_id.setdefault(e["Id"], e)
            p = e.get("ProfileId")
            if p:
                self.by_path.setdefault(p.lower(), e)
            ref = e.get("DropReference")
            if ref and p and e.get("Type") in LOOT_TYPES:
                self.drops[ref].append(e)

    def item_name(self, e):
        n = localized(e["Id"], e.get("Name"))
        if not n:
            from .profile import pretty_name
            n = pretty_name(e.get("ProfileId") or e["Id"], use_db=False)
        return self._labelled(e, n.strip())      # a few names in the database have stray spaces

    @staticmethod
    def _labelled(e, name):
        """Engrams are named after their archetype ("Engineer"), which is easy to mistake for armor of the same name
        in a search: show them as "Engram: Engineer"."""
        if e.get("Type") == "engram":
            from .i18n import t
            return t("engram_label", name)
        return name

    def english_name(self, e):
        return names().get("en", {}).get(e["Id"]) or e.get("Name") or e["Id"]

    def name_for_path(self, path):
        e = self.by_path.get((path or "").lower())
        if e is None:
            return None
        n = localized(e["Id"], e.get("Name"))
        return self._labelled(e, n.strip()) if n else None

    def by_id_ci(self, item_id):
        if not item_id:
            return None
        e = self.by_id.get(item_id)
        if e is None:
            if not hasattr(self, "_ci"):
                self._ci = {k.lower(): v for k, v in self.by_id.items()}
            e = self._ci.get(item_id.lower())
        return e

    def event(self, quest_name):
        e = self.by_id.get(quest_name)
        return e if e is not None and e.get("Type") in ("event", "quest") else None

    def traits(self):
        """Every trait in the database (where to get it is in "Note"), sorted by name. Entries marked "Disabled"
        were cut from the game (2 traits, 14 relic fragments) and are never offered."""
        out = [e for e in self.entries if e.get("ProfileId") and e.get("Type") == "trait" and not e.get("Disabled")]
        out.sort(key=lambda e: self.item_name(e).lower())
        return out

    def catalog(self):
        """Every item that can be added from the editor, sorted by type and name.

        Left out: the archetype "hidden container" items (Alien Device, Rusty Medal...). In the game they are
        found in the world and turned into the archetype's engram; added by the editor the game does not accept
        them (reported by a player), and the engram itself can be added directly."""
        out = [e for e in self.entries if e.get("ProfileId") and e.get("Type") in ADD_RULES
               and not e["Id"].startswith("Item_HiddenContainer_") and not e.get("Disabled")]
        out.sort(key=lambda e: (e["Type"], self.item_name(e).lower()))
        return out


def db():
    global _db
    if _db is None:
        try:
            with open(_DB_PATH, "r", encoding="utf-8") as f:
                _db = DB(json.load(f))
        except Exception:
            import traceback
            traceback.print_exc()
            _db = DB([])
    return _db


def archetype_label(name):
    """Archetype name ('Hunter') in the UI language. The names table has no entries for the archetypes
    themselves, but their engrams are named after them ('Engram_Hunter' -> 'Охотник')."""
    if not name:
        return name
    return localized("Engram_" + name.replace(" ", ""), name)


def world_label(world_key):
    return WORLD_NAMES.get(world_key or "", world_key or "—")


def split_camel(s):
    s = re.sub(r"(?<=[a-z])(?=[A-Z0-9])|(?<=[A-Z])(?=[A-Z][a-z])|(?<=[0-9])(?=[A-Za-z])", " ", s)
    return re.sub(r"\s+", " ", s.replace("_", " ")).strip()
