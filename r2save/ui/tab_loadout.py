"""Loadout tab: the character in the middle, everything worn around it. A click on a slot picks another owned item."""
from .common import *  # noqa: F401,F403
from .. import figure, icons
from ..loadout import EDITABLE, REMOVABLE, Loadout, entry_of
from .tiles import Tile, TileGrid

GAP = 8                                         # at 100 % display scaling, as all sizes here
LEFT, RIGHT = (21, 22, 5, 7, 8, 9), (6, 12, 13, 14, 15, "traits")
CARDS = ((0, 1.0), (1, 1.0), (3, 0.9), (10, 1.7))        # slot, share of the width
SLOT_ICONS = {21: "engram", 22: "engram", 5: "head", 7: "body", 8: "gloves", 9: "legs", 6: "amulet", 0: "long_gun",
              1: "hand_gun", 3: "melee", 10: "relic", "traits": "trait"}
ROW_MIN, ROW_MAX, CARD_H, SUB_H = 42, 66, 132, 32


class Cell:
    """A clickable place: a slot (`sub` None) or something attached to a weapon or relic."""
    __slots__ = ("slot", "sub", "item", "icon", "name", "note", "edit", "small", "box")

    def __init__(self, slot, sub, item, icon, name, note, edit, small=False):
        self.slot, self.sub, self.item, self.icon, self.name, self.note = slot, sub, item, icon, name, note
        self.edit, self.small, self.box = edit, small, (0, 0, 0, 0)


