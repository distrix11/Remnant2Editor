"""Traits tab: levels with a trait-point budget check."""
from .common import *  # noqa: F401,F403
from .common import _ask_int  # noqa: F401
from .. import icons
from .trait_board import Card, TraitBoard


class TraitsTab:
    def _tab_traits(self):
        f = self._frame(t("tab_traits"), "traits")
        card, self.tr_budget = theme.card(f, text="", justify="left")
        card.pack(anchor="w", fill="x", pady=(0, 8))
        top = ttk.Frame(f)
        top.pack(fill="x", pady=(0, 6))
        ttk.Label(top, text=t("search")).pack(side="left")
        self.tr_q = tk.StringVar()
        srch = self.tr_srch = SearchEntry(top, self.tr_q, width=26, on_change=self.fill_traits)
        srch.pack(side="left", padx=4)
        self.tr_q_entry = srch.entry
        self.tr_hide_sys = tk.BooleanVar(value=bool(settings.get("tr_hide_sys")))
        ttk.Checkbutton(top, text=t("tr_hide_sys"), variable=self.tr_hide_sys,
                        command=lambda: (settings.set("tr_hide_sys", bool(self.tr_hide_sys.get())),
                                         self.fill_traits())).pack(side="left", padx=(14, 0))
        self.tr_view = tk.StringVar(value=settings.get("traits_view") or "tiles")
        for val, key in (("list", "col_view_list"), ("tiles", "col_view_tiles")):
            ttk.Radiobutton(top, text=t(key), value=val, variable=self.tr_view,
                            command=self._tr_switch_view).pack(side="right", padx=(8, 0))
        self._tr_box = ttk.Frame(f)
        self._tr_box.pack(fill="both", expand=True)
        self.tr_board = TraitBoard(self._tr_box, self._board_level, self._board_unlock, self._board_open,
                                   self._board_menu)
        self.tr_t = Table(self._tr_box, [("name", t("col_trait")), ("kind", t("col_kind")), ("lvl", t("col_level"))],
                          [300, 160, -100])
        bar = ttk.Frame(f)
        bar.pack(anchor="w", pady=(6, 0))
        b = self._tr_list_btns = ttk.Frame(bar)         # for the selected row; the tiles have their own buttons
        ttk.Button(b, text=t("trait_level_btn"), command=self.trait_level).pack(side="left")
        ttk.Button(b, text="-1", width=4, command=lambda: self.trait_step(-1)).pack(side="left", padx=(6, 0))
        ttk.Button(b, text="+1", width=4, command=lambda: self.trait_step(1)).pack(side="left", padx=(4, 0))
        ttk.Button(b, text=t("max_level"), command=lambda: self.trait_step(None, target=10)).pack(side="left", padx=(4, 0))
        b = self._tr_btns = ttk.Frame(bar)
        b.pack(side="left")
        ttk.Button(b, text=t("trait_add_btn"), style="Accent.TButton", command=self.show_add_trait).pack(side="left")
        ttk.Button(b, text=t("tr_respec_btn"), command=self.trait_respec).pack(side="left", padx=(6, 0))
        points = ttk.Button(b, text=t("tr_points_btn"), command=self.trait_points)
        points.pack(side="left", padx=(6, 0))
        set_tooltip(points, t("tip_tr_points"))
        ttk.Label(f, style="Muted.TLabel", text=t("traits_note"), wraplength=theme.px(1000)).pack(anchor="w", pady=(8, 0))
        self.tr_t.on_activate(self.trait_level)
        self.tr_t.on_menu(lambda: [(t("trait_level_btn"), self.trait_level),
                                   ("+1", lambda: self.trait_step(1)),
                                   ("-1", lambda: self.trait_step(-1)),
                                   (t("max_level"), lambda: self.trait_step(None, target=10)), None,
                                   (t("trait_add_btn"), self.show_add_trait),
                                   (t("tr_respec_btn"), self.trait_respec), (t("tr_points_btn"), self.trait_points)])
        self._tr_switch_view(save=False)

    # --- the visual view ----------------------------------------------------------------------------------------

    def _tr_switch_view(self, save=True):
        tiles = self.tr_view.get() == "tiles"
        if save:
            settings.set("traits_view", self.tr_view.get())
        (self.tr_t if tiles else self.tr_board).pack_forget()
        (self.tr_board if tiles else self.tr_t).pack(fill="both", expand=True)
        if tiles:
            self._tr_list_btns.pack_forget()
        else:
            self._tr_list_btns.pack(side="left", padx=(0, 14), before=self._tr_btns)
        if save:
            self.fill_traits()

    def _fill_board(self, q, hide_sys):
        d = db()

        def match(*words):
            return not q or q in " ".join(words).lower()
        core, own, fixed = [], [], []
        for tr in self._traits:
            path, free = tr.path or "", tr.kind not in self.char.SPENDABLE_KINDS
            disp = self._trait_display_name(tr)
            if tr.kind == "perk":                   # nothing to see or set there; the list has them
                continue
            if (hide_sys and free) or not match(disp, tr.name, t("kind_" + tr.kind)):
                continue
            icon = icons.arch_icon(tr.name) if tr.kind == "archetype" else icons.trait_icon(path)
            gift, giver = self.char.trait_gift(tr)
            card = Card(path.lower(), disp, icon, tr.level or 0, "fixed" if free else "edit", tr, gift,
                        archetype_label(giver) if giver else "", self.char.trait_cap(tr))
            (fixed if free else core if tr.kind == "core" else own).append(card)
        missing = [Card(e["ProfileId"].lower(), d.item_name(e), icons.kind_of(e), 0, "missing", e)
                   for e in self._missing_traits() if match(d.item_name(e), d.english_name(e), e.get("Note") or "")]
        for cards in (own, missing):
            cards.sort(key=lambda c: c.name.lower())
        fixed.sort(key=lambda c: (-c.level, c.name.lower()))
        sections = [("%s · %d" % (t(key), len(cards)), cards) for key, cards in
                    (("tr_sec_core", core), ("tr_sec_own", own), ("tr_sec_missing", missing), ("tr_sec_fixed", fixed))
                    if cards]
        spent, avail = self.char.trait_budget()
        self.tr_board.show(sections, None if avail is None else avail - spent, (q, hide_sys, self.char.slot),
                           t("tr_add_nomatch"))

    def _board_level(self, card, want):
        """A click asked for `want` own points: give as many as fit in and are free."""
        tr = card.ref
        want = max(min(want, card.cap), min(want, tr.level))
        v = min(want, self.tr_board.limit(card))
        if v == tr.level:
            return self.set_status(t("tr_no_points") if tr.level < card.cap else self._trait_cap_text(tr))
        self._apply_trait_level(tr, v)
        if v < want and tr.level == v:
            self.set_status("● " + t("tr_points_enough", card.name, v), dirty=True)

    def _board_unlock(self, card):
        self._unlock_trait(card.ref)

    def _board_open(self, card):
        if card.state == "missing":
            return self._unlock_trait(card.ref)
        self.trait_level(card.ref)

    def _board_menu(self, card):
        path = card.ref["ProfileId"] if card.state == "missing" else card.ref.path
        if card.state == "missing":
            out = [(t("tr_unlock_menu"), lambda: self._unlock_trait(card.ref))]
        else:
            out = [(t("trait_level_btn"), lambda: self.trait_level(card.ref))]
            if card.state == "edit":
                out += [(t("max_level"), lambda: self._board_level(card, card.cap), card.level < card.cap),
                        (t("tr_to_zero"), lambda: self._apply_trait_level(card.ref, 0), card.level > 0)]
        note = (db().by_path.get((path or "").lower()) or {}).get("Note")
        out.append(None)
        if note:
            out.append((t("menu_where"), lambda: self.show_where(card.name, note)))
        if self.in_collection(path):
            out.append((t("menu_collection"), lambda: self.show_in_collection(path)))
        out.append((t("menu_copy_name"), lambda: self.copy_text(card.name)))
        return out

    def show_in_traits(self, path):
        """Open the Traits tab on one trait."""
        self.open_tab(TAB_TRAITS)
        self.tr_srch.set("")
        self.fill_traits()
        if self.tr_view.get() == "tiles":
            self.tr_board.update_idletasks()
            return self.tr_board.select((path or "").lower())
        i = next((i for i, tr in enumerate(self._traits) if (tr.path or "").lower() == (path or "").lower()), None)
        if i is not None:
            self.tr_t.select(i)

    def _trait_display_name(self, tr):
        return archetype_label(tr.name) if tr.kind == "archetype" else tr.name

    def fill_traits(self):
        if self.char is None:
            return
        self.tr_t.clear()
        self._traits = self.char.traits()
        q = self.tr_q.get().strip().lower() if hasattr(self, "tr_q") else ""
        hide_sys = bool(self.tr_hide_sys.get()) if hasattr(self, "tr_hide_sys") else False
        if self.tr_view.get() == "tiles":
            self._fill_board(q, hide_sys)
        for i, tr in enumerate(self._traits if self.tr_view.get() == "list" else ()):
            free = tr.kind not in self.char.SPENDABLE_KINDS
            if hide_sys and free:
                continue
            disp = self._trait_display_name(tr)
            if q and q not in ("%s %s %s" % (disp, tr.name, t("kind_" + tr.kind))).lower():
                continue
            self.tr_t.add(i, (disp, t("kind_" + tr.kind), self._trait_level_text(tr)), tags=("muted",) if free else ())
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

    def _trait_level_text(self, tr):
        gift = self.char.trait_gift(tr)[0]
        return "%d (+%d)" % (tr.level, gift) if gift else tr.level

    def _trait_cap_text(self, tr):
        """Why no more points go into this trait."""
        gift, giver = self.char.trait_gift(tr)
        disp = self._trait_display_name(tr)
        if not giver:
            return t("tr_full", disp)
        if tr.kind == "archetype_trait":
            return t("tr_by_arch", disp, archetype_label(giver))
        return t("tr_capped", disp, self.char.trait_cap(tr), gift, archetype_label(giver))

    def _apply_trait_level(self, tr, v, asked=False):
        """`asked`: the user already agreed to change an entry that the game manages."""
        old = tr.level
        if v > old:                     # the game would hand back what does not fit in
            v = max(old, min(v, self.char.trait_cap(tr)))
            if v == old:
                return self.set_status(self._trait_cap_text(tr))
        if v == old:
            return
        disp = self._trait_display_name(tr)
        if tr.kind not in self.char.SPENDABLE_KINDS and not asked:
            if not messagebox.askyesno(TITLE, t("tr_sys_confirm", disp), safe_default=True):
                return
        if tr.kind in self.char.SPENDABLE_KINDS and v > old:
            spent, avail = self.char.trait_budget()
            new_spent = spent - old + v
            if avail is not None and new_spent > avail and \
                    not messagebox.askyesno(TITLE, t("tr_over_confirm", disp, new_spent, avail)):
                return
        self._edit(self.pd, "%s: %d → %d" % (disp, old, v), lambda: tr.set_level(v))

    def trait_step(self, delta=None, target=None):
        sel = self.tr_t.selected()
        if sel is None:
            return
        tr = self._traits[int(sel)]
        v = max(0, min(10, target if target is not None else tr.level + delta))
        self._apply_trait_level(tr, v)

    def trait_respec(self):
        if self.char is None:
            return
        todo = [tr for tr in self.char.traits() if tr.kind in self.char.SPENDABLE_KINDS and tr.level > 0]
        if not todo:
            return messagebox.showinfo(TITLE, t("tr_respec_none"))
        pts = sum(tr.level for tr in todo)
        if not messagebox.askyesno(TITLE, t("tr_respec_confirm", len(todo), pts), safe_default=True):
            return

        def apply():
            for tr in todo:
                tr.set_level(0)
        self._edit(self.pd, t("tr_respec_done", pts), apply)

    def trait_points(self):
        """Ask how many trait points the character has: from the spent ones up to all traits at 10."""
        if self.char is None:
            return
        old, game = self.char.trait_points, self.char.TRAIT_POINTS_MAX
        if old is None:
            return messagebox.showinfo(TITLE, t("tr_points_unknown"))
        spent = self.char.trait_budget()[0]
        own = sum(tr.kind in self.char.SPENDABLE_KINDS for tr in self._traits)
        top = max(old, game, 10 * (own + len(self._missing_traits())))
        text = t("tr_points_prompt", game) + ("\n" + t("tr_points_spent", spent) if spent else "")
        v = _ask_int(self, t("tr_points_btn"), text, old, spent, top)
        if v is None or v == old:
            return
        if v > game and v > old and not messagebox.askyesno(TITLE, t("tr_points_confirm", v, game), safe_default=True):
            return
        self._edit(self.pd, t("tr_points_done", old, v), lambda: self.char.set_trait_points(v))

    def trait_level(self, tr=None):
        """Ask for the level of a trait: `tr`, or the selected row."""
        if tr is None:
            sel = self.tr_t.selected()
            if sel is None:
                return
            tr = self._traits[int(sel)]
        disp = self._trait_display_name(tr)
        if tr.kind not in self.char.SPENDABLE_KINDS:
            if not messagebox.askyesno(TITLE, t("tr_sys_confirm", disp), safe_default=True):
                return
        top = max(tr.level, self.char.trait_cap(tr))
        if top == 0:
            return messagebox.showinfo(TITLE, self._trait_cap_text(tr))
        text = t("trait_prompt") if not self.char.trait_gift(tr)[0] else self._trait_cap_text(tr)
        v = _ask_int(self, disp, text, tr.level, 0, top)
        if v is not None:
            self._apply_trait_level(tr, v, asked=True)

    # --- unlock a trait the character does not have yet ---------------------------------------------------------

    def _missing_traits(self):
        """Database traits this character has not unlocked (the base traits, perks and archetypes excluded)."""
        if self.char is None:
            return []
        have = {(tr.path or "").lower() for tr in self.char.traits()}
        return [e for e in db().traits()
                if e["ProfileId"].lower() not in have and trait_kind(e["ProfileId"]) in ("trait", "archetype_trait")]

    def _unlock_trait(self, e, parent=None):
        """Add one trait from the database, at level 0."""
        if self.pd is not None and self.pd.read_only:
            return messagebox.showinfo(TITLE, t("ro_edit", self.pd.name))
        name, path, ch = db().item_name(e), e["ProfileId"], self.char
        arch = archetype_trait_of(path)
        a = next((x for x in ch.archetypes() if x.name.lower() == arch.lower()), None) if arch is not None else None
        text = t("tr_add_confirm", name) if arch is None else t("tr_add_arch_confirm", name, archetype_label(arch))
        if (arch is None or a is None or (a.level or 0) < 10) and not messagebox.askyesno(TITLE, text,
                                                                                         parent=parent or self):
            return
        self._edit(self.pd, t("tr_added", name), lambda: ch.add_trait(path))

    def show_add_trait(self):
        if self.char is None:
            return
        if self.pd is not None and self.pd.read_only:
            return messagebox.showinfo(TITLE, t("ro_edit", self.pd.name))
        d = db()
        win = DarkWindow(self, t("tr_add_title"), "900x560")
        ttk.Label(win.body, text=t("tr_add_note"), style="Muted.TLabel", wraplength=theme.px(860),
                  justify="left").pack(anchor="w", pady=(0, 8))
        top = ttk.Frame(win.body)
        top.pack(fill="x", pady=(0, 6))
        ttk.Label(top, text=t("search")).pack(side="left")
        q = tk.StringVar()
        tbl = Table(win.body, [("name", t("col_trait")), ("kind", t("col_kind")), ("where", t("tr_col_where"))],
                    [220, 170, 460], height=10, multi=True)
        detail = ttk.Label(win.body, text="", style="Muted.TLabel", wraplength=theme.px(860), justify="left")
        rows = []
        count = ttk.Label(top, text="", style="Muted.TLabel")

        def fill():
            tbl.clear()
            needle = q.get().strip().lower()
            rows[:] = [e for e in self._missing_traits()
                       if not needle or needle in " ".join((d.item_name(e), d.english_name(e),
                                                            e.get("Note") or "")).lower()]
            count.config(text=t("count", len(rows)))
            for i, e in enumerate(rows):
                note = e.get("Note") or ""
                short = note if len(note) <= 95 else note[:94].rsplit(" ", 1)[0] + "…"
                kind = trait_kind(e["ProfileId"])
                tbl.add(i, (d.item_name(e), t("kind_" + kind), short),
                        tags=("muted",) if kind == "archetype_trait" else ())
            if not rows:
                tbl.add("none", (t("tr_add_none") if not needle else t("tr_add_nomatch"), "", ""), tags=("muted",))
            detail.config(text="")

        srch = SearchEntry(top, q, width=30, on_change=fill)
        srch.pack(side="left", padx=4)
        q_entry = srch.entry
        count.pack(side="left", padx=12)
        tbl.pack(fill="both", expand=True)
        detail.pack(anchor="w", pady=(6, 0))

        def on_sel(_e=None):
            sels = [s for s in tbl.selected_all() if s != "none"]
            if not sels:
                detail.config(text="")
                return
            if len(sels) > 1:
                detail.config(text=t("inv_n_selected", len(sels)))
                return
            e = rows[int(sels[0])]
            detail.config(text=t("where_get", e.get("Note") or "—"))

        def add():
            sels = [s for s in tbl.selected_all() if s != "none"]
            if not sels:
                return messagebox.showinfo(TITLE, t("tr_add_pick"), parent=win)
            if len(sels) > 1:
                self.add_many([rows[int(s)] for s in sels])
                fill()
                return
            e = rows[int(sels[0])]
            self._unlock_trait(e, win)
            fill()

        tbl.tv.bind("<<TreeviewSelect>>", on_sel)
        tbl.on_activate(add)

        def enter(_e=None):
            """Enter in the search box: with exactly one match, add it."""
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
