"""Secondary windows: change list, backups, about."""
from .common import *  # noqa: F401,F403
from .. import settings, shortcut
from .. import __version__, APP_NAME, AUTHOR, REPO_URL
from ..storage import prune_backups
from .. import updates
try:
    from .. import selfupdate
except ImportError:         # the script package comes without it
    selfupdate = None
from .. import whatsnew
from . import anim
from .common import _ask_int, _fmt_local, _INT_TYPES, _ask_int as ask_int  # noqa: F401


def _log_dir():
    """Where Remnant2SaveEditor.pyw sends editor.log (see the entry point)."""
    return os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "Remnant2SaveEditor")


class DialogsMixin:
    def show_changes(self):
        win = DarkWindow(self, t("changes_title"), "760x420")
        tbl = Table(win.body, [("file", t("col_file")), ("change", t("col_change"))], [140, 560], height=12)
        tbl.pack(fill="both", expand=True)

        def fill():
            tbl.clear()
            for i, (d, x) in enumerate(self.log):
                tbl.add(i, (d.name, x))
            if not self.log:
                tbl.add("none", ("", t("no_changes_yet")), tags=("muted",))
        fill()
        b = ttk.Frame(win.body)
        b.pack(fill="x", pady=(10, 0))
        b_undo = ttk.Button(b, text=t("undo_last"))
        b_redo = ttk.Button(b, text=t("redo"))
        b_all = ttk.Button(b, text=t("undo_all"))

        def sync_btns():
            b_undo.state(["!disabled" if self.log else "disabled"])
            b_all.state(["!disabled" if self.log else "disabled"])
            b_redo.state(["!disabled" if getattr(self, "redo_log", None) else "disabled"])

        def undo_one():
            self.undo_last()
            fill()
            sync_btns()

        def redo_one():
            self.redo_last()
            fill()
            sync_btns()

        def undo_every():
            if self.log and messagebox.askyesno(TITLE, t("discard"), parent=win, safe_default=True):
                self.undo_all()
                fill()
                sync_btns()
        b_undo.configure(command=undo_one)
        b_redo.configure(command=redo_one)
        b_all.configure(command=undo_every)
        b_undo.pack(side="left")
        b_redo.pack(side="left", padx=(6, 0))
        b_all.pack(side="left", padx=6)
        ttk.Button(b, text=t("close"), style="Accent.TButton", command=win.destroy).pack(side="right")
        sync_btns()

    def show_backups(self):
        doc = self.main_doc
        if doc is None:
            return
        sdir = save_dir_of(doc.path)
        win = DarkWindow(self, t("bk_title"), "900x520")
        tbl = Table(win.body, [("file", t("col_file")), ("src", t("col_source")), ("date", t("col_date")),
                               ("inside", t("col_inside")), ("size", t("col_size"))], [130, 110, 190, 330, -90],
                    height=13)
        tbl.pack(fill="both", expand=True)
        details = ttk.Label(win.body, text="", style="Muted.TLabel", wraplength=860, justify="left")
        details.pack(anchor="w", pady=(6, 0))
        rows, job = [], [None]
        known = self.__dict__.setdefault("_bk_inside", {})      # what a backup holds; the files never change

        def inside(b):
            """Archetypes and trait points of a profile, the active world of a world save."""
            try:
                sf = SaveFile.load(b["path"])
                if sf.is_profile:
                    ch = Profile(sf).active_character()
                    names = " / ".join(archetype_label(a) for a in (ch.archetype, ch.secondary) if a)
                    return t("bk_inside", names or "—", *ch.trait_budget())
                w = WorldSave(sf).active_world()
                return self._world_name(w) if w else "—"
            except Exception:                                   # damaged or foreign file: still listed
                return "—"

        def read_next(todo):
            """Read the backups one by one, small ones first, so the window opens at once."""
            job[0] = None
            if not todo or not tbl.winfo_exists():
                return
            i, b = todo.pop(0)
            key = (b["path"], b["mtime"], i18n.get_lang())
            if key not in known:
                known[key] = inside(b)
            tbl.tv.set(str(i), "inside", known[key])
            job[0] = self.after(1, read_next, todo)

        def fill():
            tbl.clear()
            if job[0] is not None:
                self.after_cancel(job[0])
            rows[:] = list_backups(sdir)
            for i, b in enumerate(rows):
                tbl.add(i, (b["target"], t("src_" + b["source"]), _fmt_local(b["mtime"]), "…",
                            "%.0f KB" % (b["size"] / 1024.0)))
            read_next(sorted(enumerate(rows), key=lambda x: x[1]["size"] > 200000))
            if not rows:
                tbl.add("none", (t("bk_none"), "", "", "", ""), tags=("muted",))

        def on_sel(_e=None):
            sel = tbl.selected()
            if sel is None or sel == "none":
                return
            b = rows[int(sel)]
            dcache = self.__dict__.setdefault("_bk_details", {})
            dkey = (b["path"], b["mtime"], i18n.get_lang())
            if dkey not in dcache:
                try:
                    sf = SaveFile.load(b["path"])
                    if sf.is_profile:
                        pr = Profile(sf)
                        ch = pr.active_character()
                        dcache[dkey] = t("bk_details_profile", len(pr.characters()),
                                         t("slot", ch.slot, archetype_label(ch.archetype),
                                           archetype_label(ch.secondary), ch.power_level) if ch else "—")
                    else:
                        ws = WorldSave(sf)
                        w = ws.active_world()
                        played = sf.data.objects[0].props["TimePlayed"].value / 3600.0
                        dcache[dkey] = t("bk_details_world", self._world_name(w) if w else "—",
                                         self._describe(w, *w.respawn) if w else "—", played)
                except Exception as ex:
                    dcache[dkey] = str(ex)
            details.config(text="%s\n%s" % (b["path"], dcache[dkey]))

        def do_restore():
            sel = tbl.selected()
            if sel is None or sel == "none":
                return
            b = rows[int(sel)]
            msg = t("bk_restore_confirm", b["target"], _fmt_local(b["mtime"]))
            if self.dirty:
                msg += t("bk_unsaved_note", len(self.log))
            if not messagebox.askyesno(TITLE, msg, parent=win):
                return
            if game_running():
                return messagebox.showerror(TITLE, t("game_running"), parent=win)
            try:
                target, safety = restore(b["path"], check_game=False)
            except Exception as ex:
                traceback.print_exc()
                return messagebox.showerror(TITLE, t("not_saved", ex), parent=win)
            main = self.main_doc.path
            self.load(main, quiet=True)
            fill()
            messagebox.showinfo(TITLE, t("bk_restored", target, b["path"], safety or "—"), parent=win)

        def open_dir():
            d = os.path.join(sdir, "_editor_backups")
            os.makedirs(d, exist_ok=True)
            if sys.platform == "win32":
                os.startfile(d)
            else:
                messagebox.showinfo(TITLE, d, parent=win)
        fill()
        tbl.tv.bind("<<TreeviewSelect>>", on_sel)
        tbl.tv.bind("<Double-1>", lambda e: do_restore())
        bar = ttk.Frame(win.body)
        bar.pack(fill="x", pady=(10, 0))
        ttk.Button(bar, text=t("restore_btn"), style="Accent.TButton", command=do_restore).pack(side="left")
        ttk.Button(bar, text=t("open_folder"), command=open_dir).pack(side="left", padx=6)
        ttk.Button(bar, text=t("close"), command=win.destroy).pack(side="right")
        keep_vals = [10, 20, 50, 100, 0]
        keep_cb = ttk.Combobox(bar, state="readonly", width=12,
                               values=[str(v) if v else t("bk_keep_all") for v in keep_vals])
        try:
            cur = int(settings.get("backups_keep"))
        except (TypeError, ValueError):
            cur = 20
        keep_cb.current(keep_vals.index(cur) if cur in keep_vals else 1)

        def on_keep(_e=None):
            v = keep_vals[keep_cb.current()]
            settings.set("backups_keep", v)
            removed = []
            if v:
                for base in sorted({b["target"][:-4] for b in rows if b["source"] == "editor"}):
                    removed += prune_backups(os.path.join(sdir, "_editor_backups"), base, keep=v)
            fill()
            if removed:
                self.set_status(t("bk_pruned", len(removed)))
        keep_cb.bind("<<ComboboxSelected>>", on_keep)
        keep_cb.pack(side="right", padx=(4, 14))
        ttk.Label(bar, text=t("bk_keep")).pack(side="right")
        ttk.Label(win.body, text=t("bk_note"), style="Muted.TLabel", wraplength=860).pack(anchor="w", pady=(8, 0))

    def show_about(self):
        import platform
        import webbrowser
        win = DarkWindow(self, t("about_title"), "720x540")
        bar = ttk.Frame(win.body)
        bar.pack(fill="x", side="bottom", pady=(10, 0))
        ttk.Button(bar, text="GitHub", command=lambda: webbrowser.open(REPO_URL)).pack(side="left")
        ttk.Button(bar, text=t("about_open_log"), command=lambda: self.open_log_folder(win)).pack(
            side="left", padx=(8, 0))
        ttk.Button(bar, text=t("upd_check_now"),
                   command=lambda: self.start_update_check(manual=True, parent=win)).pack(side="left", padx=(8, 0))
        ttk.Button(bar, text=t("wn_btn"), command=lambda: self.show_whats_new(parent=win)).pack(
            side="left", padx=(8, 0))
        if shortcut.SUPPORTED:
            b = ttk.Button(bar, text=t("sc_btn"), command=lambda: self.make_shortcut(win))
            b.pack(side="left", padx=(8, 0))
            set_tooltip(b, t("tip_sc"))
        ttk.Button(bar, text=t("close"), style="Accent.TButton", command=win.destroy).pack(side="right", padx=(8, 0))
        anim_var = tk.BooleanVar(value=settings.get("animations") is not False)
        ttk.Checkbutton(win.body, text=t("anim_box"), variable=anim_var,
                        command=lambda: settings.set("animations", bool(anim_var.get()))).pack(
                            side="bottom", anchor="w", pady=(4, 0))
        pop_var = tk.BooleanVar(value=settings.get("popups") is not False)
        ttk.Checkbutton(win.body, text=t("popups_box"), variable=pop_var,
                        command=lambda: self.set_popups(bool(pop_var.get()))).pack(
                            side="bottom", anchor="w", pady=(4, 0))
        win_var = tk.BooleanVar(value=settings.get("winter") is not False)

        def on_winter():
            settings.set("winter", bool(win_var.get()))
            if theme.is_winter() != theme.WINTER:       # nothing to redraw outside the winter months
                win.destroy()
                self.apply_theme()
                self.show_about()
        ttk.Checkbutton(win.body, text=t("winter_box"), variable=win_var, command=on_winter).pack(
            side="bottom", anchor="w", pady=(4, 0))
        upd_var = tk.BooleanVar(value=updates.enabled())
        ttk.Checkbutton(win.body, text=t("upd_check_box"), variable=upd_var,
                        command=lambda: settings.set("check_updates", bool(upd_var.get()))).pack(
                            side="bottom", anchor="w", pady=(10, 0))
        top = ttk.Frame(win.body)
        top.pack(fill="x")
        em = theme.image("emblem_64")
        if em is not None:
            ttk.Label(top, image=em).pack(side="left", padx=(0, 16))
        head = ttk.Frame(top)
        head.pack(side="left", fill="x")
        ttk.Label(head, text=APP_NAME, style="Brand.TLabel").pack(anchor="w")
        ttk.Label(head, text=t("about_version", __version__), style="Section.TLabel").pack(anchor="w")
        ttk.Label(head, text=t("about_tagline"), style="Muted.TLabel").pack(anchor="w", pady=(2, 0))

        def link(parent, text, url):
            lbl = tk.Label(parent, text=text, fg=theme.RED_GLOW, bg=theme.BG, cursor="hand2", font=theme.FONT)
            lbl.bind("<Button-1>", lambda e: webbrowser.open(url))
            lbl.bind("<Enter>", lambda e: lbl.config(fg=theme.BRIGHT))
            lbl.bind("<Leave>", lambda e: lbl.config(fg=theme.RED_GLOW))
            return lbl

        theme.section(win.body, t("about_author")).pack(fill="x", pady=(16, 4))
        row = ttk.Frame(win.body)
        row.pack(anchor="w")
        ttk.Label(row, text="%s · MIT  —  " % AUTHOR).pack(side="left")
        link(row, REPO_URL.replace("https://", ""), REPO_URL).pack(side="left")

        theme.section(win.body, t("about_credits")).pack(fill="x", pady=(14, 4))
        for name, who, lic, url in (
                ("lib.remnant2.saves", "Andrew Savinykh", "MIT", "https://github.com/AndrewSav/lib.remnant2.saves"),
                ("lib.remnant2.analyzer", "Andrew Savinykh", "MIT", "https://github.com/AndrewSav/lib.remnant2.analyzer"),
                ("Remnant 2 Prism Planner", "Andrew Savinykh", "MIT",
                 "https://github.com/AndrewSav/remnant-two-prism-planner"),
                ("RemnantOverseer", "Angelore", "MIT", "https://github.com/Angelore/remnant-two-overseer"),
                ("Montserrat", "The Montserrat Project Authors", "SIL OFL 1.1", "https://github.com/JulietaUla/Montserrat")):
            r = ttk.Frame(win.body)
            r.pack(anchor="w", pady=1)
            link(r, name, url).pack(side="left")
            ttk.Label(r, text="  %s · %s" % (who, lic), style="Muted.TLabel").pack(side="left")

        theme.section(win.body, t("about_files")).pack(fill="x", pady=(14, 4))
        frozen = getattr(sys, "frozen", False)
        info = [t("about_settings", settings.PATH)]
        # the .exe and the .pyw (no console) both log here; a console run prints to the terminal instead
        info.append(t("about_log", os.path.join(_log_dir(), "editor.log")))
        info.append("Python %s · Tk %s · %s" % (platform.python_version(), self.tk.call("info", "patchlevel"),
                                                "exe" if frozen else "source"))
        ttk.Label(win.body, text="\n".join(info), style="Muted.TLabel", justify="left", wraplength=600).pack(anchor="w")
        ttk.Label(win.body, text=t("about_disclaimer"), style="Muted.TLabel", wraplength=600,
                  justify="left").pack(anchor="w", pady=(14, 0))
        # the window grows to fit the content (Windows display scaling makes the text taller than 500 px)
        win.update_idletasks()
        need_w, need_h = win.winfo_reqwidth(), win.winfo_reqheight()
        max_w, max_h = win.winfo_screenwidth() - 40, win.winfo_screenheight() - 80
        if need_h > win.winfo_height() or need_w > win.winfo_width():
            win.geometry("%dx%d" % (min(max(640, need_w), max_w), min(max(win.winfo_height(), need_h), max_h)))

    def make_shortcut(self, parent=None):
        try:
            shortcut.create()
        except OSError as e:
            return messagebox.showerror(TITLE, t("sc_fail", e), parent=parent)
        messagebox.showinfo(TITLE, t("sc_done", shortcut.NAME), parent=parent)

    def show_whats_new(self, parent=None):
        """Short list of what changed in this version, in the editor's style, with a Close button."""
        lines = whatsnew.notes(__version__, i18n.get_lang())
        if not lines:
            if parent is not None:
                messagebox.showinfo(TITLE, t("wn_none", __version__), parent=parent)
            return
        win = DarkWindow(parent or self, t("wn_title", __version__), "660x520")
        bar = ttk.Frame(win.body)
        bar.pack(fill="x", side="bottom", pady=(12, 0))
        ttk.Button(bar, text=t("wn_full"), command=lambda: __import__("webbrowser").open(
            REPO_URL + "#changelog")).pack(side="left")
        close = ttk.Button(bar, text=t("close"), style="Accent.TButton", command=win.destroy)
        close.pack(side="right")
        top = ttk.Frame(win.body)
        top.pack(fill="x")
        em = theme.image("emblem_64")
        if em is not None:
            ttk.Label(top, image=em).pack(side="left", padx=(0, 16))
        head = ttk.Frame(top)
        head.pack(side="left", fill="x")
        ttk.Label(head, text=t("wn_head"), style="Brand.TLabel").pack(anchor="w")
        ttk.Label(head, text=t("about_version", __version__), style="Section.TLabel").pack(anchor="w")
        theme.section(win.body, t("wn_section")).pack(fill="x", pady=(14, 6))
        for line in lines:
            r = ttk.Frame(win.body)
            r.pack(fill="x", anchor="w", pady=2)
            tk.Label(r, text="◆", fg=theme.RED_HI, bg=theme.BG, font=theme.FONT_SUB).pack(side="left", anchor="n",
                                                                                       padx=(2, 10), pady=(3, 0))
            ttk.Label(r, text=line, wraplength=560, justify="left").pack(side="left", fill="x")
        close.focus_set()
        win.bind("<Return>", lambda e: win.destroy())
        win.update_idletasks()
        need = win.winfo_reqheight()
        if need > win.winfo_height():
            win.geometry("%dx%d" % (max(660, win.winfo_reqwidth()), min(need, win.winfo_screenheight() - 80)))
        # soft entrance: the window fades in, then the lines light up one after another
        anim.reveal(win, [c for c in win.body.winfo_children() if isinstance(c, ttk.Frame)])

    def open_log_folder(self, parent=None):
        """Open the folder that holds editor.log (the file to attach to a bug report)."""
        d = _log_dir()
        try:
            os.makedirs(d, exist_ok=True)
        except OSError:
            pass
        if sys.platform == "win32":
            os.startfile(d)
        else:
            messagebox.showinfo(TITLE, d, **({"parent": parent} if parent is not None else {}))

    def start_update_check(self, manual=False, parent=None):
        """Ask GitHub for the latest release in a background thread; the result is handled on the Tk thread."""
        if getattr(self, "_upd_busy", False):
            return
        self._upd_busy = True
        import queue
        import threading
        q = queue.Queue()

        def work():
            try:
                q.put(("ok", updates.fetch_latest_info()))
            except Exception as e:  # noqa: BLE001 - any network / format problem
                q.put(("err", "%s: %s" % (type(e).__name__, e)))
        threading.Thread(target=work, daemon=True).start()

        def poll():
            try:
                kind, val = q.get_nowait()
            except queue.Empty:
                self.after(300, poll)
                return
            self._upd_busy = False
            self._update_result(kind, val, manual, parent)
        self.after(300, poll)

    def _update_result(self, kind, val, manual, parent):
        import webbrowser
        if parent is not None:
            try:
                if not parent.winfo_exists():
                    parent = None
            except tk.TclError:
                parent = None
        kw = {"parent": parent} if parent is not None else {}
        if kind != "ok":
            if manual:
                messagebox.showerror(TITLE, t("upd_failed", val), **kw)
            return
        updates.mark_checked()
        tag, body = val
        if updates.is_newer(tag):
            if not manual and settings.get("skipped_version") == tag:
                return
            choice = self.show_update_dialog(tag, updates.change_lines(body), parent)
            if choice == "install":
                self.install_update(tag)
            elif choice == "open":
                webbrowser.open(updates.RELEASES_URL)
            elif choice == "skip":
                settings.set("skipped_version", tag)
        elif manual:
            messagebox.showinfo(TITLE, t("upd_uptodate", __version__), **kw)

    def show_update_dialog(self, tag, lines, parent=None):
        """A newer release exists: its changes (from the GitHub release notes, English) and what to do.
        Returns "install" (only where the program can replace itself), "open", "later" or "skip"."""
        can_install = selfupdate is not None and selfupdate.available()
        result = {"v": "later"}
        win = DarkWindow(parent or self, t("upd_title"), "640x460")
        body = win.body
        top = ttk.Frame(body)
        top.pack(fill="x")
        em = theme.image("emblem_64")
        if em is not None:
            ttk.Label(top, image=em).pack(side="left", padx=(0, 16))
        head = ttk.Frame(top)
        head.pack(side="left", fill="x")
        ttk.Label(head, text=t("upd_head", tag), style="Brand.TLabel").pack(anchor="w")
        ttk.Label(head, text=t("upd_have", __version__), style="Muted.TLabel").pack(anchor="w", pady=(2, 0))

        def done(v):
            result["v"] = v
            win.destroy()
        bar = ttk.Frame(body)
        bar.pack(fill="x", side="bottom", pady=(12, 0))
        main = "install" if can_install else "open"
        b_open = ttk.Button(bar, text=t("upd_" + main), style="Accent.TButton", command=lambda: done(main))
        b_open.pack(side="left")
        if can_install:
            ttk.Button(bar, text=t("upd_page"), command=lambda: done("open")).pack(side="left", padx=(8, 0))
        ttk.Button(bar, text=t("upd_skip"), command=lambda: done("skip")).pack(side="right")
        ttk.Button(bar, text=t("upd_later"), command=lambda: done("later")).pack(side="right", padx=(0, 8))
        ttk.Label(body, text=t("upd_note_install" if can_install else "upd_note"), style="Muted.TLabel",
                  wraplength=580, justify="left").pack(
            side="bottom", anchor="w", pady=(10, 0))
        if lines:
            theme.section(body, t("upd_changes")).pack(fill="x", pady=(14, 6))
            for line in lines:
                r = ttk.Frame(body)
                r.pack(fill="x", anchor="w", pady=1)
                tk.Label(r, text="◆", fg=theme.RED_HI, bg=theme.BG, font=theme.FONT_SUB).pack(
                    side="left", anchor="n", padx=(2, 10), pady=(3, 0))
                ttk.Label(r, text=line, wraplength=540, justify="left").pack(side="left", fill="x")
        b_open.focus_set()
        win.bind("<Return>", lambda e: done(main))
        win.update_idletasks()
        need = win.winfo_reqheight()
        if need > win.winfo_height():
            win.geometry("%dx%d" % (max(win.winfo_width(), win.winfo_reqwidth()),
                                    min(need, win.winfo_screenheight() - 80)))
        anim.reveal(win, [c for c in body.winfo_children() if isinstance(c, ttk.Frame)])
        self.wait_window(win)
        return result["v"]

    def finish_update(self):
        """After every start: delete the files that an update replaced."""
        if selfupdate is not None and selfupdate.install_dir() is not None:
            import threading
            threading.Thread(target=selfupdate.clean_up, daemon=True).start()

    def install_update(self, tag):
        """Download the new version with a progress window, swap the files and start it."""
        import queue
        import threading
        import webbrowser
        if not self._confirm_discard():
            return
        up, q, stop = selfupdate.Update(tag), queue.Queue(), threading.Event()
        win = DarkWindow(self, t("upd_title"), "520x200")
        ttk.Label(win.body, text=t("upd_head", tag), style="Section.TLabel").pack(anchor="w")
        text = ttk.Label(win.body, text=t("upd_loading"), style="Muted.TLabel")
        text.pack(anchor="w", pady=(6, 10))
        track = tk.Canvas(win.body, height=theme.px(8), bg=theme.PANEL2, highlightthickness=0, bd=0)
        track.pack(fill="x")
        fill = track.create_rectangle(0, 0, 0, theme.px(8), fill=theme.RED_HI, outline="")
        cancel = ttk.Button(win.body, text=t("cancel"), command=stop.set)
        cancel.pack(side="bottom", anchor="e")
        win.protocol("WM_DELETE_WINDOW", stop.set)
        win.bind("<Escape>", lambda e: stop.set())

        def work():
            try:
                up.fetch(lambda done, total: q.put(("part", (done, total))), stop.is_set)
                q.put(("ok", None))
            except selfupdate.UpdateError as e:
                q.put(("err", e))
            except Exception as e:  # noqa: BLE001 - whatever it is, the old version keeps working
                q.put(("err", selfupdate.UpdateError("archive", "%s: %s" % (type(e).__name__, e))))
        threading.Thread(target=work, daemon=True).start()

        def failed(e):
            win.destroy()
            if e.code == "cancelled":
                return self.set_status(t("upd_cancelled"))
            if messagebox.askyesno(TITLE, t("upd_broken" if e.code == "broken" else "upd_install_failed", t("upd_err_" + e.code), e.detail or "—")):
                webbrowser.open(updates.RELEASES_URL)

        def poll():
            last = None
            while True:
                try:
                    last = q.get_nowait()
                except queue.Empty:
                    break
                if last[0] != "part":
                    break
            if last is None:
                return self.after(80, poll)
            kind, val = last
            if kind == "err":
                return failed(val)
            if kind == "part":
                track.coords(fill, 0, 0, track.winfo_width() * val[0] / val[1], theme.px(8))
                text.config(text=t("upd_loaded", val[0] / 1048576.0, val[1] / 1048576.0))
                return self.after(80, poll)
            if stop.is_set():
                up.discard()
                return failed(selfupdate.UpdateError("cancelled"))
            text.config(text=t("upd_swapping"))
            cancel.state(["disabled"])
            win.update_idletasks()
            self._save_ui_state()
            try:
                up.install()
            except selfupdate.UpdateError as e:
                return failed(e)
            # from here on nothing new may be imported: the exe that holds the modules is another one now
            try:
                up.restart()
            finally:
                os._exit(0)
        self.after(80, poll)

    def show_quest_items(self):
        """Quest items of the selected world (they live in save_N.sav, not in the character inventory)."""
        from ..world import DUPLICABLE_QUEST_ITEMS
        if self.ws is None:
            return messagebox.showinfo(TITLE, t("qi_no_world"))
        win = DarkWindow(self, t("qi_title"), "760x440")
        ttk.Label(win.body, text=t("qi_note"), style="Muted.TLabel", wraplength=720,
                  justify="left").pack(anchor="w", pady=(0, 8))
        tbl = Table(win.body, [("world", t("world")), ("item", t("col_item")), ("id", "ID")], [220, 400, -60],
                    height=12)
        tbl.pack(fill="both", expand=True)
        rows = {}

        def fill():
            tbl.clear()
            rows.clear()
            n = 0
            for w in self.ws.worlds():
                for q in w.quest_items():
                    key = "%d:%d" % (w.slot, q.id)
                    rows[key] = (w.slot, q.id)
                    dup = any(k in q.path for k in DUPLICABLE_QUEST_ITEMS)
                    tbl.add(key, (self._world_name(w) + (t("active_mark") if w.active else ""), q.name, q.id),
                            tags=() if dup else ("muted",))
                    n += 1
            if not n:
                tbl.add("none", ("", t("qi_empty"), ""), tags=("muted",))

        def duplicate():
            sel = tbl.selected()
            if sel not in rows:
                return messagebox.showinfo(TITLE, t("qi_pick"), parent=win)
            slot, qid = rows[sel]
            w = next(x for x in self.ws.worlds() if x.slot == slot)
            q = next(x for x in w.quest_items() if x.id == qid)
            if not any(k in q.path for k in DUPLICABLE_QUEST_ITEMS):
                return messagebox.showinfo(TITLE, t("qi_not_dup", q.name), parent=win)
            n = _ask_int(win, q.name, t("qi_copies"), 2, 1, 20)
            if n is None:
                return
            name = q.name
            self._edit(self.wd, t("qi_done", name, n),
                       lambda: next(x for x in self.ws.worlds() if x.slot == slot).duplicate_quest_item(
                           next(x for x in next(y for y in self.ws.worlds() if y.slot == slot).quest_items()
                                if x.id == qid), n))
            fill()

        def add_pin():
            """Add a quest item (ADDABLE_QUEST_ITEMS: the Override Pin) to the world of the selected row, or to
            the active world when nothing is selected."""
            from ..world import ADDABLE_QUEST_ITEMS
            sel = tbl.selected()
            worlds = self.ws.worlds()
            slot = rows[sel][0] if sel in rows else self.ws.active_slot
            w = next((x for x in worlds if x.slot == slot), None) or (worlds[0] if worlds else None)
            if w is None:
                return messagebox.showinfo(TITLE, t("qi_no_world"), parent=win)
            e = db().by_id_ci(ADDABLE_QUEST_ITEMS[0])
            name, path, wslot = db().item_name(e), e["ProfileId"], w.slot
            if any(q.path.lower() == path.lower() for q in w.quest_items()):
                return messagebox.showinfo(TITLE, t("qi_add_have", name, self._world_name(w)), parent=win)
            if not messagebox.askyesno(TITLE, t("qi_add_confirm", name, self._world_name(w)), parent=win):
                return
            self._edit(self.wd, t("qi_added", name, self._world_name(w)),
                       lambda: next(x for x in self.ws.worlds() if x.slot == wslot).add_quest_item(path))
            fill()
        fill()
        b = ttk.Frame(win.body)
        b.pack(fill="x", pady=(10, 0))
        ttk.Button(b, text=t("qi_dup_btn"), command=duplicate).pack(side="left")
        ttk.Button(b, text=t("qi_add_btn"), command=add_pin).pack(side="left", padx=(6, 0))
        ttk.Button(b, text=t("close"), style="Accent.TButton", command=win.destroy).pack(side="right")