class LoadoutView(ttk.Frame):
    """on_open(cell): a cell was clicked; menu(cell): entries of its right-click menu."""

    def __init__(self, master, on_open, menu):
        super().__init__(master)
        self.k, self.title = theme.SCALE, ""
        self.cells, self._job, self._hover, self._pulse, self._popup = [], None, None, None, None
        self._on_open, self._menu, self._fonts = on_open, menu, {}
        c = self.c = tk.Canvas(self, bg=theme.BG, highlightthickness=0, bd=0)
        self._sb = ttk.Scrollbar(self, orient="vertical", command=c.yview)
        c.configure(yscrollcommand=self._sb.set)
        c.pack(side="left", fill="both", expand=True)
        c.bind("<Configure>", lambda e: self.redraw())
        c.bind("<Motion>", lambda e: self._set_hover(self.at(e.x, e.y)))
        c.bind("<Leave>", lambda e: self._set_hover(None))
        c.bind("<MouseWheel>", lambda e: self._sb.winfo_ismapped() and c.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        c.bind("<Button-1>", self._click)
        c.bind("<Button-3>", self._right)

    def show(self, cells, title):
        self.cells, self.title, self._hover, self._pulse = cells, title, None, None
        self.redraw()

    def at(self, x, y):
        y = self.c.canvasy(y)
        # attached things lie on top of their card, so look from the end
        return next((n for n in range(len(self.cells) - 1, -1, -1)
                     if self.cells[n].box[0] <= x <= self.cells[n].box[2]
                     and self.cells[n].box[1] <= y <= self.cells[n].box[3]), None)

    # --- layout --------------------------------------------------------------------------------------------------

    def _place(self):
        """Give every cell its box; returns (figure area, height of everything)."""
        k, w = self.k, self.c.winfo_width()
        g = GAP * k
        card_h = CARD_H * k
        rows = len(LEFT)
        rh = min(ROW_MAX * k, max(ROW_MIN * k, (self.c.winfo_height() - 3 - card_h - g * rows) / float(rows)))
        cw = min(400 * k, max(230 * k, w * 0.3))
        by = {(c.slot, c.sub.n if c.sub else None): c for c in self.cells}
        for x0, column in ((0, LEFT), (w - 1 - cw, RIGHT)):
            for n, slot in enumerate(column):
                y = n * (rh + g)
                by[slot, None].box = (x0, y, x0 + cw, y + rh)
        top = rows * (rh + g)
        unit = (w - 1 - g * (len(CARDS) - 1)) / sum(s for _, s in CARDS)
        x = 0
        for slot, share in CARDS:
            x1 = x + unit * share
            by[slot, None].box = (x, top, x1, top + card_h)
            subs = [c for c in self.cells if c.slot == slot and c.sub]
            cols = 2 if len(subs) > 2 else 1
            sw = (x1 - x - g * (cols + 1)) / cols
            for i, c in enumerate(subs):
                sx = x + g + i % cols * (sw + g)
                sy = top + 54 * k + i // cols * (SUB_H + 5) * k
                c.box = (sx, sy, sx + sw, sy + SUB_H * k)
            x = x1 + g
        return (cw + g, 0, w - 1 - cw - g, top - g), top + card_h + 1

    # --- drawing -------------------------------------------------------------------------------------------------

    def redraw(self):
        if self._job is None:
            self._job = self.after_idle(self._draw)

    def _draw(self):
        self._job = None
        c, k = self.c, self.k
        c.delete("all")
        if c.winfo_width() < 200 or not self.cells:
            return
        (x0, y0, x1, y1), total = self._place()
        need = total > c.winfo_height() + 2
        if need != bool(self._sb.winfo_manager()):
            self._sb.pack(side="right", fill="y", before=c) if need else self._sb.pack_forget()
        c.configure(scrollregion=(0, 0, c.winfo_width(), max(total, c.winfo_height())))
        mid = (x0 + x1) / 2.0
        if x1 - x0 > 120 * k:
            c.create_text(mid, y1, anchor="s", text=TileGrid._fit(self, self.title, theme.FONT_B, x1 - x0),
                          font=theme.FONT_B, fill=theme.MUTED)
            fh = min(y1 - y0 - 24 * k, (x1 - x0) * 1.9)
            r = min(fh * 0.46, (x1 - x0) * 0.48)
            cy = y0 + fh / 2.0
            for q, col in ((1.0, 0.25), (0.8, 0.5)):
                c.create_polygon(mid, cy - r * q, mid + r * q, cy, mid, cy + r * q, mid - r * q, cy, fill="",
                                 outline=theme.mix(theme.BG, theme.BORDER, 0.4 + col), width=max(1, k))
            c.create_image(mid, cy, image=figure.photo(c, fh))
        for n in range(len(self.cells)):
            self._draw_cell(n)

    def _colors(self, n):
        cell = self.cells[n]
        fill = theme.PANEL2 if cell.small else theme.PANEL
        line = theme.BORDER
        if n == self._hover:
            fill, line = theme.RAISED if cell.small else theme.HOVER, theme.mix(theme.BORDER, theme.RED_HI, 0.6)
        if self._pulse is not None and self._pulse[0] == n:
            p = self._pulse[1]
            return theme.mix(theme.mix(fill, theme.RED_HI, 0.45), fill, p), theme.mix(theme.RED_GLOW, line, p)
        return fill, line

    def _draw_cell(self, n):
        c, k, cell = self.c, self.k, self.cells[n]
        x0, y0, x1, y1 = cell.box
        fill, line = self._colors(n)
        theme.rounded(c, x0, y0, x1, y1, fill=fill, outline=line, tags="b%d" % n)
        empty = cell.name is None
        name = t("lo_empty") if empty else cell.name
        fit = lambda s, font, room: TileGrid._fit(self, s, font, room)
        if cell.small:
            size, mid = int(18 * k), (y0 + y1) / 2.0
            tx = x0 + size + 14 * k
            note = c.create_text(x1 - 9 * k, mid, anchor="e", text=cell.note, font=theme.FONT_SUB, fill=theme.MUTED)
            room = (c.bbox(note) or (x1,))[0] - tx - 6 * k
            c.create_text(tx, mid, anchor="w", text=fit(name, theme.FONT_SUB, room), font=theme.FONT_SUB,
                          fill=theme.DIM if empty else theme.TEXT)
            x = x0 + 8 * k
        else:
            size = int(28 * k)
            mid = y0 + 28 * k if cell.slot in dict(CARDS) else (y0 + y1) / 2.0
            tx = x0 + size + 24 * k
            room = x1 - tx - 10 * k
            c.create_text(tx, mid - k, anchor="sw", text=fit(name, theme.FONT, room), font=theme.FONT,
                          fill=theme.DIM if empty else theme.TEXT)
            c.create_text(tx, mid + 3 * k, anchor="nw", text=fit(cell.note, theme.FONT_SUB, room), font=theme.FONT_SUB,
                          fill=theme.MUTED)
            x = x0 + 12 * k
        c.create_image(x, mid, anchor="w", image=icons.photo(c, cell.icon, size, fill if empty else None))

    def _paint(self, n):
        if n is not None and n < len(self.cells):
            fill, line = self._colors(n)
            self.c.itemconfigure("b%d" % n, fill=fill, outline=line)

    # --- mouse ---------------------------------------------------------------------------------------------------

    def _set_hover(self, n):
        if n is not None and not self.cells[n].edit:
            n = None
        if n != self._hover:
            old, self._hover = self._hover, n
            self._paint(old)
            self._paint(n)
            self.c.configure(cursor="hand2" if n is not None else "")

    def _click(self, e):
        n = self.at(e.x, e.y)
        if n is None:
            return
        cell = self.cells[n]
        if cell.edit and anim.enabled():
            def step(p):
                if n < len(self.cells) and self.cells[n] is cell:
                    self._pulse = (n, p) if p < 1 else None
                    self._paint(n)
            anim.animate(self.c, anim.CLICK_MS, step, lambda: step(1))
        self._on_open(cell)

    def _right(self, e):
        n = self.at(e.x, e.y)
        entries = self._menu(self.cells[n]) if n is not None else None
        if entries:
            self._popup = popup(self.c, entries, e.x_root, e.y_root, self._popup)


class LoadoutTab:
    def _tab_loadout(self):
        f = self._frame(t("tab_loadout"), "loadout")
        bar = ttk.Frame(f)
        bar.pack(side="bottom", fill="x", pady=(10, 0))
        ttk.Button(bar, text=t("build_mine_btn"), style="Accent.TButton", command=self.show_my_build).pack(side="left")
        ttk.Button(bar, text=t("build_open_btn"), command=self.show_open_build).pack(side="left", padx=6)
        ttk.Label(bar, text=t("lo_note"), style="Muted.TLabel").pack(side="left", padx=(10, 0))
        self.lo_view = LoadoutView(f, self._lo_open, self._lo_menu)
        self.lo_view.pack(fill="both", expand=True)

    def fill_loadout(self):
        d = db()
        lo = Loadout(self.char)

        def named(e, item):
            return d.item_name(e) if e is not None else item.name if item is not None else None

        def level(item, e):
            if item is None or e is None or e["Type"] in ("prism", "mod") or not item.levelable:
                return ""
            if e["Type"] == "fragment":
                return fragment_rank(item.level or 1)
            return "+%d" % (item.level or 0)
        cells = []
        for slot in LEFT + RIGHT + tuple(s for s, _ in CARDS):
            if slot == "traits":
                spent, avail = self.char.trait_budget()
                cells.append(Cell(slot, None, None, "trait", t("tab_traits"), t("lo_points", spent, avail), True))
                continue
            item = lo.worn.get(slot)
            e = entry_of(item)
            key = t("build_slot_" + build_slot(slot))
            name, note = named(e, item), key
            if slot in (21, 22):
                skill = lo.worn.get(slot - 4)
                name = name and archetype_label(self.char.archetype if slot == 21 else self.char.secondary)
                note = named(entry_of(skill), skill) or key
            elif level(item, e):
                note = "%s · %s" % (key, level(item, e))
            cells.append(Cell(slot, None, item, SLOT_ICONS.get(slot, "ring"), name, note, slot in EDITABLE))
            for s in lo.subs(item) if item is not None else ():
                cells.append(Cell(slot, s, s.item, "mutator" if s.type == "mutator" else "mod" if s.type == "mod" else
                                  "fragment" if s.type == "fragment" else "engram", named(s.entry, s.item),
                                  t("lo_built_in") if s.type == "mod" and s.fixed else level(s.item, s.entry) if s.entry
                                  else t("itype_" + s.type), not s.fixed, True))
        who = " / ".join(archetype_label(a) for a in (self.char.archetype, self.char.secondary) if a)
        self.lo_view.show(cells, who)

    # --- choosing ------------------------------------------------------------------------------------------------

    def _lo_title(self, cell):
        return t("itype_" + cell.sub.type) if cell.sub else t("build_slot_" + build_slot(cell.slot))

    def _lo_menu(self, cell):
        if cell.slot == "traits":
            return None
        out = []
        if cell.edit:
            out.append((t("lo_change"), lambda: self._lo_open(cell)))
            if cell.item is not None and (cell.sub or cell.slot in REMOVABLE):
                out.append((t("lo_take_off"), lambda: self._lo_set(cell, None)))
        if cell.name:
            out.append((t("menu_copy_name"), lambda: self.copy_text(cell.name)))
        return out

    def _lo_open(self, cell):
        """Owned items for a slot, to pick one."""
        if cell.slot == "traits":
            return self.nb.select(TAB_TRAITS)
        if not cell.edit:
            why = "arch" if cell.slot in (21, 22) else cell.sub.type
            return self.set_status(t("lo_fixed_" + why))
        lo = Loadout(self.char)
        items = lo.sub_fits(cell.sub) if cell.sub else lo.fits(cell.slot)
        if not items:
            return messagebox.showinfo(TITLE, t("lo_nothing"))
        d = db()
        win = DarkWindow(self, self._lo_title(cell), "760x560")
        q = tk.StringVar()
        top = ttk.Frame(win.body)
        top.pack(fill="x", pady=(0, 8))
        ttk.Label(top, text=t("search")).pack(side="left")
        entry = ttk.Entry(top, textvariable=q, width=30)
        entry.pack(side="left", padx=(8, 0))
        bar = ttk.Frame(win.body)
        bar.pack(side="bottom", fill="x", pady=(10, 0))
        shown = []

        def sub(i):
            e, parts = entry_of(i), []
            if e["Type"] == "fragment":
                parts.append("%s (%d)" % (fragment_rank(i.level or 1), i.level or 1))
            elif e["Type"] != "mod" and i.levelable:
                parts.append("+%d" % (i.level or 0))
            host, slot = lo.host_of(i), i.entry["EquipmentSlotIndex"].value
            if host is not None:
                parts.append(t("lo_on", d.item_name(entry_of(host))))
            elif slot != -1:
                parts.append(t("build_slot_" + build_slot(slot)))
            return " · ".join(parts) or t("itype_" + e["Type"])

        def fill(*_):
            text = q.get().strip().lower()
            shown[:] = [i for i in items if text in ("%s %s" % (d.item_name(entry_of(i)),
                                                               d.english_name(entry_of(i)))).lower()]
            grid.set_items([Tile(d.item_name(entry_of(i)), sub(i), icons.kind_of(entry_of(i)),
                                 cell.item is not None and i.id == cell.item.id) for i in shown], key=text)
            grid.select([n for n, i in enumerate(shown) if cell.item is not None and i.id == cell.item.id], see=True)
            picked()

        def picked(*_):
            ok = len(grid.sel) == 1 and (cell.item is None or shown[min(grid.sel)].id != cell.item.id)
            use.state(["!disabled" if ok else "disabled"])

        def take(item):
            win.destroy()
            self._lo_set(cell, item)

        def use_it():
            if use.instate(["!disabled"]):
                take(shown[min(grid.sel)])
        use = ttk.Button(bar, text=t("lo_equip"), style="Accent.TButton", command=use_it)
        use.pack(side="left")
        if cell.item is not None and (cell.sub or cell.slot in REMOVABLE):
            ttk.Button(bar, text=t("lo_take_off"), command=lambda: take(None)).pack(side="left", padx=6)
        ttk.Button(bar, text=t("close"), command=win.destroy).pack(side="right")
        grid = TileGrid(win.body, picked, use_it, lambda: [(t("lo_equip"), use_it, use.instate(["!disabled"]))])
        grid.pack(fill="both", expand=True)
        fill()
        q.trace_add("write", fill)
        entry.focus_set()
        entry.bind("<Return>", lambda e: use_it())
        self._lo_win, self._lo_grid = win, grid
        return win

    def _lo_set(self, cell, item):
        """Write the choice as one undoable change."""
        where = self._lo_title(cell)
        if item is not None:
            text = t("lo_done", where, db().item_name(entry_of(item)))
        else:
            text = t("lo_taken", where, cell.name)

        def change():
            lo = Loadout(self.char)
            if cell.sub:
                lo.attach(cell.sub, item)
            else:
                lo.equip(cell.slot, item)
        self._edit(self.pd, text, change)


def build_slot(slot):
    from ..build import SLOT_KEYS
    return SLOT_KEYS[slot]
