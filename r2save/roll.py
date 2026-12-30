"""Can an item still be got in a rolled world? The database only says where things drop; whether one was picked up, was
given up by a choice, or needs something this world does not have is read from the quests of the save.

The rules follow lib.remnant2.analyzer (MIT, Andrew Savinykh) plus a few choices it does not know. In doubt an item stays
available: a line too many is better than a hidden item."""
import re

from .core import StructProp
from .itemdb import db

RIBBONS = {"Amulet_GoldenRibbon": ("Council Chamber", "Gilded Chambers", "Glistering Cloister"),
           "Amulet_SilverRibbon": ("The Great Hall", "Pathway of the Fallen", "Shattered Gallery")}
QUILTED = {"Quest_Boss_NightWeaver", "Quest_Miniboss_BloatKing", "Quest_Miniboss_DranGrenadier",
           "Quest_Miniboss_FaeArchon", "Quest_Miniboss_RedPrince", "Quest_SideD_CrimsonHarvest",
           "Quest_SideD_FaeCouncil", "Quest_SideD_Ravenous", "Quest_SideD_ThreeMenMorris",
           "Quest_SideD_TownTurnToDust", "Quest_SideD_CharnelHouse"}
IMPOSTERS = ("Quest_Boss_Faelin", "Quest_Boss_Faerlin")          # only one of them can be killed
FEAST = ("Trait_Glutton", "Weapon_BoneChopper", "Amulet_NeckboneNecklace", "Ring_FeastmastersSignet",
         "Quest_Item_OTK_FeastmasterLeftovers")                 # behind the door the Ravenous Medallion opens
VENDORS = {"Nimue": ("Nimue's Retreat", "Beatific Palace"), "Bedel": ("The Forbidden Grove",),
           "Leywise": ("Forlorn Coast",), "Walt": ("Ancient Canopy",)}         # all others live in Ward 13


def leaf(path):
    s = (path or "").rsplit(".", 1)[-1]
    return s[:-2] if s.endswith("_C") else s


def _plain(v):
    """The bare value of a property: a number, a name or a path."""
    for _ in range(4):
        for a in ("name", "path", "value"):
            if hasattr(v, a):
                v = getattr(v, a)
                break
        else:
            return v
    return v


def _bag(p):
    return p.value.value if isinstance(p.value, StructProp) else p.value


class Quest:
    """What one quest of the roll says about itself."""
    __slots__ = ("id", "name", "done", "zone_id", "obj", "destroyed")

    def __init__(self, obj):
        p = obj.props
        self.obj, self.name = obj, re.sub(r"(_OneShot)?(_V2)?$", "", leaf(obj.path))
        self.id = p["ID"].value
        st, z = p.get("QuestState"), p.get("ZoneID")
        self.done = st is not None and str(_plain(st.value)).endswith("::Complete")
        self.zone_id = z.value if z is not None else None
        loot = next((c for c in obj.components or () if c.key == "Loot" and c.props is not None), None)
        d = loot.props.get("Destroyed") if loot is not None else None
        self.destroyed = d is not None and bool(_plain(d.value))

    def flag(self, name):
        """A property or a dialogue variable of the quest that is set."""
        p = self.obj.props.get(name)
        if p is not None and _plain(p.value):
            return True
        return any(v.name.name == name and str(_plain(v.value)) not in ("0", "None", "False")
                   for c in self.obj.components or () if c.variables is not None for v in c.variables.items)

    def spawns(self):
        """(name of an item the quest puts into the world, has it been picked up)."""
        for c in self.obj.components or ():
            sp = c.props.get("Spawns") if c.props is not None else None
            for b in sp.value.items if sp is not None else ():
                e = b.get("SpawnEntry")
                e = _bag(e) if e is not None else None
                a, k = (e.get("ActorBP"), e.get("Type")) if e is not None else (None, None)
                name = leaf(_plain(a.value)) if a is not None and isinstance(_plain(a.value), str) else ""
                if name and k is not None and str(_plain(k.value)).endswith("::Item"):
                    d = b.get("Destroyed")
                    yield name, d is not None and bool(_plain(d.value))


