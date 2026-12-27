"""Challenges and achievements: how far a character has got, and what each of them unlocks.

The game keeps a counter per objective in the character's Challenge component (ObjectiveProgressList: ObjectiveID,
Progress; an objective that was never started is not listed). The item database knows the objectives and the account
awards made of them, and the items name the award they need. The awards an account has are in the profile
(AccountAwards), so one that was earned with another character counts too. Nothing here is ever changed."""
import struct

from . import settings
from .i18n import get_lang, lang_file
from .itemdb import db, world_label

CHALLENGE, ACHIEVEMENT = "challenge", "achievement"

# Awards of the game: Id -> (target of a single counter, English, Russian). Several objectives = one step each.
AWARDS = {
    "AccountAward_FinishCampaign_Survivor": (1, "Finish the campaign on any difficulty",
                                             "Пройти кампанию на любой сложности"),
    "AccountAward_FinishCampaign_Veteran": (1, "Finish the campaign on Veteran or higher",
                                            "Пройти кампанию на «Ветеране» или выше"),
    "AccountAward_FinishCampaign_Nightmare": (1, "Finish the campaign on Nightmare or higher",
                                              "Пройти кампанию на «Кошмаре» или выше"),
    "AccountAward_FinishCampaign_Apocalypse": (1, "Finish the campaign on Apocalypse",
                                               "Пройти кампанию на «Апокалипсисе»"),
    "AccountAward_FinishCampaign_Hardcore": (1, "Finish the campaign in Hardcore", "Пройти кампанию в хардкоре"),
    "AccountAward_FinishCampaign_Hardcore_Veteran": (1, "Finish the campaign in Hardcore on Veteran",
                                                     "Пройти кампанию в хардкоре на «Ветеране»"),
    "AccountAward_Complete5Biomes": (5, "Finish 5 worlds", "Пройти 5 миров"),
    "AccountAward_Complete15Biomes": (15, "Finish 15 worlds", "Пройти 15 миров"),
    "AccountAward_Complete30Biomes": (30, "Finish 30 worlds", "Пройти 30 миров"),
    "AccountAward_DefeatXWorldBosses": (10, "Defeat 10 world bosses", "Победить 10 боссов мира"),
    "AccountAward_HardcoreYaesha": (1, "Defeat a world boss of Yaesha in Hardcore",
                                    "Победить босса мира Yaesha в хардкоре"),
    "AccountAward_HardcoreLosomn": (1, "Defeat a world boss of Losomn in Hardcore",
                                    "Победить босса мира Losomn в хардкоре"),
    "AccountAward_HardcoreNerud": (1, "Defeat a world boss of N'Erud in Hardcore",
                                   "Победить босса мира N'Erud в хардкоре"),
    "AccountAward_HardcoreLabyrinth": (1, "Defeat the boss of the Labyrinth in Hardcore",
                                       "Победить босса Labyrinth в хардкоре"),
    "AccountAward_DefeatAllBosses": (1, "Defeat all bosses of the base game", "Победить всех боссов основной игры"),
    "AccountAward_HighFiveTeamate": (1, "High five someone in co-op", "Дать пять напарнику в кооперативе"),
    "AccountAward_Die15Times": (15, "Die 15 times", "Умереть 15 раз"),
    "AccountAward_FlopDodge": (100, "Flop 100 times when dodging", "Упасть плашмя 100 раз при уклонении"),
    "AccountAward_Polygun": (1, "Find the Polygun", "Найти Полипушку"),
    "AccountAward_Anguish": (1, "Find Anguish", "Найти Пытку"),
    "AccountAward_Genesis": (1, "Find Genesis", "Найти Генезис"),
    "AccountAward_Redeemer": (1, "Find the Redeemer", "Найти Искупителя"),
    "AccountAward_QuiltedHeart": (1, "Find the Quilted Heart", "Найти Стёганое сердце"),
    "AccountAward_VoidHeart": (1, "Find the Void Heart", "Найти Опустошенное сердце"),
    "AccountAward_OneTrueKingSigil": (1, "Find the One True King Sigil", "Найти Символ Истинного короля"),
    "AccountAward_NimuesRibbon": (1, "Find Nimue's Ribbon", "Найти Ленточку Нимуэ"),
    "AccountAward_AllSeeingEye": (1, "Find the All Seeing Eye", "Найти Всевидящее око"),
}

