"""The visual side of the Traits tab: a card per trait with its icon and ten dots that set the level.

Only the cards in view are drawn, and a new level redraws only the cards that look different after it."""
from .common import *  # noqa: F401,F403
from .. import icons, shapes
from .tiles import TileGrid

CARD_W, CARD_H, GAP, HEAD_H = 272, 62, 8, 32        # at 100 % display scaling
STEP, DOT, BTN = 16, 12, 24                         # from dot to dot, size of a dot, size of - and +
LEVELS = 10


class Card:
    """state: "edit" (points can be spent), "fixed" (run by the game) or "missing" (not unlocked yet). `level`: own
    points; `gift`: free ones from the archetype `giver`; `cap`: how many own points fit in."""
    __slots__ = ("key", "name", "icon", "level", "state", "ref", "gift", "giver", "cap", "box")

    def __init__(self, key, name, icon, level, state, ref, gift=0, giver="", cap=LEVELS):
        self.gift, self.giver, self.cap = gift, giver, cap
        self.key, self.name, self.icon, self.level, self.state, self.ref = key, name, icon, level, state, ref
        self.box = (0, 0, 0, 0)


class TraitBoard(ttk.Frame):
    """on_level(card, level): a new level was asked for; on_unlock(card); on_open(card): double click or Enter;
    menu(card): entries of the right-click menu."""

    def __init__(self, master, on_level, on_unlock, on_open, menu):
        super().__init__(master)
        self.k = theme.SCALE
        self.sections, self.cards, self.free = [], [], None
        self.focus_key = None
        self._on_level, self._on_unlock, self._on_open, self._menu = on_level, on_unlock, on_open, menu
        self._key = self._hover = self._part = self._popup = self._job = self._pulse = None
        self._pulse_n, self._cols, self._total, self._empty, self._view = 0, 1, 0, "", None
        c = self.c = tk.Canvas(self, bg=theme.PANEL, highlightthickness=0, bd=0, takefocus=1, height=theme.px(120))
        self._sb = ttk.Scrollbar(self, orient="vertical", command=c.yview)
        c.configure(yscrollcommand=self._scrolled)
        self._sb.pack(side="right", fill="y")
        c.pack(side="left", fill="both", expand=True)
        c.bind("<Configure>", lambda e: self._layout())
        c.bind("<Button-1>", self._click)
        c.bind("<Double-1>", self._double)
        c.bind("<Button-3>", self._right)
        c.bind("<Motion>", lambda e: self._set_hover(*self.at(e.x, e.y)))
        c.bind("<Leave>", lambda e: self._set_hover(None, None))
        c.bind("<KeyPress>", self._key_press)
        c.bind("<Menu>", self._right_key)
        c.bind("<Shift-F10>", self._right_key)
        c.bind("<FocusIn>", lambda e: self._paint(self._index(self.focus_key)))
        c.bind("<FocusOut>", lambda e: self._paint(self._index(self.focus_key)))
        bind_wheel(c, self._wheel)
        self._glide = anim.Glide(c, self._place)
        self._glow = anim.Glow(c, self._paint)

    # --- content ------------------------------------------------------------------------------------------------

    def show(self, sections, free, key=None, empty=""):
        """`sections`: [(title, [Card])]; `free`: trait points left, None if the save does not say. With the same
        `key` (search and filters) as before the scroll position stays."""
        same = key is not None and key == self._key
        top = self.c.canvasy(0) if same else 0
        old = (self.sections, self.cards, [self._look(c) for c in self.cards])
        self.sections, self.free, self._key, self._empty = sections, free, key, empty
        self.cards = [c for _t, cards in sections for c in cards]
        if same and self._job is None and self.cards and self._outline(old[0]) == self._outline(sections):
            for i, card in enumerate(self.cards):       # only levels changed: everything stays where it is
                card.box = old[1][i].box
                if self._look(card) != old[2][i] and self.c.find_withtag("b%d" % i):
                    self.c.delete("g%d" % i)
                    self._draw_card(i)
            return
        if self._hover is not None and self._hover >= len(self.cards):
            self._hover = self._part = None
        self._layout()
        self._scroll_to(top)

    @staticmethod
    def _outline(sections):
        return [(title, [(c.key, c.state, c.name) for c in cards]) for title, cards in sections]

    def _look(self, card):
        """What the picture of a card depends on besides its place."""
        return card.level, card.gift, card.giver, self.limit(card) > card.level

    def select(self, key, see=True):
        self.focus_key = key
        i = self._index(key)
        if i is not None and see:
            y0, y1 = self.cards[i].box[1::2]
            top, h = self.c.canvasy(0), self.c.winfo_height()
            if y0 < top + HEAD_H * self.k:
                self._scroll_to(y0 - (HEAD_H + GAP) * self.k)
            elif y1 > top + h:
                self._scroll_to(y1 - h + GAP * self.k)
        self._redraw()

    def _index(self, key):
        return next((i for i, c in enumerate(self.cards) if c.key == key), None) if key is not None else None

    def limit(self, card):
        """How many own points the trait can take: what fits in and what is free."""
        free = LEVELS if self.free is None else max(0, self.free)
        return max(card.level, min(card.cap, card.level + free))

    # --- geometry -----------------------------------------------------------------------------------------------

    def _layout(self):
        w, k = self.c.winfo_width(), self.k
        if w < 50:
            return
        gap = GAP * k
        self._cols = max(1, int((w - gap) // (CARD_W * k + gap)))
        cw = (w - gap * (self._cols + 1)) / self._cols
        y = 0
        for _title, cards in self.sections:
            y += HEAD_H * k
            for n, card in enumerate(cards):
                x, cy = gap + n % self._cols * (cw + gap), y + n // self._cols * (CARD_H * k + gap)
                card.box = (x, cy, x + cw, cy + CARD_H * k)
            y += (len(cards) + self._cols - 1) // self._cols * (CARD_H * k + gap)
        self._total = y + gap
        self.c.configure(scrollregion=(0, 0, w, max(self._total, self.c.winfo_height())))
        self._redraw()

    def _controls(self, card):
        """(x of the minus button, x of the first dot, x of the plus button, top, bottom) of a card."""
        x0, _, _, y1 = card.box
        x, b = x0 + 46 * self.k, y1 - 6 * self.k
        dots = x + (BTN + 5) * self.k
        return x, dots, dots + (LEVELS * STEP + 1) * self.k, b - BTN * self.k, b

    def at(self, wx, wy):
        """(card index, part) under the mouse; part: a dot 1..10, "-", "+", "unlock" or None."""
        x, y = self.c.canvasx(wx), self.c.canvasy(wy)
        for i, card in enumerate(self.cards):
            x0, y0, x1, y1 = card.box
            if not (x0 <= x <= x1 and y0 <= y <= y1):
                continue
            minus, dots, plus, top, bottom = self._controls(card)
            if card.state == "fixed" or not top <= y <= bottom:
                return i, None
            if card.state == "missing":
                return i, "unlock" if minus <= x <= self._unlock_right(card) else None
            if minus <= x <= minus + BTN * self.k:
                return i, "-"
            if plus <= x <= plus + BTN * self.k:
                return i, "+"
            n = int((x - dots) // (STEP * self.k)) + 1
            return i, n if 1 <= n <= LEVELS and x >= dots else None
        return None, None

    def _unlock_right(self, card):
        minus = self._controls(card)[0]
        return minus + 22 * self.k + self._measure(t("tr_unlock"))

    def _measure(self, text):
        from tkinter import font as tkfont
        cache = self.__dict__.setdefault("_widths", {})
        if text not in cache:
            cache[text] = tkfont.Font(root=self, font=theme.FONT_SUB).measure(text)
        return cache[text]

    def _scrolled(self, a, b):
        self._sb.set(a, b)
        if (a, b) != self._view:                # Tk also reports the same place again, e.g. after a new cursor
            self._view = (a, b)
            if self._job is None:
                self._draw_visible()

    def _scroll_to(self, y):
        self._glide.stop()
        self._place(y)

    def _place(self, y):
        self.c.yview_moveto(max(0.0, y) / max(self._total, self.c.winfo_height(), 1))

    # --- drawing ------------------------------------------------------------------------------------------------

    def _redraw(self):
        if self._job is None:
            self._job = self.after_idle(self._draw)

    def _draw(self):
        self._job = None
        c, k = self.c, self.k
        c.delete("all")
        if c.winfo_width() < 50:
            return
        if not self.cards:
            c.create_text(c.winfo_width() / 2.0, 40 * k, text=self._empty, font=theme.FONT, fill=theme.MUTED)
            return
        for title, cards in self.sections:
            if cards:
                x, y = cards[0].box[:2]
                c.create_text(x + 2 * k, y - 8 * k, anchor="sw", text=title, font=theme.FONT_SUB, fill=theme.MUTED)
        self._draw_visible()

    def _draw_visible(self):
        """Draw the cards in view that are not there yet."""
        top = self.c.canvasy(0)
        bottom = top + self.c.winfo_height()
        for i, card in enumerate(self.cards):
            if card.box[3] >= top and card.box[1] <= bottom and not self.c.find_withtag("b%d" % i):
                self._draw_card(i)

    def _colors(self, i):
        card = self.cards[i]
        bright = card.state == "edit"
        fill, line = (theme.PANEL2, theme.PANEL2) if bright else (theme.BG, theme.BORDER)
        fill = theme.mix(fill, theme.RAISED, self._glow.level(i))
        if card.key == self.focus_key and self.c.focus_displayof() is self.c:
            line = theme.RED_HI
        if self._pulse is not None and self._pulse[0] == card.key:
            p = self._pulse[1]
            return theme.mix(theme.mix(fill, theme.RED_HI, 0.35), fill, p), theme.mix(theme.RED_GLOW, line, p)
        return fill, line

    def _paint(self, i):
        if i is not None and i < len(self.cards):
            fill, line = self._colors(i)
            self.c.itemconfigure("b%d" % i, fill=fill, outline=line)

    def _dot(self, kind):
        """A level dot: "on", "off", "add" and "cut" (what a click would add or take away), "gift", "fixed"."""
        dots = self.__dict__.setdefault("_dots", {})
        if kind not in dots:
            d = int(round(DOT * self.k))
            fill, line = {"on": (theme.RED, theme.RED_HI), "off": (theme.BG, theme.DIM),
                          "add": (theme.mix(theme.BG, theme.RED_GLOW, 0.45), theme.RED_GLOW),
                          "cut": (theme.mix(theme.BG, theme.RED, 0.35), theme.RED_HI),
                          "gift": (theme.mix(theme.BG, theme.GOLD, 0.75), theme.GOLD),
                          "fixed": (theme.DIM, theme.DIM)}[kind]
            dots[kind] = tk.PhotoImage(master=self, data=shapes.box(d, d, d / 2.0, fill, line))
        return dots[kind]

    def _target(self, card, part):
        """The own points a click on `part` asks for; None if the click does nothing."""
        if part == "-":
            return card.level - 1 if card.level > 0 else None
        if part == "+":
            return card.level + 1 if card.level < LEVELS else None
        if isinstance(part, int):               # the last lit dot switches itself off, so 0 can be reached too
            if part == card.gift + card.level and card.level:
                return card.level - 1
            own = max(0, part - card.gift)      # the first dots are the free ones
            return own if own != card.level else None
        return None

    def _draw_card(self, i):
        c, k, card = self.c, self.k, self.cards[i]
        g = "g%d" % i
        x0, y0, x1, y1 = card.box
        fill, line = self._colors(i)
        theme.rounded(c, x0, y0, x1, y1, fill=fill, outline=line, tags=("b%d" % i, g))
        bright = card.state == "edit"
        c.create_image(x0 + 9 * k, (y0 + y1) / 2.0, anchor="w", tags=g,
                       image=icons.photo(c, card.icon, int(30 * k), None if bright else theme.BG))
        minus, dots, plus, top, bottom = self._controls(card)
        mid, right = (top + bottom) / 2.0, x1 - 11 * k
        if card.state != "missing":
            c.create_text(right, y0 + 7 * k, anchor="ne", tags=g, text=str(min(LEVELS, card.gift + card.level)),
                          font=theme.FONT_B, fill=theme.MUTED if not bright else theme.GOLD
                          if card.gift + card.level >= LEVELS else theme.TEXT)
        room = right - 26 * k - minus
        if card.gift:
            by = c.create_text(right - 24 * k, y0 + 9 * k, anchor="ne", tags=g, font=theme.FONT_SUB, fill=theme.GOLD,
                               text="%s +%d" % (card.giver, card.gift))
            room = c.bbox(by)[0] - minus - 6 * k
        c.create_text(minus, y0 + 7 * k, anchor="nw", tags=g, text=TileGrid._fit(self, card.name, theme.FONT, room),
                      font=theme.FONT, fill=theme.TEXT if bright else theme.MUTED)
        self._draw_controls(i)

    def _draw_controls(self, i):
        """The dots and buttons, again and again while the mouse moves over them."""
        c, k, card = self.c, self.k, self.cards[i]
        tag = "k%d" % i
        c.delete(tag)
        tags = (tag, "g%d" % i)
        minus, dots, plus, top, bottom = self._controls(card)
        mid = (top + bottom) / 2.0
        part = self._part if i == self._hover else None
        if card.state == "missing":
            on = part == "unlock"
            theme.rounded(c, minus, top, self._unlock_right(card), bottom, fill=theme.SEL if on else theme.PANEL2,
                          outline=theme.RED_HI if on else theme.BORDER, tags=tags)
            c.create_text(minus + 11 * k, mid, anchor="w", text=t("tr_unlock"), font=theme.FONT_SUB, tags=tags,
                          fill=theme.TEXT if on else theme.MUTED)
            return
        want = self._target(card, part)
        if want is not None:
            want = min(want, self.limit(card))
        for n in range(1, LEVELS + 1):
            own = n - card.gift                 # the free dots come first
            kind = "on" if own <= card.level else "off"
            if card.state == "fixed":
                kind = "fixed" if n <= card.level else "off"
            elif own <= 0:
                kind = "gift"
            elif want is not None and card.level < own <= want:
                kind = "add"
            elif want is not None and want < own <= card.level:
                kind = "cut"
            c.create_image(dots + ((n - 0.5) * STEP) * k, mid, image=self._dot(kind), tags=tags)
        if card.state == "fixed":
            return
        for name, x, sign in (("-", minus, "−"), ("+", plus, "+")):
            goal = self._target(card, name)
            works = goal is not None and goal <= self.limit(card)
            on = part == name and works
            theme.rounded(c, x, top, x + BTN * k, bottom, fill=theme.SEL if on else theme.PANEL,
                          outline=theme.RED_HI if on else theme.BORDER, tags=tags)
            c.create_text(x + BTN * k / 2.0, mid, text=sign, font=theme.FONT_B, tags=tags,
                          fill=theme.TEXT if works else theme.mix(theme.PANEL, theme.DIM, 0.5))

    # --- mouse and keyboard -------------------------------------------------------------------------------------

    def _set_hover(self, i, part):
        if (i, part) == (self._hover, self._part):
            return
        old, old_part = self._hover, self._part
        self._hover, self._part = i, part
        if old != i:
            self._glow.set(i)
        if self._job is None:                       # else everything is about to be drawn anyway
            for n, changed in ((old, old_part is not None), (i, part is not None or old == i)):
                if n is not None and n < len(self.cards):
                    if changed:
                        self._draw_controls(n)
        if (part is None) != (old_part is None):
            self.c.configure(cursor="hand2" if part is not None else "")

    def _flash(self, key):
        if not anim.enabled():
            return
        self._pulse_n += 1
        n, self._pulse = self._pulse_n, (key, 0.0)

        def step(p, end=False):
            if n == self._pulse_n:
                self._pulse = None if end else (key, p)
                self._paint(self._index(key))
        anim.animate(self.c, anim.CLICK_MS, step, lambda: step(1, True))

    def _use(self, i, part):
        """A click on a dot or a button, or its key."""
        card = self.cards[i]
        if part == "unlock":
            return self._on_unlock(card)
        want = self._target(card, part)
        if want is not None:
            self._flash(card.key)
            self._on_level(card, want)

    def _focus_card(self, key):
        old, self.focus_key = self._index(self.focus_key), key
        self._paint(old)
        self._paint(self._index(key))

    def _click(self, e):
        self.c.focus_set()
        i, part = self.at(e.x, e.y)
        if i is not None:
            self._focus_card(self.cards[i].key)
            if part is not None:
                self._use(i, part)

    def _double(self, e):
        """Quick clicks on + and - come as double clicks: count them all. Elsewhere it opens the trait."""
        i, part = self.at(e.x, e.y)
        if i is None:
            return
        if part in ("-", "+"):
            self._use(i, part)
        elif part is None:
            self._on_open(self.cards[i])

    def _right(self, e):
        self.c.focus_set()
        i, _part = self.at(e.x, e.y)
        if i is not None:
            self._focus_card(self.cards[i].key)
            self._popup = popup(self.c, self._menu(self.cards[i]), e.x_root, e.y_root, self._popup)

    def _right_key(self, _e):
        i = self._index(self.focus_key)
        if i is not None:
            x0, _, x1, y1 = self.cards[i].box
            self._popup = popup(self.c, self._menu(self.cards[i]), self.c.winfo_rootx() + int((x0 + x1) / 2),
                                self.c.winfo_rooty() + int(y1 - self.c.canvasy(0)), self._popup)
        return "break"

    def _key_press(self, e):
        if e.state & 0x4 or not self.cards:         # Ctrl+...: shortcuts of the window
            return None
        i = self._index(self.focus_key)
        if e.keysym in ("Left", "Right", "Up", "Down", "Home", "End"):
            self.select(self.cards[self._neighbour(i, e.keysym)].key)
            return "break"
        if i is None:
            return None
        if e.char and e.char in "+=-":              # the names of these keys differ between Tk versions
            if self.cards[i].state == "edit":
                self._use(i, "-" if e.char == "-" else "+")
            return "break"
        if e.keysym in ("Return", "KP_Enter"):
            self._on_open(self.cards[i])
            return "break"
        return None

    def _neighbour(self, i, key):
        last = len(self.cards) - 1
        if i is None or key == "Home":
            return 0
        if key == "End":
            return last
        if key in ("Left", "Right"):
            return min(last, max(0, i + (1 if key == "Right" else -1)))
        # up and down: the nearest card of the next row, also across a section title
        x, y = self.cards[i].box[:2]
        down = key == "Down"
        rows = {c.box[1] for c in self.cards if (c.box[1] > y if down else c.box[1] < y)}
        if not rows:
            return i
        row = min(rows) if down else max(rows)
        return min((abs(c.box[0] - x), n) for n, c in enumerate(self.cards) if c.box[1] == row)[1]

    def _wheel(self, e):
        room = self._total - self.c.winfo_height()
        if room > 0:
            self._glide.by(-wheel_delta(e) * (CARD_H + GAP) * self.k, room)
            self._set_hover(None, None)             # another card comes under the cursor
        return "break"
