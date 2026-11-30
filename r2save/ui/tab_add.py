"""Add item tab: catalog and manual path."""
import re

from .common import *  # noqa: F401,F403
from .common import _ask_int, _fmt_local, _INT_TYPES, _ask_int as ask_int  # noqa: F401


class AddItemTab:
    def _tab_add(self):
        f = self._frame(t("tab_add"), "add")
        top = ttk.Frame(f)
        top.pack(fill="x", pady=(0, 6))
        ttk.Label(top, text=t("search")).pack(side="left")
        self.cat_q = tk.StringVar()
        self.cat_q_entry = ttk.Entry(top, textvariable=self.cat_q, width=28)
        self.cat_q_entry.pack(side="left", padx=4)
        self.cat_q.trace_add("write", lambda *a: self.fill_catalog())
        ttk.Label(top, text=t("item_type")).pack(side="left", padx=(12, 4))
        self.cat_type = ttk.Combobox(top, state="readonly", width=16)
        self._cat_types = [ALL] + sorted(ADD_RULES)
        self.cat_type["values"] = [t("all")] + [t("itype_" + k) for k in self._cat_types[1:]]
        self.cat_type.current(0)
        self.cat_type.pack(side="left")
        self.cat_type.bind("<<ComboboxSelected>>", lambda e: self.fill_catalog())
        self.cat_hide = tk.BooleanVar(value=False)   # show everything by default, owned rows are marked
        ttk.Checkbutton(top, text=t("hide_owned"), variable=self.cat_hide,
                        command=self.fill_catalog).pack(side="left", padx=(14, 0))
        self.cat_count = ttk.Label(top, text="", style="Muted.TLabel")
        self.cat_count.pack(side="left", padx=12)
        self.cat_t = Table(f, [("name", t("col_item")), ("type", t("col_type_s")), ("world", t("col_world")),
                               ("have", t("col_have"))], [320, 130, 220, -70])
        self.cat_t.pack(fill="both", expand=True)
        self.cat_note = ttk.Label(f, text="", style="Muted.TLabel", wraplength=1050, justify="left")
        self.cat_note.pack(anchor="w", pady=(4, 0))
        r = ttk.Frame(f)
        r.pack(anchor="w", pady=6)
        ttk.Label(r, text=t("quantity")).pack(side="left")
        self.cat_qty = tk.StringVar(value="1")
        ttk.Entry(r, textvariable=self.cat_qty, width=8).pack(side="left", padx=4)
        self.cat_add_btn = ttk.Button(r, text=t("add_selected"), style="Accent.TButton",
                                      command=self.add_from_catalog)
        self.cat_add_btn.pack(side="left", padx=(8, 0))
        self.cat_set_btn = ttk.Button(r, text=t("add_set"), command=self.add_set_from_catalog)   # shown for armor only
        ttk.Button(r, text=t("remove_selected"), command=self.remove_from_catalog).pack(side="left", padx=(18, 0))
        ttk.Label(f, text=t("catalog_note"), style="Muted.TLabel", wraplength=1050).pack(anchor="w")
        self.cat_t.tv.bind("<<TreeviewSelect>>", self._cat_sel)
        self.cat_t.tv.bind("<Double-1>", lambda e: self.add_from_catalog())
        self.cat_t.tv.bind("<Delete>", lambda e: self.remove_from_catalog())

        # manual add by blueprint path: for advanced users, folded away so the catalog gets the space
        self.manual_btn = ttk.Button(f, text="", style="Link.TButton", command=self._toggle_manual)
        self.manual_btn.pack(anchor="w", pady=(6, 0))
        self.manual_box = ttk.Frame(f)
        self._manual_open = getattr(self, "_manual_open", False)
        mb = self.manual_box
        m = ttk.Frame(mb)
        m.pack(fill="x", pady=(4, 0))
        self.add_path = tk.StringVar()
        ttk.Entry(m, textvariable=self.add_path, width=80).pack(side="left", fill="x", expand=True)
        self.add_kind = tk.StringVar(value="ItemInstanceData")
        m1 = ttk.Frame(mb)
        m1.pack(anchor="w", pady=(2, 0))
        ttk.Radiobutton(m1, text=t("kind_material"), value="ItemInstanceData",
                        variable=self.add_kind).pack(side="left")
        ttk.Radiobutton(m1, text=t("kind_equipment"), value="EquipmentInstanceData",
                        variable=self.add_kind).pack(side="left", padx=(12, 0))
        m2 = ttk.Frame(mb)
        m2.pack(anchor="w", pady=(4, 0))
        ttk.Label(m2, text=t("quantity")).pack(side="left")
        self.add_qty = tk.StringVar(value="1")
        ttk.Entry(m2, textvariable=self.add_qty, width=8).pack(side="left", padx=4)
        ttk.Button(m2, text=t("add"), command=self.add_item).pack(side="left", padx=(8, 0))
        ttk.Label(m2, style="Warn.TLabel", text=t("add_warn").split("\n")[0]).pack(side="left", padx=(12, 0))
        self._show_manual()

    def _show_manual(self):
        self.manual_btn.config(text=("▾  " if self._manual_open else "▸  ") + t("manual_hdr"))
        if self._manual_open:
            self.manual_box.pack(fill="x", after=self.manual_btn)
        else:
            self.manual_box.pack_forget()

    def _toggle_manual(self):
        self._manual_open = not self._manual_open
        self._show_manual()

    def fill_catalog(self):
        if self.char is None:
            return
        d = db()
        q = self.cat_q.get().lower().strip()
        ti = self.cat_type.current()
        typ = self._cat_types[ti] if 0 <= ti < len(self._cat_types) else ALL
        owned = self._owned_paths()
        hide = self.cat_hide.get()
        self.cat_t.clear()
        self._cat_rows = []
        n_owned = 0
        for e in d.catalog():
            if typ != ALL and e["Type"] != typ:
                continue
            have = e["ProfileId"].lower() in owned
            if hide and have:
                continue
            name = d.item_name(e)
            if q and q not in (name + " " + d.english_name(e) + " " + e["Id"]).lower():
                continue
            self._cat_rows.append(e)
            n_owned += have
            self.cat_t.add(len(self._cat_rows) - 1, (name, t("itype_" + e["Type"]), world_label(e.get("World")),
                                                     "✓" if have else ""), tags=("muted",) if have else ())
        self.cat_count.config(text=t("count_owned", len(self._cat_rows), n_owned))
        self.cat_note.config(text="")
        self._update_set_btn()

    def _cat_sel(self, _e=None):
        sel = self.cat_t.selected()
        if sel is None:
            return
        e = self._cat_rows[int(sel)]
        note = e.get("Note") or ""
        text = (t("where_get", note) + "   ·   " if note else "") + e["ProfileId"]
        if e.get("Type") == "engram":
            text = t("engram_hint") + "\n" + text
        self.cat_note.config(text=text)
        self._update_set_btn()

    def add_from_catalog(self):
        if self.char is None:
            return
        sel = self.cat_t.selected()
        if sel is None:
            return messagebox.showinfo(TITLE, t("pick_item"))
        e = self._cat_rows[int(sel)]
        name = db().item_name(e)
        if e["ProfileId"].lower() in self._owned_paths():
            return messagebox.showinfo(TITLE, t("already_have", name))
        world = e.get("World") or ""
        if world.startswith("World_DLC") and not getattr(self, "_dlc_ok", False):
            if not messagebox.askyesno(TITLE, t("dlc_confirm", name, world_label(world))):
                return
            self._dlc_ok = True       # ask once per session
        inst, has_qty = ADD_RULES[e["Type"]]
        qty = None
        if has_qty:
            try:
                qty = int(self.cat_qty.get())
                if not 1 <= qty <= 999999:
                    raise ValueError
            except ValueError:
                return messagebox.showerror(TITLE, t("qty_int"))
        ch = self.char
        path = e["ProfileId"]
        self._edit(self.pd, t("added", name) + ("" if qty is None else " x%d" % qty),
                   lambda: ch.add_item(path, qty, inst))

    def _update_set_btn(self):
        """'Add whole set' makes sense only for armor: show it while the Armor filter is on or an armor row is selected."""
        if not hasattr(self, "cat_set_btn"):
            return
        ti = self.cat_type.current()
        typ = self._cat_types[ti] if 0 <= ti < len(self._cat_types) else ALL
        sel = self.cat_t.selected()
        row_armor = False
        if sel is not None:
            try:
                row_armor = self._cat_rows[int(sel)]["Type"] == "armor"
            except (IndexError, ValueError):
                row_armor = False
        want = typ == "armor" or row_armor
        shown = self.cat_set_btn.winfo_manager() != ""
        if want and not shown:
            self.cat_set_btn.pack(side="left", padx=(8, 0), after=self.cat_add_btn)
        elif not want and shown:
            self.cat_set_btn.pack_forget()

    _ARMOR_ID = re.compile(r"^Armor_(Head|Body|Legs|Gloves)_(.+)$")

    def _armor_set(self, e):
        """Catalog entries of the armor set the armor piece `e` belongs to (same suffix in the same folder)."""
        m = self._ARMOR_ID.match(e["Id"])
        if m is None:
            return [e]
        folder = e["ProfileId"].rsplit("/", 1)[0]
        out = []
        for x in db().catalog():
            mx = self._ARMOR_ID.match(x["Id"])
            if mx and mx.group(2) == m.group(2) and x["ProfileId"].rsplit("/", 1)[0] == folder:
                out.append(x)
        return out

    def add_set_from_catalog(self):
        """Add every missing piece of the selected armor piece's set in one undoable change."""
        if self.char is None:
            return
        sel = self.cat_t.selected()
        if sel is None:
            return messagebox.showinfo(TITLE, t("set_pick_armor"))
        e = self._cat_rows[int(sel)]
        if e["Type"] != "armor":
            return messagebox.showinfo(TITLE, t("set_pick_armor"))
        d = db()
        pieces = self._armor_set(e)
        if len(pieces) < 2:
            return messagebox.showinfo(TITLE, t("set_single", d.item_name(e)))
        owned = self._owned_paths()
        missing = [x for x in pieces if x["ProfileId"].lower() not in owned]
        if not missing:
            return messagebox.showinfo(TITLE, t("set_all_owned", d.item_name(e)))
        world = e.get("World") or ""
        if world.startswith("World_DLC") and not getattr(self, "_dlc_ok", False):
            if not messagebox.askyesno(TITLE, t("dlc_confirm", d.item_name(e), world_label(world))):
                return
            self._dlc_ok = True
        names = [d.item_name(x) for x in missing]
        if not messagebox.askyesno(TITLE, t("set_confirm", len(missing), "\n".join("• " + n for n in names))):
            return
        ch = self.char
        inst = ADD_RULES["armor"][0]
        paths = [x["ProfileId"] for x in missing]

        def add_all():
            for pth in paths:
                ch.add_item(pth, None, inst)
        self._edit(self.pd, t("set_added", ", ".join(names)), add_all)

    def remove_from_catalog(self):
        """Delete the selected catalog item from the inventory (same checks and confirmation as Inventory > Delete)."""
        if self.char is None:
            return
        sel = self.cat_t.selected()
        if sel is None:
            return messagebox.showinfo(TITLE, t("pick_item"))
        e = self._cat_rows[int(sel)]
        path = e["ProfileId"].lower()
        it = next((i for i in self.char.items() if i.path and i.path.lower() == path), None)
        if it is None:
            return messagebox.showinfo(TITLE, t("not_owned", db().item_name(e)))
        self.delete_item(it)

    def add_item(self):
        if self.char is None:
            return
        path = self.add_path.get().strip()
        kind = self.add_kind.get()
        qty = None
        if kind == "ItemInstanceData":
            try:
                qty = int(self.add_qty.get())
                if qty < 1:
                    raise ValueError
            except ValueError:
                return messagebox.showerror(TITLE, t("qty_int"))
        ch = self.char
        self._edit(self.pd, lambda it: t("added", it.name), lambda: ch.add_item(path, qty, kind))
