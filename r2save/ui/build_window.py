"""Sharing builds by code: copying is one click, "Paste a build" shows the code, what is in it, and wears it."""
from .common import *  # noqa: F401,F403
from .. import build, loadout


class BuildMixin:
    def copy_build(self):
        """The code of the current gear and traits goes to the clipboard; the button says so for a moment."""
        if self.char is None:
            return
        b = build.capture(self.char)
        if not (b.items or b.traits):
            return messagebox.showinfo(TITLE, t("build_empty"))
        code = b.code()
        self.clipboard_clear()
        self.clipboard_append(code)
        self.set_status(t("build_copied", code[:28] + "…"), dirty=self.dirty)
        btn = self.build_copy_btn
        btn.config(text=t("build_copied_btn"))

        def back():
            try:
                btn.config(text=t("build_mine_btn"))
            except tk.TclError:
                pass                                            # the window was rebuilt meanwhile
        self.after(2000, back)

    def show_paste_build(self):
        """A field with the code, the build it holds compared with the character, and one button to wear it."""
        if self.char is None:
            return
        win = DarkWindow(self, t("build_open"), "820x640")
        ttk.Label(win.body, text=t("build_field"), style="Muted.TLabel").pack(anchor="w", pady=(0, 4))
        top = ttk.Frame(win.body)
        top.pack(fill="x")
        field = tk.Text(top, height=4, width=10, wrap="char", undo=True, bg=theme.FIELD, fg=theme.TEXT,
                        insertbackground=theme.TEXT, selectbackground=theme.RED, selectforeground=theme.BRIGHT,
                        relief="flat", highlightthickness=1, highlightbackground=theme.BORDER,
                        highlightcolor=theme.RED_HI, padx=theme.px(8), pady=theme.px(6), font=("Consolas", 10))
        paste_btn = ttk.Button(top, text=t("build_paste"))
        paste_btn.pack(side="right", anchor="n", padx=(8, 0))
        field.pack(side="left", fill="x", expand=True)
        note = ttk.Label(win.body, text="", style="Muted.TLabel", wraplength=theme.px(780), justify="left")
        note.pack(anchor="w", pady=(6, 8))
        bar = ttk.Frame(win.body)
        bar.pack(side="bottom", fill="x", pady=(10, 0))
        tbl = self._build_table(win.body)
        now = {"build": None, "rows": [], "from": ""}
        add_var = tk.BooleanVar(value=False)

        def missing():
            """Items the editor can add: skills come with the archetype's level, not from the catalog."""
            out = {}
            for r in now["rows"]:
                if r.state == build.MISSING and r.entry["Type"] in ADD_RULES and not r.entry.get("Disabled"):
                    out[r.entry["Id"]] = r.entry
            return list(out.values())

        def read(*_):
            """The field changed: say at once whether the code is good and what is in it."""
            field.edit_modified(False)
            text = field.get("1.0", "end").strip()
            now["build"], now["rows"], bad = None, [], None
            try:
                now["build"] = b = build.parse(text)
                now["rows"] = build.compare(b, self.char)
            except build.BuildError as e:
                bad = e.reason
            self._build_fill(tbl, now["rows"])
            n = len(missing())
            add_box.config(text=t("build_add", n))
            add_box.state(["!disabled" if n else "disabled"])
            if not n:
                add_var.set(False)
            if bad:
                note.config(text=t("build_" + bad) if text else t("build_waiting"),
                            style="Warn.TLabel" if text else "Muted.TLabel")
                return wear_btn.state(["disabled"])
            arch = " / ".join(archetype_label(loadout.arch_of(p.entry["ProfileId"])) for p in
                              (b.items.get(21), b.items.get(22)) if p is not None and p.entry)
            have = sum(r.state in (build.OK, build.LOWER) for r in now["rows"])
            worn = build.capture(self.char).items
            same = b.items and set(b.items) == set(worn) and all(ids(b.items[s]) == ids(worn[s]) for s in worn)
            note.config(style="Muted.TLabel", text=now["from"] + t("build_good", b.name or arch, have, len(now["rows"]))
                        + (" " + t("build_wear_same") if same else ""))
            wear_btn.state(["!disabled" if b.items and not same else "disabled"])

        def ids(p):
            return p.id, sorted(x.id for x in p.parts)

        def put(text, origin):
            now["from"] = origin
            field.delete("1.0", "end")
            field.insert("1.0", text)
            field.edit_modified(False)
            read()

        def clipboard():
            try:
                return self.clipboard_get()[:20000]
            except tk.TclError:
                return ""

        def paste():
            put(build.find_code(clipboard()) or clipboard().strip(), t("build_from_clip") + " ")

        def typed(_e=None):
            if field.edit_modified():
                now["from"] = ""
                read()

        def key(e):
            """Ctrl+V and Ctrl+A in any keyboard layout. Pasting replaces what is in the field."""
            code = e.keycode if sys.platform == "win32" else {"v": 86, "a": 65}.get(e.keysym.lower())
            if code == 86:
                paste()
                return "break"
            if code == 65:
                field.tag_add("sel", "1.0", "end-1c")
                return "break"
            return None

        def wear():
            b, extra = now["build"], missing() if add_var.get() else []

            def change():
                for e in extra:
                    inst, has_qty = ADD_RULES[e["Type"]]
                    self.char.add_item(e["ProfileId"], 1 if has_qty else None, inst)
                return loadout.wear(b, self.char)
            res = self._edit(self.pd, t("build_worn"), change)
            if res is None:
                return
            n, left = res
            if not n and not extra:
                self.undo_last()                                # nothing changed: leave no entry behind
            text = t("build_wear_done") if n else t("build_wear_none")
            if left:
                text += "\n\n" + t("build_wear_left") + "\n" + "\n".join("• %s: %s" % (
                    db().item_name(p.entry) if p.entry else p.id, t("build_left_" + why)) for p, why in left[:14])
                if len(left) > 14:
                    text += "\n…"
            dlc = sum((e.get("World") or "").startswith("World_DLC") for e in extra)
            if dlc:
                text += "\n\n" + t("many_dlc", dlc)
            messagebox.showinfo(TITLE, text, parent=win)
            if n:
                win.destroy()
            else:
                read()

        def where(_e=None):
            sel = tbl.selected()
            e = now["rows"][int(sel)].entry if sel is not None else None
            if e is not None and e.get("Note"):
                messagebox.showinfo(db().item_name(e), t("where_get", e["Note"]), parent=win)
        paste_btn.config(command=paste)
        wear_btn = ttk.Button(bar, text=t("build_wear"), style="Accent.TButton", command=wear)
        wear_btn.pack(side="left")
        add_box = ttk.Checkbutton(bar, text="", variable=add_var)
        add_box.pack(side="left", padx=(12, 0))
        ttk.Button(bar, text=t("close"), command=win.destroy).pack(side="right")
        tbl.tv.bind("<Double-1>", where)
        tbl.on_menu(lambda: [(t("menu_where"), where,
                              bool((now["rows"][int(tbl.selected())].entry or {}).get("Note")))])
        field.bind("<<Modified>>", typed)
        field.bind("<Control-KeyPress>", key)
        try:                                                    # a build in the clipboard is put in right away;
            build.parse(clipboard())                            # anything else there is nobody's business
            paste()
        except build.BuildError:
            read()
        field.focus_set()
        self._build_win, self._build_field = win, field
        return win

    # --- the list ------------------------------------------------------------------------------------------------

    def _build_table(self, parent):
        cols = [("slot", t("build_col_slot")), ("item", t("col_item")), ("lvl", t("col_level")),
                ("state", t("build_col_state"))]
        tbl = Table(parent, cols, [int(w * theme.SCALE) for w in (130, 320, 130, 150)], height=8)
        tbl.pack(fill="both", expand=True)
        return tbl

    @staticmethod
    def _build_level(e, level):
        if level is None or (e is not None and e["Type"] == "prism"):
            return ""
        if e is not None and e["Type"] == "fragment":
            return "%s (%d)" % (fragment_rank(level), level)
        return str(level) if e is not None and e["Type"] == "trait" else "+%d" % level

    def _build_fill(self, tbl, rows):
        tbl.clear()
        d = db()
        for i, r in enumerate(rows):
            e = r.entry
            name = d.item_name(e) if e is not None else r.part.id
            state = t("build_" + r.state, self._build_level(e, r.have)) if r.state == build.LOWER else t(
                "build_" + r.state)
            vals = ["" if r.sub else t("build_slot_" + r.slot), ("      " if r.sub else "") + name,
                    self._build_level(e, r.part.level), state]
            tags = ("muted",) if r.state == build.OK else ("miss",) if r.state != build.UNKNOWN else ()
            tbl.add(i, vals, tags=tags)
