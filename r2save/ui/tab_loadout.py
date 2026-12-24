"""Loadout tab: the character in the middle, everything worn around it. A click on a slot picks another owned item."""
from .common import *  # noqa: F401,F403
from .. import figure, icons, shapes
from ..loadout import EDITABLE, REMOVABLE, Loadout, arch_of, entry_of
from .tiles import Tile, TileGrid

GAP = 8                                         # at 100 % display scaling, as all sizes here
# the arrangement of the game's own character screen
LEFT, RIGHT = (5, 7, 9, 8, 10), (6, 12, 13, 14, 15)
CARDS = (0, 3, 1)
SLOT_ICONS = {17: "skill", 18: "skill", 5: "head", 7: "body", 8: "gloves", 9: "legs", 6: "amulet", 0: "long_gun",
              1: "hand_gun", 3: "melee", 10: "relic"}
SUB_ICONS = {"prism": "engram"}
ARC = (0.0, 0.62, 1.0, 0.72, 0.1)               # how far each slot of a column is out on the arc
CARD_H, SUB_H, PANEL_W = 50, 30, 158


class Cell:
    """A clickable place: a slot (`sub` None) or something attached to a weapon or relic."""
    __slots__ = ("slot", "sub", "item", "icon", "name", "note", "edit", "kind", "level", "box", "text")

    def __init__(self, slot, sub, item, icon, name, note, edit, kind, level=None):
        self.slot, self.sub, self.item, self.icon, self.name, self.note = slot, sub, item, icon, name, note
        self.edit, self.level = edit, level
        self.kind = kind              # round (archetype), box (icon with the text beside it), card (weapon), small
        self.box = self.text = (0, 0, 0, 0)


