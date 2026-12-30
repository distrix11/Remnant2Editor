"""Sharing builds by code: copying is one click, "Paste a build" shows the code, what is in it, and wears it.
"My builds" keeps builds under names of their own."""
from .common import *  # noqa: F401,F403
from .. import build, loadout, mybuilds, prism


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
        self.toast(t("build_copied", code[:28] + "…"), ok=True)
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
                        insertbackground=theme.TEXT, selectbackground=theme.RED, selectforeground=theme.ON_RED,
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
                if r.state == build.MISSING and not r.roll and r.entry["Type"] in ADD_RULES and not r.entry.get("Disabled"):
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
            prism_var.set(False)                                # a stranger's prism goes on only when asked for
            prism_box.state(["disabled"])
            level_box.state(["disabled"])
            keep_btn.state(["disabled" if bad else "!disabled"])
            if bad:
                note.config(text=t("build_" + bad) if text else t("build_waiting"),
                            style="Warn.TLabel" if text else "Muted.TLabel")
                return wear_btn.state(["disabled"])
            arch = self._build_archs(b)
            have, total = self._build_owned(now["rows"])
            prism_box.state(["!disabled" if b.rolls else "disabled"])
            same = self._is_worn(b) and not loadout.raise_levels(b, self.char, apply=False)
            note.config(style="Muted.TLabel", text=now["from"] + t("build_good", b.name or arch, have, total)
                        + (" " + t("build_wear_same") if same else ""))
            wear_btn.state(["!disabled" if b.items and not same else "disabled"])
            level_box.state(["!disabled"])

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
            n = self._wear_build(now["build"], win, missing() if add_var.get() else [],
                                 rolls=prism_var.get(), levels=level_var.get())
            if n:
                win.destroy()
            elif n == 0:
                read()

        def where(_e=None):
            sel = tbl.selected()
            e = now["rows"][int(sel)].entry if sel is not None else None
            if e is not None and e.get("Note"):
                messagebox.showinfo(db().item_name(e), t("where_get", e["Note"]), parent=win)
        paste_btn.config(command=paste)
        wear_btn = ttk.Button(bar, text=t("build_wear"), style="Accent.TButton", command=wear)
        wear_btn.pack(side="left")
        opts = ttk.Frame(win.body)
        opts.pack(side="bottom", fill="x", pady=(10, 0))
        add_box = ttk.Checkbutton(opts, text="", variable=add_var)
        add_box.pack(anchor="w", pady=(0, 6))
        level_var = tk.BooleanVar(value=False)
        level_box = ttk.Checkbutton(opts, text=t("build_lvl"), variable=level_var)
        level_box.pack(side="left")
        prism_var = tk.BooleanVar(value=False)
        prism_box = ttk.Checkbutton(opts, text=t("build_prism"), variable=prism_var)
        prism_box.pack(side="left", padx=(18, 0))
        ttk.Button(bar, text=t("close"), command=win.destroy).pack(side="right")
        keep_btn = ttk.Button(bar, text=t("mb_keep"), command=lambda: self._keep_build(now["build"], win))
        keep_btn.pack(side="right", padx=(0, 8))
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
        self._build_win, self._build_field, self._build_prism, self._build_do = win, field, prism_var, wear
        self._build_level_var, self._build_wear_btn = level_var, wear_btn
        return win

    def _wear_build(self, b, win, extra=(), traits=False, rolls=False, levels=False):
        """Put a build on as one change; `extra`: items to add first, `traits`: spend the points as in the build too,
        `rolls`: give the prism its bonuses too, `levels`: upgrade to the levels of the build too. Says what was left out. Returns the number of changes, None if nothing could be edited."""
        def change():
            for e in extra:
                inst, has_qty = ADD_RULES[e["Type"]]
                self.char.add_item(e["ProfileId"], 1 if has_qty else None, inst)
            n, left = loadout.wear(b, self.char)
            m, less = loadout.spread_traits(b, self.char) if traits else (0, [])    # after the archetypes: the limits
            k, odd = loadout.set_prism(b, self.char) if rolls else (0, [])          # of the traits depend on them
            if k:                                               # its bonuses are in: which prism it is does not matter
                left = [x for x in left if (x[0].entry or {}).get("Type") != "prism"]
            up = loadout.raise_levels(b, self.char) if levels else 0
            return n + m + k + up, left + less + odd, k, m, up
        res = self._edit(self.pd, t("build_worn"), change)
        if res is None:
            return None
        n, left, k, m, up = res
        if not n and not extra:
            self.undo_last()                                    # nothing changed: leave no entry behind
        text = t("build_on") if n else t("build_wear_none" if left else
                                         "build_wear_same")
        if m:
            text += "\n\n" + t("build_traits_done")
        if up:
            text += "\n\n" + t("build_lvl_done", up)
        if k:
            text += "\n\n" + t("build_prism_done")
        elif not n and not left and not levels and loadout.raise_levels(b, self.char, apply=False):
            text = t("build_lvl_only")
        elif not n and not left and not rolls and b.rolls and not self._is_worn(b):
            text = t("build_prism_only")
        if left:
            text += "\n\n" + t("build_wear_left") + "\n" + "\n".join("• %s: %s" % (
                db().item_name(p.entry) if p.entry else p.id, t("build_left_" + why)) for p, why in left[:14])
            if len(left) > 14:
                text += "\n…"
        dlc = sum((e.get("World") or "").startswith("World_DLC") for e in extra)
        if dlc:
            text += "\n\n" + t("many_dlc", dlc)
        messagebox.showinfo(TITLE, text, parent=win)
        return n

    def _is_worn(self, b):
        """The character wears exactly the items of this build, with the same prism (traits aside)."""
        def ids(p):
            return p.id, sorted(x.id for x in p.parts)
        now = build.capture(self.char)
        worn = now.items
        if b.rolls and sorted(b.rolls) != sorted(now.rolls):
            return False
        return bool(b.items) and set(b.items) == set(worn) and all(ids(b.items[s]) == ids(worn[s]) for s in worn)

    @staticmethod
    def _build_owned(rows):
        """(items of the build the character has, all of them); the bonuses of a prism are no items."""
        its = [r for r in rows if not r.roll]
        return sum(r.state in (build.OK, build.LOWER) for r in its), len(its)

    @staticmethod
    def _build_archs(b):
        return " / ".join(archetype_label(loadout.arch_of(p.entry["ProfileId"])) for p in
                          (b.items.get(21), b.items.get(22)) if p is not None and p.entry)

    # --- my builds -----------------------------------------------------------------------------------------------

    def _store_builds(self, saved, win):
        try:
            mybuilds.store(saved)
            return True
        except OSError as e:
            messagebox.showerror(TITLE, t("mb_no_write", e), parent=win)
            return False

    def _keep_build(self, b, win):
        """Ask for a name and save a build under it. Returns the name, or None."""
        saved = mybuilds.load()
        name = simpledialog.askstring(t("mb_title"), t("mb_name"), b.name or self._build_archs(b), parent=win)
        name = build.clean_name(name)
        if not name:
            return None
        i = mybuilds.find(saved, name)
        if i is None and len(saved) >= mybuilds.MAX_BUILDS:
            messagebox.showinfo(TITLE, t("mb_full", mybuilds.MAX_BUILDS), parent=win)
            return None
        if i is not None and not messagebox.askyesno(TITLE, t("mb_replace", saved[i].name), parent=win):
            return None
        new = mybuilds.Saved(name, build.Build(b.items, b.traits, name, b.rolls))
        if i is None:
            saved.append(new)
        else:
            saved[i] = new
        if not self._store_builds(saved, win):
            return None
        self.set_status(t("mb_saved", name), dirty=self.dirty)
        self.toast(t("mb_saved", name), ok=True)
        return name

    def show_my_builds(self):
        """The saved builds, what is in the picked one, and a button to put it on."""
        if self.char is None:
            return
        win = DarkWindow(self, t("mb_title"), "860x660")
        saved, rows = [], []
        top = ttk.Frame(win.body)
        top.pack(fill="x", pady=(0, 8))
        ttk.Button(top, text=t("mb_save_now"), style="Accent.TButton", command=lambda: keep()).pack(side="left")
        ttk.Label(top, text=t("mb_note"), style="Muted.TLabel", wraplength=theme.px(560), justify="left").pack(
            side="left", padx=(12, 0))
        bar = ttk.Frame(win.body)
        bar.pack(side="bottom", fill="x", pady=(10, 0))
        lst = Table(win.body, [("name", t("mb_col_name")), ("arch", t("mb_col_arch")), ("have", t("mb_col_have")),
                               ("on", "")], [300, 260, 120, 90], height=6)
        lst.pack(fill="both", expand=True, pady=(0, 8))
        tbl = self._build_table(win.body)
        spread = tk.BooleanVar(value=settings.get("build_traits") is not False)
        rolls = tk.BooleanVar(value=settings.get("build_prism") is True)
        lift = tk.BooleanVar(value=settings.get("build_levels") is True)

        def fill(pick=None):
            """Read the file again and show it; `pick`: the name to select."""
            saved[:] = mybuilds.load()
            lst.clear()
            for i, s in enumerate(saved):
                cmp_ = build.compare(s.build, self.char)
                have, total = self._build_owned(cmp_)
                lst.add(i, (s.name, self._build_archs(s.build), t("mb_have", have, total),
                            t("mb_on") if self._is_worn(s.build) else ""))
            if not saved:
                lst.add("none", (t("mb_none"), "", "", ""), tags=("muted",))
            i = mybuilds.find(saved, pick) if pick else None
            if saved:
                lst.select(i if i is not None else 0)
            show()

        def current():
            sel = lst.selected()
            return saved[int(sel)] if sel not in (None, "none") and int(sel) < len(saved) else None

        def show(_e=None):
            s = current()
            rows[:] = build.compare(s.build, self.char) if s is not None else []
            self._build_fill(tbl, rows)
            for b in need_one:
                b.state(["!disabled" if s is not None else "disabled"])

        def keep():
            b = build.capture(self.char)
            if not (b.items or b.traits):
                return messagebox.showinfo(TITLE, t("build_empty"), parent=win)
            name = self._keep_build(b, win)
            if name:
                fill(name)

        def wear():
            s = current()
            if s is None:
                return
            settings.set("build_traits", bool(spread.get()))
            settings.set("build_prism", bool(rolls.get()))
            settings.set("build_levels", bool(lift.get()))
            if self._wear_build(s.build, win, traits=spread.get(), rolls=rolls.get(),
                                levels=lift.get()):
                win.destroy()

        def rename():
            s = current()
            if s is None:
                return
            name = build.clean_name(simpledialog.askstring(t("mb_title"), t("mb_name"), s.name, parent=win))
            if not name or name == s.name:
                return
            other = mybuilds.find(saved, name)
            if other is not None and saved[other] is not s:
                return messagebox.showinfo(TITLE, t("mb_taken", name), parent=win)
            s.name = name
            self._store_builds(saved, win)
            fill(name)

        def delete():
            s = current()
            if s is None or not messagebox.askyesno(TITLE, t("mb_delete_ask", s.name), parent=win, safe_default=True):
                return
            saved.remove(s)
            self._store_builds(saved, win)
            fill()

        def copy():
            s = current()
            if s is not None:
                self.copy_text(build.Build(s.build.items, s.build.traits, s.name, s.build.rolls).code())
                self.set_status(t("mb_copied", s.name), dirty=self.dirty)
        wear_btn = ttk.Button(bar, text=t("build_wear"), style="Accent.TButton", command=wear)
        wear_btn.pack(side="left")
        opts = ttk.Frame(win.body)
        opts.pack(side="bottom", fill="x", pady=(10, 0), before=lst)
        ttk.Checkbutton(opts, text=t("mb_spread"), variable=spread).pack(side="left")
        ttk.Checkbutton(opts, text=t("build_lvl"), variable=lift).pack(side="left", padx=(18, 0))
        ttk.Checkbutton(opts, text=t("build_prism"), variable=rolls).pack(side="left", padx=(18, 0))
        ttk.Button(bar, text=t("close"), command=win.destroy).pack(side="right")
        del_btn = ttk.Button(bar, text=t("mb_delete"), command=delete, width=-1)
        ren_btn = ttk.Button(bar, text=t("mb_rename"), command=rename, width=-1)
        copy_btn = ttk.Button(bar, text=t("mb_copy"), command=copy, width=-1)
        for b in (del_btn, ren_btn, copy_btn):
            b.pack(side="right", padx=(0, 8))
        need_one = (wear_btn, del_btn, ren_btn, copy_btn)
        lst.tv.bind("<<TreeviewSelect>>", show)
        lst.on_activate(wear)
        lst.on_menu(lambda: [] if current() is None else [
            (t("build_wear"), wear), (t("mb_copy"), copy), (t("mb_rename"), rename), None, (t("mb_delete"), delete)])
        fill()
        self._mb_win, self._mb_list, self._mb_spread, self._mb_prism = win, lst, spread, rolls
        self._mb_levels = lift
        self._mb_do = {"keep": keep, "wear": wear, "rename": rename, "delete": delete, "copy": copy}
        return win

    # --- the list ------------------------------------------------------------------------------------------------

    def _build_table(self, parent):
        cols = [("slot", t("build_col_slot")), ("item", t("col_item")), ("lvl", t("col_level")),
                ("state", t("build_col_state"))]
        tbl = Table(parent, cols, [130, 320, 130, 150], height=8)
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
            name = prism.bonus_name(r.part.id) if r.roll else d.item_name(e) if e is not None else r.part.id
            state = t("build_" + r.state, self._build_level(e, r.have)) if r.state == build.LOWER else t(
                "build_" + r.state)
            vals = ["" if r.sub else t("build_slot_" + r.slot), ("            " if r.roll else "      " if r.sub else "") + name,
                    self._build_level(e, r.part.level), state]
            tags = ("muted",) if r.state == build.OK else ("miss",) if r.state != build.UNKNOWN else ()
            tbl.add(i, vals, tags=tags)
