"""Teleport tab: spawn points and Blood Moon."""
from .common import *  # noqa: F401,F403
from .common import _ask_int, _fmt_local, _INT_TYPES, _ask_int as ask_int  # noqa: F401
from .tp_map import TeleportMap


class TeleportTab:
    def _tab_teleport(self):
        f = self._frame(t("tab_tp"), "teleport")
        top = ttk.Frame(f)
        top.pack(fill="x", pady=(0, 6))
        ttk.Label(top, text=t("world")).pack(side="left")
        self.tp_world_cb = ttk.Combobox(top, state="readonly", width=46)
        self.tp_world_cb.pack(side="left", padx=4)
        self.tp_world_cb.bind("<<ComboboxSelected>>", lambda e: self._tp_pick_world())
        self.tp_unvisited = tk.BooleanVar(value=False)
        self.tp_links = tk.BooleanVar(value=False)
        ttk.Checkbutton(top, text=t("show_unvisited"), variable=self.tp_unvisited,
                        command=self.fill_teleport).pack(side="left", padx=(16, 0))
        ttk.Checkbutton(top, text=t("show_links"), variable=self.tp_links,
                        command=self.fill_teleport).pack(side="left", padx=(12, 0))
        ttk.Checkbutton(top, text=t("show_tech"), variable=self.show_tech,
                        command=self._apply_tech).pack(side="right")
        srch = ttk.Frame(f)
        srch.pack(fill="x", pady=(0, 6))
        ttk.Label(srch, text=t("search")).pack(side="left")
        self.tp_q = tk.StringVar(value=getattr(self, "_tp_q_keep", ""))
        tp_srch = self.tp_srch = SearchEntry(srch, self.tp_q, width=30, on_change=self.fill_teleport)
        tp_srch.pack(side="left", padx=4)
        self.tp_q_entry = tp_srch.entry
        self.tp_count = ttk.Label(srch, text="", style="Muted.TLabel")
        self.tp_count.pack(side="left", padx=12)
        # table or schematic map (remembered)
        self.tp_view = tk.StringVar(value=settings.get("teleport_view") or "table")
        for val, key in (("map", "tp_view_map"), ("table", "tp_view_table")):
            ttk.Radiobutton(srch, text=t(key), value=val, variable=self.tp_view,
                            command=self._tp_switch_view).pack(side="right", padx=(8, 0))
        card, self.tp_info = theme.card(f, text="", justify="left")
        card.pack(anchor="w", fill="x", pady=(0, 6))
        bm = ttk.Frame(f)
        bm.pack(fill="x", pady=(0, 2))
        self.bm_btn = ttk.Button(bm, text=t("bm_btn"), command=self.blood_moon)
        self.bm_btn.pack(side="left")
        self.bm_reset_btn = ttk.Button(bm, text=t("bm_reset_btn"), command=self.blood_moon_reset)
        self.bm_reset_btn.pack(side="left", padx=(6, 0))
        self.bm_lbl = ttk.Label(bm, text="", style="Muted.TLabel")
        self.bm_lbl.pack(side="left", padx=(10, 0))
        self.bm_warn = ttk.Label(f, text="", style="Warn.TLabel")
        holder = ttk.Frame(f)
        holder.pack(fill="both", expand=True, pady=(4, 0))
        self._tp_holder = holder
        self.tp_t = Table(holder, [("zone", t("col_zone")), ("point", t("col_point")), ("type", t("col_type_s")),
                                   ("open", t("col_open")), ("lvl", t("col_level")), ("id", t("col_id"))],
                          [210, 330, 130, 110, -90, 190])
        self.tp_map = TeleportMap(holder, on_pick=self._tp_map_pick, on_activate=lambda iid: self.teleport(),
                                  zone_label=self._zl, menu=self._tp_menu)
        self.tp_map.point_text = lambda link: self._point_label(link, self._quest_names(link.zone.world))
        self._tp_switch_view(save=False)
        # in a low window the table gives way, never the warning under it
        foot = ttk.Frame(f)
        foot.pack(side="bottom", fill="x", before=holder)
        b = ttk.Frame(foot)
        b.pack(anchor="w", pady=(6, 0))
        ttk.Button(b, text=t("tp_btn"), style="Accent.TButton", command=self.teleport).pack(side="left")
        self.stone_open_btn = ttk.Button(b, text=t("stone_open_btn"), command=self.open_stone)
        self.stone_open_btn.pack(side="left", padx=(18, 0))
        ttk.Button(b, text=t("stone_open_all_btn"), command=self.open_all_stones).pack(side="left", padx=(6, 0))
        ttk.Label(foot, style="Muted.TLabel", text=t("tp_note")).pack(anchor="w", pady=(8, 0))
        ttk.Label(foot, style="Warn.TLabel", text=t("tp_warn"), wraplength=theme.px(1050)).pack(anchor="w", pady=(4, 0))
        self.tp_t.on_activate(self.teleport)
        self.tp_t.on_menu(self._tp_menu)
        # keep the map highlight and stone button state in step with the table selection
        self.tp_t.tv.bind("<<TreeviewSelect>>", self._tp_on_sel, add="+")

    def _tp_menu(self):
        sel = self.tp_t.selected()
        link = self._tp_rows[int(sel)] if sel is not None and sel.isdigit() and int(sel) < len(self._tp_rows) else None
        can_open = bool(link is not None and link.type == "Waypoint" and not link.discovered)
        return [(t("tp_btn"), self.teleport, link is not None), (t("stone_open_btn"), self.open_stone, can_open)]

    def _tp_on_sel(self, _e=None):
        sel = self.tp_t.selected()
        idx = int(sel) if sel is not None and sel.isdigit() and int(sel) < len(self._tp_rows) else None
        link = self._tp_rows[idx] if idx is not None else None
        can_open = bool(link is not None and link.type == "Waypoint" and not link.discovered)
        if hasattr(self, "stone_open_btn"):
            self.stone_open_btn.state(["!disabled" if can_open else "disabled"])
        if getattr(self, "tp_map", None) is not None and self.tp_view.get() == "map":
            self.tp_map.set_selected(idx)

    def _bm_set_warn(self, text):
        """Blood Moon warning; takes no room while there is nothing to say."""
        self.bm_warn.config(text=text)
        if text:
            self.bm_warn.pack(anchor="w", pady=(2, 2), before=self._tp_holder)
        else:
            self.bm_warn.pack_forget()

    def _tp_switch_view(self, save=True):
        if self.tp_view.get() == "map":
            self.tp_t.pack_forget()
            self.tp_map.pack(fill="both", expand=True)
        else:
            self.tp_map.pack_forget()
            self.tp_t.pack(fill="both", expand=True)
        if save:
            settings.set("teleport_view", self.tp_view.get())
            self._tp_render_map()

    def _tp_render_map(self):
        """Redraw the schematic map from the rows the table shows (same filters, same selection)."""
        if getattr(self, "tp_map", None) is None or self.tp_view.get() != "map":
            return
        w = self._current_tp_world()
        sel = self.tp_t.selected()
        self.tp_map.render(w, self._tp_rows, w.respawn if w is not None else None,
                           int(sel) if sel is not None and sel.isdigit() else None)

    def _tp_map_pick(self, iid):
        self.tp_t.select(iid)          # <<TreeviewSelect>> redraws the map

    def _tp_worlds(self):
        return self.ws.worlds() if self.ws is not None else []

    def _world_name(self, w):
        return t("campaign") if w.is_campaign else t("adventure", w.region)

    def _tp_pick_world(self):
        i = self.tp_world_cb.current()
        ws = self._tp_worlds()
        if 0 <= i < len(ws):
            self._tp_world = ws[i].slot
            self._remember_world("tp", self._tp_world)
        self.fill_teleport()

    def _current_tp_world(self):
        return next((x for x in self._tp_worlds() if x.slot == self._tp_world), None)

    def _zl(self, label):
        return localized(label, label)

    def _describe(self, w, zone_id, link_name):
        z, l = w.find(zone_id, link_name)
        if z is None:
            return w.describe(zone_id, link_name)
        if l is None:
            return "%s · %s" % (self._zl(z.label), link_name)
        return "%s · %s" % (self._zl(z.label), self._point_label(l, self._quest_names(w)))

    def _point_label(self, link, qnames):
        parts = [t("type_" + link.type)]
        stone = link.stone_name
        if stone:
            # world stones: the save stores the travel-menu name ('Mournful Promenade')
            parts.append(self._zl(stone))
            return " · ".join(parts)
        words = [t("hint_" + w) if ("hint_" + w) in i18n.S else w for w in point_hint(link.name_id)]
        qn = qnames.get(quest_id_of(link.name_id))
        if qn and qn not in (link.zone.label, self._zl(link.zone.label)):
            parts.append(qn)
        if words:
            parts.append(" ".join(words))
        return " · ".join(parts)

    def _quest_names(self, w):
        d = db()
        out = {}
        for qid, (quest, state, zone_id) in w.quests().items():
            if quest.startswith(("Quest_Story_", "Quest_Global", "Quest_Event_")):
                continue
            ev = d.event(quest)
            if ev is not None:
                out[qid] = localized(quest, None) or self._zl(ev.get("Name") or ev.get("EventLocation"))
        return out

    def fill_teleport(self):
        self.tp_t.clear()
        self._tp_rows = []
        worlds = self._tp_worlds()
        self._bm_set_warn("")
        if not worlds:
            self.tp_world_cb["values"] = []
            self.tp_world_cb.set("")
            self.tp_info.config(text=t("no_world", self.char.slot) if self.char is not None else "")
            self.bm_lbl.config(text="")
            self._tp_render_map()
            return
        self.tp_world_cb["values"] = [self._world_name(w) + (t("active_mark") if w.active else "") for w in worlds]
        if self._tp_world is None or self._tp_world not in [w.slot for w in worlds]:
            act = self.ws.active_world()
            remembered = self._remembered_world("tp")
            if remembered in [w.slot for w in worlds]:
                self._tp_world = remembered
            else:
                self._tp_world = act.slot if act is not None else worlds[0].slot
        idx = [w.slot for w in worlds].index(self._tp_world)
        self.tp_world_cb.current(idx)
        w = worlds[idx]
        self.tp_info.config(text=t("tp_info", self._describe(w, *w.respawn), self._describe(w, *w.last_checkpoint)))
        bmo = w.blood_moon()
        if bmo is None:
            self.bm_lbl.config(text=t("bm_none"))
            self.bm_btn.state(["disabled"])
            self.bm_reset_btn.state(["disabled"])
        else:
            fmt = lambda d: d.strftime("%d.%m %H:%M") + " UTC" if d is not None else "—"
            ch = bmo.chance
            self.bm_lbl.config(text=t("bm_info", ("%g" % ch) if ch is not None else "?",
                                      fmt(bmo.last_check), fmt(bmo.last_triggered)))
            self.bm_btn.state(["!disabled"])
            self.bm_reset_btn.state(["!disabled"])
            if bmo.stuck:
                self._bm_set_warn(t("bm_stuck"))
        cur = w.respawn
        qnames = self._quest_names(w)
        needle = self.tp_q.get().strip().lower()
        focus_iid = None
        for z in w.zones():
            forced = z.id in (self._tp_focus_zone, cur[0]) or self._tp_kept == (w.slot, z.id)
            if not z.visited and not self.tp_unvisited.get() and not forced:
                continue
            for l in z.links():
                is_cur = (z.id, l.name_id) == cur
                if not l.can_respawn or l.disabled:
                    continue
                if not l.safe and not self.tp_links.get() and not is_cur:
                    continue
                if not l.discovered and not self.tp_unvisited.get() and not forced and not is_cur:
                    continue
                name = self._point_label(l, qnames)
                if needle and needle not in " ".join((self._zl(z.label), z.label, name, l.name_id)).lower():
                    continue
                if is_cur:
                    name = "▶ " + name
                self._tp_rows.append(l)
                iid = len(self._tp_rows) - 1
                self.tp_t.add(iid, (self._zl(z.label), name, t("type_" + l.type), "✓" if l.discovered else ("⚠" if l.undiscovered_stone else "—"),
                                    "" if z.level is None else z.level, l.name_id),
                              tags=("cur",) if is_cur else (() if l.discovered else ("muted",)))
                if self._tp_focus_zone == z.id and focus_iid is None and l.safe:
                    focus_iid = iid
        self.tp_count.config(text=t("count_points", len(self._tp_rows)))
        if focus_iid is not None:
            self.tp_t.select(focus_iid)
        elif self._tp_focus_zone is not None:
            z = next((z for z in w.zones() if z.id == self._tp_focus_zone), None)
            if z is not None:
                self.set_status(t("tp_focus_none", self._zl(z.label)), dirty=True)
        if self._tp_focus_zone is not None:
            self._tp_kept = (w.slot, self._tp_focus_zone)     # stays in the list until the next jump
        self._tp_focus_zone = None
        self._tp_render_map()
        self._tp_on_sel()
        if focus_iid is not None and self.tp_view.get() == "map":
            self.after_idle(lambda: self.tp_map.scroll_to(focus_iid))

    def teleport(self):
        sel = self.tp_t.selected()
        if sel is None:
            return messagebox.showinfo(TITLE, t("tp_pick"))
        link = self._tp_rows[int(sel)]
        w = link.zone.world
        if (link.zone.id, link.name_id) == w.respawn and w.active:
            return self.set_status(t("tp_already_here"))
        point = self._point_label(link, self._quest_names(w))
        if link.undiscovered_stone:
            if not messagebox.askyesno(TITLE, t("tp_confirm_stone", self._zl(link.zone.label), point), safe_default=True):
                return
        elif not (link.safe and link.discovered and link.zone.visited):
            if not messagebox.askyesno(TITLE, t("tp_confirm_risky", self._zl(link.zone.label), point), safe_default=True):
                return
        if not w.active and not messagebox.askyesno(TITLE, t("tp_confirm_world", self._world_name(w))):
            return
        self._edit(self.wd, t("tp_done", self._zl(link.zone.label), point), lambda: w.teleport(link))

    def blood_moon(self):
        w = self._current_tp_world()
        bmo = w.blood_moon() if w is not None else None
        if bmo is None:
            return
        if not messagebox.askyesno(TITLE, t("bm_confirm")):
            return
        self._edit(self.wd, "%s: %s" % (self._world_name(w), t("bm_done")), bmo.force)

    def blood_moon_reset(self):
        w = self._current_tp_world()
        bmo = w.blood_moon() if w is not None else None
        if bmo is None:
            return
        if not messagebox.askyesno(TITLE, t("bm_reset_confirm")):
            return
        self._edit(self.wd, "%s: %s" % (self._world_name(w), t("bm_reset_done")), bmo.reset)

    def open_stone(self):
        sel = self.tp_t.selected()
        if sel is None:
            return messagebox.showinfo(TITLE, t("tp_pick"))
        link = self._tp_rows[int(sel)]
        if link.type != "Waypoint":
            return messagebox.showinfo(TITLE, t("stone_not_stone"))
        if link.discovered:
            return messagebox.showinfo(TITLE, t("stone_already", self._zl(link.stone_name or link.zone.label)))
        name = self._zl(link.stone_name or link.zone.label)
        self._edit(self.wd, t("stone_opened", name), link.discover)

    def open_all_stones(self):
        w = self._current_tp_world()
        if w is None:
            return
        todo = [l for l in w.stones() if not l.discovered]
        if not todo:
            return messagebox.showinfo(TITLE, t("stone_all_open", self._world_name(w)))
        shown = [self._zl(l.stone_name or l.zone.label) for l in todo[:15]]
        names = ", ".join(shown) + ((" " + t("max_more", len(todo) - 15)) if len(todo) > 15 else "")
        if not messagebox.askyesno(TITLE, t("stone_open_all_confirm", len(todo), self._world_name(w), names)):
            return
        self._edit(self.wd, t("stone_opened_all", len(todo), self._world_name(w)), w.discover_all_stones)
