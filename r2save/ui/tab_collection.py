"""Collection tab: everything collectable against what the character owns, drawn as a progress dashboard and a
grid of tiles (or a plain list), with where to get each item and whether the current rolls have it."""
from .common import *  # noqa: F401,F403
from .. import collection as coll
from .. import icons, wishlist
from .tiles import Tile, TileGrid



class CollectionTab:
    def _tab_collection(self):
        f = self._frame(t("tab_col"), "collection")
        self._col_items = []
        self._col_view_items = []
        self._col_sel = None          # item shown in the panel on the right
        self._col_marked = set()      # paths of all selected items (Ctrl / Shift + click)
        self._col_stale = True
        self._col_type = None
        self._col_world = None
        k = max(1.0, self.winfo_fpixels("1i") / 96.0)
        self._col_k = k

        # dashboard: overall ring + one card per type (or per world)
        self.col_dash = tk.Canvas(f, height=int(150 * k), bg=theme.BG, highlightthickness=0, bd=0)
        self.col_dash.pack(fill="x")
        self._col_hover_card = None
        self._col_ring = (0, 0, 0)
        self.col_dash.bind("<Configure>", lambda e: self._col_draw_dash())
        self.col_dash.bind("<Button-1>", self._col_dash_click)
        self.col_dash.bind("<Motion>", self._col_dash_motion)
        self.col_dash.bind("<Leave>", lambda e: self._col_set_dash_hover(None))

        # filters
        top = ttk.Frame(f)
        top.pack(fill="x", pady=(6, 6))
        ttk.Label(top, text=t("search")).pack(side="left")
        self.col_q = tk.StringVar()
        col_srch = self.col_srch = SearchEntry(top, self.col_q, width=24, on_change=self._col_fill_view)
        col_srch.pack(side="left", padx=4)
        self.col_q_entry = col_srch.entry
        self.col_missing = tk.BooleanVar(value=False)
        self.col_roll = tk.BooleanVar(value=False)
        ttk.Checkbutton(top, text=t("col_only_missing"), variable=self.col_missing,
                        command=self._col_fill_view).pack(side="left", padx=(12, 0))
        self.col_roll_cb = ttk.Checkbutton(top, text=t("col_only_roll"), variable=self.col_roll,
                                           command=self._col_fill_view)
        self.col_roll_cb.pack(side="left", padx=(10, 0))
        self.col_wish = tk.BooleanVar(value=False)
        self.col_wish_cb = ttk.Checkbutton(top, text=t("wl_filter", 0), variable=self.col_wish,
                                           command=self._col_fill_view)
        self.col_wish_cb.pack(side="left", padx=(10, 0))
        set_tooltip(self.col_wish_cb, t("tip_wl_filter"))
        self.col_view = tk.StringVar(value=settings.get("collection_view") or "tiles")
        self.col_group = tk.StringVar(value="type")
        for val, key in (("list", "col_view_list"), ("tiles", "col_view_tiles")):
            ttk.Radiobutton(top, text=t(key), value=val, variable=self.col_view,
                            command=self._col_switch_view).pack(side="right", padx=(8, 0))
        ttk.Label(top, text="│", style="Muted.TLabel").pack(side="right", padx=(8, 0))
        for val, key in (("world", "col_by_world"), ("type", "col_by_type")):
            ttk.Radiobutton(top, text=t(key), value=val, variable=self.col_group,
                            command=self._col_group_changed).pack(side="right", padx=(8, 0))
        legend = ttk.Frame(f)
        legend.pack(fill="x", pady=(0, 4))
        self.col_count = ttk.Label(legend, text="", style="Muted.TLabel")
        self.col_count.pack(side="right")
        ttk.Label(legend, text=t("col_diamond_hint"), style="Muted.TLabel").pack(side="left")

        body = ttk.Frame(f)
        body.pack(fill="both", expand=True)
        # detail panel on the right (scrollable top, pinned buttons at bottom)
        side = ttk.Frame(body, style="Card.TFrame", width=int(320 * k), padding=(int(4 * k), int(4 * k)))
        side.pack(side="right", fill="y", padx=(8, 0))
        side.pack_propagate(False)
        inner = tk.Frame(side, bg=theme.PANEL)
        inner.pack(fill="both", expand=True, padx=12, pady=10)
        wrap = int(280 * k)
        # buttons first, at the bottom: long texts above must never push them out of the panel
        btns = tk.Frame(inner, bg=theme.PANEL)
        btns.pack(side="bottom", fill="x", pady=(8, 0))
        self.col_add_btn = ttk.Button(btns, text=t("col_add_btn"), style="Panel.Accent.TButton", command=self.col_add)
        self.col_add_btn.pack(fill="x")
        pair = tk.Frame(btns, bg=theme.PANEL)       # one row: in a low window the description needs the room
        pair.pack(fill="x", pady=(6, 0))
        self.col_wish_btn = ttk.Button(pair, text=t("wl_btn_off"), style="Panel.TButton", width=-1,
                                       command=self._col_wish)
        self.col_wish_btn.pack(side="right", padx=(6, 0))
        set_tooltip(self.col_wish_btn, t("tip_wl_btn"))
        self.col_tp_btn = ttk.Button(pair, text=t("col_tp_btn"), style="Panel.TButton", width=-1,
                                     command=self.col_teleport)
        self.col_tp_btn.pack(side="left", fill="x", expand=True)
        self.col_all_btn = ttk.Button(btns, text=t("col_all_btn", 0), style="Panel.TButton", command=self.col_add_all)
        self.col_all_btn.pack(fill="x", pady=(6, 0))
        dwrap = tk.Frame(inner, bg=theme.PANEL)
        dwrap.pack(fill="both", expand=True)
        dc = self._col_dc = tk.Canvas(dwrap, bg=theme.PANEL, highlightthickness=0, bd=0)
        dsb = ttk.Scrollbar(dwrap, orient="vertical", command=dc.yview)
        dc.configure(yscrollcommand=dsb.set)
        dc.pack(side="left", fill="both", expand=True)
        dbody = tk.Frame(dc, bg=theme.PANEL)
        dwin = dc.create_window((0, 0), window=dbody, anchor="nw")

        def _sync_detail(_e=None):
            dc.configure(scrollregion=dc.bbox("all"))
            bb = dc.bbox("all")
            need = bool(bb and bb[3] > dc.winfo_height() + 2)
            if need and not dsb.winfo_manager():
                dsb.pack(side="right", fill="y")
            elif not need and dsb.winfo_manager():
                dsb.pack_forget()
        dbody.bind("<Configure>", _sync_detail)
        dc.bind("<Configure>", lambda e: (dc.itemconfigure(dwin, width=e.width), _sync_detail()))
        bind_wheel(dwrap, lambda e: (dc.yview_scroll(-1 if wheel_delta(e) > 0 else 1, "units"), "break")[1]
                   if dsb.winfo_manager() else None)
        self.col_d_name = tk.Label(dbody, text=t("col_pick"), bg=theme.PANEL, fg=theme.TEXT, font=theme.FONT_B,
                                   wraplength=wrap, justify="left", anchor="w")
        self.col_d_name.pack(fill="x")
        self.col_d_meta = tk.Label(dbody, text="", bg=theme.PANEL, fg=theme.MUTED, font=theme.FONT_SUB,
                                   wraplength=wrap, justify="left", anchor="w")
        self.col_d_meta.pack(fill="x", pady=(2, 8))
        self.col_d_state = tk.Label(dbody, text="", bg=theme.PANEL, fg=theme.TEXT, font=theme.FONT,
                                    justify="left", anchor="w")
        self.col_d_state.pack(fill="x")
        self.col_d_where = tk.Label(dbody, text="", bg=theme.PANEL, fg=theme.TEXT, font=theme.FONT_SUB,
                                    wraplength=wrap, justify="left", anchor="w")
        self.col_d_where.pack(fill="x", pady=(8, 0))
        self.col_d_roll = tk.Label(dbody, text="", bg=theme.PANEL, fg=theme.GOLD, font=theme.FONT_SUB,
                                   wraplength=wrap, justify="left", anchor="w")
        self.col_d_roll.pack(fill="x", pady=(8, 0))

        # views: tiles (canvas) and list (table), only one packed at a time
        self.col_grid = TileGrid(body, self._col_grid_sel, self._col_activate, self._col_menu)
        self.col_list_box = ttk.Frame(body)
        self.col_t = Table(self.col_list_box, [("name", t("col_item")), ("type", t("col_type_s")),
                                               ("world", t("col_world")), ("state", t("col_state")),
                                               ("roll", t("col_in_roll"))], [280, 120, 190, 110, 230], multi=True)
        self.col_t.pack(fill="both", expand=True)
        self.col_t.tv.bind("<<TreeviewSelect>>", self._col_list_sel)
        self.col_t.on_activate(self._col_activate)
        self.col_t.on_menu(self._col_menu)
        self._col_switch_view(save=False)
        self._col_show_detail(None)

    # --- data ---------------------------------------------------------------------------------------------------

    def fill_collection(self):
        """Rebuild from the character and the rolled worlds (after load / edits); cheap enough (~0.3 s)."""
        if self.char is None:
            self._col_items = []
        else:
            self._col_items = coll.build(self.char, self.ws.worlds() if self.ws is not None else ())
        self._col_stale = False
        if self.ws is None:
            self.col_roll.set(False)
            self.col_roll_cb.state(["disabled"])
        else:
            self.col_roll_cb.state(["!disabled"])
        # keep the selected item selected (e.g. right after adding it)
        if self._col_sel is not None:
            path = self._col_sel.path.lower()
            self._col_sel = next((it for it in self._col_items if it.path.lower() == path), None)
        who = (self.main_doc.path, self.char.slot) if self.char is not None and self.main_doc is not None else None
        if who != getattr(self, "_col_grown", None) and who is not None and anim.enabled():
            self._col_grown, self._col_grow = who, 0.0              # the ring and the bars fill up once per character

            def step(p):
                self._col_grow = p
                self._col_draw_dash()
            anim.when_seen(self.col_dash, lambda: anim.animate(self.col_dash, 700, step))
        self._col_draw_dash()
        self._col_fill_view()

    def _col_label(self, typ):
        return t("ctype_" + typ)

    def _col_filtered(self):
        q = self.col_q.get().strip().lower()
        out = []
        for it in self._col_items:
            if self._col_type and it.type != self._col_type:
                continue
            if self._col_world and it.world != self._col_world:
                continue
            if self.col_missing.get() and it.owned:
                continue
            if self.col_roll.get() and not it.hits:
                continue
            if self.col_wish.get() and it.path.lower() not in self._wishes:
                continue
            if q and q not in (it.name + " " + db().english_name(it.e)).lower():   # names only, not the hints
                continue
            out.append(it)
        return out

    def _col_fill_view(self):
        self._wishes = wishlist.paths()
        self.col_wish_cb.config(text=t("wl_filter", len(self._wishes)))
        self._col_view_items = self._col_filtered()
        n_miss = sum(1 for it in self._col_view_items if not it.owned)
        self.col_count.config(text=t("wl_empty") if self.col_wish.get() and not self._wishes else
                              t("col_count", len(self._col_view_items), n_miss))
        n_add = len(self._col_addable(self._col_view_items))
        can_write = self.pd is not None and not self.pd.read_only
        self.col_all_btn.config(text=t("col_all_btn", n_add))
        self.col_all_btn.state(["!disabled" if (n_add and can_write) else "disabled"])
        vis = {it.path.lower() for it in self._col_view_items}
        self._col_marked &= vis
        if self._col_sel is not None and self._col_sel.path.lower() not in vis:
            self._col_sel = None
        if self._col_sel is None and self._col_view_items:              # never an empty panel
            self._col_sel = self._col_view_items[0]
            self._col_marked = {self._col_sel.path.lower()}
        if self.col_view.get() == "tiles":
            self._col_draw_tiles()
        else:
            self._col_fill_list()
        self._col_show_detail(self._col_sel)

    # --- dashboard ----------------------------------------------------------------------------------------------

    def _col_groups(self):
        if self.col_group.get() == "world":
            return [(w, w, h, n) for w, (h, n) in coll.summary(self._col_items, key=lambda it: it.world).items()]
        return [(ty, self._col_label(ty), h, n) for ty, (h, n) in coll.summary(self._col_items).items()]

    def _col_draw_dash(self):
        c, k = self.col_dash, self._col_k
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 50:
            return
        have = sum(it.owned for it in self._col_items)
        total = len(self._col_items) or 1
        pct = have * 100.0 / total
        grow = getattr(self, "_col_grow", 1.0)
        # ring
        r, th = 54 * k, 11 * k
        cx, cy = 72 * k, h / 2
        self._col_ring = (cx, cy, r + th / 2)
        c.create_oval(cx - r, cy - r, cx + r, cy + r, outline=theme.PANEL2, width=th)
        if have:
            c.create_arc(cx - r, cy - r, cx + r, cy + r, start=90, extent=-359.9 * have / total * grow, style="arc",
                         outline=theme.RED_HI, width=th)
        c.create_text(cx, cy - 7 * k, text="%d%%" % round(pct * grow), fill=theme.RED_GLOW, font=(theme.FONT_H[0], 18, "bold"))
        c.create_text(cx, cy + 16 * k, text="%d / %d" % (have, len(self._col_items)), fill=theme.MUTED,
                      font=theme.FONT_SUB)
        # cards
        groups = self._col_groups()
        self._col_cards = []
        x0 = cx + r + 26 * k
        cols = 6 if len(groups) > 10 else 5
        rows = max(1, (len(groups) + cols - 1) // cols)
        gap = 8 * k
        cw = max(80 * k, (w - x0 - gap * (cols - 1) - 2) / cols)
        ch = max(36 * k, (h - gap * (rows - 1) - 6 * k) / rows)
        active = self._col_world if self.col_group.get() == "world" else self._col_type
        for i, (key, label, gh, gn) in enumerate(groups):
            col, row = i % cols, i // cols
            x, y = x0 + col * (cw + gap), 3 * k + row * (ch + gap)
            sel = key == active
            hov = key == self._col_hover_card
            fill = theme.PANEL2 if sel else (theme.RAISED if hov else theme.PANEL)
            outline = theme.RED_HI if sel else (theme.DIM if hov else theme.PANEL2)
            theme.rounded(c, x, y, x + cw, y + ch, fill=fill, outline=outline, width=2 if sel else 1)
            room = max(24 * k, cw - 66 * k)
            c.create_text(x + 10 * k, y + 7 * k, text=TileGrid._fit(self, label, theme.FONT_B, room),
                          anchor="nw", fill=theme.TEXT, font=theme.FONT_B)
            c.create_text(x + cw - 10 * k, y + 8 * k, text="%d/%d" % (gh, gn), anchor="ne",
                          fill=theme.GOLD if gh == gn else theme.MUTED, font=theme.FONT_SUB)
            by = y + ch - 11 * k
            c.create_rectangle(x + 10 * k, by, x + cw - 10 * k, by + 4 * k, fill=theme.BG, outline="")
            if gn:
                c.create_rectangle(x + 10 * k, by, x + 10 * k + (cw - 20 * k) * gh / gn * grow, by + 4 * k,
                                   fill=theme.RED_HI, outline="")
            self._col_cards.append((x, y, x + cw, y + ch, key))

    def _col_set_dash_hover(self, key):
        if key != self._col_hover_card:
            self._col_hover_card = key
            self._col_draw_dash()

    def _col_dash_motion(self, e):
        hit = None
        for x1, y1, x2, y2, key in getattr(self, "_col_cards", []):
            if x1 <= e.x <= x2 and y1 <= e.y <= y2:
                hit = key
                break
        cx, cy, rr = self._col_ring
        on_ring = (e.x - cx) ** 2 + (e.y - cy) ** 2 <= rr ** 2 and (self._col_type or self._col_world)
        self.col_dash.configure(cursor="hand2" if (hit is not None or on_ring) else "")
        self._col_set_dash_hover(hit)

    def _col_dash_click(self, e):
        cx, cy, rr = self._col_ring
        if (e.x - cx) ** 2 + (e.y - cy) ** 2 <= rr ** 2:
            if self._col_type or self._col_world:
                self._col_type = self._col_world = None
                self._col_draw_dash()
                self._col_fill_view()
            return
        for x1, y1, x2, y2, key in getattr(self, "_col_cards", []):
            if x1 <= e.x <= x2 and y1 <= e.y <= y2:
                if self.col_group.get() == "world":
                    self._col_world = None if self._col_world == key else key
                else:
                    self._col_type = None if self._col_type == key else key
                self._col_draw_dash()
                self._col_fill_view()
                anim.flash_box(self.col_dash, x1, y1, x2, y2, theme.PANEL2)
                return

    def _col_group_changed(self):
        self._col_type = self._col_world = None
        self._col_draw_dash()
        self._col_fill_view()

    # --- tiles --------------------------------------------------------------------------------------------------

    def _col_draw_tiles(self):
        if self.col_view.get() != "tiles":
            return
        levels = self.owned_levels() if self.char is not None else {}

        def sub(it):
            lvl = levels.get(it.path.lower())
            return self._col_label(it.type) + (" · " + lvl if lvl else "")
        self.col_grid.set_items(
            [Tile(it.name, sub(it), icons.kind_of(it.e), it.owned, bool(it.hits), bright=it.owned,
                  star=it.path.lower() in self._wishes, id=it.path)
             for it in self._col_view_items],
            key=(self._col_type, self._col_world, self.col_q.get(), self.col_missing.get(), self.col_roll.get(),
                 self.col_wish.get()))
        self.col_grid.select(self._col_marked_rows())

    def _col_marked_rows(self):
        return [i for i, it in enumerate(self._col_view_items) if it.path.lower() in self._col_marked]

    def _col_grid_sel(self, rows, focus):
        items = self._col_view_items
        self._col_marked = {items[i].path.lower() for i in rows}
        self._col_sel = items[focus] if focus is not None else None
        self._col_show_detail(self._col_sel)

    def _col_activate(self):
        """Double-click / Enter: add missing item, or jump to Inventory for owned items."""
        many = self._col_selected()
        if len(many) > 1:
            return self.col_add()
        it = self._col_sel
        if it is None:
            return
        if it.owned:
            if it.type == "trait":
                self.show_in_traits(it.path)
            else:
                self.show_in_inventory(it.path)
        else:
            self.col_add()

    def _col_menu(self):
        many = self._col_selected()
        if len(many) > 1:
            n = len(self._col_addable(many))
            return [(t("add_selected_n", n), self.col_add, bool(n))] + self.level_menu(x.path for x in many) + (
                self.wish_menu([x.path for x in many])) + [
                    None,
                    (t("menu_copy_names"), lambda: self.copy_text("\n".join(x.name for x in many)))]
        it = self._col_sel
        if it is None:
            return []
        out = [(t("col_add_btn"), self.col_add, bool(self._col_addable([it])))] + self.level_menu([it.path])
        if it.owned and it.type != "trait":
            inv_it = self.char.find_item(it.path) if self.char is not None else None
            out.append((t("menu_mine"), lambda p=it.path: self.show_in_inventory(p)))
            if inv_it is not None:
                out.append((t("remove_selected"), lambda x=inv_it: self.delete_item(x)))
        out += [(t("col_tp_btn"), self.col_teleport, bool(it.hits))] + self.wish_menu([it.path]) + [
                None,
                (t("menu_where"), lambda: self.show_where(it.name, it.note), bool(it.note)),
                (t("menu_copy_name"), lambda: self.copy_text(it.name)),
                (t("menu_copy_path"), lambda: self.copy_text(it.path))]
        return out

    # --- selection helpers --------------------------------------------------------------------------------------

    def _col_selected(self):
        """Selected items the current filters show, in display order."""
        return [it for it in self._col_view_items if it.path.lower() in self._col_marked]

    @staticmethod
    def _col_addable(items):
        return [it for it in items if not it.owned and it.addable]

    def in_collection(self, path):
        e = db().by_path.get((path or "").lower())
        if e is None or e.get("Type") not in coll.TYPES or e.get("Disabled"):
            return False
        return e["Type"] != "trait" or trait_kind(e["ProfileId"]) in ("trait", "archetype_trait")

    def show_in_collection(self, path):
        """Open the Collection tab on one item (from the right-click menus of the other tabs)."""
        if self.prof is None:
            return
        self.col_missing.set(False)
        self.col_roll.set(False)
        self.col_wish.set(False)
        self._col_type = self._col_world = None
        self.col_srch.set("")
        self.nb.select(TAB_COL)
        self.update_idletasks()
        if getattr(self, "_col_stale", True) or TAB_COL in getattr(self, "_stale", set()):
            self._stale.discard(TAB_COL)
            self.fill_collection()
        else:
            self._col_draw_dash()
            self._col_fill_view()
        key = (path or "").lower()
        i = next((n for n, x in enumerate(self._col_view_items) if x.path.lower() == key), None)
        if i is None:
            return
        self._col_sel = self._col_view_items[i]
        self._col_marked = {key}
        self._col_show_detail(self._col_sel)
        if self.col_view.get() == "tiles":
            self.col_grid.select({i}, see=True)
        else:
            self.after_idle(lambda: self.col_t.select(i))

    # --- list ---------------------------------------------------------------------------------------------------

    def _col_fill_list(self):
        tbl = self.col_t
        tbl.clear()
        for i, it in enumerate(self._col_view_items):
            roll = ""
            if it.hits:
                h = it.hits[0]
                roll = "%s · %s" % (self._world_name(h.world), h.entry.where or h.entry.name)
            tbl.add(i, (("★ " if it.path.lower() in self._wishes else "") + it.name, self._col_label(it.type), it.world, t("owned") if it.owned else t("missing"), roll),
                    tags=("muted",) if it.owned else (("miss",) if it.hits else ()))
        for i in self._col_marked_rows()[:1]:
            tbl.select(i)

    def _col_list_sel(self, _e=None):
        sel = self.col_t.selected()
        if sel is None:
            return
        try:
            self._col_sel = self._col_view_items[int(sel)]
        except (IndexError, ValueError):
            return
        self._col_marked = {self._col_view_items[int(i)].path.lower() for i in self.col_t.selected_all()}
        self._col_show_detail(self._col_sel)

    def _col_switch_view(self, save=True):
        if self.col_view.get() == "tiles":
            self.col_list_box.pack_forget()
            self.col_grid.pack(side="left", fill="both", expand=True)
        else:
            self.col_grid.pack_forget()
            self.col_list_box.pack(side="left", fill="both", expand=True)
        if save:
            settings.set("collection_view", self.col_view.get())
            self._col_fill_view()

    # --- details and actions ------------------------------------------------------------------------------------

    def _col_show_detail(self, it):
        can_write = self.pd is not None and not self.pd.read_only
        many = self._col_selected()
        wish = self.wish_menu([x.path for x in many] or ([it.path] if it is not None else []))
        self.col_wish_btn.config(text=t("wl_btn_on" if wish and wish[0][0] == t("wl_remove") else "wl_btn_off"))
        self.col_wish_btn.state(["!disabled" if wish and wish[0][2] else "disabled"])
        if len(many) > 1:
            n = len(self._col_addable(many))
            self.col_d_name.config(text=t("col_n_selected", len(many)))
            self.col_d_meta.config(text=t("col_n_addable", n))
            for lbl in (self.col_d_state, self.col_d_where, self.col_d_roll):
                lbl.config(text="")
            self.col_add_btn.config(text=t("add_selected_n", n))
            self.col_add_btn.state(["!disabled" if (n and can_write) else "disabled"])
            self.col_tp_btn.state(["disabled"])
            return
        self.col_add_btn.config(text=t("col_add_btn"))
        if it is None:
            self.col_d_name.config(text=t("col_pick"))
            for lbl in (self.col_d_meta, self.col_d_state, self.col_d_where, self.col_d_roll):
                lbl.config(text="")
            self.col_add_btn.state(["disabled"])
            self.col_tp_btn.state(["disabled"])
            return
        self.col_d_name.config(text=it.name)
        self.col_d_meta.config(text="%s · %s" % (self._col_label(it.type), it.world))
        state_txt = t("owned") if it.owned else t("missing")
        if it.owned and self.char is not None:
            lvl = self.owned_levels().get(it.path.lower())
            if lvl:
                state_txt += " · " + lvl
        self.col_d_state.config(text=state_txt, fg=theme.MUTED if it.owned else theme.GOLD)
        self.col_d_where.config(text=t("where_get", it.note) if it.note else "")
        if it.hits:
            lines = ["%s · %s%s" % (self._world_name(h.world), h.entry.name,
                                    (" — " + h.entry.where) if h.entry.where and h.entry.where != h.entry.name else "")
                     for h in it.hits[:6]]
            self.col_d_roll.config(text=t("col_roll_hdr") + "\n" + "\n".join("◆ " + l for l in lines))
        else:
            self.col_d_roll.config(text="")
        if hasattr(self, "_col_dc"):
            self._col_dc.yview_moveto(0)
        can_add = not it.owned and it.addable and can_write
        self.col_add_btn.state(["!disabled"] if can_add else ["disabled"])
        self.col_tp_btn.state(["!disabled"] if it.hits else ["disabled"])

    # --- wish list ------------------------------------------------------------------------------------------------

    def wish_menu(self, paths):
        """The menu entry that puts these items on the wish list, or takes them off when all of them are on it."""
        paths = [p for p in paths if self.in_collection(p)]
        if not paths:
            return []
        on = wishlist.paths()
        if all(p.lower() in on for p in paths):
            return [(t("wl_remove"), lambda: self.set_wish(paths, False), True)]
        owned = self._owned_paths()
        new = [p for p in paths if p.lower() not in on and p.lower() not in owned]
        return [(t("wl_add"), lambda: self.set_wish(new, True), bool(new))]

    def set_wish(self, paths, on):
        try:
            wishlist.change(paths, on)
        except OSError as e:
            return messagebox.showerror(TITLE, t("wl_no_write", e))
        names = [db().name_for_path(p) or p for p in paths]
        text = t("wl_added" if on else "wl_removed", ", ".join(names[:3]) + (" …" if len(names) > 3 else ""))
        self.set_status(text, dirty=self.dirty)
        self.toast(text, ok=on)
        if self._col_items:
            self._col_fill_view()
        self._an_refilter()
        self._mini_fill()

    def _col_wish(self):
        many = self._col_selected() or ([self._col_sel] if self._col_sel is not None else [])
        entry = self.wish_menu([x.path for x in many])
        if entry and entry[0][2]:
            entry[0][1]()

    def col_add_all(self):
        """Add everything the current filters show that is missing and can be added."""
        self.add_many([it.e for it in self._col_addable(self._col_view_items)])

    def col_add(self):
        many = self._col_selected()
        if len(many) > 1:
            return self.add_many([it.e for it in self._col_addable(many)])
        it = self._col_sel
        if it is None or it.owned or not it.addable or self.char is None:
            return
        name, path, ch = it.name, it.path, self.char
        if it.type == "trait":
            arch = archetype_trait_of(path)
            if arch is not None:
                a = next((x for x in ch.archetypes() if x.name.lower() == arch.lower()), None)
                if (a is None or (a.level or 0) < 10) and not messagebox.askyesno(
                        TITLE, t("tr_add_arch_confirm", name, archetype_label(arch))):
                    return
            elif not messagebox.askyesno(TITLE, t("tr_add_confirm", name)):
                return
            self._edit(self.pd, t("tr_added", name), lambda: ch.add_trait(path))
            return
        world = it.world_key
        if world.startswith("World_DLC") and not getattr(self, "_dlc_ok", False):
            if not messagebox.askyesno(TITLE, t("dlc_confirm", name, world_label(world))):
                return
            self._dlc_ok = True
        inst, has_qty = ADD_RULES[it.type]
        self._edit(self.pd, t("added", name), lambda: ch.add_item(path, 1 if has_qty else None, inst))

    def col_teleport(self):
        it = self._col_sel
        if it is None or not it.hits:
            return
        if len(it.hits) == 1:
            h = it.hits[0]
            return self._teleport_to_entry(h.world_slot, h.entry)
        entries = []
        for h in it.hits:
            lbl = "%s · %s" % (self._world_name(h.world), h.entry.where or h.entry.name)
            entries.append((lbl, lambda hit=h: self._teleport_to_entry(hit.world_slot, hit.entry)))
        b = self.col_tp_btn
        self._col_tp_menu = popup(b, entries, b.winfo_rootx(), b.winfo_rooty(), getattr(self, "_col_tp_menu", None))
