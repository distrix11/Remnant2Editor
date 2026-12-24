"""Collection tab: everything collectable against what the character owns, drawn as a progress dashboard and a
grid of tiles (or a plain list), with where to get each item and whether the current rolls have it."""
from .common import *  # noqa: F401,F403
from .. import collection as coll

TILE_W, TILE_H, GAP = 178, 52, 8         # at 100 % display scaling


class CollectionTab:
    def _tab_collection(self):
        f = self._frame(t("tab_col"), "collection")
        self._col_items = []
        self._col_view_items = []
        self._col_sel = None          # item shown in the panel on the right
        self._col_marked = set()      # paths of all selected items (Ctrl / Shift + click)
        self._col_anchor = None
        self._col_menu_w = None
        self._col_stale = True
        self._col_type = None
        self._col_world = None
        k = max(1.0, self.winfo_fpixels("1i") / 96.0)
        self._col_k = k

        # dashboard: overall ring + one card per type (or per world)
        self.col_dash = tk.Canvas(f, height=int(150 * k), bg=theme.BG, highlightthickness=0, bd=0)
        self.col_dash.pack(fill="x")
        self.col_dash.bind("<Configure>", lambda e: self._col_draw_dash())
        self.col_dash.bind("<Button-1>", self._col_dash_click)

        # filters
        top = ttk.Frame(f)
        top.pack(fill="x", pady=(6, 6))
        ttk.Label(top, text=t("search")).pack(side="left")
        self.col_q = tk.StringVar()
        self.col_q_entry = ttk.Entry(top, textvariable=self.col_q, width=24)
        self.col_q_entry.pack(side="left", padx=4)
        self.col_q.trace_add("write", lambda *a: self._col_fill_view())
        self.col_missing = tk.BooleanVar(value=False)
        self.col_roll = tk.BooleanVar(value=False)
        ttk.Checkbutton(top, text=t("col_only_missing"), variable=self.col_missing,
                        command=self._col_fill_view).pack(side="left", padx=(12, 0))
        ttk.Checkbutton(top, text=t("col_only_roll"), variable=self.col_roll,
                        command=self._col_fill_view).pack(side="left", padx=(10, 0))
        self.col_count = ttk.Label(top, text="", style="Muted.TLabel")
        self.col_view = tk.StringVar(value=settings.get("collection_view") or "tiles")
        self.col_group = tk.StringVar(value="type")
        for val, key in (("list", "col_view_list"), ("tiles", "col_view_tiles")):
            ttk.Radiobutton(top, text=t(key), value=val, variable=self.col_view,
                            command=self._col_switch_view).pack(side="right", padx=(8, 0))
        ttk.Label(top, text="│", style="Muted.TLabel").pack(side="right", padx=(8, 0))
        for val, key in (("world", "col_by_world"), ("type", "col_by_type")):
            ttk.Radiobutton(top, text=t(key), value=val, variable=self.col_group,
                            command=self._col_group_changed).pack(side="right", padx=(8, 0))
        self.col_count.pack(side="left", padx=12)       # last: in a narrow window it gives way to the switches

        body = ttk.Frame(f)
        body.pack(fill="both", expand=True)
        # detail panel on the right
        side = ttk.Frame(body, style="Card.TFrame", width=int(320 * k), padding=(int(4 * k), int(4 * k)))
        side.pack(side="right", fill="y", padx=(8, 0))
        side.pack_propagate(False)
        inner = tk.Frame(side, bg=theme.PANEL)
        inner.pack(fill="both", expand=True, padx=12, pady=10)
        wrap = int(290 * k)
        # buttons first, at the bottom: long texts above must never push them out of the panel
        btns = tk.Frame(inner, bg=theme.PANEL)
        btns.pack(side="bottom", fill="x")
        self.col_add_btn = ttk.Button(btns, text=t("col_add_btn"), style="Panel.Accent.TButton", command=self.col_add)
        self.col_add_btn.pack(fill="x")
        self.col_tp_btn = ttk.Button(btns, text=t("col_tp_btn"), style="Panel.TButton",
                                     command=self.col_teleport)
        self.col_tp_btn.pack(fill="x", pady=(6, 0))
        self.col_all_btn = ttk.Button(btns, text=t("col_all_btn", 0), style="Panel.TButton", command=self.col_add_all)
        self.col_all_btn.pack(fill="x", pady=(6, 0))
        self.col_d_name = tk.Label(inner, text=t("col_pick"), bg=theme.PANEL, fg=theme.TEXT, font=theme.FONT_B,
                                   wraplength=wrap, justify="left", anchor="w")
        self.col_d_name.pack(fill="x")
        self.col_d_meta = tk.Label(inner, text="", bg=theme.PANEL, fg=theme.MUTED, font=theme.FONT_SUB,
                                   wraplength=wrap, justify="left", anchor="w")
        self.col_d_meta.pack(fill="x", pady=(2, 8))
        self.col_d_state = tk.Label(inner, text="", bg=theme.PANEL, fg=theme.TEXT, font=theme.FONT,
                                    justify="left", anchor="w")
        self.col_d_state.pack(fill="x")
        self.col_d_where = tk.Label(inner, text="", bg=theme.PANEL, fg=theme.TEXT, font=theme.FONT_SUB,
                                    wraplength=wrap, justify="left", anchor="w")
        self.col_d_where.pack(fill="x", pady=(8, 0))
        self.col_d_roll = tk.Label(inner, text="", bg=theme.PANEL, fg=theme.GOLD, font=theme.FONT_SUB,
                                   wraplength=wrap, justify="left", anchor="w")
        self.col_d_roll.pack(fill="x", pady=(8, 0))

        # views: tiles (canvas) and list (table), only one packed at a time
        self.col_tiles_box = ttk.Frame(body)
        self.col_canvas = tk.Canvas(self.col_tiles_box, bg=theme.PANEL, highlightthickness=0, bd=0)
        sb = ttk.Scrollbar(self.col_tiles_box, orient="vertical", command=self.col_canvas.yview)
        self.col_canvas.configure(yscrollcommand=sb.set)
        self.col_canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.col_canvas.bind("<Configure>", lambda e: self._col_draw_tiles())
        self.col_canvas.bind("<Button-1>", self._col_tile_click)
        self.col_canvas.bind("<Double-1>", lambda e: self.col_add() if not e.state & 0x5 else None)
        self.col_canvas.bind("<Button-3>", self._col_tile_menu)
        self.col_canvas.bind("<Enter>", lambda e: self.col_canvas.bind_all("<MouseWheel>", self._col_wheel))
        self.col_canvas.bind("<Leave>", lambda e: self.col_canvas.unbind_all("<MouseWheel>"))
        self.col_list_box = ttk.Frame(body)
        self.col_t = Table(self.col_list_box, [("name", t("col_item")), ("type", t("col_type_s")),
                                               ("world", t("col_world")), ("state", t("col_state")),
                                               ("roll", t("col_in_roll"))], [280, 120, 190, 110, 230], multi=True)
        self.col_t.pack(fill="both", expand=True)
        self.col_t.tv.bind("<<TreeviewSelect>>", self._col_list_sel)
        self.col_t.tv.bind("<Double-1>", lambda e: self.col_add())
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
        # keep the selected item selected (e.g. right after adding it)
        if self._col_sel is not None:
            path = self._col_sel.path.lower()
            self._col_sel = next((it for it in self._col_items if it.path.lower() == path), None)
        self._col_draw_dash()
        self._col_fill_view()
        self._col_show_detail(self._col_sel)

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
            if q and q not in (it.name + " " + db().english_name(it.e)).lower():   # names only, not the hints
                continue
            out.append(it)
        return out

    def _col_fill_view(self):
        self._col_view_items = self._col_filtered()
        n_miss = sum(1 for it in self._col_view_items if not it.owned)
        self.col_count.config(text=t("col_count", len(self._col_view_items), n_miss))
        n_add = len(self._col_addable(self._col_view_items))
        self.col_all_btn.config(text=t("col_all_btn", n_add))
        self.col_all_btn.state(["!disabled" if n_add else "disabled"])
        if self.col_view.get() == "tiles":
            self._col_draw_tiles()
        else:
            self._col_fill_list()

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
        # ring
        r, th = 54 * k, 11 * k
        cx, cy = 72 * k, h / 2
        c.create_oval(cx - r, cy - r, cx + r, cy + r, outline=theme.PANEL2, width=th)
        if have:
            c.create_arc(cx - r, cy - r, cx + r, cy + r, start=90, extent=-359.9 * have / total, style="arc",
                         outline=theme.RED_HI, width=th)
        c.create_text(cx, cy - 7 * k, text="%d%%" % round(pct), fill=theme.RED_GLOW, font=(theme.FONT_H[0], 18, "bold"))
        c.create_text(cx, cy + 16 * k, text="%d / %d" % (have, len(self._col_items)), fill=theme.MUTED,
                      font=theme.FONT_SUB)
        # cards
        groups = self._col_groups()
        self._col_cards = []
        x0 = cx + r + 26 * k
        cols = 5
        rows = max(1, (len(groups) + cols - 1) // cols)
        gap = 8 * k
        cw = (w - x0 - gap * (cols - 1) - 2) / cols
        ch = (h - gap * (rows - 1) - 6 * k) / rows
        active = self._col_world if self.col_group.get() == "world" else self._col_type
        for i, (key, label, gh, gn) in enumerate(groups):
            col, row = i % cols, i // cols
            x, y = x0 + col * (cw + gap), 3 * k + row * (ch + gap)
            sel = key == active
            theme.rounded(c, x, y, x + cw, y + ch, fill=theme.PANEL2 if sel else theme.PANEL,
                          outline=theme.RED_HI if sel else theme.PANEL2, width=2 if sel else 1)
            c.create_text(x + 10 * k, y + 8 * k, text=label, anchor="nw", fill=theme.TEXT, font=theme.FONT_B,
                          width=cw - 70 * k)
            c.create_text(x + cw - 10 * k, y + 8 * k, text="%d/%d" % (gh, gn), anchor="ne",
                          fill=theme.GOLD if gh == gn else theme.MUTED, font=theme.FONT_SUB)
            by = y + ch - 12 * k
            c.create_rectangle(x + 10 * k, by, x + cw - 10 * k, by + 4 * k, fill=theme.BG, outline="")
            if gn:
                c.create_rectangle(x + 10 * k, by, x + 10 * k + (cw - 20 * k) * gh / gn, by + 4 * k,
                                   fill=theme.RED_HI, outline="")
            self._col_cards.append((x, y, x + cw, y + ch, key))

    def _col_dash_click(self, e):
        for x1, y1, x2, y2, key in getattr(self, "_col_cards", []):
            if x1 <= e.x <= x2 and y1 <= e.y <= y2:
                if self.col_group.get() == "world":
                    self._col_world = None if self._col_world == key else key
                else:
                    self._col_type = None if self._col_type == key else key
                self._col_draw_dash()
                self._col_fill_view()
                return

    def _col_group_changed(self):
        self._col_type = self._col_world = None
        self._col_draw_dash()
        self._col_fill_view()

    # --- tiles --------------------------------------------------------------------------------------------------

    def _col_draw_tiles(self):
        if self.col_view.get() != "tiles":
            return
        c, k = self.col_canvas, self._col_k
        c.delete("all")
        w = c.winfo_width()
        if w < 50:
            return
        tw, th, gap = TILE_W * k, TILE_H * k, GAP * k
        cols = max(1, int((w - gap) // (tw + gap)))
        tw = (w - gap * (cols + 1)) / cols                       # stretch tiles to fill the row
        self._col_tiles = []
        for i, it in enumerate(self._col_view_items):
            col, row = i % cols, i // cols
            x, y = gap + col * (tw + gap), gap + row * (th + gap)
            sel = it is self._col_sel or it.path.lower() in self._col_marked
            if it.owned:
                fill, outline, fg = theme.PANEL2, theme.PANEL2, theme.TEXT
            else:
                fill, outline, fg = theme.BG, theme.BORDER, theme.MUTED
            if sel:
                fill, outline, fg = theme.SEL, theme.RED_HI, theme.TEXT
            theme.rounded(c, x, y, x + tw, y + th, fill=fill, outline=outline)
            name = it.name if len(it.name) <= 34 else it.name[:33] + "…"
            c.create_text(x + 10 * k, y + 8 * k, text=name, anchor="nw", fill=fg, font=theme.FONT,
                          width=tw - 34 * k)
            c.create_text(x + 10 * k, y + th - 6 * k, text=self._col_label(it.type), anchor="sw",
                          fill=theme.DIM if not it.owned and not sel else theme.MUTED, font=theme.FONT_SUB)
            if it.owned:
                c.create_text(x + tw - 9 * k, y + 7 * k, text="✓", anchor="ne", fill=theme.MUTED, font=theme.FONT_B)
            elif it.hits:
                # can be picked up in a world rolled right now
                mx, my, s = x + tw - 14 * k, y + 14 * k, 5 * k
                c.create_polygon(mx, my - s, mx + s, my, mx, my + s, mx - s, my, fill=theme.GOLD, outline="")
            self._col_tiles.append((x, y, x + tw, y + th, it))
        rows = (len(self._col_view_items) + cols - 1) // cols
        c.configure(scrollregion=(0, 0, w, gap + rows * (th + gap)))

    def _col_tile_at(self, e):
        c = self.col_canvas
        x, y = c.canvasx(e.x), c.canvasy(e.y)
        for i, (x1, y1, x2, y2, _it) in enumerate(getattr(self, "_col_tiles", [])):
            if x1 <= x <= x2 and y1 <= y <= y2:
                return i
        return None

    def _col_tile_click(self, e):
        """Click selects a tile, Ctrl+click adds or removes one, Shift+click selects up to it."""
        i = self._col_tile_at(e)
        if i is None:
            return
        items = self._col_view_items
        it, key = items[i], items[i].path.lower()
        a = next((n for n, x in enumerate(items) if x.path.lower() == self._col_anchor), None)
        if e.state & 0x1 and a is not None:
            self._col_marked = {x.path.lower() for x in items[min(a, i):max(a, i) + 1]}
        elif e.state & 0x4:
            self._col_marked ^= {key}
            self._col_anchor = key
            if key not in self._col_marked:
                it = next((x for x in items if x.path.lower() in self._col_marked), None)
        else:
            self._col_marked, self._col_anchor = {key}, key
        self._col_sel = it
        self._col_draw_tiles()
        self._col_show_detail(it)

    def _col_tile_menu(self, e):
        i = self._col_tile_at(e)
        if i is None:
            return
        it = self._col_view_items[i]
        if it.path.lower() not in self._col_marked:
            self._col_marked, self._col_anchor, self._col_sel = {it.path.lower()}, it.path.lower(), it
            self._col_draw_tiles()
            self._col_show_detail(it)
        self._col_menu_w = popup(self.col_canvas, self._col_menu(), e.x_root, e.y_root, self._col_menu_w)

    def _col_menu(self):
        many = self._col_selected()
        if len(many) > 1:
            n = len(self._col_addable(many))
            return [(t("add_selected_n", n), self.col_add, bool(n)), None,
                    (t("menu_copy_names"), lambda: self.copy_text("\n".join(x.name for x in many)))]
        it = self._col_sel
        if it is None:
            return []
        return [(t("col_add_btn"), self.col_add, bool(self._col_addable([it]))),
                (t("col_tp_btn"), self.col_teleport, bool(it.hits)), None,
                (t("menu_where"), lambda: self.show_where(it.name, it.note), bool(it.note)),
                (t("menu_copy_name"), lambda: self.copy_text(it.name)),
                (t("menu_copy_path"), lambda: self.copy_text(it.path))]

    # --- selection helpers --------------------------------------------------------------------------------------

    def _col_selected(self):
        """Selected items the current filters show, in display order."""
        return [it for it in self._col_view_items if it.path.lower() in self._col_marked]

    @staticmethod
    def _col_addable(items):
        return [it for it in items if not it.owned and it.addable]

    def in_collection(self, path):
        e = db().by_path.get((path or "").lower())
        if e is None or e.get("Type") not in coll.TYPES:
            return False
        return e["Type"] != "trait" or trait_kind(e["ProfileId"]) in ("trait", "archetype_trait")

    def show_in_collection(self, path):
        """Open the Collection tab on one item (from the right-click menus of the other tabs)."""
        self.col_missing.set(False)
        self.col_roll.set(False)
        self._col_type = self._col_world = None
        self.col_q.set("")
        self.nb.select(TAB_COL)
        self.update_idletasks()
        self.fill_collection()
        key = (path or "").lower()
        i = next((n for n, x in enumerate(self._col_view_items) if x.path.lower() == key), None)
        if i is None:
            return
        self._col_sel = self._col_view_items[i]
        self._col_marked, self._col_anchor = {key}, key
        self._col_show_detail(self._col_sel)
        if self.col_view.get() == "tiles":
            self._col_draw_tiles()
            total = float(str(self.col_canvas.cget("scrollregion")).split()[3])
            self.col_canvas.yview_moveto(max(0.0, (self._col_tiles[i][1] - 60 * self._col_k) / total))
        else:
            self.after_idle(lambda: self.col_t.select(i))

    def _col_wheel(self, e):
        self.col_canvas.yview_scroll(int(-e.delta / 120) * 3, "units")

    # --- list ---------------------------------------------------------------------------------------------------

    def _col_fill_list(self):
        tbl = self.col_t
        tbl.clear()
        for i, it in enumerate(self._col_view_items):
            roll = ""
            if it.hits:
                h = it.hits[0]
                roll = "%s · %s" % (self._world_name(h.world), h.entry.where or h.entry.name)
            tbl.add(i, (it.name, self._col_label(it.type), it.world, t("owned") if it.owned else t("missing"), roll),
                    tags=("muted",) if it.owned else (("miss",) if it.hits else ()))

    def _col_list_sel(self, _e=None):
        sel = self.col_t.selected()
        if sel is None:
            return
        try:
            self._col_sel = self._col_view_items[int(sel)]
        except (IndexError, ValueError):
            return
        self._col_marked = {self._col_view_items[int(i)].path.lower() for i in self.col_t.selected_all()}
        self._col_anchor = self._col_sel.path.lower()
        self._col_show_detail(self._col_sel)

    def _col_switch_view(self, save=True):
        if self.col_view.get() == "tiles":
            self.col_list_box.pack_forget()
            self.col_tiles_box.pack(side="left", fill="both", expand=True)
        else:
            self.col_tiles_box.pack_forget()
            self.col_list_box.pack(side="left", fill="both", expand=True)
        if save:
            settings.set("collection_view", self.col_view.get())
            self._col_fill_view()

    # --- details and actions ------------------------------------------------------------------------------------

    def _col_show_detail(self, it):
        many = self._col_selected()
        if len(many) > 1:
            n = len(self._col_addable(many))
            self.col_d_name.config(text=t("col_n_selected", len(many)))
            self.col_d_meta.config(text=t("col_n_addable", n))
            for lbl in (self.col_d_state, self.col_d_where, self.col_d_roll):
                lbl.config(text="")
            self.col_add_btn.config(text=t("add_selected_n", n))
            self.col_add_btn.state(["!disabled" if n else "disabled"])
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
        self.col_d_state.config(text=t("owned") if it.owned else t("missing"),
                                fg=theme.MUTED if it.owned else theme.GOLD)
        note = it.note if len(it.note) <= 420 else it.note[:419].rsplit(" ", 1)[0] + " …"
        self.col_d_where.config(text=t("where_get", note) if note else "")
        if it.hits:
            lines = ["%s · %s%s" % (self._world_name(h.world), h.entry.name,
                                    (" — " + h.entry.where) if h.entry.where and h.entry.where != h.entry.name else "")
                     for h in it.hits[:4]]
            self.col_d_roll.config(text=t("col_roll_hdr") + "\n" + "\n".join("◆ " + l for l in lines))
        else:
            self.col_d_roll.config(text="")
        can_add = not it.owned and it.addable and self.pd is not None and not self.pd.read_only
        self.col_add_btn.state(["!disabled"] if can_add else ["disabled"])
        self.col_tp_btn.state(["!disabled"] if it.hits else ["disabled"])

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
        h = it.hits[0]
        self._teleport_to_entry(h.world_slot, h.entry)
