"""The small window above the game: what is left in the current zone, in the whole world, and the wish list. And the
short hint at the start of the game that tells which key opens it. The last list are the challenges and achievements."""
import math

from .common import *  # noqa: F401,F403
from . import anim
from .. import icons, settings, wishlist
from ..hotkey import DOWN, END, LEFT, RIGHT, UP

theme = theme.Night()                           # noqa: F405 - above the game it stays dark

VIEWS = ("zone", "world", "wish", "goal")
ARROWS = (LEFT, UP, RIGHT, DOWN, END)


SIZES = {"normal": 1.0, "large": 1.25, "huge": 1.5}


def _size():
    return SIZES.get(settings.get("mini_size"), 1.0)


def px(n):
    return int(round(theme.px(n) * _size()))


def font(f, points=None):
    """A font of the editor (or its family in `points`) in the size chosen for the game."""
    return (f[0], int(round((points or f[1]) * _size()))) + tuple(f[2:])


class Row:
    """One line of the list. path is None for something that is no item (a trait book); key tells the lines apart."""
    __slots__ = ("key", "name", "path", "type", "place", "icon", "note", "here", "star", "goal", "right", "bar")

    def __init__(self, name, path, type, place, icon, note="", here=False, star=False, key=None, goal=None,
                 right=None, bar=None):
        self.key = key or path
        self.name, self.path, self.type, self.place = name, path, type, place
        self.icon, self.note, self.here, self.star = icon, note, here, star
        self.goal, self.right, self.bar = goal, right, bar      # a challenge: its key, "28 / 30" and the share done


def build_rows(entries, zone, wishes):
    """{view: [Row]} of what can still be got in this world; what is in `zone` comes first."""
    rows, seen = [], set()
    for e in sorted(entries, key=lambda e: not e.at(zone)):         # an item found in two places: the near one
        if e.done:
            continue
        place = e.name if not e.where or e.where == e.name else "%s · %s" % (e.name, e.where)
        if e.kind == "trait":
            rows.append(Row(t("an_trait"), None, "trait", e.where or "", "trait", t("mini_book"), e.at(zone),
                            key="quest %s" % e.quest_id))
        for l in e.missing:
            p = l.path.lower()
            if p in seen:
                continue
            seen.add(p)
            d = db().by_path.get(p) or {}
            if e.kind in ("item", "location"):                      # these are named after the item or the zone itself
                place = e.where or e.name
            rows.append(Row(l.name, p, l.type, place, icons.kind_of(d) if d else "material", d.get("Note") or "",
                            e.at(zone), p in wishes))
    rows.sort(key=lambda r: (not r.here, r.place, r.name))
    return {"zone": sorted((r for r in rows if r.here), key=lambda r: not r.star), "world": rows, "wish": [r for r in rows if r.star]}


def goal_rows(goals, followed):
    """Rows of the unfinished challenges: the followed ones first, then the nearest to their end."""
    out = []
    for g in sorted((g for g in goals if not g.done), key=lambda g: g.key not in followed):
        names = [db().item_name(e) for e in g.rewards]
        note = []
        if len(g.steps) > 1:
            note.append(t("mini_goal_left", ", ".join(s.name for s in g.steps if not s.done)))
        if names:
            note.append(t("mini_goal_gives", ", ".join(names[:3]) + (" …" if len(names) > 3 else "")))
            if len(names) == 1 and g.rewards[0].get("Note"):
                note.append(g.rewards[0]["Note"])
        if g.title:
            note.append(t("mini_goal_ach", g.title))
        out.append(Row(g.text, None, None, ", ".join(names[:2]) or g.title or t("ch_kind_" + g.kind),
                       icons.kind_of(g.rewards[0]) if g.rewards else "trophy", "\n".join(note), star=g.key in followed,
                       key="goal " + g.key, goal=g.key, right="%s / %s" % (thousands(g.have), thousands(g.target)),
                       bar=g.share))
    return out


def thousands(n):
    return "{:,}".format(n).replace(",", " ")


