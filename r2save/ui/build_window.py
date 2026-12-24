"""Windows for sharing builds: "My build" (copy) and "Open a build" (paste, compare, add what is missing)."""
from .common import *  # noqa: F401,F403
from .. import build, loadout


class BuildMixin:
    def show_my_build(self):
        """The current gear and traits as a text to share."""
        if self.char is None:
            return
        b = build.capture(self.char)
        if not (b.items or b.traits):
            return messagebox.showinfo(TITLE, t("build_empty"))
        win = DarkWindow(self, t("build_mine"), "760x560")
        ttk.Label(win.body, text=t("build_mine_note"), style="Muted.TLabel", wraplength=theme.px(720),
                  justify="left").pack(anchor="w", pady=(0, 8))
        top = ttk.Frame(win.body)
        top.pack(fill="x", pady=(0, 8))
        ttk.Label(top, text=t("build_name")).pack(side="left")
        name = tk.StringVar()
        ttk.Entry(top, textvariable=name, width=40).pack(side="left", padx=(8, 0))
        bar = ttk.Frame(win.body)
        bar.pack(side="bottom", fill="x", pady=(10, 0))
        done = ttk.Label(win.body, text="", style="Muted.TLabel")
        done.pack(side="bottom", anchor="w", pady=(6, 0))
        tbl = self._build_table(win.body, state=False)
        self._build_fill(tbl, build.compare(b, None), state=False)

        def copy(make):
            b.name = build.clean_name(name.get())
            self.clipboard_clear()
            self.clipboard_append(make(b))
            done.config(text=t("build_copied"))
        ttk.Button(bar, text=t("build_copy"), style="Accent.TButton",
                   command=lambda: copy(build.describe)).pack(side="left")
        ttk.Button(bar, text=t("build_copy_code"), command=lambda: copy(build.Build.code)).pack(side="left", padx=6)
        ttk.Button(bar, text=t("close"), command=win.destroy).pack(side="right")
        self._build_win = win
        return win

    def show_open_build(self):
        """Paste a build and compare it with the character. A build already in the clipboard opens at once."""
        if self.char is None:
            return
        win = DarkWindow(self, t("build_open"), "820x600")
        ttk.Label(win.body, text=t("build_open_note"), style="Muted.TLabel", wraplength=theme.px(780),
                  justify="left").pack(anchor="w", pady=(0, 8))
        title = ttk.Label(win.body, text="", style="Section.TLabel")
        title.pack(anchor="w")
        info = ttk.Label(win.body, text="", style="Muted.TLabel")
        info.pack(anchor="w", pady=(2, 8))
        bar = ttk.Frame(win.body)
        bar.pack(side="bottom", fill="x", pady=(10, 0))
        tbl = self._build_table(win.body, state=True)
        now = {"build": None, "rows": []}

        def missing():
            """Entries that can be added: skills come with the archetype's level, not from the catalog."""
            return [r.entry for r in now["rows"] if r.state == build.MISSING
                    and (r.entry["Type"] in ADD_RULES or r.entry["Type"] == "trait") and not r.entry.get("Disabled")]

        def refresh():
            b = now["build"]
            wear_btn.state(["!disabled" if b is not None and b.items else "disabled"])
            if b is None:
                return add_btn.state(["disabled"])
            rows = now["rows"] = build.compare(b, self.char)
            self._build_fill(tbl, rows, state=True)
            count = lambda s: sum(r.state == s for r in rows)
            title.config(text=b.name or t("build_open"))
            text = t("build_sum", count(build.OK), len(rows), count(build.MISSING) + count(build.UNKNOWN),
                     count(build.LOWER))
            if b.traits:
                text += "\n" + t("build_points", sum(p.level for p in b.traits), self.char.trait_budget()[1])
            info.config(text=text)
            n = len({e["Id"] for e in missing()})
            add_btn.config(text=t("build_add", n))
            add_btn.state(["!disabled" if n else "disabled"])

        def paste(quiet=False):
            try:
                text = self.clipboard_get()
            except tk.TclError:
                text = ""
            try:
                now["build"] = build.parse(text)
            except build.BuildError as e:
                if not quiet:
                    messagebox.showinfo(TITLE, t("build_" + e.reason), parent=win)
                return
            refresh()

        def add():
            self.add_many(missing(), parent=win)
            refresh()

        def wear():
            b = now["build"]
            if not messagebox.askyesno(TITLE, t("build_wear_ask"), parent=win):
                return
            res = self._edit(self.pd, t("build_worn", b.name or t("build_open")), lambda: loadout.wear(b, self.char))
            if res is None:
                return
            n, left = res
            if not n:
                self.undo_last()                            # nothing changed: leave no entry behind
            text = t("build_wear_done", n) if n else t("build_wear_same" if not left else "build_wear_none")
            if left:
                text += "\n\n" + t("build_wear_left") + "\n" + "\n".join("• %s: %s" % (
                    db().item_name(p.entry) if p.entry else p.id, t("build_left_" + why)) for p, why in left[:14])
                if len(left) > 14:
                    text += "\n…"
            refresh()
            messagebox.showinfo(TITLE, text, parent=win)

        def where(_e=None):
            sel = tbl.selected()
            e = now["rows"][int(sel)].entry if sel is not None else None
            if e is not None and e.get("Note"):
                messagebox.showinfo(db().item_name(e), t("where_get", e["Note"]), parent=win)
        ttk.Button(bar, text=t("build_paste"), style="Accent.TButton", command=paste).pack(side="left")
        add_btn = ttk.Button(bar, text=t("build_add", 0), command=add)
        add_btn.pack(side="left", padx=6)
        wear_btn = ttk.Button(bar, text=t("build_wear"), command=wear)
        wear_btn.pack(side="left")
        ttk.Button(bar, text=t("close"), command=win.destroy).pack(side="right")
        tbl.tv.bind("<Double-1>", where)
        tbl.on_menu(lambda: [(t("menu_where"), where,
                              bool((now["rows"][int(tbl.selected())].entry or {}).get("Note")))])
        refresh()
        paste(quiet=True)
        self._build_win = win
        return win

    # --- the list ------------------------------------------------------------------------------------------------

    def _build_table(self, parent, state):
        cols = [("slot", t("build_col_slot")), ("item", t("col_item")), ("lvl", t("col_level"))]
        widths = [130, 320, 130]
        if state:
            cols.append(("state", t("build_col_state")))
            widths.append(150)
        tbl = Table(parent, cols, [int(w * theme.SCALE) for w in widths], height=8)
        tbl.pack(fill="both", expand=True)
        return tbl

    @staticmethod
    def _build_level(e, level):
        if level is None or (e is not None and e["Type"] == "prism"):
            return ""
        if e is not None and e["Type"] == "fragment":
            return "%s (%d)" % (fragment_rank(level), level)
        return str(level) if e is not None and e["Type"] == "trait" else "+%d" % level

    def _build_fill(self, tbl, rows, state):
        tbl.clear()
        d = db()
        for i, r in enumerate(rows):
            e = r.entry
            name = d.item_name(e) if e is not None else r.part.id
            vals = ["" if r.sub else t("build_slot_" + r.slot), ("      " if r.sub else "") + name,
                    self._build_level(e, r.part.level)]
            tags = ()
            if state:
                text = t("build_" + r.state, self._build_level(e, r.have)) if r.state == build.LOWER else t(
                    "build_" + r.state)
                vals.append(text)
                tags = ("muted",) if r.state == build.OK else ("miss",) if r.state != build.UNKNOWN else ()
            tbl.add(i, vals, tags=tags)
