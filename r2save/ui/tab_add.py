"""All items: the catalog to add from and adding by path. Shown inside the Inventory tab (tab_inventory.py)."""
import re

from .common import *  # noqa: F401,F403
from .. import icons
from .tiles import Tile, TileGrid
from .common import _ask_int, _fmt_local, _INT_TYPES, _ask_int as ask_int  # noqa: F401


class AddItemTab:
    def _catalog_page(self, top, f):
        """Build the catalog: its filters go into `top` (next to the shared search box), the rest into `f`."""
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
        self.cat_view = tk.StringVar(value=settings.get("catalog_view") or "tiles")
        for val, key in (("table", "tp_view_table"), ("tiles", "col_view_tiles")):
            ttk.Radiobutton(top, text=t(key), value=val, variable=self.cat_view,
                            command=self._cat_switch_view).pack(side="right", padx=(8, 8 if val == "table" else 0))
        self.cat_count = ttk.Label(top, text="", style="Muted.TLabel")
        self.cat_count.pack(side="left", padx=12)
        # the table keeps the rows and the selection; the tiles show the same rows
        holder = ttk.Frame(f)
        holder.pack(fill="both", expand=True)
        self.cat_grid = TileGrid(holder, self._cat_grid_sel, self._cat_dbl, self._cat_menu)
        self.cat_grid.c.bind("<Delete>", lambda e: self.remove_from_catalog())
        self.cat_t = Table(holder, [("name", t("col_item")), ("type", t("col_type_s")), ("world", t("col_world")),
                               ("have", t("col_have"))], [320, 130, 220, -90], multi=True)
        self._cat_switch_view(save=False)
        self._cat_sel_idx = set()
        self.cat_note = ttk.Label(f, text="", style="Muted.TLabel", wraplength=theme.px(1050), justify="left")
        self.cat_note.pack(anchor="w", pady=(4, 0))
        r = ttk.Frame(f)
        r.pack(fill="x", pady=6)
        ttk.Label(r, text=t("quantity")).pack(side="left")
        self.cat_qty = tk.StringVar(value="1")
        self.cat_qty_entry = ttk.Entry(r, textvariable=self.cat_qty, width=8)
        self.cat_qty_entry.pack(side="left", padx=4)
        self.cat_add_btn = ttk.Button(r, text=t("add_selected"), style="Accent.TButton",
                                      command=self.add_from_catalog)
        self.cat_add_btn.pack(side="left", padx=(8, 0))
        self.cat_lvl_btn = ttk.Button(r, text=t("level_btn"), command=self.level_from_catalog)      # of owned items
        self.cat_lvl_btn.pack(side="left", padx=(8, 0))
        self.cat_set_btn = ttk.Button(r, text=t("add_set"), command=self.add_set_from_catalog)   # shown for armor only
        self.cat_rem_btn = ttk.Button(r, text=t("remove_selected"), command=self.remove_from_catalog)
        self.cat_rem_btn.pack(side="left", padx=(18, 0))
        help_mark(r, t("catalog_note")).pack(side="right", padx=(12, 0))
        self.cat_t.tv.bind("<<TreeviewSelect>>", self._cat_table_sel)
        self.cat_t.on_activate(self._cat_dbl)
        self.cat_t.tv.bind("<Delete>", lambda e: self.remove_from_catalog())
        self.cat_t.on_menu(self._cat_menu)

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
        q = self.inv_q.get().lower().strip()
        ti = self.cat_type.current()
        typ = self._cat_types[ti] if 0 <= ti < len(self._cat_types) else ALL
        owned = self._owned_paths()
        hide = self.cat_hide.get()
        self._cat_rows = []
        n_owned = 0
        matches = self._cat_matches(q)
        self.inv_seg["all"].config(text="%s (%d)" % (t("inv_all"), len(d.catalog())))
        self.inv_seg["mine"].config(text="%s (%d)" % (t("inv_mine"), len(self.char.items())))
        tiles_mode = self.cat_view.get() == "tiles"
        if not tiles_mode:
            self.cat_t.clear()
        for e in matches:
            if typ != ALL and e["Type"] != typ:
                continue
            have = e["ProfileId"].lower() in owned
            if hide and have:
                continue
            self._cat_rows.append(e)
            n_owned += have
            if not tiles_mode:
                self.cat_t.add(len(self._cat_rows) - 1, (d.item_name(e), t("itype_" + e["Type"]),
                                                         world_label(e.get("World")), "✓" if have else ""),
                               tags=("muted",) if have else ())
        self._cat_sel_idx = {i for i in getattr(self, "_cat_sel_idx", set()) if i < len(self._cat_rows)}
        if tiles_mode:
            levels = self.owned_levels()

            def sub(e):
                """Second line of a tile: the level of an owned item, else where it is from."""
                lvl = levels.get(e["ProfileId"].lower())
                return "%s · %s" % (t("itype_" + e["Type"]), lvl or world_label(e.get("World")))
            self.cat_grid.set_items([Tile(d.item_name(e), sub(e), icons.kind_of(e),
                                          e["ProfileId"].lower() in owned, bright=e["ProfileId"].lower() not in owned,
                                          id=e["ProfileId"])
                                     for e in self._cat_rows],
                                    key=(q, typ, hide))
            if self._cat_sel_idx:
                self.cat_grid.select(self._cat_sel_idx)
        self.cat_count.config(text=t("count_owned", len(self._cat_rows), n_owned))
        self._cat_sel()

    @staticmethod
    def _cat_matches(q):
        """Catalog entries whose name (shown or English) or id contains q."""
        d = db()
        return [e for e in d.catalog()
                if not q or q in (d.item_name(e) + " " + d.english_name(e) + " " + e["Id"]).lower()]

    def _cat_dbl(self):
        """Double click: add the item, or go to it when the character already has it."""
        rows = self._cat_selected()
        if len(rows) == 1 and rows[0]["ProfileId"].lower() in self._owned_paths():
            return self.show_in_inventory(rows[0]["ProfileId"])
        return self.add_from_catalog()

    def _cat_switch_view(self, save=True):
        tiles = self.cat_view.get() == "tiles"
        (self.cat_t if tiles else self.cat_grid).pack_forget()
        (self.cat_grid if tiles else self.cat_t).pack(fill="both", expand=True)
        if save:
            settings.set("catalog_view", self.cat_view.get())
            self.fill_catalog()

    def _cat_grid_sel(self, rows, _focus):
        self._cat_sel_idx = set(rows)
        self._cat_sel()

    def _cat_table_sel(self, _e=None):
        self._cat_sel_idx = {int(i) for i in self.cat_t.selected_all() if i.isdigit()}
        self._cat_sel()

    def _cat_selected(self):
        """Catalog entries of the selected rows."""
        return [self._cat_rows[i] for i in sorted(getattr(self, "_cat_sel_idx", ())) if 0 <= i < len(self._cat_rows)]

    def _cat_menu(self):
        rows = self._cat_selected()
        if not rows:
            return []
        owned = self._owned_paths()
        new = [e for e in rows if e["ProfileId"].lower() not in owned]
        d = db()
        if len(rows) > 1:
            return [(t("add_selected_n", len(new)), self.add_from_catalog, bool(new))] + self.level_menu(
                e["ProfileId"] for e in rows) + [
                    None] + self.wish_menu([e["ProfileId"] for e in rows]) + [
                    (t("menu_copy_names"), lambda: self.copy_text("\n".join(d.item_name(e) for e in rows)))]
        e = rows[0]
        note, path, name = e.get("Note") or "", e["ProfileId"], d.item_name(e)
        out = [(t("add_selected"), self.add_from_catalog, bool(new))]
        if e["Type"] == "armor":
            out.append((t("add_set"), self.add_set_from_catalog))
        if not new:
            out += self.level_menu([path])
            out.append((t("menu_mine"), lambda: self.show_in_inventory(path)))
        return out + self.wish_menu([path]) + [
                      None, (t("menu_where"), lambda: self.show_where(name, note), bool(note)),
                      (t("menu_collection"), lambda: self.show_in_collection(path), self.in_collection(path)),
                      (t("menu_copy_name"), lambda: self.copy_text(name)),
                      (t("menu_copy_path"), lambda: self.copy_text(path)), None,
                      (t("remove_selected"), self.remove_from_catalog, not new)]

    def _cat_levelable(self):
        """The character's items among the selected ones that can be upgraded."""
        want = {e["ProfileId"].lower() for e in self._cat_selected()}
        return [it for it in self.char.items() if (it.path or "").lower() in want and it.levelable and (
            it.max_level or is_fragment(it.path))] if want and self.char is not None else []

    def level_from_catalog(self):
        items = self._cat_levelable()
        if items:
            self.ask_level(items[0]) if len(items) == 1 else self.ask_levels(items)

    def _cat_sel(self, _e=None):
        rows = self._cat_selected()
        owned = self._owned_paths() if self.char is not None else set()
        n_new = sum(e["ProfileId"].lower() not in owned for e in rows)
        n_have = len(rows) - n_new
        has_qty = any(ADD_RULES.get(e["Type"], (None, False))[1] for e in rows) if rows else False
        if hasattr(self, "cat_qty_entry"):
            self.cat_qty_entry.state(["!disabled" if has_qty else "disabled"])
        if hasattr(self, "cat_lvl_btn"):
            up = self._cat_levelable()
            self._show_level_btn(self.cat_lvl_btn, up)
            if n_new:
                self.cat_lvl_btn.config(style="TButton")        # adding comes first
        if hasattr(self, "cat_rem_btn"):
            self.cat_rem_btn.state(["!disabled" if n_have else "disabled"])
        self.cat_add_btn.config(text=t("add_selected_n", n_new) if len(rows) > 1 else t("add_selected"))
        self.cat_add_btn.state(["!disabled" if (rows and n_new) else "disabled"])
        if len(rows) != 1:
            self.cat_note.config(text=t("cat_n_selected", len(rows), n_new) if rows else "")
            self._update_set_btn()
            return
        e = rows[0]
        text = self._hint_line(e.get("Note") or "", e["ProfileId"])
        if self.cat_view.get() == "tiles":           # a long name may be cut on its tile
            text = db().item_name(e) + ("   ·   " + text if text else "")
        if e.get("Type") == "engram":
            text = (t("engram_hint") + "\n" + text).strip()
        self.cat_note.config(text=text)
        self._update_set_btn()

    def add_from_catalog(self):
        if self.char is None:
            return
        rows = self._cat_selected()
        if not rows:
            return messagebox.showinfo(TITLE, t("pick_item"))
        if len(rows) > 1:
            return self.add_many(rows, self.cat_qty.get())
        e = rows[0]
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

    def add_many(self, entries, qty="1"):
        """Add several catalog entries (and traits, from the Collection) in one undoable change. Items the character
        has and traits the game would take away again are left out; the rest is listed for confirmation."""
        if self.char is None or self.pd is None:
            return
        if self.pd.read_only:
            return messagebox.showinfo(TITLE, t("ro_edit", self.pd.name))
        d, ch = db(), self.char
        owned = self._owned_paths() | {(x.path or "").lower() for x in ch.traits()}
        todo, skipped, seen = [], [], set()
        levels = {a.name.lower(): a.level or 0 for a in ch.archetypes()}
        for e in entries:
            key = e["ProfileId"].lower()
            if key in owned or key in seen:
                continue
            seen.add(key)
            arch = archetype_trait_of(e["ProfileId"]) if e["Type"] == "trait" else None
            if arch is not None and levels.get(arch.lower(), 0) < 10:
                skipped.append(e)
            else:
                todo.append(e)
        if not todo:
            return messagebox.showinfo(TITLE, t("many_none") if not skipped else t("many_arch", len(skipped)))
        n = 1
        if any(e["Type"] != "trait" and ADD_RULES[e["Type"]][1] for e in todo):
            try:
                n = int(qty)
                if not 1 <= n <= 999999:
                    raise ValueError
            except ValueError:
                return messagebox.showerror(TITLE, t("qty_int"))

        def rule(e):
            return (None, False) if e["Type"] == "trait" else ADD_RULES[e["Type"]]
        lines = ["• " + d.item_name(e) + (" ×%d" % n if rule(e)[1] and n > 1 else "") for e in todo[:15]]
        if len(todo) > 15:
            lines.append(t("max_more", len(todo) - 15))
        msg = t("many_confirm", len(todo)) + "\n\n" + "\n".join(lines)
        dlc = sum((e.get("World") or "").startswith("World_DLC") for e in todo)
        if dlc:
            msg += "\n\n" + t("many_dlc", dlc)
        if skipped:
            msg += "\n\n" + t("many_arch", len(skipped))
        if not messagebox.askyesno(TITLE, msg):
            return

        def add_all():
            for e in todo:
                if e["Type"] == "trait":
                    ch.add_trait(e["ProfileId"])
                else:
                    inst, has_qty = ADD_RULES[e["Type"]]
                    ch.add_item(e["ProfileId"], n if has_qty else None, inst)
        self._edit(self.pd, t("many_added", len(todo)), add_all)

    def _update_set_btn(self):
        """'Add whole set' makes sense only for armor: show it while the Armor filter is on or one armor row is selected."""
        if not hasattr(self, "cat_set_btn"):
            return
        ti = self.cat_type.current()
        typ = self._cat_types[ti] if 0 <= ti < len(self._cat_types) else ALL
        rows = self._cat_selected()
        row_armor = len(rows) == 1 and rows[0]["Type"] == "armor"
        want = (typ == "armor" and len(rows) <= 1) or row_armor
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
        rows = self._cat_selected()
        if len(rows) != 1 or rows[0]["Type"] != "armor":
            return messagebox.showinfo(TITLE, t("set_pick_armor"))
        e = rows[0]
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
        """Delete the selected catalog item(s) from the inventory."""
        if self.char is None:
            return
        rows = self._cat_selected()
        if not rows:
            return messagebox.showinfo(TITLE, t("pick_item"))
        by_path = {(i.path or "").lower(): i for i in self.char.items() if i.path}
        owned_items = [by_path[e["ProfileId"].lower()] for e in rows if e["ProfileId"].lower() in by_path]
        if not owned_items:
            return messagebox.showinfo(TITLE, t("not_owned", db().item_name(rows[0])))
        if len(owned_items) == 1:
            return self.delete_item(owned_items[0])
        self.delete_items(owned_items)

    def add_item(self):
        if self.char is None:
            return
        path = self.add_path.get().strip()
        kind = self.add_kind.get()
        qty = None
        if kind == "ItemInstanceData":
            try:
                qty = int(self.add_qty.get())
                if not 1 <= qty <= 2147483647:
                    raise ValueError
            except ValueError:
                return messagebox.showerror(TITLE, t("qty_int"))
        if not messagebox.askyesno(TITLE, t("manual_confirm", path), safe_default=True):
            return
        ch = self.char
        self._edit(self.pd, lambda it: t("added", it.name), lambda: ch.add_item(path, qty, kind))
