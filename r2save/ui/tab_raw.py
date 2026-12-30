"""All fields tab: raw editor for any scalar property."""
from .common import *  # noqa: F401,F403
from .common import _ask_int, _fmt_local, _INT_TYPES, _ask_int as ask_int  # noqa: F401


def _raw_editable(p):
    typ = p.type.name
    if typ in _INT_TYPES or typ in ("FloatProperty", "DoubleProperty", "StrProperty"):
        return True
    return typ == "ByteProperty" and isinstance(p.value, ByteProp) and p.value.enum_name.name == "None"


class RawTab:
    def _tab_raw(self):
        f = self._frame(t("tab_raw"), "raw")
        ttk.Label(f, text=t("raw_warn"), style="Warn.TLabel", wraplength=theme.px(1050)).pack(anchor="w", pady=(0, 6))
        top = ttk.Frame(f)
        top.pack(fill="x", pady=(0, 6))
        ttk.Label(top, text=t("raw_source")).pack(side="left")
        self.raw_src_cb = ttk.Combobox(top, state="readonly", width=18)
        self.raw_src_cb.pack(side="left", padx=(4, 12))
        self.raw_src_cb.bind("<<ComboboxSelected>>", self._raw_pick_src)
        ttk.Label(top, text=t("path_filter")).pack(side="left")
        self.raw_q = tk.StringVar()
        raw_srch = SearchEntry(top, self.raw_q, width=38, on_change=self.fill_raw, delay_ms=220)
        raw_srch.pack(side="left", padx=4)
        e = self.raw_q_entry = raw_srch.entry
        e.bind("<Return>", lambda ev: self.fill_raw())
        ttk.Button(top, text=t("find"), command=self.fill_raw).pack(side="left")
        self.raw_only_edit = tk.BooleanVar(value=False)
        ttk.Checkbutton(top, text=t("raw_only_edit"), variable=self.raw_only_edit,
                        command=self.fill_raw).pack(side="left", padx=(10, 0))
        self.raw_count = ttk.Label(top, text="", style="Muted.TLabel")
        self.raw_count.pack(side="left", padx=12)
        self.raw_t = Table(f, [("path", t("col_path")), ("type", t("col_type_s")), ("value", t("col_value"))],
                           [620, 140, 240])
        self.raw_t.pack(fill="both", expand=True)
        b = ttk.Frame(f)
        b.pack(anchor="w", pady=(6, 0))
        raw_edit_btn = ttk.Button(b, text=t("edit"), command=self.raw_edit)
        raw_edit_btn.pack(side="left")
        set_tooltip(raw_edit_btn, t("tip_raw_edit"))
        help_mark(b, t("raw_note")).pack(side="left", padx=(12, 0))
        self.raw_t.on_activate(self.raw_edit)
        self.raw_t.on_menu(self._raw_menu)

    def _raw_menu(self):
        sel = self.raw_t.selected()
        if sel is None:
            return []
        path, p = self._raw_rows[int(sel)]
        return [(t("edit"), self.raw_edit, _raw_editable(p)), None,
                (t("menu_copy_path"), lambda: self.copy_text(path)),
                (t("menu_copy_value"), lambda: self.copy_text(str(fmt_value(p.value))))]

    def _raw_doc(self):
        return self.pd if self._raw_src == "p" else self.wd

    def _raw_pick_src(self, _e=None):
        i = self.raw_src_cb.current()
        if 0 <= i < len(self._raw_srcs):
            self._raw_src = self._raw_srcs[i][0]
        self.fill_raw()

    def fill_raw(self):
        doc = self._raw_doc()
        self.raw_t.clear()
        self._raw_rows = []
        if doc is None:
            self.raw_count.config(text="")
            return
        self._raw_stale = False
        q = self.raw_q.get().strip().lower()
        only_ed = bool(self.raw_only_edit.get())
        total = 0
        for path, p, bag, sd in walk(doc.sf):
            ed = _raw_editable(p)
            if only_ed and not ed:
                continue
            val_s = fmt_value(p.value)
            if q and q not in path.lower() and q not in val_s.lower():
                continue
            total += 1
            if len(self._raw_rows) >= RAW_LIMIT:
                continue
            self._raw_rows.append((path, p))
            self.raw_t.add(len(self._raw_rows) - 1, (path, p.type.name, val_s[:200]),
                           tags=() if ed else ("muted",))
        self.raw_count.config(text=t("matches", total) + (t("matches_cut", RAW_LIMIT) if total > RAW_LIMIT else ""))

    def raw_edit(self):
        sel = self.raw_t.selected()
        if sel is None:
            return messagebox.showinfo(TITLE, t("pick_first"))
        doc = self._raw_doc()
        path, p = self._raw_rows[int(sel)]
        typ = p.type.name
        title = path.rsplit(".", 1)[-1]
        if (_raw_editable(p) or typ == "BoolProperty") and not getattr(self, "_raw_agreed", False):  # once per start
            if not messagebox.askyesno(TITLE, t("raw_first"), safe_default=True):
                return
            self._raw_agreed = True
        if typ == "BoolProperty":
            cur = bool(p.value)
            nxt = not cur
            if not messagebox.askyesno(TITLE, t("raw_bool_confirm", path, cur, nxt), safe_default=True):
                return
            v = 1 if nxt else 0
            return self._edit(doc, "%s = %s" % (path, nxt), lambda: setattr(p, "value", v))
        if typ in _INT_TYPES:
            lo, hi = _INT_TYPES[typ]
            v = _ask_int(self, title, path, p.value, lo, hi)
        elif typ in ("FloatProperty", "DoubleProperty"):
            v = simpledialog.askfloat(title, path, initialvalue=p.value, parent=self)
        elif typ in ("StrProperty",):
            v = simpledialog.askstring(title, path, initialvalue=p.value or "", parent=self)
        elif typ == "ByteProperty" and isinstance(p.value, ByteProp) and p.value.enum_name.name == "None":
            v = _ask_int(self, title, path, p.value.value, 0, 255)
            if v is None or v == p.value.value:
                return
            if not messagebox.askyesno(TITLE, t("raw_confirm", path, p.value.value, v), safe_default=True):
                return

            def setb():
                p.value.value = v
            return self._edit(doc, "%s = %d" % (path, v), setb)
        else:
            return messagebox.showinfo(TITLE, t("not_editable", typ))
        if v is None or v == p.value:
            return
        if not messagebox.askyesno(TITLE, t("raw_confirm", path, p.value, v), safe_default=True):
            return

        def setv():
            p.value = v
        self._edit(doc, "%s = %s" % (path, v), setv)
