"""Following the game while it runs: the save files are read again whenever the game has written them, and a small
window that stays above the game shows what is left in the current zone.

Nothing here writes to a save or touches the game. Once a second the time stamps are looked at; a changed file is read
in a background thread as soon as it has stopped changing (see core.read_shared)."""
import threading

from .common import *  # noqa: F401,F403
from .. import challenges as chl
from .. import collection as coll
from .. import settings, wishlist
from ..gamepad import PadKeys
from ..hotkey import DOWN, END, KEYS, LEFT, RIGHT, UP, FrontProgram, HotKeys
from ..loadout import restore_own_mods, without_own_mod
from ..storage import GAME_EXES
from . import news
from .mini import ARROWS, VIEWS, KeyHint, MiniWindow, NewsToast, build_rows, goal_rows, wish_rest
from ..doc import Doc, file_stamp

TICK_MS = 1000
PAD_KEYS = {"up": UP, "down": DOWN, "left": LEFT, "right": RIGHT, "mark": END}
NEWS_AGE = 30                   # seconds a message waits for the game to come to the front
TIP_AFTER = 4                   # seconds the game has to be in front before the hint comes


class LiveMixin:
    def _live_init(self):
        self._live_seen = None          # stamps of the changed files at the last tick
        self._live_job = None           # the thread reading them; its result goes into _live_new
        self._live_new = None           # ({path: Doc}, stamps) or (None, stamps) when reading failed
        self._live_bad = None           # stamps that could not be read
        self._live_told = None          # stamps the user was told about, with unsaved changes of their own
        self._live_time = None          # when the game last wrote something we read
        self._live_gain = []            # names of what the character got since the last update
        self._mini = None
        self._mini_turn = 0
        self._repair_seen = None        # (path, stamp) of the profile already looked at for broken weapons
        self._repair_no = False
        self._tip = None                # the hint at the start of the game
        self._tip_due, self._tip_front, self._game_seen = False, None, None
        self._news_rolls, self._news_rolls_of = {}, None
        self._news_first = False        # the game has started and not saved its world yet
        self._news, self._news_zones = [], {}   # [(time, Message)]; {zone: (time, what was left)}
        self._mini_state = {"view": "zone", "sel": {}}
        self._hot, self._hot_failed = HotKeys(), None
        self._arrows, self._arrows_on, self._game_front = HotKeys(), False, FrontProgram(GAME_EXES)
        self._pad = PadKeys()

    def _live_tick(self):
        try:
            self._live_step()
            self._hot_update()
            self._tip_step(time.time())
            self._news_step(time.time())
            self._repair_step()
        except Exception:  # noqa: BLE001 - following the game must never break the editor
            traceback.print_exc()
        self.after(TICK_MS, self._live_tick)

    def _live_step(self):
        if self._live_job is not None:
            if self._live_job.is_alive():
                return
            self._live_job = None
        if self._live_new is not None:
            if self._live_busy():
                return                              # a dialog works with the current data: wait until it is closed
            (docs, stamps), self._live_new = self._live_new, None
            if docs is None:
                self._live_bad = stamps             # half written or unknown: try again when it changes
            elif not self.dirty and all(p in [d.path for d in self.docs()] and file_stamp(p) == s for p, s in stamps):
                return self._live_apply(docs)
        stamps = tuple((d.path, file_stamp(d.path)) for d in self.docs() if d.changed_on_disk())
        if not stamps or stamps == self._live_bad or any(s is None for _p, s in stamps):
            self._live_seen = None
            return
        if stamps != self._live_seen:               # still being written: look again in a second
            self._live_seen = stamps
            return
        if self.dirty:
            if stamps == self._live_told:
                return
            self._live_told = stamps
            return self.set_status(t("stale_status", ", ".join(os.path.basename(p) for p, _s in stamps)), dirty=True)

        def work():
            try:
                docs = {p: Doc(p) for p, _s in stamps}
            except Exception:  # noqa: BLE001
                docs = None
            self._live_new = (docs, stamps)
        self._live_job = threading.Thread(target=work, daemon=True)
        self._live_job.start()

    def _repair_step(self):
        """Offer to repair weapons an older version of the editor added without their mod (see loadout.LOST_MODS)."""
        if self.prof is None or self.pd is None or self.pd.read_only or self.dirty or self._game_state \
                or self._game_thread is None or self._game_thread.is_alive() or not self.winfo_viewable() \
                or self._repair_seen == (self.pd.path, self.pd.stamp) or self._live_busy():
            return
        self._repair_seen = (self.pd.path, self.pd.stamp)
        broken = [(c, w) for c in self.prof.characters() for w in without_own_mod(c)]
        if not broken or self._repair_no:
            return
        names = ", ".join(sorted({w.name for _c, w in broken}))
        if not messagebox.askyesno(TITLE, t("fix_mods_ask", names)):
            self._repair_no = True                  # not again before the next start
            return
        self._edit(self.pd, t("fix_mods_done", names), lambda: [restore_own_mods(c) for c in self.prof.characters()])

    def _live_busy(self):
        try:
            return self.grab_current() is not None
        except KeyError:                            # an open drop-down list, which tkinter does not know
            return True

    def _live_apply(self, docs):
        """Put freshly read files in place of the old ones; tab, filters, selection and scroll position stay."""
        slot = self.char.slot if self.char is not None else None
        followed = self.prof is not None and slot == self.prof.active_slot
        act = self.ws.active_world() if self.ws is not None else None
        on_active = act is not None and self._an_world == act.slot
        owned = coll.owned_paths(self.char) if self.char is not None else set()
        before, goals = news.state_of(self.ws), self._goals()
        if self.pd is not None:
            self.pd = docs.get(self.pd.path, self.pd)
        if self.wd is not None:
            self.wd = docs.get(self.wd.path, self.wd)
        self.log, self.redo_log = [], []
        self._rewrap()
        if followed and self.prof is not None and self.prof.active_slot != slot:
            new = next((c for c in self._chars if c.slot == self.prof.active_slot), None)
            if new is not None:                     # another character was picked in the game
                self.char = new
                self._load_world_for(new)
                self._an_world = None
        act = self.ws.active_world() if self.ws is not None else None
        if on_active and act is not None:
            self._an_world = act.slot               # e.g. from the campaign into an adventure
        self._live_time = time.time()
        same = self.char is not None and self.char.slot == slot
        got = sorted(coll.owned_paths(self.char) - owned) if same else []
        self._live_gain = [n for n in map(db().name_for_path, got) if n]    # perks and the like have no name
        self._apply_loaded()
        if same:
            entered = self._news_first and self.wd is not None and self.wd.path in docs
            if entered:
                self._news_first = False
            self._news_collect(before, [p for p in got if self.in_collection(p)], self._live_time, entered)
            if settings.get("popups") is not False:
                self._news += [(self._live_time, m) for m in news.about_goals(
                    goals, self._goals(), chl.followed(), finished_only=self._mini is not None)]
        when = time.strftime("%H:%M:%S")
        gain = ", ".join(self._live_gain[:4]) + (" …" if len(self._live_gain) > 4 else "")
        self.set_status(t("live_got", when, gain) if gain else t("live_status", when))

    def _goals(self):
        """The challenges of the character; none if this save has something unexpected there."""
        if self.char is None or self.prof is None:
            return []
        try:
            return chl.build(self.char, self.prof)
        except Exception:  # noqa: BLE001 - only information, the rest has to go on working
            traceback.print_exc()
            return []

    def follow_goal(self, key, on):
        chl.follow(key, on)
        if self._ch_goals:
            self._ch_fill()
        self._mini_fill()

    def set_popups(self, on):
        """The switch in the ? window for everything that pops up in the game (the window opened by key stays)."""
        settings.set("popups", on)
        if not on:
            self._news, self._tip_due = [], False
            if self._tip_shown():
                self._tip.leave()

    # --- messages in the game ------------------------------------------------------------------------------------

    def _news_collect(self, before, got, now, entered=False):
        """Compare with the state before this update and queue what the player may want to know. `entered`: the player
        has just come into the world from the menu, where the zone is news even if it is the old one."""
        after = news.state_of(self.ws)
        if before is None or after is None:
            return
        (slot0, zone0, rolls0), (slot, zone_id, rolls) = before, after
        rolls0 = {**rolls0, **self._news_rolls} if self._news_rolls_of == self.wd.path else rolls0
        self._news_rolls, self._news_rolls_of = news.keep_unready(rolls0, rolls), self.wd.path
        if settings.get("popups") is False:
            return
        wishes, owned = wishlist.paths(), self._owned_paths()
        worlds = {w.slot: w for w in self.ws.worlds()}

        def rows(w):
            return build_rows(analyze(w, owned), self._zone_of(w), wishes)
        out = []
        for s in news.new_rolls(rolls0, rolls):
            w = worlds[s]
            out.append(news.about_roll(self._world_name(w) if w.is_campaign else w.region, rows(w)))
        if self._mini is None and not out:              # the open window shows the rest anyway
            here, zone = rows(worlds[slot]), self._zone_of(worlds[slot])
            if got:
                out.append(news.about_find(got, here, wishes))
            if zone is not None and zone.id != news.WARD_13 and (entered or (slot, zone_id) != (slot0, zone0)):
                last, left = self._news_zones.get((slot, zone_id), (0, None))
                if now - last > news.AGAIN or left != len(here["zone"]):
                    key = settings.get("mini_key")
                    out.append(news.about_zone(self._zl(zone.label), here, key if key in KEYS else None))
                self._news_zones[slot, zone_id] = (now, len(here["zone"]))
        self._news += [(now, m) for m in out if m is not None]

    def _news_step(self, now):
        self._news = [(at, m) for at, m in self._news if now - at < NEWS_AGE]
        if self._news and self._game_state and not self._tip_shown() and self._game_front():
            _at, message = self._news.pop(0)
            self._tip = NewsToast(self, message, self._game_front.rect(), self.toggle_mini)

    # --- where the character is ----------------------------------------------------------------------------------

    @staticmethod
    def _zone_of(world):
        """The zone the game would load this world into, which is where it was last saved. None if unknown."""
        try:
            zone_id = world.respawn[0]
        except (AttributeError, TypeError, IndexError):
            return None
        return next((z for z in world.zones() if z.id == zone_id), None)

    # --- the key that shows and hides the small window ------------------------------------------------------------

    def _hot_update(self):
        """Hold the key only while the game runs or the window is open, so that other programs can use it otherwise."""
        name = settings.get("mini_key")
        want = KEYS.get(name) if self._game_state or self._mini is not None else None
        if (want,) == self._hot.codes or want is None and not self._hot.codes or \
                want is not None and want == self._hot_failed:
            return
        self._hot_failed = None
        if want is None:
            return self._hot.stop()
        if not self._hot.start([want]):
            self._hot_failed = want                 # not again every second
            self.set_status(t("mini_key_taken", name), dirty=True)
        self._show_key_hint()

    def _show_key_hint(self):
        """The line in the "game is running" banner that says which key opens the window in the game."""
        key = settings.get("mini_key")
        if key in KEYS and self._hot_failed is None and self.prof is not None:
            self.key_hint.config(text=t("mini_press", key))
            self.key_hint.pack(fill="x")
        else:
            self.key_hint.pack_forget()

    def _hot_poll(self):
        try:
            if len(self._hot.take()) % 2:
                self.toggle_mini()
            # the arrows belong to the window only while it is open and the game is in front
            want = self._mini is not None and settings.get("mini_arrows") is not False and self._game_front()
            if want != self._arrows_on:
                self._arrows_on = want
                self._arrows.start(ARROWS) if want else self._arrows.stop()
            # the gamepad is looked at only when switched on, and only while the game is in front
            if bool(settings.get("mini_pad") and self._game_state and self._game_front()) != self._pad.running:
                self._pad.stop() if self._pad.running else self._pad.start()
            for cmd in self._pad.take():
                if cmd == "toggle":
                    self.toggle_mini()
                elif self._mini is not None:
                    self._mini.key(PAD_KEYS[cmd])
            self._mini_turn = (self._mini_turn + 1) % 8
            if not self._mini_turn and self._game_front():
                for w in (self._mini, self._tip if self._tip_shown() else None):
                    if w is not None:
                        w.raise_above()
            for code in self._arrows.take():
                if self._mini is not None:
                    self._mini.key(code)
        except Exception:  # noqa: BLE001 - a key press must never break the editor
            traceback.print_exc()
        self.after(50, self._hot_poll)

    def _tip_step(self, now):
        """Once per start of the game: as soon as it has been in front for a few seconds, show which key to press."""
        if self._game_state:
            # one missed look at the task list is no new start
            if self._game_seen is None or now - self._game_seen > 15:
                self._tip_due, self._tip_front = True, None
                self._news_first, self._news_zones = True, {}
            self._game_seen = now
        if not self._tip_due:
            return
        if self._mini is not None:
            self._tip_due = False                   # the player knows the key
            return
        if not self._game_state or not self._game_front():
            self._tip_front = None
            return
        self._tip_front = self._tip_front or now
        key = settings.get("mini_key")
        if now - self._tip_front < TIP_AFTER or self._tip_shown() or settings.get("popups") is False or \
                key not in KEYS or not self._hot.codes or self.prof is None:
            return
        self._tip_due = False
        self._tip = KeyHint(self, key, self._game_front.rect(), self.toggle_mini)

    def _tip_shown(self):
        return self._tip is not None and bool(self._tip.winfo_exists())

    def _hot_stop(self):
        self._hot.stop()
        self._arrows.stop()
        self._pad.stop()

    def _pick_mini_size(self, size):
        settings.set("mini_size", size)
        self._mini_fill()

    def _pick_mini_key(self, name):
        settings.set("mini_key", name if name in KEYS else "")
        self._hot_failed = None
        self._hot_update()
        self._show_key_hint()
        self._mini_fill()

    # --- the small window ----------------------------------------------------------------------------------------

    def toggle_mini(self):
        if self._mini is not None and self._mini.winfo_exists():
            self._mini.destroy()
            self._mini = None
            return
        if self._tip_shown():
            self._tip.leave()
        self._news = [(at, m) for at, m in self._news if m.kind == "roll"]
        self._mini = MiniWindow(self, self._mini_closed, self._mini_state)
        self._mini_fill()

    def _mini_closed(self):
        self._mini = None

    def _mini_fill(self):
        if self._mini is None or not self._mini.winfo_exists():
            return
        self._mini.show(*self._mini_data())

    def _mini_data(self):
        """(title, line below, {view: rows}, what is new, keys, age of the progress) for the small window."""
        key = settings.get("mini_key")
        hint = [t("mini_keys")] if settings.get("mini_arrows") is not False else []
        if key in KEYS and self._hot_failed is None:
            hint.append(t("mini_hide", key))
        if settings.get("mini_pad"):
            hint = [x for x in (" · ".join(hint), t("mini_pad_keys")) if x]
        else:
            hint = [" · ".join(hint)]
        foot = "+ " + ", ".join(self._live_gain[:3]) + (" …" if len(self._live_gain) > 3 else "") \
            if self._live_gain else ""
        w = self.ws.active_world() if self.ws is not None else None
        goals = goal_rows(self._goals(), chl.followed())
        at = self.pd.stamp if self.pd is not None else None
        when = t("mini_goal_when", time.strftime("%H:%M:%S", time.localtime(at[0] / 1e9))) if at else ""
        if w is None:
            return t("mini_title"), t("mini_no_world"), dict({v: [] for v in VIEWS}, goal=goals), foot, "\n".join(hint), when
        zone, owned, wishes = self._zone_of(w), self._owned_paths(), wishlist.paths()
        rows = build_rows(analyze(w, owned), zone, wishes)
        rows["goal"] = goals
        rows["wish"] += wish_rest(rows["world"], wishes, {p.lower() for p in owned})
        sub = self._world_name(w)
        if self._live_time:
            sub += " · " + t("an_updated", time.strftime("%H:%M:%S", time.localtime(self._live_time)))
        return self._zl(zone.label) if zone is not None else t("mini_title"), sub, rows, foot, "\n".join(hint), when