# Objectives without an award of their own: the part of the name before " - " -> the same.
OBJECTIVES = {
    "Die 10 Times": (10, "Be killed by bosses 10 times on Apocalypse", "Погибнуть от боссов 10 раз на «Апокалипсисе»"),
    "Break 15 Statues": (15, "Break 15 statues of yourself", "Разбить 15 своих статуй"),
    "Defeat the OTK without taking any damage.": (1, "Defeat the One True King without taking damage",
                                                  "Победить Истинного короля, не получив урона"),
    "Defeat 50 Boss Rush Bosses": (50, "Defeat 50 bosses in Boss Rush", "Победить 50 боссов в Boss Rush"),
    "Defeat 200 Boss Rush Bosses": (200, "Defeat 200 bosses in Boss Rush", "Победить 200 боссов в Boss Rush"),
    "Defeat 500 Boss Rush Bosses": (500, "Defeat 500 bosses in Boss Rush", "Победить 500 боссов в Boss Rush"),
}
# What these ask for is not known, so they are not shown.
UNKNOWN = ("Revive Allies", "Earth Not Orth")

# Achievements by title: (target, Russian description); the English description is in the database.
ACHIEVEMENTS = {
    "Blue Goddess": (1, "Встретить Нимуэ"),
    "Familiar Face": (1, "Встретить флейтиста"),
    "Equal Measures": (1, "Узнать своё мировоззрение у Мейдры"),
    "Not a Janitor": (1, "Встретить Покровителя"),
    "Tall Tales": (1, "Выслушать все истории Мадтута"),
    "Am I Seeing This?": (10, "Победить 10 аберраций"),
    "Ghost in the Machine": (25, "Победить 25 аберраций"),
    "Not So Special Now": (100, "Победить 100 особых врагов"),
    "Quest for Survival": (1, "Победить босса мира"),
    "Only Human": (1, "Победить босса в одиночной игре, не получив урона"),
    "Chaos": (1, "Победить Разорителя"),
    "Dark Designs": (1, "Победить Ночную Ткачиху"),
    "Forever is a Long Time Coming": (1, "Победить последнего босса"),
    "Gleaming the Cube": (1, "Победить босса Labyrinth"),
    "Madman's Paradise": (1, "Победить Тал Рату"),
    "Power Surge": (1, "Победить стража Н'еруда"),
    "The God Gambit": (1, "Победить Осквернение (Many Faces)"),
    "The Killing Jar": (1, "Победить корневого богомола (Root Mantis)"),
    "Traitor": (1, "Победить самозванца среди фэйри"),
    "Red Room": (1, "Найти комнату Кровавой луны"),
    "The Agenda": (1, "Найти лабораторию Лето"),
    "Boss'n Up": (1, "Создать оружие босса"),
    "Edgelord": (10, "Собрать 10 видов оружия ближнего боя"),
    "Cutting Edge": (20, "Собрать 20 видов оружия ближнего боя"),
    "First of Many": (1, "Выбрать первый архетип"),
    "Duality": (1, "Надеть второй архетип"),
    "Shhh...It's a Secret": (1, "Получить секретный архетип"),
    "Top Performer": (10, "Поднять любой архетип до 10 уровня"),
    "Not Your Average Trait": (1, "Получить не стартовый трейт"),
    "All These Traits...": (10, "Получить 10 трейтов"),
    "Proving Grounds": (20, "Получить 20 трейтов"),
    "Scrap Collector": (50000, "Собрать 50 000 Scrap"),
    "Scrap Hoarder": (100000, "Собрать 100 000 Scrap"),
    "Strapped": (15, "Собрать 15 стволов"),
    "The Trigger": (30, "Собрать 30 стволов"),
    "The Web": (1, "Получить предмет из паутины Ночной Ткачихи"),
    "Was This Supposed To Happen?": (1, "Получить альтернативную награду босса мира"),
    "The Collector": (10, "Собрать 10 реликвий"),
    "Bad Moon Rising": (1, "Создать предмет на алтаре Кровавой луны"),
    "Carnage in C-Minor": (1, "Сыграть тайную мелодию на водяной арфе"),
    "Expanding Horizons": (1, "Создать не стартовый мод"),
    "Crafty": (15, "Создать 15 модов"),
    "Trait Chaser": (10, "Поднять любой трейт до 10"),
    "Maxed Out!": (1, "Получить все очки трейтов"),
    "Almost There": (5, "Улучшить оружие босса до +5"),
    "The Ultimate Weapon": (10, "Улучшить оружие босса до +10"),
    "Good, But Could Be Better!": (10, "Улучшить обычное оружие до +10"),
    "No One Should Have All That Power": (20, "Улучшить обычное оружие до +20"),
    "Make Some Room": (1, "Увеличить запас реликвии"),
    "Transmutate": (10, "Улучшить мутатор до +10"),
    "Regicide": (1, "Победить Истинного короля"),
    "A Foul Feast": (1, "Отнести объедки тому, кто им не рад"),
    "Succession": (1, "Открыть единственную истинную концовку"),
    "Master of the Dark Arts": (1, "Получить архетип «Мастер обрядов»"),
    "You Shall Pass": (1, "Получить награду от хранителя моста"),
    "Requiem of the Forgotten Kingdom": (1, "Пройти историю «Забытого королевства»"),
    "Thank You For Being a Friend": (1, "Завести друга"),
    "The Burden Hardest to Bear": (1, "Сделать трудный выбор"),
    "Master of Elements": (1, "Получить архетип «Колдун»"),
    "Triple Takeover": (1, "Получить арбалет «Троица»"),
    "The Ultimate Doom": (1, "Пройти историю «Тёмного горизонта»"),
    "B.O.T.": (1, "Найти хорошее в прототипе"),
    "The Master Builder": (1, "Выполнить задачу Искры"),
    "Master of Technology": (1, "Получить архетип «Смотритель»"),
    "Still Not a Janitor": (1, "Выслушать признание Покровителя"),
}