def wish_rest(rows, wishes, owned):
    """Wishes that this world does not have (any more)."""
    have, out = {r.path for r in rows}, []
    for p in wishes - have - owned:
        e = db().by_path.get(p)
        if e is not None:
            out.append(Row(db().item_name(e), p, e["Type"], t("mini_not_here"), icons.kind_of(e), e.get("Note") or "",
                           star=True))
    return sorted(out, key=lambda r: r.name)


class AboveGame(tk.Toplevel):
    """A frameless window above everything else, also above a game in borderless or windowed mode, that never takes the
    focus from the game."""

    def __init__(self, app):
        super().__init__(app)
        self.withdraw()
        self.overrideredirect(True)
        self.configure(bg=theme.BORDER)
        self.bind("<Map>", lambda e: self.after_idle(self._no_focus))   # Tk makes the real window only then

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

    def raise_above(self):
        """Back above the game, which puts itself on top of everything when it is restored. Tk's -topmost does nothing
        for a window that already has it."""
        if sys.platform != "win32":
            return
        try:
            import ctypes
            put = ctypes.windll.user32.SetWindowPos
            put.argtypes = [ctypes.c_void_p, ctypes.c_void_p] + [ctypes.c_int] * 4 + [ctypes.c_uint]
            put(int(self.wm_frame(), 16), -1, 0, 0, 0, 0, 0x1 | 0x2 | 0x10 | 0x200)  # no size, move, focus, owner
        except (OSError, ValueError, AttributeError, tk.TclError):
            pass


