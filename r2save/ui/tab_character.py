"""Character tab: overview and archetype XP."""
from .common import *  # noqa: F401,F403
from .common import _ask_int, _fmt_local, _INT_TYPES, _ask_int as ask_int  # noqa: F401
from .. import collection, icons
from .tiles import Tile, TileGrid


class CharacterTab:
    def _tab_overview(self):
        f = self._frame(t("tab_char"), "character")
        k = theme.px
        top = ttk.Frame(f)
        top.pack(fill="x")
        self._ov_arch = []
        for i, key in enumerate(("primary", "secondary")):
            top.columnconfigure(i, weight=1, uniform="arch")
            c = ttk.Frame(top, style="Card.TFrame", padding=(k(16), k(11)))
            c.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else k(4), k(4) if i == 0 else 0))
            emblem = ttk.Label(c, style="CardText.TLabel")
            emblem.pack(side="left", padx=(0, k(14)))
            ttk.Label(c, text=t("ov_" + key), style="CardMuted.TLabel").pack(anchor="w")
            row = ttk.Frame(c, style="Panel.TFrame")
            row.pack(fill="x", pady=(k(2), k(7)))
            name = ttk.Label(row, text="", style="CardTitle.TLabel")
            name.pack(side="left")
            level = ttk.Label(row, text="", style="CardText.TLabel")
            level.pack(side="right", anchor="s", pady=(0, k(3)))
            bar = tk.Canvas(c, height=k(6), bg=theme.PANEL, highlightthickness=0, bd=0)
            bar.pack(fill="x")
            self._ov_arch.append({"name": name, "level": level, "bar": bar, "share": 0.0, "row": None,
                                  "emblem": emblem, "color": theme.RED_HI, "shown": 0.0})
            bar.bind("<Configure>", lambda e, n=i: self._ov_bar(n))
            self._clickable(c, lambda n=i: self._ov_arch_click(n), guard=lambda n=i: self._ov_arch[n]["row"] is not None)
        tiles = ttk.Frame(f)
        tiles.pack(fill="x", pady=(k(8), 0))
        self._ov_tiles = {}
        for i, key in enumerate(("power", "items", "traits", "xp", "coll")):
            tiles.columnconfigure(i, weight=1, uniform="tile")
            c = ttk.Frame(tiles, style="Card.TFrame", padding=(k(16), k(9)))
            c.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else k(4), 0 if i == 4 else k(4)))
            ttk.Label(c, text=t("ov_" + key), style="CardMuted.TLabel").pack(anchor="w")
            v = ttk.Label(c, text="", style="CardTitle.TLabel")
            v.pack(anchor="w")
            self._ov_tiles[key] = v
            if key in ("traits", "coll"):
                self._clickable(c, lambda n=TAB_TRAITS if key == "traits" else TAB_COL: self.nb.select(n))
        theme.section(f, t("archetypes_hdr")).pack(fill="x", pady=(14, 6))
        self._arch_sel = None
        self.arch_g = TileGrid(f, self._arch_pick, self.arch_set_xp, lambda: [
            (t("set_xp"), self.arch_set_xp), (t("max_level"), lambda: self.arch_set_xp(ARCHETYPE_MAX_XP)),
            (t("max_all_arch"), self.arch_max_all)], tile_w=250)
        self.arch_g.pack(fill="both", expand=True)
        b = ttk.Frame(f)
        b.pack(anchor="w", pady=(6, 0))
        ttk.Button(b, text=t("set_xp"), command=self.arch_set_xp).pack(side="left")
        ttk.Button(b, text=t("max_level"), command=lambda: self.arch_set_xp(ARCHETYPE_MAX_XP)).pack(
            side="left", padx=6)
        ttk.Button(b, text=t("max_all_arch"), command=self.arch_max_all).pack(side="left")
        ttk.Label(f, style="Muted.TLabel", text=t("arch_note")).pack(anchor="w", pady=(8, 0))

    def _arch_pick(self, rows, focus):
        self._arch_sel = focus if focus in rows else min(rows) if rows else None

    def _arch_select(self, row):
        self._arch_sel = row
        self.arch_g.select([row], see=True)

    def _clickable(self, w, command, card=None, guard=None):
        """Make a card and everything in it react to a click."""
        card = card or w

        def click(_e):
            if guard is not None and not guard():
                return
            anim.flash(card)
            command()
        w.configure(cursor="hand2")
        w.bind("<Button-1>", click)
        for c in w.winfo_children():
            self._clickable(c, command, card, guard)

    def _ov_bar(self, n):
        a = self._ov_arch[n]
        c = a["bar"]
        w, h = c.winfo_width(), c.winfo_height()
        c.delete("all")
        if w < 20:
            return
        theme.rounded(c, 0, 0, w - 1, h - 1, r=h / 2.0, fill=theme.PANEL2, outline="")
        if a["shown"] > 0:
            theme.rounded(c, 0, 0, max(h, (w - 1) * a["shown"]), h - 1, r=h / 2.0, fill=a["color"], outline="")

    def _ov_grow(self, n):
        """Let the bar run to its new length."""
        a = self._ov_arch[n]
        start = a["shown"]
        if start == a["share"] or not anim.enabled():
            a["shown"] = a["share"]
            return self._ov_bar(n)
        a["job"] = job = a.get("job", 0) + 1

        def step(p):
            if a["job"] == job:
                a["shown"] = start + (a["share"] - start) * p
                self._ov_bar(n)
        anim.when_seen(a["bar"], lambda: anim.animate(a["bar"], 700, step))
        return self._ov_bar(n)

    def _ov_number(self, key, value, show):
        """Let a number on its card run to the new value."""
        v = self._ov_tiles[key]
        if value is None or not anim.enabled():
            v._shown = value or 0
            return v.config(text=show(value))
        start, v._shown = getattr(v, "_shown", 0), value
        if start == value:
            return v.config(text=show(value))
        v.config(text=show(start))
        return anim.when_seen(v, lambda: anim.count(v, start, value, show))

    def _ov_arch_click(self, n):
        """Click on an archetype card: pick its level."""
        row = self._ov_arch[n]["row"]
        if row is not None:
            self._arch_select(row)
            self.arch_set_xp()

    def fill_overview(self):
        c = self.char
        num = lambda v: "—" if v is None else "{:,}".format(v).replace(",", " ")
        archs = c.archetypes()
        for n, label in enumerate((c.archetype, c.secondary)):
            card = self._ov_arch[n]
            i = next((i for i, a in enumerate(archs) if a.slot == n), None)
            lvl = (archs[i].level or 0) if i is not None else 0
            card["row"] = i
            card["share"] = min(1.0, (archs[i].xp or 0) / float(ARCHETYPE_MAX_XP)) if i is not None else 0.0
            card["name"].config(text=archetype_label(label) if label else "—")
            card["level"].config(text=t("ov_level", lvl) if i is not None else "")
            icon = icons.arch_icon(label) if label else None
            card["emblem"].config(image=icons.photo(self, icon, theme.px(40)) if icon else "")
            card["color"] = theme.mix(icons.COLORS[icon], theme.RED_HI, 0.25) if icon else theme.RED_HI
            self._ov_grow(n)
        spent, avail = c.trait_budget()
        over = avail is not None and spent > avail
        self._ov_number("power", c.power_level, num)
        self._ov_number("items", c.item_level, num)
        self._ov_tiles["traits"].config(foreground=theme.RED_GLOW if over else theme.TEXT)
        self._ov_number("traits", spent, lambda v: "%d / %s" % (v, num(avail)))
        self._ov_number("xp", c.experience, num)
        have_col, tot_col = collection.progress(c)
        self._ov_number("coll", int(round(100.0 * have_col / (tot_col or 1))), lambda v: "%d%%" % v)
        tiles = []
        for a in archs:
            slot = {0: t("primary"), 1: t("secondary")}.get(a.slot, "")
            sub = " · ".join(x for x in (t("tile_level", a.level or 0), num(a.xp) + " XP", slot) if x)
            tiles.append(Tile(archetype_label(a.name), sub, icons.arch_icon(a.name), bright=bool(a.xp),
                              bar=min(1.0, (a.xp or 0) / float(ARCHETYPE_MAX_XP))))
        self.arch_g.set_items(tiles, key=c.slot)
        if self._arch_sel is not None and self._arch_sel < len(tiles):
            self.arch_g.select([self._arch_sel])

    def arch_set_xp(self, value=None, arch=None):
        if arch is None:
            sel = self._arch_sel
            if sel is None or sel >= len(self.char.archetypes()):
                return messagebox.showinfo(TITLE, t("pick_arch"))
            arch = self.char.archetypes()[int(sel)]
        a = arch
        if value is None:
            value = self._ask_arch_level(a)
            if value is None:
                return
        if value == a.xp:
            return
        old = a.xp
        desc = "%s: %s %d → %d (XP %d → %d)" % (archetype_label(a.name), t("col_level").lower(), archetype_level_for_xp(old),
                                                 archetype_level_for_xp(value), old, value)
        self._edit(self.pd, desc, lambda: a.set_xp(value))

    def arch_max_all(self):
        if self.char is None:
            return
        todo = [a for a in self.char.archetypes() if (a.xp or 0) < ARCHETYPE_MAX_XP]
        if not todo:
            return messagebox.showinfo(TITLE, t("max_all_arch_none"))
        if not messagebox.askyesno(TITLE, t("max_all_arch_confirm", len(todo))):
            return

        def apply():
            for a in todo:
                a.set_xp(ARCHETYPE_MAX_XP)
        self._edit(self.pd, t("max_all_arch_done", len(todo)), apply)

    def _ask_arch_level(self, a):
        """Pick an archetype level with a slider (0..10); returns the XP to store, or None.
        Keeping the current level keeps the current XP; another level sets the XP that level starts at."""
        fmt = lambda n: "{:,}".format(n).replace(",", " ")     # 117 125
        cur_xp = a.xp or 0
        cur_lvl = archetype_level_for_xp(cur_xp)
        result = {"xp": None}
        win = DarkWindow(self, t("arch_xp_title"), "560x380")
        body = win.body
        ttk.Label(body, text=archetype_label(a.name), style="Section.TLabel").pack(anchor="w")
        ttk.Label(body, text=t("arch_now", cur_lvl, fmt(cur_xp)), style="Muted.TLabel").pack(anchor="w", pady=(2, 10))
        big = ttk.Label(body, text="", style="Brand.TLabel")
        big.pack(anchor="w")
        var = tk.DoubleVar(value=cur_lvl)
        scale = ttk.Scale(body, from_=0, to=10, orient="horizontal", variable=var, style="Level.Horizontal.TScale")
        scale.pack(fill="x", pady=(8, 0))
        ticks = ttk.Frame(body)
        ticks.pack(fill="x")
        for i in range(11):
            ticks.columnconfigure(i, weight=1, uniform="tick")
            ttk.Label(ticks, text=str(i), style="Muted.TLabel", anchor="center").grid(row=0, column=i, sticky="ew")
        bar = tk.Canvas(body, height=6, bg=theme.PANEL2, highlightthickness=0, bd=0)
        bar.pack(fill="x", pady=(12, 4))
        xp_lbl = ttk.Label(body, text="", justify="left")
        xp_lbl.pack(anchor="w")

        def xp_for(lvl):
            return cur_xp if lvl == cur_lvl else archetype_xp_for_level(lvl)

        def update(_v=None):
            lvl = int(round(var.get()))
            if abs(var.get() - lvl) > 1e-6:
                var.set(lvl)                         # snap to whole levels
            xp = xp_for(lvl)
            big.config(text=t("arch_level_big", lvl))
            nxt = t("arch_next", lvl + 1, fmt(ARCHETYPE_LEVEL_XP[lvl + 1] - xp)) if lvl < 10 else t("arch_max_reached")
            xp_lbl.config(text="XP: %s / %s   ·   %s" % (fmt(xp), fmt(ARCHETYPE_MAX_XP), nxt))
            w = bar.winfo_width()
            bar.delete("all")
            if w > 1:
                bar.create_rectangle(0, 0, int(w * xp / float(ARCHETYPE_MAX_XP)), 6, fill=theme.RED_HI, outline="")
        scale.configure(command=update)
        bar.bind("<Configure>", update)

        def exact():
            v = _ask_int(win, t("arch_xp_title"), t("arch_xp_prompt", archetype_label(a.name), ARCHETYPE_MAX_XP),
                         xp_for(int(round(var.get()))), 0, ARCHETYPE_MAX_XP)
            if v is not None:
                result["xp"] = v
                win.destroy()

        def ok():
            result["xp"] = xp_for(int(round(var.get())))
            win.destroy()

        ttk.Label(body, text=t("arch_slider_note"), style="Muted.TLabel", wraplength=520,
                  justify="left").pack(anchor="w", pady=(10, 0))
        btns = ttk.Frame(body)
        btns.pack(fill="x", side="bottom", pady=(12, 0))
        ttk.Button(btns, text=t("arch_exact"), command=exact).pack(side="left")
        ttk.Button(btns, text=t("cancel"), command=win.destroy).pack(side="right")
        ttk.Button(btns, text="OK", style="Accent.TButton", command=ok).pack(side="right", padx=(0, 8))
        win.bind("<Return>", lambda e: ok())
        def nudge(step):
            var.set(max(0, min(10, int(round(var.get())) + step)))
            update()
            return "break"
        for key, step in (("<Left>", -1), ("<Right>", 1)):
            win.bind(key, lambda e, s=step: nudge(s))
        update()
        win.update_idletasks()
        need = win.winfo_reqheight()
        if need > win.winfo_height():
            win.geometry("%dx%d" % (max(560, win.winfo_reqwidth()), need))
        scale.focus_set()
        self.wait_window(win)
        return result["xp"]