class Roll:
    def __init__(self, world, owned):
        self.world, self.db = world, db()
        self.owned = {leaf(p).lower() for p in owned}
        self.zones = world.zones()
        self.labels = {z.label for z in self.zones}
        self.quests = [Quest(o) for o in world.quest_objects()]
        self.by_name = {}
        for q in self.quests:
            self.by_name.setdefault(q.name, q)
        self.bag = {leaf(i.path).lower() for i in world.quest_items()}
        self.picked = {}                                    # item: every copy of it in this roll was picked up
        for q in self.quests:
            for name, gone in q.spawns():
                self.picked[name.lower()] = self.picked.get(name.lower(), True) and gone
        core, boss = self.by_name.get("Quest_Story_TheCore"), self.by_name.get("Quest_Boss_NerudGuardian")
        self.pin_used = core is not None and core.flag("Ending_B")
        # the Override Pin destroys N'Erud together with Sha'Hala: nobody can go there again in this roll
        lost = self.pin_used and boss is not None and boss.done
        self.lost = {z.id for z in self.zones if lost and self._biome(z) == "Nerud"}
        self.lost_quests = {z.quest_id for z in self.zones if z.id in self.lost}
        self.lost_labels = {z.label for z in self.zones if z.id in self.lost}
        self._memo = {}

    @staticmethod
    def _biome(zone):
        for link in zone.links():
            c = _plain(link._v("Category"))
            if c and c != "None":
                return c
        return None

    # --- where ---------------------------------------------------------------------------------------------------

    def _place_lost(self, quest=None, label=None):
        if quest is not None:
            return quest.id in self.lost_quests or quest.zone_id in self.lost
        return label in self.lost_labels

    def _has(self, item_id):
        return item_id.lower() in self.owned or item_id.lower() in self.bag

    def _spent(self, item_id):
        """A quest item that was found here and handed over or used."""
        return bool(self.picked.get(item_id.lower())) and not self._has(item_id)

    def _source(self, e):
        """(is the place of this item in the roll at all, its quest)."""
        kind, ref = e.get("DropType"), e.get("DropReference") or ""
        if kind == "Event":
            q = self.by_name.get(ref)
            return q is not None and not self._place_lost(quest=q), q
        if kind == "Location":
            return any(x == "Ward 13" or x in self.labels and x not in self.lost_labels
                       for x in (y.strip() for y in ref.split("|"))), None
        if kind == "Vendor":
            if ref == "Drzyr Replicator":
                q = self.by_name.get("Quest_OverworldPOI_TheCustodian")
                return q is not None and not self._place_lost(quest=q), None
            return ref not in VENDORS or any(x in self.labels for x in VENDORS[ref]), None
        if kind == "World":
            q = self.by_name.get("Quest_Event_" + e["Id"])
            return q is None or not q.destroyed and not self._place_lost(quest=q), None
        return True, None

    # --- can it be got -------------------------------------------------------------------------------------------

    def open(self, e, quest=None, label=None):
        """May the item `e` still be got here? `quest` or `label`: the place it is listed under."""
        if e.get("Disabled"):
            return False                                    # cut from the game
        if quest is not None or label is not None:
            if self._place_lost(quest, label):
                return False
        if not self._left(e, quest):
            return False
        return self._choice(e) and self._needs(e)

    def _left(self, e, quest):
        """Not picked up yet. A boss or an event that is over has given what it had, a dungeon has not."""
        gone = self.picked.get(e["Id"].lower(), self.picked.get(leaf(e.get("ProfileId")).lower()))
        mat = e.get("Material")
        if gone is None and mat:
            gone = self.picked.get(mat.lower())
        if mat and self._has(mat):
            return True                                     # it only has to be crafted
        if gone is not None:
            return not gone
        if quest is None or not quest.done:
            return True
        kind = (self.db.event(quest.name) or {}).get("Subtype")
        return kind == "dungeon" or quest.name.startswith("Quest_RootEarth_Zone")

    def _flag(self, quest, name):
        q = self.by_name.get(quest)
        return q is not None and q.flag(name)

    def _meta(self, name):
        """A variable of the campaign or adventure itself."""
        return any(v.name.name == name and str(_plain(v.value)) not in ("0", "None", "False")
                   for c in self.world.obj.components or () if c.variables is not None for v in c.variables.items)

    def _choice(self, e):
        """The items whose way to them depends on more than their place."""
        i = e["Id"]
        if i in RIBBONS:
            q = self.by_name.get("Quest_Injectable_GoldenHall_SilverGold")
            z = next((z.label for z in self.zones if q is not None and z.id == q.zone_id), None)
            return z in RIBBONS[i] or not any(z in v for v in RIBBONS.values())
        if i.endswith("_CrimsonGuard"):
            return "Quest_Miniboss_RedPrince" in self.by_name
        if i == "Relic_Consumable_QuiltedHeart":
            done = self.world.save.completed_quests() | set(self.by_name)
            return len(QUILTED & done) + any(x in done for x in IMPOSTERS) >= 6
        if i == "Relic_Consumable_ProfaneHeart":
            return self.world.is_campaign
        if i in ("Relic_Consumable_VoidHeart", "Ring_DowngradedRing"):
            return "Quest_Story_TheCore" in self.by_name and not self.pin_used
        if i in ("Weapon_Deceit", "Weapon_Godsplitter"):
            return self._has(e["Material"]) or not any(self.by_name[x].done for x in IMPOSTERS if x in self.by_name)
        if i == "Ring_FaelinsSigil":
            return not self._flag("Quest_Boss_Faerlin", "ReceivedFaelinReward")
        if i == "Ring_FaerinsSigil":
            return not self._flag("Quest_Boss_Faerlin", "ReceivedFaerinReward")
        if i == "Amulet_OneTrueKingSigil":                  # one roll gives one sigil, so the other must be there already
            return self._has("Ring_FaelinsSigil") or self._has("Ring_FaerinsSigil")
        if i == "Ring_BandOfTheFanatic":                    # the preacher speaks only to who came in his robes
            return not self._meta("OTKDockAggro") and not self._flag("Quest_Story_OneTrueKing", "ReceivedReward") \
                and all(self._has("Armor_%s_Ritualist" % x) for x in ("Body", "Gloves", "Head", "Legs"))
        if i == "Armor_Head_TopHat":
            return not self._meta("OTKDockAggro")
        if i == "MetaGem_Dreadful":
            return not self._meta("OTKDockPreacherDead")
        if i == "Mod_Familiar":
            return not self._flag("Quest_Global_TheHunterDream", "Killed_DreamHuntress")
        if i == "Amulet_RedDoeSigil":                       # for the box as it was found
            return not self._spent("Quest_Item_OrnateLockbox")
        if i == "Ring_BurdenOfTheRebel":                    # for the seed out of the box
            return self._has("Quest_Item_ThaenSeed") or not self._spent("Quest_Item_OrnateLockbox")
        if i == "Weapon_RoyalBroadsword":                   # in the prison one gets to by fighting the Empress early on
            q = self.by_name.get("Quest_Story_Empress")
            return q is None or not q.done
        if i in FEAST:                                      # the medallion went to the Nightweaver's Web instead
            return not (self._spent("Quest_Item_RavenousMedallion")
                        and (self._has("Material_DecrepitRune") or self._has("Weapon_RunePistol")))
        return True

    def _needs(self, e):
        """'A, B | C' of the database: A and B, or C, which the character has or can get in this roll."""
        rule = e.get("Prerequisite")
        if not rule:
            return True
        return any(all(self.reachable(x.strip()) for x in part.split(",") if x.strip()) for part in rule.split("|"))

    def reachable(self, item_id):
        """The character has this item or can still get it in this roll."""
        if item_id in self._memo:
            return self._memo[item_id]
        e = self.db.by_id.get(item_id)
        if e is None or not e.get("ProfileId") or e.get("Type") in ("engram", "award", "challenge", "achievement"):
            return True
        self._memo[item_id] = False                         # against going in circles
        ok = self._has(item_id) or leaf(e["ProfileId"]).lower() in self.owned | self.bag
        if not ok:
            there, quest = self._source(e)
            ok = there and self.open(e, quest)
        self._memo[item_id] = ok
        return ok
