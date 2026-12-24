"""Traits tab: levels with a trait-point budget check."""
from .common import *  # noqa: F401,F403
from .common import _ask_int  # noqa: F401


class TraitsTab:
    def _tab_traits(self):
        f = self._frame(t("tab_traits"), "traits")
        card, self.tr_budget = theme.card(f, text="", justify="left")
        card.pack(anchor="w", fill="x", pady=(0, 8))
        self.tr_t = Table(f, [("name", t("col_trait")), ("kind", t("col_kind")), ("lvl", t("col_level"))],
                          [300, 160, -100])
        self.tr_t.pack(fill="both", expand=True)
        b = ttk.Frame(f)
        b.pack(anchor="w", pady=(6, 0))
        ttk.Button(b, text=t("trait_level_btn"), command=self.trait_level).pack(side="left")
        ttk.Button(b, text=t("trait_add_btn"), command=self.show_add_trait).pack(side="left", padx=(6, 0))
        ttk.Label(f, style="Muted.TLabel", text=t("traits_note"), wraplength=1000).pack(anchor="w", pady=(8, 0))
        self.tr_t.tv.bind("<Double-1>", lambda e: self.trait_level())
        self.tr_t.on_menu(lambda: [(t("trait_level_btn"), self.trait_level), None,
                                   (t("trait_add_btn"), self.show_add_trait)])

    def fill_traits(self):
        self.tr_t.clear()
        self._traits = self.char.traits()
        for i, tr in enumerate(self._traits):
            free = tr.kind not in self.char.SPENDABLE_KINDS
            self.tr_t.add(i, (archetype_label(tr.name) if tr.kind == "archetype" else tr.name, t("kind_" + tr.kind), tr.level), tags=("muted",) if free else ())
        spent, avail = self.char.trait_budget()
        if avail is None:
            self.tr_budget.config(text=t("tr_budget_unknown", spent), style="Info.TLabel")
        elif spent > avail:
            self.tr_budget.config(text=t("tr_budget_over", spent, avail, spent - avail), style="InfoWarn.TLabel")
        else:
            self.tr_budget.config(text=t("tr_budget", spent, avail, avail - spent), style="Info.TLabel")

    def traits_overspent(self):
        """(spent, available) when the active character spends more than it has, else None."""
        if self.char is None:
            return None
        spent, avail = self.char.trait_budget()
        return (spent, avail) if avail is not None and spent > avail else None

    def trait_level(self, tr=None):
        """Ask for the level of a trait: `tr`, or the selected row."""
        if tr is None:
            sel = self.tr_t.selected()
            if sel is None:
                return
            tr = self._traits[int(sel)]
        v = _ask_int(self, tr.name, t("trait_prompt"), tr.level, 0, 10)
        if v is None:
            return
        old = tr.level
        if tr.kind in self.char.SPENDABLE_KINDS and v > old:
            spent, avail = self.char.trait_budget()
            new_spent = spent - old + v
            if avail is not None and new_spent > avail and \
                    not messagebox.askyesno(TITLE, t("tr_over_confirm", tr.name, new_spent, avail)):
                return
        self._edit(self.pd, "%s: %d → %d" % (tr.name, old, v), lambda: tr.set_level(v))

    # --- unlock a trait the character does not have yet ---------------------------------------------------------

    def _missing_traits(self):
        """Database traits this character has not unlocked (the base traits, perks and archetypes excluded)."""
        if self.char is None:
            return []
        have = {(tr.path or "").lower() for tr in self.char.traits()}
        return [e for e in db().traits()
                if e["ProfileId"].lower() not in have and trait_kind(e["ProfileId"]) in ("trait", "archetype_trait")]

    def show_add_trait(self):
        if self.char is None:
            return
        if self.pd is not None and self.pd.read_only:
            return messagebox.showinfo(TITLE, t("ro_edit", self.pd.name))
        d = db()
        win = DarkWindow(self, t("tr_add_title"), "900x560")
        ttk.Label(win.body, text=t("tr_add_note"), style="Muted.TLabel", wraplength=860,
                  justify="left").pack(anchor="w", pady=(0, 8))
        top = ttk.Frame(win.body)
        top.pack(fill="x", pady=(0, 6))
        ttk.Label(top, text=t("search")).pack(side="left")
        q = tk.StringVar()
        q_entry = ttk.Entry(top, textvariable=q, width=30)
        q_entry.pack(side="left", padx=4)
        count = ttk.Label(top, text="", style="Muted.TLabel")
        count.pack(side="left", padx=12)
        tbl = Table(win.body, [("name", t("col_trait")), ("kind", t("col_kind")), ("where", t("tr_col_where"))],
                    [220, 170, 460], height=10)
        tbl.pack(fill="both", expand=True)
        detail = ttk.Label(win.body, text="", style="Muted.TLabel", wraplength=860, justify="left")
        detail.pack(anchor="w", pady=(6, 0))
        rows = []

        def fill():
            tbl.clear()
            needle = q.get().strip().lower()
            # search the shown name, the English name and the hint (so "leech" finds «Пиявка» too)
            rows[:] = [e for e in self._missing_traits()
                       if not needle or needle in " ".join((d.item_name(e), d.english_name(e),
                                                            e.get("Note") or "")).lower()]
            count.config(text=t("count", len(rows)))
            for i, e in enumerate(rows):
                note = e.get("Note") or ""
                short = note.split(". ")[0][:90] + ("…" if len(note) > 90 or ". " in note else "")
                kind = trait_kind(e["ProfileId"])
                tbl.add(i, (d.item_name(e), t("kind_" + kind), short),
                        tags=("muted",) if kind == "archetype_trait" else ())
            if not rows:
                tbl.add("none", (t("tr_add_none") if not needle else t("tr_add_nomatch"), "", ""), tags=("muted",))
            detail.config(text="")

        def on_sel(_e=None):
            sel = tbl.selected()
            if sel is None or sel == "none":
                return
            e = rows[int(sel)]
            detail.config(text=t("where_get", e.get("Note") or "—"))

        def add():
            sel = tbl.selected()
            if sel is None or sel == "none":
                return messagebox.showinfo(TITLE, t("tr_add_pick"), parent=win)
            e = rows[int(sel)]
            name, path = d.item_name(e), e["ProfileId"]
            arch = archetype_trait_of(path)
            if arch is not None:
                a = next((x for x in self.char.archetypes() if x.name.lower() == arch.lower()), None)
                if (a is None or (a.level or 0) < 10) and not messagebox.askyesno(
                        TITLE, t("tr_add_arch_confirm", name, archetype_label(arch)), parent=win):
                    return
            elif not messagebox.askyesno(TITLE, t("tr_add_confirm", name), parent=win):
                return
            ch = self.char
            self._edit(self.pd, t("tr_added", name), lambda: ch.add_trait(path))
            fill()

        tbl.tv.bind("<<TreeviewSelect>>", on_sel)
        tbl.tv.bind("<Double-1>", lambda e: add())
        q.trace_add("write", lambda *a: fill())
        def enter(_e=None):
            """Enter in the search box: with exactly one match, add it (it still asks for confirmation)."""
            if len(rows) == 1:
                tbl.select(0)
                add()
        q_entry.bind("<Return>", enter)
        fill()
        q_entry.focus_set()
        bar = ttk.Frame(win.body)
        bar.pack(fill="x", pady=(10, 0))
        ttk.Button(bar, text=t("tr_add_do"), style="Accent.TButton", command=add).pack(side="left")
        ttk.Button(bar, text=t("close"), command=win.destroy).pack(side="right")
