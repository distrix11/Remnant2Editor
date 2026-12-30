"""World analysis tab."""
from .common import *  # noqa: F401,F403
from .. import gamepad, wishlist
from ..hotkey import KEYS
from .mini import SIZES
from .common import _ask_int, _fmt_local, _INT_TYPES, _ask_int as ask_int  # noqa: F401


class AnalysisTab:
    def _tab_analysis(self):
        f = self._frame(t("tab_an"), "analysis")
        top = ttk.Frame(f)
        top.pack(fill="x", pady=(0, 6))
        ttk.Label(top, text=t("world")).pack(side="left")
        self.an_world_cb = ttk.Combobox(top, state="readonly", width=42)
        self.an_world_cb.pack(side="left", padx=4)
        self.an_world_cb.bind("<<ComboboxSelected>>", lambda e: self._an_pick_world())
        self.an_missing = tk.BooleanVar(value=False)
        ttk.Checkbutton(top, text=t("only_missing"), variable=self.an_missing,
                        command=self._an_refilter).pack(side="left", padx=(14, 0))
        self.an_wish = tk.BooleanVar(value=False)
        an_wish_cb = ttk.Checkbutton(top, text=t("wl_only"), variable=self.an_wish, command=self._an_refilter)
        an_wish_cb.pack(side="left", padx=(14, 0))
        set_tooltip(an_wish_cb, t("tip_wl_only"))
        self.an_sum = ttk.Label(top, text="", style="Muted.TLabel")
        self.an_sum.pack(side="left", padx=12)

        srch = ttk.Frame(f)
        srch.pack(fill="x", pady=(0, 6))
        ttk.Label(srch, text=t("search")).pack(side="left")
        self.an_q = tk.StringVar()
        an_srch = SearchEntry(srch, self.an_q, width=20, on_change=self._an_refilter)
        an_srch.pack(side="left", padx=4)
        self.an_q_entry = an_srch.entry
        ttk.Label(srch, text=t("col_kind") + ":").pack(side="left", padx=(12, 4))
        self.an_kind_cb = ttk.Combobox(srch, state="readonly", width=18)
        self.an_kind_cb.pack(side="left")
        self.an_kind_cb.bind("<<ComboboxSelected>>", lambda e: self._an_refilter())
        self._an_kinds = [ALL]
        self.an_zone, self.an_open = tk.BooleanVar(value=False), tk.BooleanVar(value=False)
        for var, key in ((self.an_zone, "an_zone"), (self.an_open, "an_open")):
            cb = ttk.Checkbutton(srch, text=t(key), variable=var, command=self._an_refilter)
            cb.pack(side="left", padx=(12, 0))
            set_tooltip(cb, t("tip_" + key))
        ttk.Button(srch, text=t("an_collapse_all"), command=lambda: self._an_expand_all(False)).pack(side="right")
        ttk.Button(srch, text=t("an_expand_all"), command=lambda: self._an_expand_all(True)).pack(side="right", padx=(0, 6))

        self.an_live = ttk.Label(f, text="", style="Muted.TLabel")
        self.an_live.pack(anchor="w", pady=(0, 4))
        self.an_t = Table(f, [("kind", t("col_kind")), ("where", t("col_where")), ("state", t("col_state")),
                              ("loot", t("col_loot"))], [140, 230, 90, -175], tree=(t("col_what"), 320))
        self.an_t.pack(fill="both", expand=True)
        b = ttk.Frame(f)
        b.pack(anchor="w", pady=(6, 0))
        ttk.Button(b, text=t("an_to_tp"), command=self.analysis_to_teleport).pack(side="left")
        ttk.Button(b, text=t("an_copy_btn"), command=self.analysis_copy_missing).pack(side="left", padx=(6, 0))
        mini = ttk.Button(b, text=t("mini_btn"), command=self.toggle_mini)
        mini.pack(side="left", padx=(6, 0))
        set_tooltip(mini, t("tip_mini"))
        key_cb = ttk.Combobox(b, state="readonly", width=7, values=[t("mini_no_key")] + list(KEYS))
        key_cb.set(settings.get("mini_key") if settings.get("mini_key") in KEYS else t("mini_no_key"))
        key_cb.pack(side="left", padx=(4, 0))
        key_cb.bind("<<ComboboxSelected>>", lambda e: self._pick_mini_key(key_cb.get()))
        set_tooltip(key_cb, t("tip_mini_key"))
        size_cb = ttk.Combobox(b, state="readonly", width=12, values=[t("mini_size_" + s) for s in SIZES])
        size_cb.current(list(SIZES).index(settings.get("mini_size")) if settings.get("mini_size") in SIZES else 0)
        size_cb.pack(side="left", padx=(4, 0))
        size_cb.bind("<<ComboboxSelected>>", lambda e: self._pick_mini_size(list(SIZES)[size_cb.current()]))
        set_tooltip(size_cb, t("tip_mini_size"))
        arrows = tk.BooleanVar(value=settings.get("mini_arrows") is not False)

        def on_arrows():
            settings.set("mini_arrows", bool(arrows.get()))
            self._mini_fill()
        arrows_cb = ttk.Checkbutton(b, text=t("mini_arrows"), variable=arrows, command=on_arrows)
        arrows_cb.pack(side="left", padx=(8, 0))
        set_tooltip(arrows_cb, t("tip_mini_arrows"))
        pad = tk.BooleanVar(value=bool(settings.get("mini_pad")))

        def on_pad():
            settings.set("mini_pad", bool(pad.get()))
            self._mini_fill()
            self.set_status(t(("mini_pad_found" if gamepad.connected() else "mini_pad_none") if pad.get()
                              else "mini_pad_off"), dirty=self.dirty)
        pad_cb = ttk.Checkbutton(b, text=t("mini_pad"), variable=pad, command=on_pad)
        pad_cb.pack(side="left", padx=(8, 0))
        set_tooltip(pad_cb, t("tip_mini_pad"))
        self.an_bm_btn = ttk.Button(b, text=t("bm_btn"), command=self._an_blood_moon)
        self.an_t.on_activate(self._an_activate)
        self.an_t.on_menu(self._an_menu)
        help_mark(b, t("an_note")).pack(side="right", padx=(12, 0))

    def _an_expand_all(self, opened):
        tv = self.an_t.tv
        for iid in tv.get_children(""):
            tv.item(iid, open=opened)

    def _an_activate(self):
        sel = self.an_t.selected()
        e = self._an_rows.get(sel) if sel else None
        if e is None:
            return
        if "_" in sel:
            l = e.loot[int(sel.rsplit("_", 1)[1])]
            if self.prof is not None and self.in_collection(l.path):
                self.show_in_collection(l.path)
        else:
            tv = self.an_t.tv
            tv.item(sel, open=not tv.item(sel, "open"))

    def _an_add_loot(self, loot):
        if self.char is None or self.pd is None:
            return
        e = db().by_path.get((loot.path or "").lower())
        if e is None:
            return
        self.add_many([e])

    def _an_blood_moon(self):
        w, _ = getattr(self, "_an_entries", (None, []))
        bmo = w.blood_moon() if w is not None else None
        if bmo is None:
            return
        if not messagebox.askyesno(TITLE, t("bm_confirm")):
            return
        self._edit(self.wd, "%s: %s" % (self._world_name(w), t("bm_done")), bmo.force)

    def _an_menu(self):
        sel = self.an_t.selected()
        out = [(t("an_to_tp"), self.analysis_to_teleport, sel in self._an_rows)]
        e = self._an_rows.get(sel) if sel else None
        if e is not None and "_" in sel:         # a loot row "e<entry>_<item>"
            l = e.loot[int(sel.rsplit("_", 1)[1])]
            can_prof = self.prof is not None
            can_add = bool(can_prof and not l.owned and self.pd is not None and not self.pd.read_only
                           and (l.type in ADD_RULES or (l.type == "trait"
                                and trait_kind(l.path) in ("trait", "archetype_trait"))))
            out += [None,
                    (t("col_add_btn"), lambda lt=l: self._an_add_loot(lt), can_add),
                    (t("menu_collection"), lambda p=l.path: self.show_in_collection(p),
                     can_prof and self.in_collection(l.path))] + self.wish_menu([l.path]) + [
                    (t("menu_copy_name"), lambda n=l.name: self.copy_text(n))]
        elif e is not None:
            out += [None, (t("menu_copy_name"), lambda n=e.name: self.copy_text(n))]
        return out

    def _an_pick_world(self):
        i = self.an_world_cb.current()
        ws = self._tp_worlds()
        if 0 <= i < len(ws):
            self._an_world = ws[i].slot
            self._remember_world("an", self._an_world)
        self.fill_analysis()

    def fill_analysis(self):
        worlds = self._tp_worlds()
        if not worlds:
            self.an_t.clear()
            self._an_rows = {}
            self.an_world_cb["values"] = []
            self.an_world_cb.set("")
            self.an_sum.config(text=t("no_world", self.char.slot) if self.char is not None else "")
            self.an_bm_btn.pack_forget()
            self.an_live.config(text="")
            self._an_entries = (None, [])
            return
        self.an_world_cb["values"] = [self._world_name(w) + (t("active_mark") if w.active else "") for w in worlds]
        if self._an_world is None or self._an_world not in [w.slot for w in worlds]:
            act = self.ws.active_world()
            remembered = self._remembered_world("an")
            if remembered in [w.slot for w in worlds]:
                self._an_world = remembered
            else:
                self._an_world = act.slot if act is not None else worlds[0].slot
        idx = [w.slot for w in worlds].index(self._an_world)
        self.an_world_cb.current(idx)
        w = worlds[idx]
        try:
            entries = analyze(w, self._owned_paths())
        except Exception as e:
            traceback.print_exc()
            self.an_sum.config(text=t("an_error"))
            return
        self._an_entries = (w, entries)
        if w.blood_moon() is not None:
            if not self.an_bm_btn.winfo_manager():
                self.an_bm_btn.pack(side="left", padx=(14, 0))
        else:
            self.an_bm_btn.pack_forget()
        kinds = sorted({e.kind for e in entries})
        prev_k = self._an_kinds[self.an_kind_cb.current()] if 0 <= self.an_kind_cb.current() < len(self._an_kinds) else ALL
        self._an_kinds = [ALL] + kinds
        self.an_kind_cb["values"] = [t("all")] + [
            t("an_" + k.replace(" ", "_")) if ("an_" + k.replace(" ", "_")) in i18n.S else k for k in kinds]
        self.an_kind_cb.current(self._an_kinds.index(prev_k) if prev_k in self._an_kinds else 0)
        self._an_refilter()

    def _an_refilter(self):
        self.an_t.clear()
        self._an_rows = {}
        w, entries = getattr(self, "_an_entries", (None, []))
        if w is None:
            return
        only_missing = self.an_missing.get()
        q = self.an_q.get().strip().lower() if hasattr(self, "an_q") else ""
        ki = self.an_kind_cb.current() if hasattr(self, "an_kind_cb") else 0
        want_kind = self._an_kinds[ki] if 0 <= ki < len(self._an_kinds) else ALL
        zone, only_zone, only_open = self._zone_of(w), self.an_zone.get(), self.an_open.get()
        left = len({l.path.lower() for e in entries if e.at(zone) and not e.done for l in e.missing})
        live = [t("an_here", self._zl(zone.label), left)] if zone is not None else []
        if self._live_time:
            live.append(t("an_updated", time.strftime("%H:%M:%S", time.localtime(self._live_time))))
        self.an_live.config(text=" · ".join(live))
        only_wish, wishes, here = self.an_wish.get(), wishlist.paths(), set()
        tv = self.an_t.tv
        n_missing = 0
        shown = 0
        for i, e in enumerate(entries):
            miss = e.missing
            n_missing += len(miss)
            if only_zone and not e.at(zone) or only_open and e.done:
                continue
            wished = {l.path.lower() for l in miss if (l.path or "").lower() in wishes}
            here |= wished
            if only_missing and not miss or only_wish and not wished:
                continue
            if want_kind != ALL and e.kind != want_kind:
                continue
            loot_rows = [
                (j, l) for j, l in enumerate(e.loot)
                if not (only_missing and (l.owned or l.gone)) and not (only_wish and (l.path or "").lower() not in wished)
            ]
            if q:
                head_hit = q in ("%s %s %s" % (e.name, e.where or "", e.quest or "")).lower()
                if not head_hit:
                    loot_rows = [(j, l) for j, l in loot_rows if q in (l.name + " " + self._english(l.path)).lower()]
                    if not loot_rows:
                        continue
            loot = "%s%d/%d" % ("◆ " if miss else "", sum(l.owned for l in e.loot), len(e.loot)) if e.loot else ""
            kind = t("an_" + e.kind.replace(" ", "_")) if ("an_" + e.kind.replace(" ", "_")) in i18n.S else e.kind
            tags = () if miss else ("muted",)
            iid = "e%d" % i
            tv.insert("", "end", iid=iid, text=("★ " if wished else "") + e.name, values=(kind, e.where or "", t("state_done") if e.done else "",
                                                               loot), tags=tags,
                      open=bool(q) or only_wish or (bool(miss) and only_missing))
            self._an_rows[iid] = e
            shown += 1
            for j, l in loot_rows:
                tv.insert(iid, "end", iid="%s_%d" % (iid, j),
                          text=("★ " if (l.path or "").lower() in wished else "") + l.name,
                          values=(t("itype_" + l.type) if ("itype_" + l.type) in i18n.S else l.type, "", "",
                                  t("owned") if l.owned else t("an_gone") if l.gone else t("missing")),
                          tags=("muted",) if l.owned or l.gone else ("miss",))
                self._an_rows["%s_%d" % (iid, j)] = e
        sum_txt = t("an_summary", shown, n_missing)
        if only_wish and not here:
            sum_txt = t("wl_none_here") if wishes else t("wl_empty")
        elif here:
            sum_txt = t("wl_here", len(here)) + " · " + sum_txt        # first: a narrow window cuts the end off
        if self.prof is None:
            sum_txt += " · " + t("an_no_profile")
        self.an_sum.config(text=sum_txt)

    def analysis_to_teleport(self):
        sel = self.an_t.selected()
        e = self._an_rows.get(sel) if sel else None
        if e is None:
            return messagebox.showinfo(TITLE, t("an_pick_row"))
        self._teleport_to_entry(self._an_world, e)

    def _teleport_to_entry(self, world_slot, e):
        """Open the Teleport tab on the zone of an analysis entry (boss, dungeon, event...) in world `world_slot`.
        Used by World analysis and Collection."""
        w = next((x for x in self._tp_worlds() if x.slot == world_slot), None)
        zone_id = e.zone_id
        if zone_id is None and e.where_key and w is not None:
            z = next((z for z in w.zones() if z.label == e.where_key), None)
            zone_id = z.id if z else None
        if zone_id is None:
            return messagebox.showinfo(TITLE, t("an_no_zone"))
        # prefer the dungeon itself when the entry names one
        if w is not None and e.where_key:
            z = next((z for z in w.zones() if z.label == e.where_key), None)
            if z is not None:
                zone_id = z.id
        self._teleport_to_zone(world_slot, zone_id)

    def _teleport_to_zone(self, world_slot, zone_id):
        """Open the Teleport tab on a zone."""
        # clear the Teleport search first: setting it redraws the tab at once, which would use up the focus zone
        self.tp_srch.set("")
        self._tp_world = world_slot
        self.open_tab(TAB_TP)
        self._tp_focus_zone = zone_id
        self.fill_teleport()

    def analysis_copy_missing(self):
        """Copy what is still missing in this roll to the clipboard, one line per boss / dungeon / event."""
        w, entries = getattr(self, "_an_entries", (None, []))
        lines = []
        total = 0
        for e in entries:
            miss = e.missing
            if not miss:
                continue
            total += len(miss)
            kind = t("an_" + e.kind.replace(" ", "_")) if ("an_" + e.kind.replace(" ", "_")) in i18n.S else e.kind
            where = " · %s" % e.where if e.where and e.where != e.name else ""
            lines.append("- %s (%s%s): %s" % (e.name, kind, where, ", ".join(l.name for l in miss)))
        if w is None or not lines:
            return messagebox.showinfo(TITLE, t("an_copy_none"))
        text = t("an_copy_head", self._world_name(w), total) + "\n" + "\n".join(lines) + "\n"
        self.clipboard_clear()
        self.clipboard_append(text)
        self.set_status(t("an_copy_done", total))
        self.toast(t("an_copy_done", total), ok=True)
