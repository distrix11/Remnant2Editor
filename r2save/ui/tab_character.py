"""Character tab: overview and archetype XP."""
from .common import *  # noqa: F401,F403
from .common import _ask_int, _fmt_local, _INT_TYPES, _ask_int as ask_int  # noqa: F401


class CharacterTab:
    def _tab_overview(self):
        f = self._frame(t("tab_char"), "character")
        card, self.ov_lbl = theme.card(f, text="", justify="left")
        card.pack(anchor="w", fill="x")
        theme.section(f, t("archetypes_hdr")).pack(fill="x", pady=(14, 6))
        self.arch_t = Table(f, [("name", t("col_arch")), ("level", t("col_level")), ("xp", "XP"),
                                ("slot", t("col_equipped"))], [220, -100, -100, 140])
        self.arch_t.pack(fill="both", expand=True)
        b = ttk.Frame(f)
        b.pack(anchor="w", pady=(6, 0))
        ttk.Button(b, text=t("set_xp"), command=self.arch_set_xp).pack(side="left")
        ttk.Button(b, text=t("max_level"), command=lambda: self.arch_set_xp(ARCHETYPE_MAX_XP)).pack(
            side="left", padx=6)
        ttk.Label(f, style="Muted.TLabel", text=t("arch_note")).pack(anchor="w", pady=(8, 0))
        self.arch_t.tv.bind("<Double-1>", lambda e: self.arch_set_xp())

    def fill_overview(self):
        c = self.char
        self.ov_lbl.config(text=t("overview", archetype_label(c.archetype), archetype_label(c.secondary), c.power_level, c.item_level,
                                  c.trait_rank, c.trait_points, c.experience))
        self.arch_t.clear()
        for i, a in enumerate(c.archetypes()):
            slot = {0: t("primary"), 1: t("secondary")}.get(a.slot, "")
            self.arch_t.add(i, (archetype_label(a.name), a.level, a.xp, slot))

    def arch_set_xp(self, value=None):
        sel = self.arch_t.selected()
        if sel is None:
            return messagebox.showinfo(TITLE, t("pick_arch"))
        a = self.char.archetypes()[int(sel)]
        if value is None:
            value = self._ask_arch_level(a)
            if value is None or value == a.xp:
                return
        old = a.xp
        desc = "%s: %s %d → %d (XP %d → %d)" % (archetype_label(a.name), t("col_level").lower(), archetype_level_for_xp(old),
                                                 archetype_level_for_xp(value), old, value)
        self._edit(self.pd, desc, lambda: a.set_xp(value))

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
            bar.update_idletasks()
            w = bar.winfo_width()
            bar.delete("all")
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
        for key, step in (("<Left>", -1), ("<Right>", 1)):
            win.bind(key, lambda e, s=step: (var.set(max(0, min(10, int(round(var.get())) + s))), update()))
        update()
        win.update_idletasks()
        need = win.winfo_reqheight()
        if need > win.winfo_height():
            win.geometry("%dx%d" % (max(560, win.winfo_reqwidth()), need))
        scale.focus_set()
        self.wait_window(win)
        return result["xp"]
