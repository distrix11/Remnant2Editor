"""One search field for everything: items and traits, challenges and the places of the current worlds."""
from .common import *  # noqa: F401,F403
from .. import challenges as chl
from .. import collection as coll
from .. import finder, wishlist

LIMIT = 200


class SearchMixin:
    def _search_things(self):
        d, out = db(), []
        worlds = self.ws.worlds() if self.ws is not None else ()
        tracked = coll.build(self.char, worlds)
        have = {it.path.lower() for it in tracked}
        for it in tracked:
            out.append(finder.Found(finder.ITEM, it.name, [d.english_name(it.e)], it, it.type, it.path))
        for e in d.catalog():                                   # materials, consumables and the like
            if e["ProfileId"].lower() not in have:
                out.append(finder.Found(finder.ITEM, d.item_name(e), [d.english_name(e)], e, e["Type"], e["ProfileId"]))
        for g in self._goals():
            out.append(finder.Found(finder.GOAL, g.text, [g.english, g.title] + [d.item_name(e) for e in g.rewards], g))
        for w in worlds:
            seen = set()
            for z in w.zones():
                stones = [self._zl(ln.stone_name) for ln in z.links() if ln.stone_name]
                name = self._zl(z.label)
                if name not in seen:
                    seen.add(name)
                    out.append(finder.Found(finder.PLACE, name, [z.label] + stones, (w, z)))
        return out

    def show_search(self, text=""):
        if self.char is None:
            return None
        old = getattr(self, "_search_win", None)
        if old is not None and old.winfo_exists():
            old.lift()
            self._search["entry"].focus_set()
            if text:
                self._search["q"].set(text)
                self._search["fill"]()
            return old
        win = self._search_win = DarkWindow(self, t("srch_title"), "900x600")
        things, shown = self._search_things(), []
        owned, levels, wishes = self._owned_paths(), self.owned_levels(), [wishlist.paths()]
        q = tk.StringVar(value=text)
        top = ttk.Frame(win.body)
        top.pack(fill="x", pady=(0, 8))
        count = ttk.Label(top, text="", style="Muted.TLabel")
        count.pack(side="right", padx=(12, 0))
        srch = SearchEntry(top, q, width=40, on_change=lambda: fill(), delay_ms=90)
        srch.pack(side="left", fill="x", expand=True)
        bar = ttk.Frame(win.body)
        bar.pack(side="bottom", fill="x", pady=(10, 0))
        info = ttk.Label(win.body, text="", style="Muted.TLabel", wraplength=theme.px(860), justify="left")
        info.pack(side="bottom", anchor="w", pady=(8, 0))
        tbl = Table(win.body, [("name", t("mb_col_name")), ("type", t("col_type_s")), ("have", t("build_col_state")),
                               ("where", t("srch_where"))], [270, 110, 150, 270], height=8, icon=True)
        tbl.pack(fill="both", expand=True)

        def hits(f):
            return getattr(f.ref, "hits", []) if f.kind == finder.ITEM else []

        def place(h):
            return "%s · %s" % (h.entry.where or h.entry.name, self._world_name(h.world))

        def cells(f):
            if f.kind == finder.GOAL:
                g = f.ref
                return f.name, t("ch_kind_" + g.kind), t("ch_done") if g.done else "%d / %d" % (g.have, g.target), ""
            if f.kind == finder.PLACE:
                w, z = f.ref
                return f.name, t("srch_place"), t("srch_seen" if z.visited else "srch_unseen"), self._world_name(w)
            key, where = f.path.lower(), hits(f)
            mine = key in owned
            return (("★ " if key in wishes[0] else "") + f.name, t("itype_" + f.type),
                    (t("owned") + ("  " + levels[key] if key in levels else "")) if mine else t("missing"),
                    place(where[0]) + (" (+%d)" % (len(where) - 1) if len(where) > 1 else "") if where else "")

        def icon(f):
            if f.kind == finder.ITEM:
                return icons.item_icon(f.path)
            return "trophy" if f.kind == finder.GOAL else "place"

        def fill(keep=None):
            found = finder.search(things, q.get())
            shown[:] = found[:LIMIT]
            tbl.clear()
            for i, f in enumerate(shown):
                miss = f.kind == finder.ITEM and f.path.lower() not in owned
                tbl.add(i, cells(f), tags=("miss",) if miss else (), icon=icon(f))
            if shown:
                tbl.select(keep if keep is not None and keep < len(shown) else 0)
            count.config(text="" if not q.get().strip() else t("srch_none") if not found else
                         t("srch_first", len(found), LIMIT) if len(found) > LIMIT else t("srch_count", len(found)))
            pick()

        def current():
            sel = tbl.selected()
            return shown[int(sel)] if sel is not None and int(sel) < len(shown) else None

        def pick(_e=None):
            f = current()
            for b in (show_btn, tp_btn, col_btn, wish_btn):
                b.state(["disabled"])
            if f is None:
                return info.config(text=t("srch_hint") if not q.get().strip() else "")
            show_btn.state(["!disabled"])
            lines = []
            if f.kind == finder.ITEM:
                note = (f.ref.note if isinstance(f.ref, coll.CItem) else f.ref.get("Note")) or ""
                lines = ([t("where_get", note)] if note else []) + ["◆ " + place(h) for h in hits(f)[:4]]
                if hits(f):
                    tp_btn.state(["!disabled"])
                if self.in_collection(f.path):
                    col_btn.state(["!disabled"])
                    wish_btn.state(["!disabled" if f.path.lower() in wishes[0] or f.path.lower() not in owned
                                    else "disabled"])
                wish_btn.config(text=t("wl_btn_on" if f.path.lower() in wishes[0] else "wl_btn_off"))
            elif f.kind == finder.GOAL and f.ref.rewards:
                lines = [t("ch_rewards") + ": " + ", ".join(db().item_name(e) for e in f.ref.rewards)]
            elif f.kind == finder.PLACE:
                tp_btn.state(["!disabled"])
            info.config(text="\n".join(lines))

        def leave(do):
            win.destroy()
            do()

        def show():
            f = current()
            if f is None:
                return
            if f.kind == finder.GOAL:
                return leave(lambda: self.show_in_challenges(f.ref.key))
            if f.kind == finder.PLACE:
                return teleport()
            if f.path.lower() not in owned:
                return leave(lambda: self.show_in_collection(f.path) if self.in_collection(f.path)
                             else self.show_in_catalog(f.path, f.name))
            leave(lambda: (self.show_in_traits if f.type == "trait" else self.show_in_inventory)(f.path))

        def teleport():
            f = current()
            if f is None:
                return
            if f.kind == finder.PLACE:
                w, z = f.ref
                return leave(lambda: self._teleport_to_zone(w.slot, z.id))
            if len(hits(f)) == 1:
                h = hits(f)[0]
                return leave(lambda: self._teleport_to_entry(h.world_slot, h.entry))
            self._search_menu = popup(tp_btn, [(place(h), lambda h=h: leave(
                lambda: self._teleport_to_entry(h.world_slot, h.entry))) for h in hits(f)],
                tp_btn.winfo_rootx(), tp_btn.winfo_rooty(), getattr(self, "_search_menu", None))

        def wish():
            f = current()
            if f is not None:
                self.set_wish([f.path], f.path.lower() not in wishes[0])
                wishes[0] = wishlist.paths()
                fill(int(tbl.selected()))

        def move(step):
            if shown:
                sel = tbl.selected()
                tbl.select(max(0, min(len(shown) - 1, (int(sel) if sel is not None else -1) + step)))
            return "break"
        show_btn = ttk.Button(bar, text=t("srch_show"), style="Accent.TButton", command=show)
        show_btn.pack(side="left")
        tp_btn = ttk.Button(bar, text=t("col_tp_btn"), command=teleport)
        tp_btn.pack(side="left", padx=(8, 0))
        col_btn = ttk.Button(bar, text=t("menu_collection"),
                             command=lambda: leave(lambda p=current().path: self.show_in_collection(p)))
        col_btn.pack(side="left", padx=(8, 0))
        wish_btn = ttk.Button(bar, text=t("wl_btn_off"), command=wish)
        wish_btn.pack(side="left", padx=(8, 0))
        ttk.Button(bar, text=t("close"), command=win.destroy).pack(side="right")
        tbl.tv.bind("<<TreeviewSelect>>", pick)
        tbl.on_activate(show)
        srch.entry.bind("<Return>", lambda e: (fill(), show()) and "break")
        srch.entry.bind("<Down>", lambda e: move(1))
        srch.entry.bind("<Up>", lambda e: move(-1))
        srch.entry.bind("<Escape>", lambda e: srch.clear() if q.get() else win.destroy())
        fill()
        srch.entry.focus_set()
        self._search = {"q": q, "fill": fill, "shown": shown, "show": show, "teleport": teleport, "wish": wish,
                        "tbl": tbl, "info": info, "entry": srch.entry}
        return win
