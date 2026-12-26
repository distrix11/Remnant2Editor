"""What to tell the player in the game after it has saved: another zone, a new roll, something found, a challenge.

Only compares two states of the save; showing the messages is up to live.py."""
from .common import *  # noqa: F401,F403
from .. import icons, wishlist
from .mini import build_rows, thousands

WARD_13 = 1
AGAIN = 600             # seconds before the same zone is announced again with nothing changed
GONE = 3                # quests that have to be gone from a world to call it a new roll: playing on removes none


class Message:
    __slots__ = ("kind", "title", "sub", "icon", "gold")

    def __init__(self, kind, title, sub, icon=None, gold=False):
        self.kind, self.title, self.sub, self.icon, self.gold = kind, title, sub, icon, gold


def state_of(ws):
    """(slot of the world being played, zone id, {slot: roll}); None without a world save."""
    act = ws.active_world() if ws is not None else None
    if act is None:
        return None
    rolls = {w.slot: frozenset((i, q[0]) for i, q in w.quests().items()) for w in ws.worlds()}
    return act.slot, act.respawn[0], rolls


def new_rolls(old, new):
    """Slots whose world was rolled again or is there for the first time. A world without quests is not ready yet."""
    return [s for s, roll in sorted(new.items()) if roll and (not old.get(s) or len(old[s] - roll) >= GONE)]


def keep_unready(old, new):
    """The rolls to compare with next time: a world the game is still building keeps its old one."""
    return {s: roll or old.get(s, roll) for s, roll in new.items()}


def _names(rows, n=2):
    return ", ".join(r.name for r in rows[:n]) + (" …" if len(rows) > n else "")


def about_roll(name, rows):
    """Is it worth staying in this new world?"""
    wish, left = rows["wish"], len(rows["world"])
    if wish:
        return Message("roll", t("news_roll_wish", name, len(wish)), "★ " + _names(wish, 3), wish[0].icon, True)
    return Message("roll", t("news_roll", name), t("news_roll_none" if wishlist.paths() else "news_roll_left", left))


def about_zone(name, rows, key):
    here = rows["zone"]
    if not here:
        return None
    wish = [r for r in here if r.star]
    sub = "★ " + t("news_wish", _names(wish)) if wish else t("news_press", key) if key else _names(here, 3)
    return Message("zone", t("news_zone", name, len(here)), sub, here[0].icon, bool(wish))


def about_find(paths, rows, wishes):
    """paths: what the character has got since the last save, lower case."""
    first = sorted(paths, key=lambda p: p not in wishes)
    found = [db().by_path[p] for p in first if p in db().by_path]
    if not found:
        return None
    names = [db().item_name(e) for e in found]
    title = "+ " + ", ".join(names[:2]) + (" " + t("news_more", len(names) - 2) if len(names) > 2 else "")
    left = len(rows["zone"])
    sub = t("news_left", left) if left else t("news_all")
    gold = first[0] in wishes
    return Message("find", title, ("★ " + t("news_from_wish") + " · " if gold else "") + sub, icons.kind_of(found[0]), gold)


def about_goals(old, new, followed, finished_only=False):
    """Challenges completed since the last save, and progress of the followed ones. old, new: lists of Goal."""
    before = {g.key: g for g in old}
    done, more = [], []
    for g in new:
        was = before.get(g.key)
        if was is None or was.done:
            continue
        icon = icons.kind_of(g.rewards[0]) if g.rewards else "trophy"
        if g.done:
            gives = ", ".join(db().item_name(e) for e in g.rewards[:2])
            done.append(Message("goal", t("news_goal_done", g.text), t("mini_goal_gives", gives) if gives else
                                g.title or t("ch_done"), icon, True))
        elif g.have > was.have and g.key in followed and not finished_only:
            more.append(Message("goal", g.text, "%s / %s  (+%s)" % (thousands(g.have), thousands(g.target),
                                                                  thousands(g.have - was.have)), icon))
    return (done + more)[:3]
