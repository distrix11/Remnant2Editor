"""Following the game while it runs: the save files are read again whenever the game has written them, and a small
window that stays above the game shows what is left in the current zone.

Nothing here writes to a save or touches the game. Once a second the time stamps are looked at; a changed file is read
in a background thread as soon as it has stopped changing (see core.read_shared)."""
import threading

from .common import *  # noqa: F401,F403
from .. import collection as coll
from .. import settings, wishlist
from ..hotkey import KEYS, HotKey
from ..doc import Doc, file_stamp

TICK_MS = 1000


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
        self._hot, self._hot_failed = HotKey(), None

    def _live_tick(self):
        try:
            self._live_step()
            self._hot_update()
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
        names = [db().name_for_path(p) for p in sorted(coll.owned_paths(self.char) - owned)] if same else []
        self._live_gain = [n for n in names if n]       # perks and the like have no name of their own
        self._apply_loaded()
        when = time.strftime("%H:%M:%S")
        gain = ", ".join(self._live_gain[:4]) + (" …" if len(self._live_gain) > 4 else "")
        self.set_status(t("live_got", when, gain) if gain else t("live_status", when))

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
        if want == self._hot.code or want is not None and want == self._hot_failed:
            return
        self._hot_failed = None
        if want is None:
            return self._hot.stop()
        if self._hot.start(want):
            self._hot_poll()
        else:
            self._hot_failed = want                 # not again every second
            self.set_status(t("mini_key_taken", name), dirty=True)

    def _hot_poll(self):
        if self._hot.code is None:
            return
        if self._hot.take() % 2:
            self.toggle_mini()
        self.after(60, self._hot_poll)

    def _pick_mini_key(self, name):
        settings.set("mini_key", name if name in KEYS else "")
        self._hot_failed = None
        self._hot_update()
        self._mini_fill()

    # --- the small window ----------------------------------------------------------------------------------------

    def toggle_mini(self):
        if self._mini is not None and self._mini.winfo_exists():
            self._mini.destroy()
            self._mini = None
            return
        self._mini = MiniWindow(self, self._mini_closed)
        self._mini_fill()

    def _mini_closed(self):
        self._mini = None

    def _mini_fill(self):
        if self._mini is None or not self._mini.winfo_exists():
            return
        self._mini.show(*self._mini_data())

    def _mini_data(self):
        """(title, subtitle, [(kind, text, detail)]) for the small window."""
        w = self.ws.active_world() if self.ws is not None else None
        if w is None:
            return t("mini_title"), "", [("note", t("mini_no_world"), "")]
        zone = self._zone_of(w)
        entries = analyze(w, self._owned_paths())
        wishes = wishlist.paths()
        sub = self._world_name(w) + (" · " + time.strftime("%H:%M:%S", time.localtime(self._live_time))
                                     if self._live_time else "")
        rows, seen = [], set()
        for e in entries if zone is not None else ():
            if e.done or not e.at(zone):
                continue
            for l in sorted(e.missing, key=lambda l: l.path.lower() not in wishes):
                if l.path.lower() not in seen:
                    seen.add(l.path.lower())
                    rows.append(("wish" if l.path.lower() in wishes else "item", l.name, e.name))
        rows.sort(key=lambda r: r[0] != "wish")
        more = len(rows) - MiniWindow.ROWS
        rows = rows[:MiniWindow.ROWS] + ([("note", t("lo_more_traits", more).strip(), "")] if more > 0 else [])
        if not rows:
            rows = [("note", t("mini_nothing"), "")]
        far = []
        for e in entries:
            for l in e.missing:
                if not e.done and l.path.lower() in wishes and l.path.lower() not in seen:
                    seen.add(l.path.lower())
                    far.append(("wish", l.name, e.where if e.where and e.where != e.name else e.name))
        if far:
            rows += [("head", t("mini_far"), "")] + far[:MiniWindow.FAR]
        key = settings.get("mini_key")
        if self._live_gain:
            rows.append(("got", "+ " + ", ".join(self._live_gain[:3]) + (" …" if len(self._live_gain) > 3 else ""), ""))
        if key in KEYS and self._hot_failed is None:
            rows.append(("note", t("mini_hide", key), ""))
        return (self._zl(zone.label) if zone is not None else t("mini_title")), sub, rows


