"""What can still be got in a rolled world: small made-up worlds, one for each rule (no save file needed)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from r2save.analyzer import analyze  # noqa: E402
from r2save.itemdb import db  # noqa: E402

D = db()


class V:                                                    # a value the way the save keeps it: .value, .name
    def __init__(self, value):
        self.value = value


class N:
    def __init__(self, name):
        self.name = name


class A:
    def __init__(self, **kw):
        self.__dict__.update(kw)


class Bag(dict):
    @property
    def value(self):
        return self


def path(item):
    e = D.by_id.get(item)
    return e["ProfileId"] if e is not None and e.get("ProfileId") else "/Game/X/%s.%s_C" % (item, item)


def quest(qid, name, done=False, zone=None, items=(), flags=(), destroyed=False):
    props = Bag(ID=V(qid))
    if done:
        props["QuestState"] = V(N("EQuestState::Complete"))
    if zone is not None:
        props["ZoneID"] = V(zone)
    props.update({f: V(1) for f in flags})
    spawns = A(items=[Bag(Destroyed=V(int(got)), SpawnEntry=Bag(ActorBP=V(path(i)), Type=V(N("ESpawnType::Item"))))
                      for i, got in items])
    comps = [A(key="Rewards", props=Bag(Spawns=V(spawns)), variables=None),
             A(key="Loot", props=Bag(Destroyed=V(int(destroyed))), variables=None)]
    return A(path="/Game/Q/%s.%s_C" % (name, name), props=props, components=comps)


class Link:
    def __init__(self, category):
        self.category = category

    def _v(self, _k):
        return N(self.category)


def zone(zid, label, quest_id=0, biome="Fae"):
    return A(id=zid, label=label, quest_id=quest_id, links=lambda: [Link(biome)])


class World:
    is_campaign = True

    def __init__(self, zones, quests, bag=(), log=()):
        self._z, self._q, self._bag = zones, quests, bag
        self.obj, self.save = A(components=[]), A(completed_quests=lambda: set(log))

    def zones(self):
        return self._z

    def quest_objects(self):
        return self._q

    def quest_items(self):
        return [A(path=path(i)) for i in self._bag]

    def quests(self):
        out = {}
        for q in self._q:
            z = q.props.get("ZoneID")
            out[q.props["ID"].value] = (q.path.rsplit(".", 1)[-1][:-2], "Complete" if "QuestState" in q.props else None,
                                        z.value if z else None)
        return out


def can(item, world, owned=()):
    """True: listed as still to be got; False: known there, but not to be got; None: not listed at all."""
    hits = [l for e in analyze(world, [path(i) for i in owned]) for l in e.loot if l.path == path(item)]
    return None if not hits else any(not l.gone for l in hits)


asylum = zone(7, "The Tormented Asylum")
# the Crimson Guard armor needs the Red Prince in the same world
throne = zone(2, "Chamber of the Faithless")
assert can("Armor_Body_CrimsonGuard", World([throne], [])) is False
assert can("Armor_Body_CrimsonGuard", World([throne], [quest(9, "Quest_Miniboss_RedPrince")])) is True

# cut from the game
assert can("Trait_Resonance", World([], [quest(9, "Quest_SideD_Extermination")])) is None

# the web takes things from dungeons this world may not have
for item, dungeon, key in (("Amulet_NightweaversGrudge", "Quest_SideD_TheLament", "Quest_Item_KolketsRazor"),
                           ("Ring_RingOfRetribution", "Quest_SideD_CharnelHouse", "Quest_Item_CharnelHouse_Anklet")):
    assert can(item, World([asylum], [])) is False
    assert can(item, World([asylum], [quest(9, dungeon)])) is True
    assert can(item, World([asylum], [quest(9, dungeon, items=[(key, True)])])) is False, "used up"
    assert can(item, World([asylum], [quest(9, dungeon, items=[(key, True)])], bag=[key])) is True, "in the bag"

# the Tormented Heart was fetched with the Override Pin and traded away
horizon = zone(3, "Timeless Horizon", 30, "Nerud")
pin = "Quest_Item_Core_OverridePin"
assert can("Relic_Consumable_TormentedHeart", World([asylum, horizon], [quest(30, "Quest_Story_TheCore", items=[(pin, False)])]))
assert can("Relic_Consumable_TormentedHeart",
           World([asylum, horizon], [quest(30, "Quest_Story_TheCore", items=[(pin, True)])])) is False

# the medallion went to the web: no feast and no Glutton
feast = quest(9, "Quest_SideD_Ravenous", items=[("Quest_Item_RavenousMedallion", True)])
assert can("Trait_Glutton", World([], [feast]), owned=["Weapon_RunePistol"]) is False
assert can("Trait_Glutton", World([], [feast])) is True, "it may have opened the door"
assert can("Trait_Glutton", World([], [feast], bag=["Quest_Item_RavenousMedallion"]), owned=["Weapon_RunePistol"]) is True

# the box for the Empress: closed or opened, one of the two
red = zone(4, "The Red Throne", 40, "Jungle")
box = [("Quest_Item_OrnateLockbox", True)]
for bag, doe, rebel in (((), False, False), (["Quest_Item_OrnateLockbox"], True, True),
                        (["Quest_Item_ThaenSeed"], False, True)):
    w = World([red], [quest(40, "Quest_Story_Empress", items=box)], bag=bag)
    assert (can("Amulet_RedDoeSigil", w), can("Ring_BurdenOfTheRebel", w)) == (doe, rebel), bag
assert can("Weapon_RoyalBroadsword", World([red], [quest(40, "Quest_Story_Empress")])) is True
assert can("Weapon_RoyalBroadsword", World([red], [quest(40, "Quest_Story_Empress", done=True)])) is False

# N'Erud is gone with Sha'Hala when the pin was used, and only then
tower = zone(5, "Dormant N'Erudian Facility", 50, "Nerud")


def nerud(*flags, done=True):
    return World([horizon, tower, asylum], [quest(30, "Quest_Story_TheCore", flags=flags),
                                            quest(31, "Quest_Boss_NerudGuardian", done=done),
                                            quest(50, "Quest_SideD_Extermination"), quest(60, "Quest_SideD_Ravenous")])


assert can("Trait_Siphoner", nerud("Ending_B")) is False and can("Trait_Glutton", nerud("Ending_B")) is True
assert can("Trait_Siphoner", nerud("Ending_A")) is True
assert can("Trait_Siphoner", nerud("Ending_B", done=False)) is True

# picked up already; a book that lay there; a material in the pocket only has to be crafted
tangle = "Quest_SideD_TheTangle"
assert can("Weapon_EdgeOfTheForest", World([], [quest(9, tangle, items=[("Weapon_EdgeOfTheForest", True)])])) is False
assert can("Weapon_EdgeOfTheForest", World([], [quest(9, tangle, done=True, items=[("Weapon_EdgeOfTheForest", False)])]))
book = analyze(World([asylum], [quest(9, "Quest_Event_TraitBook", zone=7, destroyed=True)]), [])
assert [e.done for e in book if e.kind == "trait"] == [True]
boss = World([], [quest(9, "Quest_Boss_NerudGuardian", done=True)])
assert can("Weapon_Aphelion", boss) is False and can("Weapon_Aphelion", boss, owned=["Material_VoidCinder"]) is True

print("roll OK")