class Toast(AboveGame):
    """A short message: slides in at the top of the game and leaves by itself. A click opens the window."""
    STAY, HIGH = 5000, 66                       # ms, pixels

    def __init__(self, app, rect, clicked):
        super().__init__(app)
        k, h = px, px(self.HIGH)
        self._out = False
        c = self.c = tk.Canvas(self, bg=theme.BG, highlightthickness=0, bd=0, cursor="hand2")
        c.pack(padx=1, pady=1)
        w = self._fill(c, k(16), h) + k(20)
        c.create_rectangle(0, 0, w, k(3), fill=theme.RED, outline="")
        c.configure(width=w, height=h)
        c.bind("<Button-1>", lambda e: (self.destroy(), clicked()))
        left, top, right, _bottom = rect
        self._x, self._y = left + (right - left - w) // 2, top + k(36)
        self.attributes("-alpha", 0.0)
        self._step(0.0)
        self.deiconify()
        self.attributes("-topmost", True)
        self.raise_above()
        if anim.enabled():
            anim.animate(self, 420, self._step)
        else:
            self._step(1.0)
        self.after(self.STAY, self.leave)

    def _fill(self, c, x, h):
        """Draw the contents from x on, return where they end."""
        raise NotImplementedError

    def _emblem(self, c, x, h):
        em = theme.image("emblem_36")
        if em is None:
            return x
        c.create_image(x, h // 2, image=em, anchor="w")
        return x + em.width() + px(14)

    @staticmethod
    def _texts(c, x, h, title, sub, color):
        k = px
        a = c.create_text(x, h // 2 - k(1), text=title, anchor="sw", fill=color, font=font(theme.FONT_B, 11))
        b = c.create_text(x, h // 2 + k(3), text=sub, anchor="nw", fill=theme.TEXT, font=font(theme.FONT))
        return max(c.bbox(a)[2], c.bbox(b)[2])

    def _step(self, p):
        self.geometry("+%d+%d" % (self._x, self._y - int(round(px(26) * (1 - p)))))
        self.attributes("-alpha", 0.96 * p)

    def leave(self):
        if self._out:
            return
        self._out = True
        if anim.enabled():
            anim.animate(self, 320, lambda p: self._step(1 - p), self.destroy)
        else:
            self.destroy()


class NewsToast(Toast):
    """A message about the zone, the roll or a found item (news.Message)."""

    def __init__(self, app, message, rect, clicked):
        self._message = message
        super().__init__(app, rect, clicked)

    def _fill(self, c, x, h):
        m, k = self._message, px
        if m.icon is None:
            x = self._emblem(c, x, h)
        else:
            c.create_image(x, h // 2, image=icons.photo(c, m.icon, k(32), light=False), anchor="w")
            x += k(32 + 14)
        return self._texts(c, x, h, m.title, m.sub, theme.GOLD if m.gold else theme.BRIGHT)


class KeyHint(Toast):
    """At the start of the game: which key opens the window. The drawn key is pressed twice."""
    STAY = 6500

    def __init__(self, app, key, rect, clicked):
        self._key = key
        super().__init__(app, rect, clicked)
        if anim.enabled():
            for at in (1100, 1900):
                self.after(at, self._tap)

    def _fill(self, c, x, h):
        k, key = px, self._key
        x = self._emblem(c, x, h)
        label = c.create_text(x + k(14), h // 2 - k(1), text=key, anchor="w", fill=theme.BRIGHT, font=font(theme.FONT_H))
        x0, _y, x1, _y1 = c.bbox(label)
        x0, x1 = x, max(x1 + k(12), x + k(44))
        c.coords(label, (x0 + x1) // 2, h // 2 - k(1))
        c.itemconfigure(label, anchor="center")
        # the key: a dark base that stays, and a cap that goes down
        base = theme.rounded(c, x0, h // 2 - k(13), x1, h // 2 + k(18), fill=theme.BORDER, outline="")
        cap = theme.rounded(c, x0, h // 2 - k(17), x1, h // 2 + k(14), fill=theme.PANEL, outline=theme.GOLD)
        c.tag_lower(cap)
        c.tag_lower(base)
        self._cap = (cap, label)
        return self._texts(c, x1 + k(16), h, t("mini_tip"),
                           t("mini_tip_pad" if settings.get("mini_pad") else "mini_tip_sub"), theme.BRIGHT)

    def _tap(self):
        """The drawn key goes down and comes up again."""
        far, at = px(4), [0]

        def step(p):
            y = int(round(far * math.sin(math.pi * p)))
            for i in self._cap:
                self.c.move(i, 0, y - at[0])
            at[0] = y
        anim.animate(self, 340, step)


class MiniWindow(AboveGame):
    """The list. Drag to move; the place is remembered."""
    WIDTH = 450
    # (lines of the list, letters of the hint): the first pair that fits the screen is used
    FITS = ((7, 11), (6, 11), (5, 11), (5, 10), (4, 10), (4, 9), (3, 9), (3, 8), (2, 7), (2, 6))

    def __init__(self, app, closed, state):
        super().__init__(app)
        self._closed, self._app, self._from = closed, app, None
        self._state = state                     # {"view", "sel": {view: key}}: kept while the window is hidden
        self._title, self._sub, self._rows, self._foot, self._hint = "", "", {v: [] for v in VIEWS}, "", ""
        self._top, self._hot, self._when = 0, [], ""
        self.c = tk.Canvas(self, bg=theme.BG, highlightthickness=0, bd=0, width=px(self.WIDTH), height=10)
        self.c.pack(padx=1, pady=1)
        self.c.bind("<Button-1>", self._press)
        self.c.bind("<B1-Motion>", self._drag)
        self.c.bind("<ButtonRelease-1>", self._drop)
        self.c.bind("<MouseWheel>", lambda e: self.key(UP if e.delta > 0 else DOWN))
        pos = settings.get("mini_pos")
        x, y = pos if isinstance(pos, list) and len(pos) == 2 and all(type(v) is int for v in pos) else (24, 160)
        vx, vy, vw, vh = self._screens()
        x = max(vx, min(x, vx + vw - px(self.WIDTH)))
        y = max(vy, min(y, vy + vh - px(80)))
        self._pos = (x, y)
        self.geometry("+%d+%d" % (x, y))
        self.attributes("-alpha", 0.94)
        self.deiconify()
        self.attributes("-topmost", True)

    # --- contents ------------------------------------------------------------------------------------------------

    def show(self, title, sub, rows, foot, hint, when=""):
        """when: how old the progress in the Goals list is, as it only changes when the game saves."""
        self._title, self._sub, self._rows, self._foot, self._hint = title, sub, rows, foot, hint
        self._when = when
        self._draw()

    @property
    def view(self):
        return self._state["view"]

    def _index(self):
        """Position of the picked row; the first one if it is gone (picked up, or another zone)."""
        want = self._state["sel"].get(self.view)
        return next((i for i, r in enumerate(self._rows[self.view]) if r.key == want), 0)

    def _select(self, i):
        rows = self._rows[self.view]
        if rows:
            self._state["sel"][self.view] = rows[max(0, min(i, len(rows) - 1))].key

    def set_view(self, view):
        self._state["view"], self._top = view, 0
        self._draw()

    def key(self, code):
        """An arrow key or End, pressed in the game."""
        if code in (LEFT, RIGHT):
            return self.set_view(VIEWS[(VIEWS.index(self.view) + (1 if code == RIGHT else -1)) % len(VIEWS)])
        if code in (UP, DOWN):
            self._select(self._index() + (1 if code == DOWN else -1))
            return self._draw()
        if code == END:
            self.star()

    def star(self):
        """Put the picked item on the wish list or take it off."""
        rows, i = self._rows[self.view], self._index()
        if rows and rows[i].goal:
            return self._app.follow_goal(rows[i].goal, not rows[i].star)
        if rows and rows[i].path:
            for _label, fn, on in self._app.wish_menu([rows[i].path]):
                if on:
                    if self.view == "wish" and len(rows) > 1:       # the row goes away: stay beside it
                        self._state["sel"]["wish"] = rows[i + 1 if i + 1 < len(rows) else i - 1].key
                    fn()

    def _draw(self):
        room = self.winfo_screenheight() - px(12)
        for lines, letters in self.FITS:
            h = self._paint(lines, letters)
            if h <= room:
                break
        self.c.configure(width=px(self.WIDTH), height=h)
        self._place(h)
        self.raise_above()

    def _paint(self, lines, letters):
        """Draw everything, return how high it is."""
        c, k = self.c, px
        c.delete("all")
        self._hot = []                                              # [(x0, y0, x1, y1, action)]
        w, pad, y = k(self.WIDTH), k(12), k(10)

        def text(x, y, s, fill=theme.MUTED, face=font(theme.FONT_SUB), **kw):
            return c.bbox(c.create_text(x, y, text=s, anchor=kw.pop("anchor", "nw"), fill=fill, font=face, **kw))

        c.create_rectangle(0, 0, w, k(3), fill=theme.RED, outline="")
        c.create_text(w - k(16), y + k(8), text="×", fill=theme.MUTED, font=font(theme.FONT_H))
        self._hot.append((w - k(30), 0, w, k(34), self._close))
        y = text(pad, y, self._title, theme.BRIGHT, font(theme.FONT_B), width=w - k(48))[3] + k(1)
        if self._sub:
            y = text(pad, y, self._sub, width=w - 2 * pad)[3]
        y += k(6)

        # the three lists
        step = (w - 2 * pad) // len(VIEWS)
        for n, v in enumerate(VIEWS):
            x, on = pad + n * step, v == self.view
            box = text(x + step // 2, y, "%s  %d" % (t("mini_v_" + v), len(self._rows[v])),
                       theme.BRIGHT if on else theme.MUTED, anchor="n")
            c.create_line(x, box[3] + k(4), x + step, box[3] + k(4), width=k(2) if on else 1,
                          fill=theme.RED_GLOW if on else theme.BORDER)
            self._hot.append((x, y - k(4), x + step, box[3] + k(6), lambda v=v: self.set_view(v)))
        y = box[3] + k(9)
        if self.view == "goal" and self._when:
            y = text(pad, y, self._when, theme.GOLD, width=w - 2 * pad)[3] + k(7)

        rows, sel = self._rows[self.view], self._index()
        n = min(lines, len(rows))
        self._top = max(0, min(max(sel - n + 1, min(self._top, sel)), len(rows) - n))
        high = k(38)
        for i in range(self._top, self._top + n):
            r = rows[i]
            if i == sel:
                c.create_rectangle(k(5), y, w - k(5), y + high, fill=theme.PANEL, outline="")
                c.create_rectangle(k(5), y, k(7), y + high, fill=theme.RED_GLOW, outline="")
            c.create_image(pad + k(13), y + high // 2, image=icons.photo(c, r.icon, k(22), light=False))
            left, right = pad + k(34), w - pad
            kind = text(right, y + k(5), r.right or t("itype_" + r.type), anchor="ne")
            self._line(left, y + k(3), ("★ " if r.star else "") + r.name, theme.GOLD if r.star else theme.TEXT,
                       font(theme.FONT), kind[0] - left - k(8))
            self._line(left, y + k(18 if r.bar is not None else 20), r.place, theme.MUTED, font(theme.FONT_SUB), right - left)
            if r.bar is not None:
                c.create_rectangle(left, y + high - k(4), right, y + high - k(2), fill=theme.PANEL2, outline="")
                c.create_rectangle(left, y + high - k(4), left + (right - left) * r.bar, y + high - k(2), fill=theme.RED_HI,
                                   outline="")
            self._hot.append((0, y, w, y + high, lambda i=i: (self._select(i), self._draw())))
            y += high
        if not rows:
            y = text(pad, y + k(4), t("mini_none_" + self.view), width=w - 2 * pad)[3] + k(6)
        if len(rows) > n:                                           # where in the list we are
            y0, y1 = y - n * high, y
            c.create_rectangle(w - k(3), y0 + (y1 - y0) * self._top // len(rows), w,
                               y0 + (y1 - y0) * (self._top + n) // len(rows), fill=theme.MUTED, outline="")

        if rows:
            r = rows[sel]
            y += k(8)
            c.create_line(pad, y, w - pad, y, fill=theme.BORDER)
            y += k(7)
            wish = r.goal or (self._app.wish_menu([r.path]) if r.path else [])
            low = text(pad, y + (k(6) if wish else 0), t("mini_goal" if r.goal else "mini_how"), face=font(theme.FONT))[3]
            if wish:
                box = text(w - pad - k(12), y + k(5), t(("mini_goal_off" if r.star else "mini_goal_on") if r.goal else
                                                             "mini_star_off" if r.star else "mini_star_on"),
                           theme.BG if r.star else theme.GOLD, font(theme.FONT_B), anchor="ne")
                x0, low = box[0] - k(12), box[3] + k(5)
                c.tag_lower(theme.rounded(c, x0, y, w - pad, low, fill=theme.GOLD if r.star else theme.PANEL,
                                          outline=theme.GOLD))
                self._hot.append((x0, y, w - pad, low, self.star))
            # read in passing, so in large letters
            y = text(pad, low + k(5), r.note or t("mini_no_note"), theme.BRIGHT if r.note else theme.MUTED,
                     font(theme.FONT_M, letters), width=w - 2 * pad)[3]
        for s, color in ((self._foot, theme.RED_GLOW), (self._hint, theme.MUTED)):
            if s:
                y = text(pad, y + k(8), s, color, width=w - 2 * pad)[3]
        return y + k(10)

    def _line(self, x, y, s, color, face, room):
        """One line of text, cut off with … when it is too long."""
        i = self.c.create_text(x, y, text=s, anchor="nw", fill=color, font=face)
        while len(s) > 1 and self.c.bbox(i)[2] - x > room:
            s = s[:-2].rstrip() if s.endswith("…") else s[:-1].rstrip()
            s += "…"
            self.c.itemconfigure(i, text=s)

    def _place(self, h):
        """Where the user left it, moved up as far as needed to keep the lower end on the screen."""
        x, y = self._pos
        vx, vy, _vw, vh = self._screens()
        main = 0 <= x < self.winfo_screenwidth() and 0 <= y < self.winfo_screenheight()
        bottom = self.winfo_screenheight() if main else vy + vh
        self.geometry("+%d+%d" % (x, max(0 if main else vy, min(y, bottom - h - 2))))

    # --- mouse ---------------------------------------------------------------------------------------------------

    def _close(self):
        self._closed()
        self.destroy()

    def _press(self, e):
        for x0, y0, x1, y1, action in self._hot:
            if x0 <= e.x <= x1 and y0 <= e.y <= y1:
                return action()
        self._from = (e.x_root - self.winfo_x(), e.y_root - self.winfo_y())

    def _drag(self, e):
        if self._from is not None:
            self.geometry("+%d+%d" % (e.x_root - self._from[0], e.y_root - self._from[1]))

    def _drop(self, _e):
        if self._from is not None:
            self._from = None
            self._pos = (self.winfo_x(), self.winfo_y())
            settings.set("mini_pos", list(self._pos))