class Step:
    """One objective: a counter that has to reach `target`."""
    __slots__ = ("e", "have", "target")

    def __init__(self, e, have, target):
        self.e, self.have, self.target = e, have, target

    @property
    def done(self):
        return self.have >= self.target

    @property
    def name(self):
        """What is to be defeated, for goals of several steps."""
        refs = [r.strip() for r in (self.e.get("DropReference") or "").split("|")]
        if self.e.get("DropType") == "World":
            return world_label(refs[0])
        names = [db().item_name(x) for x in (db().by_id_ci(r) for r in refs) if x is not None]
        return " / ".join(names) or self.e["Name"].split(" - ")[0]


class Goal:
    """A challenge or an achievement."""
    __slots__ = ("key", "kind", "title", "text", "english", "steps", "rewards", "account")

    def __init__(self, key, kind, title, text, english, steps, rewards, account):
        self.key, self.kind, self.title, self.text, self.english = key, kind, title, text, english
        self.steps, self.rewards = steps, rewards
        self.account = account          # the account has the award already, maybe thanks to another character

    @property
    def target(self):
        return self.steps[0].target if len(self.steps) == 1 else len(self.steps)

    @property
    def have(self):
        n = self.steps[0].have if len(self.steps) == 1 else sum(s.done for s in self.steps)
        return max(0, min(n, self.target))

    @property
    def done(self):
        return self.account or self.have >= self.target

    @property
    def share(self):
        return 1.0 if self.done else self.have / float(self.target)


