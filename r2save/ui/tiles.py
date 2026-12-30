"""A scrollable grid of item tiles (icon, name, a line below), used by All items and the Collection.

Only the rows in view are drawn, so 800 items scroll as fast as 20."""
import math

from .common import *  # noqa: F401,F403
from .. import icons

TILE_W, TILE_H, GAP = 214, 58, 8         # at 100 % display scaling


class Tile:
    __slots__ = ("name", "sub", "icon", "owned", "mark", "bright", "star", "bar", "id")

    def __init__(self, name, sub, icon, owned=False, mark=False, bright=True, star=False, bar=None, id=None):
        self.name, self.sub, self.icon = name, sub, icon
        self.owned = owned        # check mark
        self.mark = mark          # gold diamond: can be found in the current roll
        self.bright = bright      # faded otherwise
        self.star = star          # on the wish list
        self.bar = bar            # a progress bar, 0..1
        self.id = id              # tells the same thing before and after an edit: what changed lights up


class TileGrid(ttk.Frame):
    """on_select(indices, focus): the user changed the selection; on_activate(): double click or Enter;
    menu(): entries for the right-click menu, as in Table.on_menu."""

    def __init__(self, master, on_select, on_activate, menu, tile_w=TILE_W):
        super().__init__(master)
        self._min_w = tile_w
        self.k = theme.SCALE
        self.items, self.sel, self.focus_i, self._anchor = [], set(), None, None
        self._on_select, self._on_activate, self._menu = on_select, on_activate, menu
        self._key = self._hover = self._popup = self._job = None
        self._cols, self._tw = 1, TILE_W
        self._drawn = None                            # (first, last) tile on the canvas
        self._pulse, self._pulse_n = None, 0          # (tile, progress 0..1) of the click animation
        c = self.c = tk.Canvas(self, bg=theme.PANEL, highlightthickness=0, bd=0, takefocus=1, height=theme.px(120))
        self._sb = ttk.Scrollbar(self, orient="vertical", command=c.yview)
        c.configure(yscrollcommand=self._scrolled)
        self._sb.pack(side="right", fill="y")
        c.pack(side="left", fill="both", expand=True)
        c.bind("<Configure>", lambda e: self._layout())
        c.bind("<Button-1>", self._click)
        c.bind("<Double-1>", lambda e: self._activate(e))
        c.bind("<Button-3>", self._right)
        c.bind("<Motion>", lambda e: self._set_hover(self.index_at(e.x, e.y)))
        c.bind("<Leave>", self._leave)
        bind_wheel(c, self._wheel)
        self._glide = anim.Glide(c, self._place, self._look)
        self._glow = anim.Glow(c, self._paint_fill)
        self._news, self._news_n = {}, 0             # {tile: 0..1}: something changed there just now
        c.bind("<Control-KeyPress>", self._select_all_key)
        c.bind("<Return>", lambda e: self._on_activate())
        c.bind("<Menu>", self._right_key)
        c.bind("<Shift-F10>", self._right_key)
        c.bind("<Home>", lambda e: self._jump(0))
        c.bind("<End>", lambda e: self._jump(len(self.items) - 1))
        c.bind("<Prior>", lambda e: self._move(-self._cols * 4))
        c.bind("<Next>", lambda e: self._move(self._cols * 4))
        for key, step in (("Left", lambda: -1), ("Right", lambda: 1), ("Up", lambda: -self._cols),
                          ("Down", lambda: self._cols)):
            c.bind("<%s>" % key, lambda e, s=step: self._move(s()))

    # --- content ------------------------------------------------------------------------------------------------

    def set_items(self, items, key=None):
        """Show these tiles. With the same `key` (search and filters) as before the scroll position stays."""
        top = self.c.canvasy(0) if key is not None and key == self._key else 0
        before = {x.id: x for x in self.items if x.id is not None} if key is not None and key == self._key else {}
        self.items, self._key = list(items), key
        self.sel, self.focus_i, self._hover, self._pulse = set(), None, None, None
        self._glow.clear()
        self._find_news(before)
        self._layout()
        self._scroll_to(top)

    def select(self, indices, see=False):
        """Set the selection from outside (does not call on_select)."""
        self.sel = {i for i in indices if 0 <= i < len(self.items)}
        self.focus_i = min(self.sel) if self.sel else None
        if self._anchor not in self.sel:
            self._anchor = self.focus_i
        if see and self.focus_i is not None:
            self.see(self.focus_i)
        self._redraw()

    def see(self, i):
        y0, y1 = self.box(i)[1::2]
        top, h = self.c.canvasy(0), self.c.winfo_height()
        if y0 < top:
            self._scroll_to(y0 - GAP * self.k)
        elif y1 > top + h:
            self._scroll_to(y1 - h + GAP * self.k)

    # --- geometry -----------------------------------------------------------------------------------------------

    def box(self, i):
        gap, th = GAP * self.k, TILE_H * self.k
        x = gap + i % self._cols * (self._tw + gap)
        y = gap + i // self._cols * (th + gap)
        return x, y, x + self._tw, y + th

    def index_at(self, wx, wy):
        x, y = self.c.canvasx(wx), self.c.canvasy(wy)
        gap, th = GAP * self.k, TILE_H * self.k
        col, row = int((x - gap) // (self._tw + gap)), int((y - gap) // (th + gap))
        if not 0 <= col < self._cols or row < 0:
            return None
        i = row * self._cols + col
        if i >= len(self.items):
            return None
        x0, y0, x1, y1 = self.box(i)
        return i if x <= x1 and y <= y1 else None

    def _height(self):
        rows = (len(self.items) + self._cols - 1) // self._cols
        return GAP * self.k + rows * (TILE_H + GAP) * self.k

    def _layout(self):
        w = self.c.winfo_width()
        if w < 50:
            return
        gap = GAP * self.k
        self._cols = max(1, int((w - gap) // (self._min_w * self.k + gap)))
        self._tw = (w - gap * (self._cols + 1)) / self._cols          # stretch tiles to fill the row
        self.c.configure(scrollregion=(0, 0, w, max(self._height(), self.c.winfo_height())))
        self._redraw()

    def _scroll_to(self, y):
        self._glide.stop()
        self._place(y)

    def _place(self, y):
        self.c.yview_moveto(max(0.0, y) / max(self._height(), self.c.winfo_height(), 1))

    def _scrolled(self, a, b):
        self._sb.set(a, b)
        if self._job is None:
            self._draw_visible()

    def _look(self):
        """Another tile may be under the mouse after scrolling."""
        c = self.c
        x, y = c.winfo_pointerx() - c.winfo_rootx(), c.winfo_pointery() - c.winfo_rooty()
        inside = 0 <= x < c.winfo_width() and 0 <= y < c.winfo_height()
        self._set_hover(self.index_at(x, y) if inside else None)

    # --- drawing ------------------------------------------------------------------------------------------------

    def _redraw(self):
        if self._job is None:
            self._job = self.after_idle(self._draw)

    def _click_flash(self, i):
        """The clicked tile gives way a little and glows, then settles."""
        if not anim.enabled():
            return
        self._pulse_n += 1
        n = self._pulse_n
        old, self._pulse = self._pulse, (i, 0.0)
        if old is not None:
            self._paint(old[0])

        def step(p, end=False):
            if n == self._pulse_n and self._pulse is not None:
                self._pulse = None if end else (i, p)
                self._paint(i)
        anim.animate(self.c, anim.CLICK_MS, step, lambda: step(1, True))

    def _paint(self, i):
        """Colours and shape of one drawn tile, without redrawing the grid."""
        if i < len(self.items) and self.c.find_withtag("t%d" % i):
            fill, line = self._colors(i)
            self.c.itemconfigure("t%d" % i, fill=fill, outline=line)
            self.c.coords("t%d" % i, *theme.rounded_points(*self._shape(i)))

    def _shape(self, i):
        """The box of a tile, a little smaller while it answers a click."""
        x0, y0, x1, y1 = self.box(i)
        if self._pulse is not None and self._pulse[0] == i:
            d = 3 * self.k * (1 - self._pulse[1])
            return x0 + d, y0 + d, x1 - d, y1 - d
        return x0, y0, x1, y1

    def _find_news(self, before):
        """Light up the tiles that an edit has changed or added, unless the whole grid is another one."""
        self._news, self._news_n = {}, self._news_n + 1
        if not before or not anim.enabled():
            return
        def look(x):
            return x.name, x.sub, x.owned, x.star, x.bar
        news = [i for i, x in enumerate(self.items) if x.id is not None and (
            x.id not in before or look(before[x.id]) != look(x))]
        if not news or len(news) > 60 or len(news) == len(self.items):
            return
        n, self._news = self._news_n, dict.fromkeys(news, 0.0)

        def step(p, end=False):
            if n == self._news_n:
                self._news = {} if end else dict.fromkeys(news, p)
                for i in news:
                    self._paint(i)
        anim.animate(self.c, 1300, step, lambda: step(1, True), anim.ease_in_out)

    def _colors(self, i):
        fill, line = self._rest_colors(i)
        if i in self._news:
            p = self._news[i]
            fill, line = theme.mix(theme.mix(fill, theme.GOLD, 0.35), fill, p), theme.mix(theme.GOLD, line, p)
        if self._pulse is not None and self._pulse[0] == i:
            p = self._pulse[1]
            return theme.mix(theme.mix(fill, theme.RED_HI, 0.45), fill, p), theme.mix(theme.RED_GLOW, line, p)
        return fill, line

    def _rest_colors(self, i):
        it = self.items[i]
        if i in self.sel:
            return theme.SEL, theme.RED_HI
        fill = theme.PANEL2 if it.bright else theme.BG
        return theme.mix(fill, theme.RAISED, self._glow.level(i)), theme.PANEL2 if it.bright else theme.BORDER

    def _draw(self):
        self._job = self._drawn = None
        self.c.delete("all")
        self._draw_visible()

    def _draw_visible(self):
        """Draw the tiles that came into view and drop those that left it."""
        c, k = self.c, self.k
        if c.winfo_width() < 50 or not self.items:
            return
        step = (TILE_H + GAP) * k
        top = c.canvasy(0)
        first = max(0, int(top // step)) * self._cols
        last = min(len(self.items), (int((top + c.winfo_height()) // step) + 1) * self._cols)
        old = range(*self._drawn) if self._drawn else ()
        if self._drawn == (first, last):
            return
        self._drawn = (first, last)
        for i in old:
            if not first <= i < last:
                c.delete("g%d" % i)
        for i in range(first, last):
            if i not in old:
                self._draw_tile(i)

    def _draw_tile(self, i):
        """Draw one tile; everything in it carries the tag g<i>."""
        c, k, g = self.c, self.k, "g%d" % i
        size = int(30 * k)
        it = self.items[i]
        x0, y0, x1, y1 = self.box(i)
        sel = i in self.sel
        fill, line = self._colors(i)
        theme.rounded(c, *self._shape(i), fill=fill, outline=line, tags=("t%d" % i, g))
        mid, tx = (y0 + y1) / 2.0, x0 + size + 22 * k
        ty = mid if it.bar is None else mid - 4 * k
        c.create_image(x0 + 11 * k, mid, anchor="w", tags=g,
                       image=icons.photo(c, it.icon, size, None if it.bright or sel else theme.BG))
        room = x1 - tx - 24 * k
        c.create_text(tx, ty - 1 * k, anchor="sw", tags=g, text=self._fit(it.name, theme.FONT, room), font=theme.FONT,
                      fill=theme.TEXT if it.bright or sel else theme.MUTED)
        c.create_text(tx, ty + 3 * k, anchor="nw", tags=g, text=self._fit(it.sub, theme.FONT_SUB, room + (0 if it.star else 14 * k)),
                      font=theme.FONT_SUB, fill=theme.MUTED if it.bright or sel else theme.DIM)
        if it.bar is not None:
            bx, by = x1 - (28 if it.star else 14) * k, y1 - 10 * k
            c.create_rectangle(tx, by, bx, by + 3 * k, fill=theme.BG, outline="", tags=g)
            if it.bar:
                c.create_rectangle(tx, by, tx + max(2 * k, (bx - tx) * it.bar), by + 3 * k, fill=theme.RED_HI, outline="",
                                   tags=g)
        if it.owned:
            c.create_text(x1 - 9 * k, y0 + 6 * k, text="✓", tags=g, anchor="ne", fill=theme.MUTED, font=theme.FONT_B)
        elif it.mark:
            mx, my, s = x1 - 14 * k, y0 + 14 * k, 5 * k
            c.create_polygon(mx, my - s, mx + s, my, mx, my + s, mx - s, my, fill=theme.GOLD, outline="",
                             tags=g)
        if it.star:
            sx, sy, s = x1 - 14 * k, y1 - 15 * k, 7 * k
            c.create_polygon(*[v for n in range(10) for v in (
                sx + s * (0.42 if n % 2 else 1) * math.sin(n * math.pi / 5),
                sy - s * (0.42 if n % 2 else 1) * math.cos(n * math.pi / 5))], fill=theme.RED_GLOW, outline="", tags=g)

    def _fit(self, text, font, room):
        """Text cut to `room` pixels with an ellipsis (cached + binary search)."""
        if room <= 4 or not text:
            return ""
        cache = self.__dict__.setdefault("_fit_cache", {})
        key = (text, font, int(room))
        hit = cache.get(key)
        if hit is not None:
            return hit
        fonts = self.__dict__.setdefault("_fonts", {})
        f = fonts.get(font)
        if f is None:
            from tkinter import font as tkfont
            f = fonts[font] = tkfont.Font(root=self, font=font)
        if f.measure(text) <= room:
            res = text
        else:
            lo, hi = 0, len(text)
            while lo < hi:
                mid = (lo + hi + 1) // 2
                if f.measure(text[:mid] + "…") <= room:
                    lo = mid
                else:
                    hi = mid - 1
            res = text[:lo].rstrip() + "…"
        if len(cache) > 4000:
            cache.clear()
        cache[key] = res
        return res

    # --- mouse and keyboard -------------------------------------------------------------------------------------

    def _set_hover(self, i):
        if i == self._hover:
            return
        self._hover = i
        self._glow.set(i)

    def _paint_fill(self, i):
        if i < len(self.items):
            self.c.itemconfigure("t%d" % i, fill=self._colors(i)[0])

    def _leave(self, _e):
        self._set_hover(None)

    def _wheel(self, e):
        room = self._height() - self.c.winfo_height()
        if room > 0:
            self._glide.by(-wheel_delta(e) * (TILE_H + GAP) * self.k, room)
        return "break"

    def _choose(self, sel, focus):
        old, self.sel, self.focus_i = self.sel, set(sel), focus
        if self._job is None:                       # else the whole grid is about to be drawn anyway
            for i in old ^ self.sel:                # only the tiles that changed and are in view
                if i < len(self.items) and self.c.find_withtag("g%d" % i):
                    self.c.delete("g%d" % i)
                    self._draw_tile(i)
        self._on_select(self.sel, focus)

    def _click(self, e):
        """Click selects a tile, Ctrl+click adds or removes one, Shift+click selects up to it."""
        self.c.focus_set()
        i = self.index_at(e.x, e.y)
        if i is None:
            return
        self._click_flash(i)
        if e.state & 0x1 and self._anchor is not None:
            self._choose(range(min(self._anchor, i), max(self._anchor, i) + 1), i)
        elif e.state & 0x4:
            sel = self.sel ^ {i}
            self._anchor = i
            self._choose(sel, i if i in sel else (min(sel) if sel else None))
        else:
            self._anchor = i
            self._choose({i}, i)

    def _activate(self, e):
        if not e.state & 0x5 and self.index_at(e.x, e.y) is not None:
            self._on_activate()

    def _right(self, e):
        self.c.focus_set()
        i = self.index_at(e.x, e.y)
        if i is None:
            return
        if i not in self.sel:
            self._anchor = i
            self._choose({i}, i)
            self.update_idletasks()
        self._popup = popup(self.c, self._menu(), e.x_root, e.y_root, self._popup)

    def _right_key(self, _e):
        if self.focus_i is None and self.items:
            self._choose({0}, 0)
        if self.focus_i is None:
            return "break"
        x0, y0, x1, y1 = self.box(self.focus_i)
        x = self.c.winfo_rootx() + int((x0 + x1) / 2 - self.c.canvasx(0))
        y = self.c.winfo_rooty() + int(y1 - self.c.canvasy(0))
        self._popup = popup(self.c, self._menu(), x, y, self._popup)
        return "break"

    def _jump(self, i):
        if self.items:
            i = max(0, min(len(self.items) - 1, i))
            self._anchor = i
            self.see(i)
            self._choose({i}, i)
        return "break"

    def _move(self, step):
        if self.items:
            i = 0 if self.focus_i is None else min(len(self.items) - 1, max(0, self.focus_i + step))
            self._anchor = i
            self.see(i)
            self._choose({i}, i)
        return "break"

    def _select_all_key(self, e):
        if (e.keycode == 65) if sys.platform == "win32" else (e.keysym.lower() == "a"):
            self._choose(range(len(self.items)), 0 if self.items else None)
            return "break"
        return None
