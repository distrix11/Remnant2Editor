"""Following the game: when a changed file is read, when it is not, and what counts as the current zone (no window)."""
import os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
TMP = tempfile.mkdtemp()
os.environ["APPDATA"] = TMP
from r2save import settings  # noqa: E402
settings.PATH = os.path.join(TMP, "settings.json")
from r2save import core  # noqa: E402
from r2save.analyzer import Entry  # noqa: E402
from r2save.ui import live  # noqa: E402

PATH = os.path.join(TMP, "сейв a.sav")


clock = [1700000000]


def game_writes(data):
    with open(PATH, "wb") as f:
        f.write(data)
    clock[0] += 5                       # writes of a game are seconds apart; here they may share one tick of the clock
    os.utime(PATH, (clock[0], clock[0]))


# reading leaves the file free for the game
game_writes(b"one")
assert core.read_shared(PATH) == b"one"
os.replace(PATH, PATH + ".x")
os.replace(PATH + ".x", PATH)
for bad in (os.path.join(TMP, "none"), TMP):
    try:
        core.read_shared(bad)
        raise SystemExit("read " + bad)
    except OSError:
        pass


class FakeDoc:
    def __init__(self, path):
        self.stamp = live.file_stamp(path)
        self.path, self.data = path, core.read_shared(path)
        if self.data == b"half":
            raise core.SaveFormatError("truncated")

    def changed_on_disk(self):
        return live.file_stamp(self.path) != self.stamp


live.Doc = FakeDoc


class Host(live.LiveMixin):
    dirty = grab = False

    def __init__(self):
        self._live_init()
        self.doc, self.got, self.said = FakeDoc(PATH), [], []

    def docs(self):
        return [self.doc]

    def grab_current(self):
        if self.grab == "list":
            raise KeyError("popdown")
        return self if self.grab else None

    def set_status(self, text, dirty=False):
        self.said.append(text)

    def _live_apply(self, docs):
        self.doc = docs[PATH]
        self.got.append(self.doc.data)

    def steps(self, n=4):
        for _ in range(n):
            self._live_step()
            if self._live_job is not None:
                self._live_job.join()


h = Host()
h.steps()
assert h.got == [] and h._live_job is None
game_writes(b"second")
h._live_step()
assert h._live_job is None, "not in the same second: the game may still be writing"
game_writes(b"second!")
h._live_step()
assert h._live_job is None, "it was still writing"
h.steps()
assert h.got == [b"second!"], h.got

game_writes(b"half")
h.steps(6)
assert len(h.got) == 1 and h._live_bad is not None, "a file that cannot be read changes nothing"
game_writes(b"third one")
h.steps()
assert h.got[-1] == b"third one"

h.dirty = True
game_writes(b"fourth")
h.steps(6)
assert h.got[-1] == b"third one" and len(h.said) == 1, "unsaved changes are never thrown away, and said once"
h.dirty = False
h.steps()
assert h.got[-1] == b"fourth", "read as soon as the changes are gone"

for grab in (True, "list"):
    h.grab = grab
    game_writes(b"dialog open %s" % str(grab).encode())
    h.steps(6)
    n = len(h.got)
    h.grab = False
    h.steps(1)
    assert len(h.got) == n + 1, "waits for the dialog, then updates"

game_writes(b"x" * 20)
h.steps(2)
assert h._live_new is not None
game_writes(b"y" * 30)                      # written again before the result was used
h.steps(1)
assert h.got[-1] != b"x" * 20
h.steps()
assert h.got[-1] == b"y" * 30
os.remove(PATH)
h.steps(6)
assert h.got[-1] == b"y" * 30

Z = type("Z", (), {})
zone, dungeon = Z(), Z()
zone.id, zone.label, dungeon.id, dungeon.label = 25, "Forsaken Quarter", 31, "Derelict Lighthouse"
side, away, lone = Entry(zone_id=25, where="Derelict Lighthouse"), Entry(zone_id=7, where="Elsewhere"), Entry()
assert side.at(zone) and side.at(dungeon) and not away.at(zone) and not lone.at(zone) and not side.at(None)

# The keys for the small window: held once, given back, counted in order. F23 and F24 are on no keyboard; a session
# without a desktop may refuse them.
from r2save.hotkey import KEYS, FrontProgram, HotKeys  # noqa: E402
assert settings.get("mini_key") in KEYS
one, two = HotKeys(), HotKeys()
assert one.start([]) == () and one.take() == []
if one.start([0x86, 0x87]) == (0x86, 0x87):
    import ctypes
    import time
    assert two.start([0x87]) == (), "one key, one owner"
    for code in (0x87, 0x86, 0x87):
        ctypes.windll.user32.PostThreadMessageW(one._tid, 0x312, code, 0)
    end, got = time.time() + 5, []
    while len(got) < 3 and time.time() < end:
        got += one.take()
        time.sleep(0.01)
    assert got == [0x87, 0x86, 0x87] and one.take() == [], got
    one.stop()
    assert two.start([0x87]) == (0x87,), "given back"