def followed():
    """Keys of the goals the player follows, in the order they were picked."""
    keys = settings.get("goals")
    return [k for k in keys if isinstance(k, str)] if isinstance(keys, list) else []


def follow(key, on):
    settings.set("goals", [k for k in followed() if k != key] + ([key] if on else []))


def progress_of(char):
    """{objective id as in the database: counter} of a character."""
    comp = char.components.get("Challenge")
    lst = comp.props.get("ObjectiveProgressList") if comp is not None and comp.props is not None else None
    out = {}
    for b in (lst.value.items if lst is not None else ()):
        gid, n = b.get("ObjectiveID"), b.get("Progress")
        if gid is None or n is None:
            continue
        raw = getattr(gid.value, "value", gid.value)
        if isinstance(raw, (bytes, bytearray)) and len(raw) == 16 and isinstance(n.value, int):
            out["%08X-%08X-%08X-%08X" % struct.unpack("<4I", bytes(raw))] = n.value
    return out


def account_awards(prof):
    """Class names of the awards the account has, e.g. {'AccountAward_Die15Times'}."""
    p = prof.sf.data.objects[0].props.get("AccountAwards")
    return {(getattr(r, "path", None) or "").rsplit(".", 1)[-1][:-2] for r in p.value.items} if p is not None else set()


def _rewards():
    """{award or objective id: [items that need it]}"""
    out = {}
    for e in db().entries:
        if e.get("Type") in ("award", "challenge", "achievement") or not e.get("ProfileId") or e.get("Disabled"):
            continue
        for key in {e.get("Prerequisite"), e.get("AccountAwardAward"), e.get("Challenge")}:
            if key:
                out.setdefault(key, []).append(e)
    return out


def english_texts():
    """The texts a translation needs, in a fixed order."""
    return list(dict.fromkeys(v[1] for table in (AWARDS, OBJECTIVES) for v in table.values()))


def build(char, prof):
    """Every known goal: unfinished ones first, the nearest to its end on top."""
    have, account, rewards = progress_of(char), account_awards(prof), _rewards()
    ru, own = get_lang() == "ru", lang_file().get("goals", {})
    by_id = {e["Id"]: e for e in db().entries if e.get("Type") in (CHALLENGE, ACHIEVEMENT)}
    out, used = [], set()

    def add(key, kind, title, target, en, text_ru, entries, items, got=False):
        out.append(Goal(key, kind, title, text_ru if ru else own.get(en, en), en,
                        [Step(e, have.get(e["Id"], 0), target) for e in entries], items, got))
    awards_of = {}                              # an achievement can be an award too
    for a in db().entries:
        if a.get("Type") != "award" or not a.get("Challenge"):
            continue
        entries = [by_id[i] for i in (x.strip() for x in a["Challenge"].split(",")) if i in by_id]
        if a["Id"] in AWARDS and entries:
            target, en, text_ru = AWARDS[a["Id"]]
            add(a["Id"], CHALLENGE, "", target, en, text_ru, entries, rewards.get(a["Id"], []), a["Id"] in account)
            used.update(e["Id"] for e in entries)
        else:
            for e in entries:
                awards_of[e["Id"]] = a["Id"]
    for i, e in by_id.items():
        if i in used:
            continue
        name, _, rest = (e.get("Name") or "").partition(" - ")
        items = rewards.get(i, []) + rewards.get(awards_of.get(i), [])
        if e["Type"] == ACHIEVEMENT and name in ACHIEVEMENTS:
            target, text_ru = ACHIEVEMENTS[name]
            add(i, ACHIEVEMENT, name, target, rest, text_ru, [e], items)
        elif name in OBJECTIVES:
            target, en, text_ru = OBJECTIVES[name]
            add(i, CHALLENGE, "", target, en, text_ru, [e], items)
    out.sort(key=lambda g: (g.done, -g.share, not g.rewards, g.target, g.text.lower()))
    return out
