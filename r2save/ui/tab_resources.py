"""Resources tab: currencies and materials."""
from .common import *  # noqa: F401,F403
from .common import _ask_int, _fmt_local, _INT_TYPES, _ask_int as ask_int  # noqa: F401


class ResourcesTab:
    def _tab_currency(self):
        f = self._frame(t("tab_res"), "resources")
        self.cur_t = Table(f, [("name", t("col_res")), ("qty", t("col_qty"))], [320, -140], icon=True)
        self.cur_t.pack(fill="both", expand=True)
        b = ttk.Frame(f)
        b.pack(anchor="w", pady=(6, 0))
        ttk.Button(b, text=t("edit"), command=self.cur_edit).pack(side="left")
        self.cur_all_btn = ttk.Button(b, text=t("res_all_btn"), command=self.cur_set_all)
        self.cur_all_btn.pack(side="left", padx=(6, 0))
        help_mark(b, t("res_note")).pack(side="left", padx=(12, 0))
        self.cur_t.on_activate(self.cur_edit)
        self.cur_t.on_menu(lambda: [(t("edit"), self.cur_edit)])

    def fill_currency(self):
        self.cur_t.clear()
        fmt = lambda v: "{:,}".format(v).replace(",", " ")
        for i, (n, p) in enumerate(CURRENCIES):
            it = self.char.find_item(p)
            self.cur_t.add(i, (self._currency_name(n, p), fmt(it.quantity) if it and it.quantity is not None else "—"),
                           icon=icons.item_icon(p))

    def _currency_name(self, n, p):
        name = db().name_for_path(p) or n
        if "CorruptedShard" in p and "10" not in name:
            name += " (max 10)"
        return name

    def cur_edit(self):
        sel = self.cur_t.selected()
        if sel is None:
            return messagebox.showinfo(TITLE, t("pick_first"))
        name, path = CURRENCIES[int(sel)]
        name = self._currency_name(name, path)
        it = self.char.find_item(path)
        if it is None and "/World_DLC" in path and not getattr(self, "_dlc_ok", False):
            if not messagebox.askyesno(TITLE, t("dlc_confirm", name, world_label("World_DLC3"))):
                return
            self._dlc_ok = True
        old = it.quantity if it else 0
        hi = 10 if "CorruptedShard" in path else 999999
        v = _ask_int(self, name, t("new_qty"), old or 1, 1, hi)
        if v is None or (it is not None and v == old):
            return
        ch = self.char
        self._edit(self.pd, "%s: %s → %d" % (name, old if it else t("none"), v), lambda: ch.set_currency(path, v))

    def cur_set_all(self):
        """One value for every resource in one undoable change. Corrupted Shards stay capped at 10; DLC alloys the
        character does not have are not created (they would sit locked in the inventory without the DLC)."""
        if self.char is None:
            return
        v = _ask_int(self, t("res_all_title"), t("res_all_prompt"), 9999, 1, 999999)
        if v is None:
            return
        ch = self.char
        plan = []
        for name, path in CURRENCIES:
            it = ch.find_item(path)
            if it is None and "/World_DLC" in path:
                continue
            target = min(v, 10) if "CorruptedShard" in path else v
            if it is not None and it.quantity == target:
                continue
            plan.append((path, target))
        if not plan:
            return
        if not messagebox.askyesno(TITLE, t("res_all_confirm", len(plan), v)):
            return

        def apply():
            for path, qty in plan:
                ch.set_currency(path, qty)
        self._edit(self.pd, t("res_all_done", len(plan), v), apply)