one.stop()
two.stop()
assert FrontProgram(["no such program.exe"])() is False

# what the small window lists
from r2save.analyzer import Loot  # noqa: E402
from r2save.itemdb import db  # noqa: E402
from r2save.ui.mini import build_rows, hint_parts, wish_rest  # noqa: E402
rings = [e["ProfileId"] for e in db().entries if e["Type"] == "ring" and e.get("ProfileId")][:6]


def loot(i, owned=False):
    return Loot("Ring %d" % i, "ring", rings[i], owned)


entries = [Entry(name="Far", kind="dungeon", zone_id=7, where="Elsewhere", loot=[loot(0), loot(1)]),
           Entry(name="Near", kind="dungeon", zone_id=25, where="Near", loot=[loot(1), loot(2), loot(3, True)]),
           Entry(name="Over", kind="boss", zone_id=25, state="Complete", loot=[loot(4)]),
           Entry(name="Trait Book", kind="trait", zone_id=25, where="Forsaken Quarter", quest_id=1),
           Entry(name="Trait Book", kind="trait", zone_id=25, where="Forsaken Quarter", quest_id=2)]
low = [r.lower() for r in rings]
rows = build_rows(entries, zone, {low[0], low[2], low[4], low[5]})
assert [r.path for r in rows["zone"]][0] == low[2] and {r.path for r in rows["zone"]} == {low[1], low[2], None}
assert len(rows["world"]) == 5 == len({r.key for r in rows["world"]}) and rows["world"][-1].path == low[0], "what is near comes first, nothing twice"
assert [r.path for r in rows["wish"]] == [low[2], low[0]]
assert {r.path for r in wish_rest(rows["world"], {low[0], low[2], low[4], low[5]}, {low[5]})} == {low[4]}
assert build_rows(entries, None, set())["zone"] == []
for typ in {e["Type"] for e in db().entries if e.get("ProfileId") and e.get("DropType") in ("Event", "Location")}:
    assert live.t("itype_" + typ) != "itype_" + typ, typ

# the hint at the start of the game: once per start, only when the game has been in front for a while
shown = []


class Tip:
    def __init__(self, app, key, rect, clicked):
        shown.append(key)

    def winfo_exists(self):
        return False


class Front:
    on = True

    def __call__(self):
        return self.on

    def rect(self):
        return 0, 0, 1920, 1080


live.KeyHint = Tip
game_writes(b"again")
h = Host()
h.prof, h._game_state, h._game_front = object(), False, Front()
h._hot = type("Held", (), {"codes": (0x77,)})()
now = 1000.0


def seconds(n):
    global now
    for _ in range(n):
        now += 1
        h._tip_step(now)


seconds(20)
assert not shown, "no game, no hint"
h._game_state, h._game_front.on = True, False
seconds(20)
assert not shown, "the game is not in front yet"
h._game_front.on = True
seconds(3)
h._game_front.on = False
seconds(1)
h._game_front.on = True
seconds(3)
assert not shown, "not in front long enough at a stretch"
seconds(60)
assert shown == ["F8"], shown
h._game_state = False                       # the task list could not be read for a moment
seconds(8)
h._game_state = True
seconds(60)
assert shown == ["F8"], "still the same start of the game"
h._game_state = False
seconds(30)
h._game_state = True
seconds(60)
assert shown == ["F8", "F8"], "a new start"
assert h._news_first and h._news_zones == {}
h._game_state = False
seconds(30)
h._game_state, h._mini = True, object()     # the window is open already
seconds(60)
h._mini = None
seconds(60)
assert len(shown) == 2, shown
settings.set("popups", False)
h._game_state = False
seconds(30)
h._game_state = True
seconds(60)
assert len(shown) == 2, "switched off"

# messages: another zone, a new roll, something found
from r2save import wishlist  # noqa: E402
from r2save.ui import news  # noqa: E402
play = frozenset((i, "Quest_%d" % i) for i in range(30))
fresh = frozenset((i, "Quest_%d" % i) for i in range(100, 130))
assert news.new_rolls({0: play, 1: play}, {0: play, 1: play | {(99, "Quest_New")}}) == [], "playing on is no new roll"
assert news.new_rolls({0: play, 1: play}, {0: play, 1: fresh}) == [1]
assert news.new_rolls({0: play}, {0: play, 1: fresh}) == [1], "the first adventure"
assert news.new_rolls({0: play, 1: play}, {0: play, 1: frozenset()}) == [], "not built yet"
kept = news.keep_unready({0: play, 1: play}, {0: play, 1: frozenset()})
assert news.new_rolls(kept, {0: play, 1: fresh}) == [1], "built in a second step"
assert news.keep_unready({0: play, 1: play}, {0: play}) == {0: play}