class MiniWindow(tk.Toplevel):
    """A frameless window above everything else, also above a game in borderless or windowed mode. Clicking it does not
    take the focus from the game. Drag to move; the place is remembered."""
    ROWS, FAR, WIDTH = 12, 5, 330

    def __init__(self, app, closed):
        super().__init__(app)
        self.withdraw()
        self.overrideredirect(True)
        self._closed, self._app, self._from = closed, app, None
        self.configure(bg=theme.BORDER)
        self.c = tk.Canvas(self, bg=theme.BG, highlightthickness=0, bd=0, width=theme.px(self.WIDTH), height=10)
        self.c.pack(padx=1, pady=1)
        self.c.bind("<Button-1>", self._press)
        self.c.bind("<B1-Motion>", self._drag)
        self.c.bind("<ButtonRelease-1>", self._drop)
        pos = settings.get("mini_pos")
        x, y = pos if isinstance(pos, list) and len(pos) == 2 and all(type(v) is int for v in pos) else (24, 160)
        vx, vy, vw, vh = self._screens()
        x = max(vx, min(x, vx + vw - theme.px(self.WIDTH)))
        y = max(vy, min(y, vy + vh - theme.px(80)))
        self.geometry("+%d+%d" % (x, y))
        self.attributes("-alpha", 0.92)
        self.deiconify()
        self.attributes("-topmost", True)
        self.bind("<Map>", lambda e: self.after_idle(self._no_focus))   # Tk makes the real window only now

    def _screens(self):
        """(left, top, width, height) of all screens together: the window may have been left on a second one."""
        if sys.platform == "win32":
            try:
                import ctypes
                gsm = ctypes.windll.user32.GetSystemMetrics
                return gsm(76), gsm(77), gsm(78), gsm(79)
            except (OSError, AttributeError):
                pass
        return 0, 0, self.winfo_screenwidth(), self.winfo_screenheight()

    def _no_focus(self):
        if sys.platform != "win32" or not self.winfo_exists():
            return
        try:
            import ctypes
            u = ctypes.windll.user32
            hwnd = ctypes.c_void_p(int(self.wm_frame(), 16))
            get, put = u.GetWindowLongW, u.SetWindowLongW
            put(hwnd, -20, get(hwnd, -20) | 0x08000000 | 0x80)      # no activation, not in Alt+Tab
        except (OSError, ValueError, AttributeError, tk.TclError):
            pass

    def show(self, title, sub, rows):
        c, k = self.c, theme.px
        c.delete("all")
        w, pad, y = k(self.WIDTH), k(12), k(10)
        c.create_rectangle(0, 0, w, k(3), fill=theme.RED, outline="")
        self._x_box = (w - k(30), 0, w, k(34))
        c.create_text(w - k(16), y + k(8), text="×", fill=theme.MUTED, font=theme.FONT_H)
        i = c.create_text(pad, y, text=title, anchor="nw", fill=theme.BRIGHT, font=theme.FONT_B, width=w - k(48))
        y = c.bbox(i)[3] + k(1)
        if sub:
            i = c.create_text(pad, y, text=sub, anchor="nw", fill=theme.MUTED, font=theme.FONT_SUB, width=w - 2 * pad)
            y = c.bbox(i)[3]
        y += k(6)
        for kind, text, detail in rows:
            if kind == "head":
                y += k(6)
                c.create_line(pad, y, w - pad, y, fill=theme.BORDER)
                y += k(6)
            color = {"wish": theme.GOLD, "item": theme.TEXT, "got": theme.RED_GLOW}.get(kind, theme.MUTED)
            left = pad
            if kind in ("wish", "item"):
                c.create_text(pad, y, text="★" if kind == "wish" else "◆", anchor="nw", fill=color, font=theme.FONT_SUB)
                left += k(18)
            i = c.create_text(left, y, text=text, anchor="nw", fill=color, width=w - left - pad,
                              font=theme.FONT_SUB if kind in ("note", "head", "got") else theme.FONT)
            y = c.bbox(i)[3]
            if detail:
                i = c.create_text(left, y - k(1), text=detail, anchor="nw", fill=theme.MUTED, font=theme.FONT_SUB,
                                  width=w - left - pad)
                y = c.bbox(i)[3]
            y += k(4)
        c.configure(height=y + k(6))
        self.attributes("-topmost", True)

    def _press(self, e):
        x0, y0, x1, y1 = self._x_box
        if x0 <= e.x <= x1 and y0 <= e.y <= y1:
            self._closed()
            return self.destroy()
        self._from = (e.x_root - self.winfo_x(), e.y_root - self.winfo_y())

    def _drag(self, e):
        if self._from is not None:
            self.geometry("+%d+%d" % (e.x_root - self._from[0], e.y_root - self._from[1]))

    def _drop(self, _e):
        if self._from is not None:
            self._from = None
            settings.set("mini_pos", [self.winfo_x(), self.winfo_y()])
