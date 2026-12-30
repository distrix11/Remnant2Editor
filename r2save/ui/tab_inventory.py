"""Inventory tab: the character's items (quantity, upgrade level, delete) and, behind a switch, the catalog of all
items to add from (tab_add.py). Both share the search box."""
from .common import *  # noqa: F401,F403
from .. import collection as coll, prism
from .tiles import Tile, TileGrid
from .common import _ask_int, _fmt_local, _INT_TYPES, _ask_int as ask_int  # noqa: F401


class InventoryTab:
    def _tab_inventory(self):
        f = self._frame(t("tab_inv"), "inventory")
        head = ttk.Frame(f)
        head.pack(fill="x", pady=(0, 6))
        self.inv_view = tk.StringVar(value="mine")
        self.inv_seg = {}
        for val in ("mine", "all"):
            b = ttk.Radiobutton(head, text=t("inv_" + val), value=val, variable=self.inv_view, style="Seg.TRadiobutton",
                                command=self._inv_switch_view)
            b.pack(side="left", padx=(0, 6))
            self.inv_seg[val] = b
        ttk.Button(head, text=t("qi_btn"), command=self.show_quest_items).pack(side="right")
        top = ttk.Frame(f)
        top.pack(fill="x", pady=(0, 6))
        ttk.Checkbutton(top, text=t("show_tech"), variable=self.show_tech,
                        command=self._apply_tech).pack(side="right")
        ttk.Label(top, text=t("search")).pack(side="left")
        self.inv_q = tk.StringVar()
        inv_srch = self.inv_srch = SearchEntry(top, self.inv_q, width=26, on_change=self._inv_search)
        inv_srch.pack(side="left", padx=4)
        self.inv_q_entry = inv_srch.entry
        self._inv_sub_stale = set()
        self.inv_filters = {"mine": ttk.Frame(top), "all": ttk.Frame(top)}
        self.inv_pages = {"mine": ttk.Frame(f), "all": ttk.Frame(f)}
        self._inv_mine(self.inv_filters["mine"], self.inv_pages["mine"])
        self._catalog_page(self.inv_filters["all"], self.inv_pages["all"])
        self._inv_switch_view()

    def _inv_mine(self, top, f):
        ttk.Label(top, text=t("category")).pack(side="left", padx=(12, 4))
        self.inv_cat = ttk.Combobox(top, state="readonly", width=20)
        self.inv_cat.pack(side="left")
        self.inv_cat.bind("<<ComboboxSelected>>", self._on_cat)
        self.inv_count = ttk.Label(top, text="", style="Muted.TLabel")
        self.inv_count.pack(side="left", padx=12)
        self.inv_look = tk.StringVar(value=settings.get("inventory_view") or "tiles")
        for val, key in (("table", "tp_view_table"), ("tiles", "col_view_tiles")):
            ttk.Radiobutton(top, text=t(key), value=val, variable=self.inv_look,
                            command=self._inv_switch_look).pack(side="right", padx=(8, 14 if val == "table" else 0))
        # the table keeps the rows and the selection; the tiles show the same rows
        holder = ttk.Frame(f)
        holder.pack(fill="both", expand=True)
        self._inv_order = []
        self.inv_g = TileGrid(holder, self._inv_grid_sel, self.inv_dbl, self._inv_menu)
        self.inv_g.c.bind("<Delete>", lambda e: self.inv_delete())
        self.inv_t = Table(holder, [("name", t("col_item")), ("cat", t("col_cat")), ("type", t("col_type")),
                               ("qty", t("col_qty_s")), ("lvl", t("col_level")), ("id", "ID")],
                           [300, 150, 200, -80, -100, -60], multi=True, icon=True)
        self._inv_switch_look(save=False)
        # shown over the empty table when a search finds nothing here
        self.inv_empty = ttk.Frame(holder, style="Panel.TFrame")
        self.inv_empty_lbl = ttk.Label(self.inv_empty, text="", style="CardText.TLabel")
        self.inv_empty_lbl.pack()
        self.inv_empty_btn = ttk.Button(self.inv_empty, text="", style="Panel.Accent.TButton",
                                        command=lambda: self.show_catalog())
        b = ttk.Frame(f)
        b.pack(anchor="w", pady=(6, 0))
        self.inv_add_btn = ttk.Button(b, text=t("tab_add"), style="Accent.TButton", command=lambda: self.show_catalog())
        self.inv_add_btn.pack(side="left")
        self.inv_lvl_btn = ttk.Button(b, text=t("level_btn"), command=self.inv_level)
        self.inv_lvl_btn.pack(side="left", padx=(18, 6))
        ttk.Button(b, text=t("inv_max_btn"), command=self.inv_max_levels).pack(side="left")
        ttk.Button(b, text=t("qty_btn"), command=self.inv_qty).pack(side="left", padx=(18, 0))
        ttk.Button(b, text=t("del_btn"), command=self.inv_delete).pack(side="left", padx=(18, 0))
        self.inv_path = ttk.Label(f, text="", style="Muted.TLabel", wraplength=theme.px(1050), justify="left")
        self.inv_path.pack(anchor="w", pady=(6, 0))
        self.inv_t.tv.bind("<<TreeviewSelect>>", self._inv_sel)
        self.inv_t.on_activate(self.inv_dbl)
        self.inv_t.tv.bind("<Delete>", lambda e: self.inv_delete())
        self.inv_t.on_menu(self._inv_menu)

    def _inv_switch_look(self, save=True):
        tiles = self.inv_look.get() == "tiles"
        (self.inv_t if tiles else self.inv_g).pack_forget()
        (self.inv_g if tiles else self.inv_t).pack(fill="both", expand=True)
        if save:
            settings.set("inventory_view", self.inv_look.get())

    def _inv_grid_sel(self, rows, focus):
        ids = [self._inv_order[i] for i in sorted(rows) if i < len(self._inv_order)]
        self.inv_t.tv.selection_set(ids)
        if focus is not None and focus < len(self._inv_order):
            self.inv_t.tv.focus(self._inv_order[focus])

    # --- my items / all items -----------------------------------------------------------------------------------

    def _inv_switch_view(self):
        view = self.inv_view.get()
        for val in ("mine", "all"):
            if val != view:
                self.inv_filters[val].pack_forget()
                self.inv_pages[val].pack_forget()
        self.inv_filters[view].pack(side="left", fill="x", expand=True)
        self.inv_pages[view].pack(fill="both", expand=True)
        if self.char is not None and view in getattr(self, "_inv_sub_stale", set()):
            self._inv_sub_stale.discard(view)
            if view == "mine":
                self.fill_inventory()
            else:
                self.fill_catalog()

    def _inv_search(self):
        view = self.inv_view.get()
        other = "all" if view == "mine" else "mine"
        self._inv_sub_stale.add(other)
        if view == "mine":
            self.fill_inventory()
        else:
            self.fill_catalog()

    def show_catalog(self):
        """Switch to all items; the search text stays, so what was not found here is found there."""
        self.cat_type.current(0)
        self.inv_view.set("all")
        self._inv_sub_stale.discard("all")
        self._inv_switch_view()
        self.fill_catalog()
        self.inv_q_entry.focus_set()

    def show_in_catalog(self, path, name):
        """Open All items on one of them."""
        self.open_tab(TAB_INV)
        self.inv_srch.set(name)
        self.cat_hide.set(False)
        self.show_catalog()
        at = next((i for i, e in enumerate(self._cat_rows) if e["ProfileId"].lower() == path.lower()), None)
        if at is not None:
            if self.cat_view.get() == "tiles":
                self.cat_grid._choose({at}, at)
            else:
                self.cat_t.select(at)

    def show_in_inventory(self, path):
        """Open the Inventory tab on the character's items and select the one with this path."""
        self.open_tab(TAB_INV)
        self.inv_srch.set("")
        self._inv_sub_stale.add("all")
        self._cat_value = ALL
        if hasattr(self, "inv_cat") and self.inv_cat["values"]:
            self.inv_cat.current(0)
        self.inv_view.set("mine")
        self._inv_sub_stale.discard("mine")
        self._inv_switch_view()
        self.fill_inventory()
        iid = next((i for i, it in self._inv_items.items() if (it.path or "").lower() == (path or "").lower()), None)
        if iid is not None:
            self.inv_t.select(iid)
            self.inv_g.update_idletasks()
            self.inv_g.select([self._inv_order.index(iid)], see=True)

    def _inv_reset_cat(self):
        self._cat_value = ALL
        if self.inv_cat["values"]:
            self.inv_cat.current(0)
        self.fill_inventory()

    def _inv_show_empty(self, shown, q):
        """Nothing found among the character's items: say so and offer the catalog or category reset."""
        self.inv_empty.place_forget()
        self.inv_empty_btn.pack_forget()
        if shown or (not q and self._cat_value == ALL):
            return
        if self._cat_value != ALL:
            self.inv_empty_lbl.config(text=t("inv_empty_cat"))
            self.inv_empty_btn.config(text=t("inv_reset_cat"), command=self._inv_reset_cat)
            self.inv_empty_btn.pack(pady=(10, 0))
        else:
            n = len(self._cat_matches(q))
            self.inv_empty_lbl.config(text=t("inv_empty_have", n) if n else t("inv_empty_none"))
            if n:
                self.inv_empty_btn.config(text=t("inv_empty_btn"), command=self.show_catalog)
                self.inv_empty_btn.pack(pady=(10, 0))
        self.inv_empty.lift()
        self.inv_empty.place(relx=0.5, rely=0.4, anchor="center")

    def owned_levels(self):
        """{path: "+5 / 10"} of the character's items that have a level."""
        out, kinds = {}, db().by_path
        for it in self.char.items():
            if it.path and it.levelable:
                mx = it.max_level
                if (kinds.get(it.path.lower()) or {}).get("Type") == "fragment":      # a relic fragment: the rarity the game shows
                    out[it.path.lower()] = "%s (%d)" % (fragment_rank(it.level), it.level or 1)
                elif mx:
                    out[it.path.lower()] = "+%d / %d" % (it.level or 0, mx)
                elif it.level:
                    out[it.path.lower()] = t("tile_level", it.level)
        return out

    def _inv_menu(self):
        items = [self._inv_items[i] for i in self.inv_t.selected_all() if i in self._inv_items]
        if not items:
            return []
        up = [it for it in items if it.levelable and it.max_level and (it.level or 0) < it.max_level]
        if len(items) > 1:
            return self.level_menu([it.path for it in items]) + [
                None, (t("menu_copy_names"), lambda: self.copy_text("\n".join(it.name for it in items))),
                None, (t("del_btn"), self.inv_delete)]
        it = items[0]
        note = (db().by_path.get((it.path or "").lower()) or {}).get("Note") or ""
        first = [(t("pr_menu"), lambda: self.show_prism(it)), None] if prism.is_prism(it) else []
        return first + [(t("qty_btn"), self.inv_qty, it.instance is not None and it.stackable),
                (self._level_text([it]), self.inv_level, it.levelable),
                (t("menu_max"), lambda: self.inv_max_levels(up), bool(up)), None,
                (t("menu_where"), lambda: self.show_where(it.name, note), bool(note)),
                (t("menu_collection"), lambda: self.show_in_collection(it.path), self.in_collection(it.path)),
                (t("menu_copy_name"), lambda: self.copy_text(it.name)),
                (t("menu_copy_path"), lambda: self.copy_text(it.path or "")), None,
                (t("del_btn"), self.inv_delete)]

    def _apply_tech(self):
        """Technical columns (data type, IDs) are hidden unless "Technical columns" is ticked (remembered)."""
        on = bool(self.show_tech.get())
        settings.set("show_tech", on)
        self.inv_t.show_columns(() if on else ("type", "id"))
        if hasattr(self, "tp_t"):
            self.tp_t.show_columns(() if on else ("id",))
        # item paths under the tables are technical too
        self._inv_sel()
        if hasattr(self, "cat_t"):
            self._cat_sel()

    def _on_cat(self, _e=None):
        i = self.inv_cat.current()
        self._cat_value = self._cat_keys[i] if 0 <= i < len(self._cat_keys) else ALL
        self.fill_inventory()

    def fill_inventory(self):
        if self.char is None:
            return
        q = self.inv_q.get().lower().strip()
        cat = self._cat_value
        self.inv_t.clear()
        self._inv_items, tiles = {}, []
        all_items = self.char.items()
        kinds = db().by_path
        n = 0
        for it in sorted(all_items, key=lambda x: (cat_label(x.category).lower(), x.name.lower())):
            if cat != ALL and it.category != cat:
                continue
            if q and q not in ("%s %s %s" % (it.name, self._english(it.path), it.path)).lower():
                continue
            qty = it.quantity
            lvl = prism.Prism(it).level if prism.is_prism(it) else it.level
            mx = it.max_level if it.levelable else None
            if lvl is None:
                lvl_s = ""
            elif (kinds.get((it.path or "").lower()) or {}).get("Type") == "fragment":
                lvl_s = "%s (%d)" % (fragment_rank(lvl), lvl or 1)
            elif mx:
                lvl_s = "+%d / %d" % (lvl, mx)
            else:
                lvl_s = "+%d" % lvl
            self._inv_items[str(it.id)] = it
            self.inv_t.add(it.id, (it.name, cat_label(it.category), (it.instance_type or "").rsplit(".", 1)[-1],
                                   1 if qty is None else qty, lvl_s, it.id), icon=icons.item_icon(it.path))
            sub = [cat_label(it.category)] + (["×%d" % qty] if qty is not None and qty != 1 else []) + (
                [lvl_s] if lvl_s else [])
            tiles.append(Tile(it.name, " · ".join(sub), icons.item_icon(it.path), id=it.id))
            n += 1
        self._inv_order = list(self._inv_items)
        self.inv_g.set_items(tiles, key=(q, cat, self.char.slot))
        self.inv_count.config(text=t("count", n))
        self.inv_seg["mine"].config(text="%s (%d)" % (t("inv_mine"), len(all_items)))
        self.inv_seg["all"].config(text="%s (%d)" % (t("inv_all"), len(db().catalog())))
        self._inv_show_empty(n, q)

    def _owned_paths(self):
        """Items and traits of the character (World analysis lists trait books too)."""
        return coll.owned_paths(self.char) if self.char is not None else set()

    def _inv_sel(self, _e=None):
        """Selected item: where it comes from in the game (same hint as the Add item catalog) and its path."""
        ids = set(self.inv_t.selected_all())
        n, rows = len(ids), {i for i, iid in enumerate(self._inv_order) if iid in ids}
        if rows != self.inv_g.sel:
            self.inv_g.select(rows)
        up = [it for it in (self._inv_items.get(i) for i in self.inv_t.selected_all())
              if it is not None and (it.levelable or prism.is_prism(it))]
        self._show_level_btn(self.inv_lvl_btn, up)
        self.inv_add_btn.config(style="TButton" if up else "Accent.TButton")      # one red button at a time
        if n > 1:
            self.inv_path.config(text=t("inv_n_selected", n))
            return
        it = self._cur_item()
        if it is None:
            self.inv_path.config(text="")
            return
        e = db().by_path.get((it.path or "").lower())
        note = (e or {}).get("Note") or ""
        self.inv_path.config(text=self._hint_line(note, it.path))

    @staticmethod
    def _level_text(items):
        """What changing the level of these items is called: fragments have a rarity."""
        return t("rank_btn" if items and all(is_fragment(it.path) for it in items) else "level_btn")

    def _show_level_btn(self, btn, items):
        """The upgrade button: red as soon as the selection can be upgraded, grey when it cannot."""
        btn.config(text=self._level_text(items), style="Accent.TButton" if items else "TButton")
        btn.state(["!disabled" if items else "disabled"])

    @staticmethod
    def _english(path):
        """English name of an item, so a search works in either language (as in the catalog)."""
        e = db().by_path.get((path or "").lower())
        return db().english_name(e) if e is not None else ""

    def _hint_line(self, note, path):
        """'Where to get it' line under a table; the item path is added with "Technical columns" on."""
        parts = [t("where_get", note)] if note else []
        if self.show_tech.get() and path:
            parts.append(path)
        return "   ·   ".join(parts)

    def _cur_item(self):
        """The selected item when exactly one row is selected."""
        sel = self.inv_t.selected_all()
        return self._inv_items.get(sel[0]) if len(sel) == 1 else None

    def _one_item(self):
        """Like _cur_item, but tells the user when several rows are selected (buttons that edit one item)."""
        if len(self.inv_t.selected_all()) > 1:
            messagebox.showinfo(TITLE, t("inv_one_only"))
            return None
        if not self.inv_t.selected_all():
            messagebox.showinfo(TITLE, t("pick_first"))
        return self._cur_item()

    def inv_dbl(self):
        items = [self._inv_items[i] for i in self.inv_t.selected_all() if i in self._inv_items]
        if not items:
            return
        if len(items) > 1:
            return self.inv_level()
        it = items[0]
        if prism.is_prism(it):
            self.show_prism(it)
        elif it.levelable and not it.has_quantity_field:
            self.inv_level()
        elif it.stackable:
            self.inv_qty()
        else:
            note = (db().by_path.get((it.path or "").lower()) or {}).get("Note") or ""
            if note:
                self.show_where(it.name, note)
            else:
                self.set_status(it.name)

    def inv_qty(self):
        it = self._one_item()
        if it is None:
            return
        if it.instance is None:
            return messagebox.showerror(TITLE, t("no_instance"))
        if not it.stackable and not messagebox.askyesno(TITLE, t("not_stackable", it.name, it.instance_type),
                                                        safe_default=True):
            return
        old = it.quantity
        v = _ask_int(self, it.name, t("new_qty"), old or 1, 1, 999999)
        if v is None or v == old:
            return
        self._edit(self.pd, "%s: x%s → x%d" % (it.name, old, v), lambda: it.set_quantity(v))

    def inv_level(self):
        items = [self._inv_items[i] for i in self.inv_t.selected_all() if i in self._inv_items]
        if not items:
            return
        if len(items) == 1:
            return self.show_prism(items[0]) if prism.is_prism(items[0]) else self.ask_level(items[0])
        lvl_items = [it for it in items if it.levelable]
        if not lvl_items:
            return messagebox.showinfo(TITLE, t("max_none"))
        self.ask_levels(lvl_items)

    def _level_range(self, it):
        """(lowest, highest, prompt) for the upgrade level of an item."""
        mx = it.max_level
        if is_fragment(it.path):                               # see ask_rank
            return 1, MAX_LEVEL_FRAGMENT, ""
        if mx is None:
            return 0, 20, t("level_prompt")
        return 0, mx, t("level_prompt_special" if it.is_special_weapon else "level_prompt_max", mx)

    def ask_level(self, it):
        """Ask for the upgrade level of one item and set it."""
        if not it.levelable:
            return messagebox.showinfo(TITLE, t("not_levelable", it.name, it.instance_type))
        if is_fragment(it.path):
            return self.ask_rank([it])
        old = it.level or 0
        lo, hi, prompt = self._level_range(it)
        v = _ask_int(self, it.name, prompt, max(lo, min(old, hi)), lo, hi)
        if v is None or v == old:
            return
        self._edit(self.pd, "%s: +%d → +%d" % (it.name, old, v), lambda: it.set_level(v))

    def ask_levels(self, items):
        """One level for several items; each stops at its own limits."""
        if all(is_fragment(it.path) for it in items):
            return self.ask_rank(items)
        ranges = [self._level_range(it) for it in items]
        lo, hi = min(r[0] for r in ranges), max(r[1] for r in ranges)
        v = _ask_int(self, TITLE, t("level_prompt_many", len(items)), hi, lo, hi)
        if v is None:
            return
        todo = [(it, max(r[0], min(v, r[1]))) for it, r in zip(items, ranges)]
        todo = [(it, x) for it, x in todo if x != (it.level or 0)]
        self._set_levels(todo, v)

    def _set_levels(self, todo, v):
        if not todo:
            return

        def apply():
            for it, x in todo:
                it.set_level(x)
        self._edit(self.pd, t("levels_change", len(todo), v), apply)

    def ask_rank(self, items):
        """Pick the rarity of relic fragments by its name, with the steps up to the next one."""
        if self.pd is not None and self.pd.read_only:
            return messagebox.showinfo(TITLE, t("ro_edit", self.pd.name))
        now = items[0].level or 1 if len(items) == 1 else max(it.level or 1 for it in items)
        tier, step = divmod(min(now, MAX_LEVEL_FRAGMENT) - 1, 5)
        win = DarkWindow(self, items[0].name if len(items) == 1 else t("rank_n", len(items)), "640x250")
        rank, plus = tk.IntVar(value=tier), tk.IntVar(value=step)
        lines = ([t("rank_now", "%s (%d)" % (fragment_rank(now), now))] if len(items) == 1 else []) + [
            t("rank_best", fragment_rank(self.char.best_fragment_level()))]
        ttk.Label(win.body, text="   ·   ".join(lines), style="Muted.TLabel").pack(anchor="w", pady=(0, 10))

        def level():
            return min(MAX_LEVEL_FRAGMENT, rank.get() * 5 + 1 + plus.get())

        def row(caption, names, var):
            ttk.Label(win.body, text=caption).pack(anchor="w", pady=(4, 4))
            f = ttk.Frame(win.body)
            f.pack(anchor="w", pady=(0, 6))
            out = [ttk.Radiobutton(f, text=n, value=i, variable=var, style="Seg.TRadiobutton", command=show)
                   for i, n in enumerate(names)]
            for b in out:
                b.pack(side="left", padx=(0, 4))
            return out

        def show():
            top = rank.get() == len(FRAGMENT_RANKS) - 1
            if top:
                plus.set(0)                                     # nothing above Mythic
            for b in steps:
                b.state(["disabled" if top else "!disabled"])
            ok.config(text=t("rank_set", fragment_rank(level())))
            ok.state(["disabled" if all((it.level or 1) == level() for it in items) else "!disabled"])

        def apply():
            v = level()
            win.destroy()
            if len(items) == 1:
                it, old = items[0], items[0].level or 1
                return self._edit(self.pd, "%s: %s → %s" % (it.name, fragment_rank(old), fragment_rank(v)),
                                  lambda: it.set_level(v))
            self._set_levels([(it, v) for it in items if (it.level or 1) != v], v)
        row(t("rank_pick"), FRAGMENT_RANKS, rank)
        steps = row(t("rank_step"), ["+%d" % i for i in range(5)], plus)
        bar = ttk.Frame(win.body)
        bar.pack(side="bottom", fill="x")
        ok = ttk.Button(bar, style="Accent.TButton", command=apply)
        ok.pack(side="left")
        ttk.Button(bar, text=t("cancel"), command=win.destroy).pack(side="right")
        show()
        self._rank_win = {"win": win, "rank": rank, "plus": plus, "show": show, "ok": ok}
        return win

    def level_menu(self, paths):
        """Right-click entries that change the level of the items the character owns among `paths` (used by the
        tiles of All items and the Collection); empty when none of them has a level."""
        want = {(p or "").lower() for p in paths}
        # only kinds whose limits are known: weapons, mutators, fragments
        items = [it for it in self.char.items() if (it.path or "").lower() in want and it.levelable
                 and (it.max_level or self._level_range(it)[0] == 1)]
        up = [it for it in items if it.max_level and (it.level or 0) < it.max_level]
        if not items:
            tr = next((x for x in self.char.traits() if (x.path or "").lower() in want), None)
            return [(t("trait_level_btn"), lambda: self.trait_level(tr))] if tr is not None and len(want) == 1 else []
        if len(items) == 1 and len(want) == 1:
            return [(self._level_text(items), lambda: self.ask_level(items[0])),
                    (t("menu_max"), lambda: self.inv_max_levels(up), bool(up))]
        many = "rank_n" if all(is_fragment(it.path) for it in items) else "menu_level_n"
        return [(t(many, len(items)), lambda: self.ask_levels(items)),
                (t("menu_max_n", len(up)), lambda: self.inv_max_levels(up), bool(up))]

    def inv_delete(self):
        items = [self._inv_items[i] for i in self.inv_t.selected_all() if i in self._inv_items]
        if not items:
            return messagebox.showinfo(TITLE, t("pick_first"))
        if len(items) == 1:
            return self.delete_item(items[0])
        self.delete_items(items)

    def _delete_notes(self, items):
        """What else changes when these items are deleted: attached things are taken apart."""
        gone, back, out_of = {i.id for i in items}, [], []
        for it in items:
            host, inside = self.char.delete_links(it)
            back += [p.name for p in inside if p.id not in gone]
            if host is not None and host.id not in gone:
                out_of.append(t("del_out_of", it.name, host.name))
        return ([t("del_back", ", ".join(back))] if back else []) + (["\n".join(out_of[:6])] if out_of else [])

    def delete_items(self, items):
        """Delete several inventory items in one undoable change, skipping any blocked items."""
        if not items or self.char is None:
            return
        ok, blocked = [], []
        for it in items:
            if self.char.delete_blockers(it):
                blocked.append(it)
            else:
                ok.append(it)
        if not ok:
            return messagebox.showerror(TITLE, t("del_many_none", len(blocked)))
        lines = ["• " + it.name + (" +%d" % it.level if it.level else "") for it in ok[:15]]
        if len(ok) > 15:
            lines.append(t("max_more", len(ok) - 15))
        msg = t("del_many_confirm", len(ok)) + "\n\n" + "\n".join(lines)
        if blocked:
            msg += "\n\n" + t("del_many_skipped", len(blocked))
        msg = "\n\n".join([msg] + self._delete_notes(ok))
        if not messagebox.askyesno(TITLE, msg, safe_default=True):
            return

        def apply():
            for it in ok:
                self.char.remove_item(it)
        self._edit(self.pd, t("del_many_change", len(ok)), apply)

    def inv_max_levels(self, only=None):
        """Upgrade several items to the game's maximum level in one undoable change: the selected rows when two or
        more are selected, otherwise every item the list shows (after search and category). Only items whose
        maximum is known (weapons, mutators, relic fragments) are changed, and levels only go up. `only`: these items (right-click)."""
        sel = self.inv_t.selected_all()
        many = only is not None or len(sel) > 1
        rows = sel if many else list(self.inv_t.tv.get_children())
        items = list(only) if only is not None else [self._inv_items[i] for i in rows if i in self._inv_items]
        todo = [it for it in items if it.levelable and it.max_level and (it.level or 0) < it.max_level]
        unknown = [it for it in items if it.levelable and not it.max_level]
        if not todo:
            return messagebox.showinfo(TITLE, t("max_none"))
        lines = ["• %s: +%d → +%d" % (it.name, it.level or 0, it.max_level) for it in todo[:15]]
        if len(todo) > 15:
            lines.append(t("max_more", len(todo) - 15))
        msg = t("max_confirm_sel" if many else "max_confirm_all", len(todo)) + "\n\n" + "\n".join(lines)
        if unknown:
            msg += "\n\n" + t("max_skipped", len(unknown))
        if not messagebox.askyesno(TITLE, msg):
            return

        def apply():
            for it in todo:
                it.set_level(it.max_level)
        self._edit(self.pd, t("max_change", len(todo)), apply)

    def delete_item(self, it):
        """Delete one inventory item after the safety checks and a confirmation (used by Inventory and Add item)."""
        if it is None:
            return
        why = self.char.delete_blockers(it)
        if why:
            lines = [t("del_why_" + code, detail) if code in ("type", "equipped") else t("del_why_" + code)
                     for code, detail in why]
            return messagebox.showerror(TITLE, t("del_blocked", it.name) + "\n\n" +
                                        "\n".join("• " + x for x in lines))
        qty = it.quantity
        label = "%s ×%d" % (it.name, qty) if it.has_quantity_field and qty else it.name
        if it.level:
            label += " +%d" % it.level
        msg = "\n\n".join([t("del_confirm", label)] + self._delete_notes([it]))
        if not messagebox.askyesno(TITLE, msg, safe_default=True):
            return
        self._edit(self.pd, t("del_change", label), lambda: self.char.remove_item(it))
