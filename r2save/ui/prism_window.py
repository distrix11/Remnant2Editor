"""The prism window: its bonuses with their levels, the legendary one, and the experience for the next level."""
from .common import *  # noqa: F401,F403
from .. import prism


class PrismMixin:
    def show_prism(self, item):
        """Change the prism in an inventory item; everything is written as one undoable change."""
        if self.pd is not None and self.pd.read_only:
            return messagebox.showinfo(TITLE, t("ro_edit", self.pd.name))
        pr = prism.Prism(item)
        now, xp_now = sorted(pr.bonuses, key=lambda b: prism.kind_of(b[0]) == "legendary"), pr.xp
        usual = [list(b) for b in now if prism.kind_of(b[0]) != "legendary"]
        rows = (usual + [[None, 1] for _ in range(prism.MAX_BONUSES)])[:max(prism.MAX_BONUSES, len(usual))]
        legend = [next((i for i, _l in now if prism.kind_of(i) == "legendary"), None)]
        known = [i for i, _l in now]
        win = DarkWindow(self, t("itype_prism"), "800x470")
        head = ttk.Label(win.body, style="Title.TLabel")
        head.pack(anchor="w", pady=(0, 10))
        bar = ttk.Frame(win.body)
        bar.pack(side="bottom", fill="x", pady=(10, 0))
        note = ttk.Label(win.body, style="Warn.TLabel")
        note.pack(side="bottom", anchor="w")
        grid = ttk.Frame(win.body)
        grid.pack(fill="x")
        grid.columnconfigure(2, weight=1)
        levels = [str(n) for n in range(1, prism.MAX_LEVEL + 1)]
        lines = []

        def build():
            """The bonuses as chosen, the legendary one last."""
            return [(i, level) for i, level in rows if i] + ([(legend[0], 1)] if legend[0] else [])

        def full():
            return all(i and level == prism.MAX_LEVEL for i, level in rows)

        def line(n, clear, choose):
            btn = ttk.Button(grid, command=choose, width=30)
            btn.grid(row=n, column=0, sticky="w", pady=3)
            lvl = None
            if n < len(rows):
                lvl = ttk.Combobox(grid, state="readonly", values=levels, width=4)
                lvl.grid(row=n, column=1, padx=8)

                def picked(_e, r=n, cb=lvl):
                    rows[r][1] = int(cb.get())
                    cb.selection_clear()
                    show()
                lvl.bind("<<ComboboxSelected>>", picked)
            what = ttk.Label(grid, style="Muted.TLabel", wraplength=theme.px(370), justify="left")
            what.grid(row=n, column=2, sticky="w", padx=(4, 8))
            off = ttk.Button(grid, text="✕", width=3, command=clear)
            off.grid(row=n, column=3)
            lines.append((btn, lvl, what, off))

        def clear_row(n):
            rows[n] = [None, 1]
            show()

        def clear_legend():
            legend[0] = None
            show()

        def choose_row(n):
            taken = {i for k, (i, _l) in enumerate(rows) if i and k != n}
            inside = {p for i in taken for p in prism.parts_of(i)}

            def done(i):
                parts = prism.parts_of(i)
                for k, r in enumerate(rows):            # a fused bonus takes the place of the two it is made of
                    if k != n and r[0] in parts:
                        rows[k] = [None, 1]
                rows[n][0] = i
                show()
            self._prism_pick(win, [r["id"] for r in prism.table()["rows"] if r["kind"] != "legendary" and
                                   r["id"] not in taken | inside], rows[n][0], done)

        def choose_legend():
            def done(i):
                legend[0] = i
                show()
            self._prism_pick(win, [r["id"] for r in prism.table()["rows"] if r["kind"] == "legendary"], legend[0], done)

        def all_max():
            for r in rows:
                if r[0]:
                    r[1] = prism.MAX_LEVEL
            show()

        for n in range(len(rows)):
            line(n, lambda n=n: clear_row(n), lambda n=n: choose_row(n))
        line(len(rows), clear_legend, choose_legend)
        xp = ttk.Frame(win.body)
        xp.pack(fill="x", pady=(14, 0))
        ttk.Label(xp, text=t("pr_xp")).pack(side="left")
        xp_var = tk.StringVar(value=str(xp_now))
        entry = ttk.Entry(xp, textvariable=xp_var, width=10)
        entry.pack(side="left", padx=8)
        need = ttk.Label(xp, style="Muted.TLabel")
        need.pack(side="left")

        def enough():
            xp_var.set(str(prism.xp_needed(prism.shown_level(build())) or 0))
        enough_btn = ttk.Button(xp, text=t("pr_xp_next"), command=enough)
        enough_btn.pack(side="left", padx=(12, 0))

        def xp_value():
            """The number in the field, None when it is not one."""
            text = re.sub(r"[\s\u00a0_]", "", xp_var.get())
            return int(text) if re.fullmatch(r"[0-9]{1,7}", text) and int(text) <= prism.MAX_XP else None

        def show(*_):
            level = prism.shown_level(build())
            head.config(text="%s  +%d" % (self._prism_name(item), level))
            for (btn, cb, what, off), (i, lv) in zip(lines, rows):
                btn.config(text=prism.bonus_name(i) if i else t("pr_empty"))
                cb.set(str(lv) if i else "")
                cb.state(["!disabled" if i else "disabled"])
                what.config(text=prism.describe(i) if i else "")
                off.state(["!disabled" if i else "disabled"])
            btn, _cb, what, off = lines[-1]
            btn.config(text=prism.bonus_name(legend[0]) if legend[0] else t("pr_legend"))
            btn.state(["!disabled" if full() or legend[0] else "disabled"])
            what.config(text=prism.describe(legend[0]) if legend[0] else "" if full() else t("pr_legend_lock"))
            off.state(["!disabled" if legend[0] else "disabled"])
            next_xp = prism.xp_needed(level)
            need.config(text=t("pr_xp_of", "{:,}".format(next_xp).replace(",", " ")) if next_xp else t("pr_xp_full"))
            enough_btn.state(["!disabled" if next_xp else "disabled"])
            bad = ""
            try:
                prism.check(build(), known)
            except prism.PrismError as e:
                bad = "%s: %s" % (prism.bonus_name(legend[0]), t("pr_legend_lock")) if e.reason == "legendary" \
                    else str(e)
            v = xp_value()
            if not bad and v is None:
                bad = t("range", 0, prism.MAX_XP)
            note.config(text=bad)
            max_btn.state(["!disabled" if any(i and lv < prism.MAX_LEVEL for i, lv in rows) else "disabled"])
            apply_btn.state(["!disabled" if not bad and (build() != now or v != xp_now) else "disabled"])

        def apply():
            new, value = build(), xp_value()
            if not apply_btn.instate(["!disabled"]):
                return
            win.destroy()

            def change():
                # looked up again: the save may have been read anew while the window was open
                pr = next(prism.Prism(i) for i in self.char.items() if i.id == item.id and prism.is_prism(i))
                pr.set_bonuses(new)
                pr.set_xp(value)
            self._edit(self.pd, "%s: +%d → +%d" % (self._prism_name(item), prism.shown_level(now),
                                                   prism.shown_level(new)), change)
        apply_btn = ttk.Button(bar, text=t("pr_apply"), style="Accent.TButton", command=apply)
        apply_btn.pack(side="left")
        max_btn = ttk.Button(bar, text=t("pr_max"), command=all_max)
        max_btn.pack(side="left", padx=8)
        ttk.Button(bar, text=t("close"), command=win.destroy).pack(side="right")
        xp_var.trace_add("write", show)
        entry.bind("<Return>", lambda e: apply())
        show()
        self._prism_win = (win, lines, apply_btn, max_btn, enough_btn, xp_var)
        return win

    @staticmethod
    def _prism_name(item):
        e = db().by_path.get((item.path or "").lower())
        return db().item_name(e) if e is not None else item.name

    def _prism_pick(self, parent, ids, current, done):
        """A list of bonuses to pick one from, with a search field."""
        win = DarkWindow(parent, t("pr_pick"), "860x560")
        q = tk.StringVar()
        top = ttk.Frame(win.body)
        top.pack(fill="x", pady=(0, 8))
        ttk.Label(top, text=t("search")).pack(side="left")
        bar = ttk.Frame(win.body)
        bar.pack(side="bottom", fill="x", pady=(10, 0))
        tbl = Table(win.body, [("name", t("pr_col_bonus")), ("kind", t("col_kind")), ("what", t("pr_col_what"))],
                    [230, 120, 450], height=12)
        about = ttk.Label(win.body, style="Muted.TLabel", wraplength=theme.px(820), justify="left")

        def fill():
            text = q.get().strip().lower()
            tbl.clear()
            for i in ids:
                name, what = prism.bonus_name(i), prism.describe(i)
                if text in ("%s %s %s" % (name, prism.english_name(i), what)).lower():
                    tbl.add(i, (name, t("pr_kind_" + prism.kind_of(i)), what))
            if current in ids:
                tbl.select(current)
            picked()

        def picked(*_):
            i = tbl.selected()
            use.state(["!disabled" if i else "disabled"])
            about.config(text=prism.describe(i) if i else "")

        def use_it(*_):
            i = tbl.selected()
            if i:
                win.destroy()
                done(i)
        srch = SearchEntry(top, q, width=30, on_change=fill)
        srch.pack(side="left", padx=(8, 0))
        use = ttk.Button(bar, text=t("pr_choose"), style="Accent.TButton", command=use_it)
        use.pack(side="left")
        ttk.Button(bar, text=t("close"), command=win.destroy).pack(side="right")
        about.pack(side="bottom", anchor="w", pady=(8, 0))
        tbl.pack(fill="both", expand=True)
        tbl.tv.bind("<<TreeviewSelect>>", picked, add="+")
        tbl.on_activate(use_it)
        fill()
        srch.entry.focus_set()
        self._prism_list = (win, tbl, use, q)
        return win