class LoadoutView(ttk.Frame):
    """on_open(cell): a cell was clicked, "traits" for the list of traits; menu(cell): its right-click menu."""

    def __init__(self, master, on_open, menu):
        super().__init__(master)
        self.k, self.info = theme.SCALE, None
        self.cells, self._job, self._hover, self._pulse, self._popup = [], None, None, None, None
        self._on_open, self._menu, self._fonts, self._traits_box = on_open, menu, {}, None
        c = self.c = tk.Canvas(self, bg=theme.BG, highlightthickness=0, bd=0)
        self._sb = ttk.Scrollbar(self, orient="vertical", command=c.yview)
        c.configure(yscrollcommand=self._sb.set)
        c.pack(side="left", fill="both", expand=True)
        c.bind("<Configure>", lambda e: self.redraw())
        c.bind("<Motion>", lambda e: self._set_hover(self.at(e.x, e.y)))
        c.bind("<Leave>", lambda e: self._set_hover(None))
        c.bind("<MouseWheel>", self._wheel)
        c.bind("<Button-1>", self._click)
        c.bind("<Button-3>", self._right)

    def show(self, cells, info):
        """`info`: {"power", "traits": [(name, level)], "points", "arch": [icon, icon], "figure": names}."""
        self.cells, self.info, self._hover, self._pulse = cells, info, None, None
        self.redraw()

    def at(self, x, y):
        y = self.c.canvasy(y)

        def inside(b):
            return b[0] <= x <= b[2] and b[1] <= y <= b[3]
        # the circle of an archetype lies over the edge of its skill, so look from the end
        return next((n for n in range(len(self.cells) - 1, -1, -1)
                     if inside(self.cells[n].box) or inside(self.cells[n].text)), None)

    # --- layout --------------------------------------------------------------------------------------------------

    def _place(self):
        """Give every cell its box; returns the measures the drawing needs."""
        k, w, h = self.k, self.c.winfo_width(), self.c.winfo_height()
        g, mid = GAP * k, w / 2.0
        cards_h = (CARD_H + 2 * (SUB_H + 5) + 6) * k
        # the ring grows with the window: 1.0 is the smallest size that fits all texts
        u = min(1.45, max(1.0, (h - 4 - cards_h) / (372 * k)))
        s, step = 48 * k * u, 58 * k * u                      # a slot, and from one to the next
        near, bulge = 158 * k * u, 40 * k * u                 # middle of the slots from the centre line
        panel = PANEL_W * k
        if near + bulge + s / 2 + 120 * k + panel > mid:      # narrow window: keep room for the names
            near = max(110 * k, mid - panel - 120 * k - s / 2 - bulge)
        by = {(c.slot, c.sub.n if c.sub else None): c for c in self.cells}
        r, top = 33 * k * u, 74 * k * u
        for side, arch, skill, column in ((-1, 21, 17, LEFT), (1, 22, 18, RIGHT)):
            edge = panel + g if side < 0 else w - panel - g

            def beside(x, y, half):
                a, b = sorted((edge, x + side * (half + 8 * k)))
                return a, y - half, b, y + half
            x, y = mid + side * (near - 26 * k * u), r + 2 * k
            by[arch, None].box = (x - r, y - r, x + r, y + r)
            sx = x + side * (r + s / 2 - 4 * k)
            by[skill, None].box = (sx - s / 2, y - s / 2, sx + s / 2, y + s / 2)
            by[skill, None].text = beside(sx, y, s / 2)
            for slot, out, n in zip(column, ARC, range(5)):
                x, y = mid + side * (near + bulge * out), top + s / 2 + n * step
                by[slot, None].box = (x - s / 2, y - s / 2, x + s / 2, y + s / 2)
                by[slot, None].text = beside(x, y, s / 2)
        ring_h = top + 5 * step
        x0, x1 = panel + 2 * g, w - panel - 2 * g
        cw = min(290 * k, (x1 - x0 - 2 * g) / 3.0)
        x = mid - (3 * cw + 2 * g) / 2
        for slot in CARDS:
            by[slot, None].box = (x, ring_h, x + cw, ring_h + CARD_H * k)
            for c in self.cells:
                if c.slot == slot and c.sub:
                    y = ring_h + (CARD_H + 5 + c.sub.n * (SUB_H + 5)) * k
                    c.box = (x, y, x + cw, y + SUB_H * k)
            x += cw + g
        total = ring_h + cards_h
        relic = [c for c in self.cells if c.slot == 10 and c.sub]
        for i, c in enumerate(relic):
            y = total - 6 * k - (len(relic) - i) * (SUB_H + 5) * k
            c.box = (0, y, panel, y + SUB_H * k)
        self._traits_box = (w - 1 - panel, 0, w - 1, total - 6 * k)
        return {"u": u, "mid": mid, "ring": ring_h, "near": near, "bulge": bulge, "total": total, "panel": panel,
                "relic": relic[0].box[1] if relic else None}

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
        m = self._place()
        need = m["total"] > c.winfo_height() + 2
        if need != bool(self._sb.winfo_manager()):
            self._sb.pack(side="right", fill="y", before=c) if need else self._sb.pack_forget()
        c.configure(scrollregion=(0, 0, c.winfo_width(), max(m["total"], c.winfo_height())))
        self._draw_middle(m)
        self._draw_panels(m)
        for n in range(len(self.cells)):
            self._draw_cell(n)

    def _draw_middle(self, m):
        """The line that joins the slots, the banners of the two archetypes and the figure."""
        c, k, mid = self.c, self.k, m["mid"]
        for column in (LEFT, RIGHT):
            pts = []
            for slot in (column[0] == 5 and 21 or 22,) + column:
                b = next(x.box for x in self.cells if x.slot == slot and x.sub is None)
                pts += [(b[0] + b[2]) / 2, (b[1] + b[3]) / 2]
            side = -1 if column is LEFT else 1
            pts += [mid + side * m["near"] * 0.78, m["ring"] + 4 * k]
            c.create_line(pts, smooth=True, fill=theme.BORDER, width=max(1, 1.5 * k))
        fh = m["ring"] - 14 * k
        bw = min(m["near"] - 62 * k * m["u"], 100 * k * m["u"])
        if bw > 30 * k:
            for side, icon, shade in ((-1, self.info["arch"][0], 0.75), (1, self.info["arch"][1], 0.5)):
                x = mid + side * bw
                c.create_polygon(mid, 4 * k, x, 14 * k, x, fh * 0.94, mid, fh, outline="",
                                 fill=theme.mix(theme.BG, theme.PANEL2, shade))
                if icon:
                    tint = theme.mix(theme.BG, icons.COLORS[icon], 0.0)
                    c.create_image(mid + side * bw / 2, fh * 0.2, image=icons.photo(c, icon, int(bw * 0.8), tint, 0.84))
        c.create_image(mid, m["ring"] / 2.0 + 2 * k, image=figure.photo(c, fh, *self.info["figure"]))

    def _draw_panels(self, m):
        """Power level and the relic's fragments on the left, the traits in use on the right."""
        c, k, info = self.c, self.k, self.info
        x0, y0, x1, y1 = self._traits_box

        def head(x, y, text, value):
            c.create_text(x, y, anchor="nw", text=text, font=theme.FONT_SUB, fill=theme.MUTED)
            c.create_text(x, y + 15 * k, anchor="nw", text=value, font=theme.FONT_H, fill=theme.TEXT)
        head(2 * k, 0, t("ov_power"), str(info["power"]))
        if m["relic"] is not None:
            c.create_text(2 * k, m["relic"] - 6 * k, anchor="sw", text=t("lo_fragments"), font=theme.FONT_SUB,
                          fill=theme.MUTED)
        c.create_rectangle(x0, y0, x1, y1, fill=theme.BG, outline="", tags="traits")
        head(x0 + 4 * k, 0, t("ov_traits"), info["points"])
        y, row = 54 * k, 34 * k
        for name, level in info["traits"][:max(0, int((y1 - y) // row))]:
            c.create_text(x0 + 4 * k, y, anchor="nw", text=TileGrid._fit(self, name, theme.FONT_SUB, x1 - x0),
                          font=theme.FONT_SUB, fill=theme.TEXT)
            for i in range(10):
                c.create_image(x0 + (3 + i * 14) * k, y + 17 * k, anchor="nw", image=self._dot(i < level))
            y += row

    def _dot(self, on):
        """One point of a trait, spent or not."""
        dots = self.__dict__.setdefault("_dots", {})
        if on not in dots:
            d = int(round(10 * self.k))
            dots[on] = tk.PhotoImage(master=self, data=shapes.box(d, d, d / 2.0, theme.RED if on else theme.BG,
                                                                 theme.RED_HI if on else theme.DIM))
        return dots[on]

    def _colors(self, n):
        cell = self.cells[n]
        fill, line = theme.PANEL2 if cell.kind == "small" else theme.PANEL, theme.BORDER
        if cell.kind == "round":
            line = theme.DIM
        if n == self._hover:
            fill, line = theme.RAISED, theme.mix(theme.BORDER, theme.RED_HI, 0.6)
        if self._pulse is not None and self._pulse[0] == n:
            p = self._pulse[1]
            return theme.mix(theme.mix(fill, theme.RED_HI, 0.45), fill, p), theme.mix(theme.RED_GLOW, line, p)
        return fill, line

    def _draw_cell(self, n):
        c, k, cell = self.c, self.k, self.cells[n]
        x0, y0, x1, y1 = cell.box
        fill, line = self._colors(n)
        mid, empty = (y0 + y1) / 2.0, cell.name is None
        name = t("lo_empty") if empty else cell.name
        color = theme.DIM if empty else theme.TEXT
        fit = lambda s, font, room: TileGrid._fit(self, s, font, room)
        if cell.kind == "round":
            c.create_oval(x0, y0, x1, y1, fill=fill, outline=line, width=max(1, 1.5 * k), tags="b%d" % n)
            ring = {"outline": theme.GOLD, "width": max(2, 2.5 * k)}
            if (cell.level or 0) >= 10:                 # a full circle as an arc can come out as nothing
                c.create_oval(x0, y0, x1, y1, fill="", **ring)
            elif cell.level:
                c.create_arc(x0, y0, x1, y1, start=90, extent=-36 * cell.level, style="arc", **ring)
        else:
            theme.rounded(c, x0, y0, x1, y1, fill=fill, outline=line, tags="b%d" % n)
        dim = fill if empty else None
        if cell.kind in ("round", "box"):
            size = int((x1 - x0) * (0.56 if cell.kind == "round" else 0.62)) // 2 * 2
            c.create_image((x0 + x1) / 2.0, mid, image=icons.photo(c, cell.icon, size, dim))
            if cell.kind == "round":
                if cell.level is not None:
                    r, bx, by = 9.5 * k, x0 + 5 * k if cell.slot == 21 else x1 - 5 * k, y1 - 9 * k
                    c.create_oval(bx - r, by - r, bx + r, by + r, fill=theme.BG, outline=theme.BORDER)
                    c.create_text(bx, by, text=str(cell.level), font=theme.FONT_SUB, fill=theme.TEXT)
                return
            a, _, b, _ = cell.text
            left = b <= x0
            x, side = (b, "e") if left else (a, "w")
            c.create_text(x, mid - k, anchor="s" + side, text=fit(name, theme.FONT, b - a), font=theme.FONT, fill=color)
            c.create_text(x, mid + 2 * k, anchor="n" + side, text=fit(cell.note, theme.FONT_SUB, b - a),
                          font=theme.FONT_SUB, fill=theme.MUTED)
            return
        small = cell.kind == "small"
        size = int((18 if small else 28) * k)
        pad = (8 if small else 12) * k
        tx = x0 + pad + size + 7 * k
        c.create_image(x0 + pad, mid, anchor="w", image=icons.photo(c, cell.icon, size, dim))
        if small:
            note = c.create_text(x1 - 9 * k, mid, anchor="e", text=cell.note, font=theme.FONT_SUB, fill=theme.MUTED)
            room = (c.bbox(note) or (x1,))[0] - tx - 6 * k
            c.create_text(tx, mid, anchor="w", text=fit(name, theme.FONT_SUB, room), font=theme.FONT_SUB, fill=color)
        else:
            c.create_text(tx, mid - k, anchor="sw", text=fit(name, theme.FONT, x1 - tx - 8 * k), font=theme.FONT,
                          fill=color)
            c.create_text(tx, mid + 2 * k, anchor="nw", text=fit(cell.note, theme.FONT_SUB, x1 - tx - 8 * k),
                          font=theme.FONT_SUB, fill=theme.MUTED)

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

    def _wheel(self, e):
        if self._sb.winfo_ismapped():
            self.c.yview_scroll(-1 if e.delta > 0 else 1, "units")

    def _click(self, e):
        n = self.at(e.x, e.y)
        if n is None:
            b = self._traits_box
            if b and self.cells and b[0] <= e.x <= b[2] and self.c.canvasy(e.y) <= b[3]:
                self._on_open("traits")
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
        self.build_copy_btn = ttk.Button(bar, text=t("build_mine_btn"), style="Accent.TButton", command=self.copy_build)
        self.build_copy_btn.pack(side="left")
        ttk.Button(bar, text=t("build_open_btn"), command=self.show_paste_build).pack(side="left", padx=6)
        ttk.Label(bar, text=t("lo_note"), style="Muted.TLabel").pack(side="left", padx=(10, 0))
        self.lo_view = LoadoutView(f, self._lo_open, self._lo_menu)
        self.lo_view.pack(fill="both", expand=True)

    def fill_loadout(self):
        d = db()
        char, lo = self.char, Loadout(self.char)
        levels = {a.slot: a.level for a in char.archetypes() if a.slot in (0, 1)}

        def named(e, item):
            return d.item_name(e) if e is not None else item.name if item is not None else None

        def level(item, e):
            if item is None or e is None or e["Type"] in ("prism", "mod", "skill") or not item.levelable:
                return ""
            if e["Type"] == "fragment":
                return fragment_rank(item.level or 1).replace("Ordinary ", "")
            return "+%d" % (item.level or 0)
        cells = []
        for slot in (17, 18, 21, 22) + LEFT + RIGHT + CARDS:
            item = lo.worn.get(slot)
            e = entry_of(item)
            key = t("build_slot_" + build_slot(slot))
            name = named(e, item)
            note = "%s · %s" % (key, level(item, e)) if level(item, e) else key
            icon, kind, lvl = SLOT_ICONS.get(slot, "ring"), "card" if slot in CARDS else "box", None
            if slot in (17, 18):                                 # the text beside a skill names the archetype too
                engram = lo.worn.get(slot + 4)
                note = archetype_label(arch_of(engram.path)) if engram is not None else key
            elif slot in (21, 22):
                kind, lvl = "round", levels.get(slot - 21)
                icon = icons.kind_of(e) if e is not None else "engram"
            edit = item is not None if slot in (17, 18, 21, 22) else slot in EDITABLE
            cells.append(Cell(slot, None, item, icon, name, note, edit, kind, lvl))
            for s in lo.subs(item) if item is not None else ():
                cells.append(Cell(slot, s, s.item, SUB_ICONS.get(s.type, s.type), named(s.entry, s.item),
                                  t("lo_built_in") if s.type == "mod" and s.fixed else level(s.item, s.entry)
                                  if s.entry else t("itype_" + s.type), not s.fixed, "small"))
        spent, avail = char.trait_budget()
        traits = [tr for tr in char.traits() if tr.level and tr.kind in char.SPENDABLE_KINDS]
        traits.sort(key=lambda tr: (-tr.level, tr.name))
        names = [arch_of(lo.worn[s].path) for s in (21, 22) if lo.worn.get(s)]
        self.lo_view.show(cells, {
            "figure": [n.lower() for n in names if n] or [""],
            "power": char.power_level, "points": "%d / %d" % (spent, avail),
            "traits": [(d.name_for_path(tr.path) or tr.name, tr.level) for tr in traits],
            "arch": [icons.kind_of(entry_of(lo.worn[s])) if lo.worn.get(s) else None for s in (21, 22)]})

    # --- choosing ------------------------------------------------------------------------------------------------

    def _lo_title(self, cell):
        return t("itype_" + cell.sub.type) if cell.sub else t("build_slot_" + build_slot(cell.slot))

    def _lo_menu(self, cell):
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
        if cell == "traits":
            return self.nb.select(TAB_TRAITS)
        if not cell.edit:
            return self.set_status(t("lo_fixed_" + (cell.sub.type if cell.sub else "arch")))
        lo = Loadout(self.char)
        items = lo.sub_fits(cell.sub) if cell.sub else lo.skill_fits(cell.slot) if cell.slot in (17, 18) else \
            lo.fits(cell.slot)
        arch = {a.name.replace(" ", ""): a.level for a in self.char.archetypes()}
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
            if e["Type"] == "engram":
                parts.append(t("lo_level", arch.get(arch_of(i.path), 0)))
                if not lo.ready(arch_of(i.path)):
                    parts.append(t("lo_no_skill"))
            elif e["Type"] == "skill":
                parts.append(archetype_label(arch_of(i.path)))
            elif e["Type"] == "fragment":
                parts.append("%s (%d)" % (fragment_rank(i.level or 1), i.level or 1))
            elif e["Type"] not in ("mod", "engram", "skill") and i.levelable:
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
                                 cell.item is not None and i.id == cell.item.id,
                                 bright=cell.slot not in (21, 22) or lo.ready(arch_of(i.path)))
                            for i in shown], key=text)
            grid.select([n for n, i in enumerate(shown) if cell.item is not None and i.id == cell.item.id], see=True)
            picked()

        def picked(*_):
            ok = len(grid.sel) == 1 and (cell.item is None or shown[min(grid.sel)].id != cell.item.id)
            use.state(["!disabled" if ok else "disabled"])

        def now_on(item):
            return item.entry["EquipmentSlotIndex"].value in (21, 22)       # changing places is always fine

        def take(item):
            if cell.slot in (21, 22) and not (now_on(item) or lo.ready(arch_of(item.path))):
                return messagebox.showinfo(TITLE, t("lo_arch_new"), parent=win)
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
            elif cell.slot in (21, 22):
                lo.set_archetype(cell.slot, item)
            elif cell.slot in (17, 18):
                lo.set_skill(cell.slot, item)
            else:
                lo.equip(cell.slot, item)
        self._edit(self.pd, text, change)


def build_slot(slot):
    from ..build import SLOT_KEYS
    return SLOT_KEYS[slot]