wishes = {low[0], low[2]}
rows = build_rows(entries, zone, wishes)
m = news.about_zone("Forsaken Quarter", rows, "F8")
assert m.gold and "4" in m.title and m.sub.startswith("★"), (m.title, m.sub)
m = news.about_zone("Forsaken Quarter", build_rows(entries, zone, set()), "F8")
assert not m.gold and "F8" in m.sub
assert news.about_zone("Empty", build_rows(entries, None, set()), "F8") is None, "nothing left: no message"
m = news.about_find([low[3], low[2]], rows, wishes)
assert m.gold and m.title.startswith("+ " + db().name_for_path(low[2])), "a wish is named first"
assert "4" in m.sub and news.about_find([], rows, wishes) is None
assert news.about_find([low[3]], build_rows(entries, None, set()), set()).sub == live.t("news_all")
assert news.about_roll("Yaesha", rows).gold and not news.about_roll("Yaesha", build_rows(entries, zone, set())).gold


class NewsHost(Host):
    prof, _game_state, _an = object(), True, entries
    zone_id, rolls = 25, {0: play, 1: play}

    def __init__(self):
        Host.__init__(self)
        self.wd, self.ws, self._game_front = self.doc, self, Front()

    def worlds(self):
        return [type("W", (), {"slot": s, "is_campaign": s == 0, "region": "Yaesha", "quests": lambda w, s=s: {i: (q, None, 1) for i, q in self.rolls[s]},
                               "respawn": (self.zone_id, "")})() for s in self.rolls]

    def active_world(self):
        return self.worlds()[0]

    def _zone_of(self, w):
        z = Z()
        z.id, z.label = self.zone_id, {25: "Forsaken Quarter", 1: "Ward 13"}.get(self.zone_id, "Elsewhere")
        return z

    def _owned_paths(self):
        return set()

    def _world_name(self, w):
        return "World %d" % w.slot

    def _zl(self, label):
        return label

    def saved(self, now, got=(), entered=False, **new):
        """The game saves; returns the kinds of the messages that come of it."""
        before = news.state_of(self)
        for k, v in new.items():
            setattr(self, k, v)
        self._news = []
        self._news_collect(before, list(got), now, entered)
        return [m.kind for _at, m in self._news]


live.analyze = lambda w, owned: entries
wishlist.PATH = os.path.join(TMP, "wishlist.json")
settings.set("popups", True)
h = NewsHost()
assert h.saved(1000) == [] and h.saved(1001, [low[3]]) == ["find"]
assert h.saved(1002, zone_id=7) == ["zone"] and h.saved(1003, zone_id=1) == [], "nothing about Ward 13"
assert h.saved(1010, zone_id=7) == [] and h.saved(2000, zone_id=25) == ["zone"], "not again right away"
assert h.saved(2001, zone_id=7) == ["zone"], "but later"
h._news_zones = {}
assert h.saved(2001) == [] and h.saved(2001, entered=True) == ["zone"], "coming in from the menu"
assert h.saved(2002, zone_id=25, rolls={0: play, 1: fresh}) == ["roll"], "a new roll goes before the zone"
assert h.saved(2003, rolls={0: play, 1: frozenset()}) == [] and h.saved(2004, rolls={0: play, 1: play}) == ["roll"]
h._mini = object()
assert h.saved(9000, [low[3]], zone_id=7) == [], "the open window shows it"
assert h.saved(9001, rolls={0: play, 1: fresh}) == ["roll"]
h._mini = None
h._news, h._tip_due = [(20000, "waiting")], True
h.set_popups(False)
assert h._news == [] and not h._tip_due
assert h.saved(20000, [low[3]], zone_id=25, rolls={0: play, 1: play}) == []
h.set_popups(True)
assert h.saved(20001) == [], "switched on again: nothing old comes up"

told = []
live.NewsToast = lambda app, message, rect, clicked: told.append(message) or Tip(None, "", None, None)
h._news = [(100, "old"), (150, "new")]
h._game_front.on = False
h._news_step(160)
assert not told and h._news == [(150, "new")]
h._game_front.on = True
h._news_step(161)
assert told == ["new"] and h._news == []
# the line about the keys: every language names all four of them, and no dash or colon is left behind a drawn key
from r2save import i18n as _i18n  # noqa: E402
_before = _i18n.get_lang()
for _code in _i18n.LANGS:
    _i18n.set_lang(_code, persist=False)
    _parts = hint_parts(_i18n.t("mini_keys") + " · " + _i18n.t("mini_hide", "F8"))
    assert [sum(k for _s, k in p) for p in _parts] == [1, 1, 1, 1], (_code, _parts)
    assert all(s[0] not in ":：—–-" for p in _parts for s, _k in p), (_code, _parts)
    assert sum(k for p in hint_parts(_i18n.t("mini_pad_keys")) for _s, k in p) == 3, _code
_i18n.set_lang(_before, persist=False)

print("live OK")
