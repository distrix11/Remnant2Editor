"""Shared pieces of the GUI: constants, dialogs aliases, Table, DarkWindow."""
import datetime
import os
import re
import sys
import time
import traceback
import tkinter as tk
from tkinter import ttk, filedialog

from .. import theme
from .. import i18n
from .. import settings
from ..i18n import t

from ..core import SaveFile, ByteProp, SaveFormatError, KNOWN_FILE_VERSIONS, peek_header
from ..nav import walk, fmt_value
from ..profile import (Profile, CURRENCIES, ARCHETYPE_MAX_XP, ARCHETYPE_LEVEL_XP, archetype_level_for_xp,
                       archetype_xp_for_level, trait_kind, archetype_trait_of)
from ..storage import default_save_dirs, game_running, launch_game, list_backups, restore, save_dir_of
from ..world import WorldSave, is_world_save, point_hint, quest_id_of
from ..doc import Doc, StaleFileError, UnknownFormatError
from ..itemdb import FRAGMENT_RANKS, MAX_LEVEL_FRAGMENT, fragment_rank, is_fragment, db, ADD_RULES, world_label, localized, archetype_label
from ..analyzer import analyze
from . import anim
from .. import icons, shapes

messagebox = theme
simpledialog = theme

TITLE = "Remnant 2 Save Editor"
LOG_HINT = r"%APPDATA%\Remnant2SaveEditor\editor.log"
RAW_LIMIT = 3000
TAB_LOAD = 1
TAB_PRISM = 2
TAB_RES = 3
TAB_INV = 4
TAB_TRAITS = 5
TAB_TP = 6
TAB_AN = 7
TAB_COL = 8
TAB_CH = 9
TAB_RAW = 10
TAB_IDS = ("character", "loadout", "prism", "resources", "inventory", "traits", "teleport", "analysis", "collection",
           "challenges", "raw")
PROFILE_TABS = (0, TAB_LOAD, TAB_PRISM, TAB_RES, TAB_INV, TAB_TRAITS, TAB_COL, TAB_CH)
ALL = "__all__"

_INT_TYPES = {
    "IntProperty": (-2**31, 2**31 - 1), "Int16Property": (-2**15, 2**15 - 1),
    "Int64Property": (-2**63, 2**63 - 1), "UInt16Property": (0, 2**16 - 1),
    "UInt32Property": (0, 2**32 - 1), "UInt64Property": (0, 2**64 - 1),
    "BoolProperty": (0, 1),
}


def _ask_int(parent, title, prompt, initial, lo, hi):
    return theme.askint(title, "%s\n(%d … %d)" % (prompt, lo, hi), initial, lo, hi, parent=parent)


def cat_label(cat):
    """Inventory category (a folder name from the item path, e.g. 'Amulets') in the UI language."""
    key = "cat_" + cat
    return t(key) if key in i18n.S else cat.replace("_", " ")


def _fmt_local(ts):
    return datetime.datetime.fromtimestamp(ts).strftime("%d.%m.%Y %H:%M:%S")


def popup(widget, entries, x, y, old=None):
    """Show a context menu at screen position x, y; entries as in Table.on_menu. Returns the menu (pass it as
    `old` next time: Tk menus are not freed on their own)."""
    if old is not None:
        try:
            old.destroy()
        except tk.TclError:
            pass
    m = theme.menu(widget)
    for en in entries or ():
        if en is None:
            m.add_separator()
        else:
            m.add_command(label="  %s  " % en[0], command=en[1],
                          state="normal" if len(en) < 3 or en[2] else "disabled")
    if entries:
        try:
            m.tk_popup(x, y)
        finally:
            m.grab_release()
    return m


def bind_wheel(widget, handler):
    """Route mousewheel events to `handler(event)` whenever the pointer is over `widget` (or a child), without
    clobbering other widgets via global bind_all/unbind_all."""
    widget._wheel_handler = handler
    root = widget._root()
    if getattr(root, "_wheel_router_installed", False):
        return
    root._wheel_router_installed = True

    def dispatch(e):
        try:
            w = root.winfo_containing(e.x_root, e.y_root)
        except (tk.TclError, KeyError):
            w = None
        while w is not None:
            fn = getattr(w, "_wheel_handler", None)
            if fn is not None:
                try:
                    if w.winfo_viewable():
                        return fn(e)
                except tk.TclError:
                    return None
                return None
            w = getattr(w, "master", None)
        return None

    root.bind_all("<MouseWheel>", dispatch, add="+")
    root.bind_all("<Button-4>", dispatch, add="+")
    root.bind_all("<Button-5>", dispatch, add="+")


def wheel_delta(e):
    """Normalized scroll notches (positive = scroll up, negative = scroll down) across Windows, macOS, and Linux."""
    if getattr(e, "num", None) == 4:
        return 1.0
    if getattr(e, "num", None) == 5:
        return -1.0
    d = getattr(e, "delta", 0) or 0
    if sys.platform == "darwin":
        return float(d)
    return d / 120.0


class SearchEntry(ttk.Frame):
    """Search field with inline clear (×) button, Escape-to-clear, and optional debounced change callback."""

    def __init__(self, master, var, width=28, on_change=None, delay_ms=130):
        super().__init__(master)
        self.var = var
        self._on_change = on_change
        self._delay_ms = delay_ms
        self._job = None
        self.entry = ttk.Entry(self, textvariable=var, width=width)
        self.entry.pack(side="left", fill="x", expand=True)
        self._clr = tk.Label(self, text="✕", bg=theme.FIELD, fg=theme.MUTED, cursor="hand2",
                             font=theme.FONT_SUB, padx=theme.px(5))
        self._clr.bind("<Button-1>", lambda e: self.clear())
        self._clr.bind("<Enter>", lambda e: self._clr.config(fg=theme.BRIGHT))
        self._clr.bind("<Leave>", lambda e: self._clr.config(fg=theme.MUTED))
        self.entry.bind("<Escape>", lambda e: self.clear())
        var.trace_add("write", self._changed)
        self._sync_clear()

    def _sync_clear(self):
        try:
            if not self.winfo_exists():
                return
            if self.var.get():
                self._clr.place(relx=1.0, rely=0.5, anchor="e", x=-theme.px(4))
            else:
                self._clr.place_forget()
        except tk.TclError:
            pass

    def _changed(self, *_):
        self._sync_clear()
        if self._on_change is None:
            return
        if self._job is not None:
            try:
                self.after_cancel(self._job)
            except tk.TclError:
                pass
        if self._delay_ms <= 0:
            self._fire()
        else:
            self._job = self.after(self._delay_ms, self._fire)

    def _fire(self):
        self._job = None
        try:
            if self.winfo_exists():
                self._on_change()
        except tk.TclError:
            pass

    def set(self, text):
        """Change the text from code: the caller redraws the list itself, so no delayed redraw follows."""
        self.var.set(text)
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None

    def clear(self):
        if self.var.get():
            self.var.set("")
            if self._job is not None:
                try:
                    self.after_cancel(self._job)
                except tk.TclError:
                    pass
                self._job = None
            if self._on_change is not None:
                self._on_change()
        self.entry.focus_set()
        return "break"


_DATE_RE = re.compile(r"^(\d{2})\.(\d{2})\.(\d{4})(?:\s+(\d{2}):(\d{2})(?::(\d{2}))?)?$")
_SIZE_RE = re.compile(r"^(\d+(?:\.\d+)?)\s*(B|KB|MB|GB)$", re.I)
_LEAD_NUM_RE = re.compile(r"^[+x▶◆●\s]*(-?\d[\d\s\u00a0]*(?:\.\d+)?)(?:\s*/.*)?$")
_SUM_RE = re.compile(r"^(\d+) \(\+(\d+)\)$")      # a trait level: own points (+ free ones)


def _sort_key(text):
    s = (text or "").strip()
    m = _DATE_RE.match(s)
    if m:
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        hh, mm, ss = int(m.group(4) or 0), int(m.group(5) or 0), int(m.group(6) or 0)
        return (0, float(y * 10000000000 + mo * 100000000 + d * 1000000 + hh * 10000 + mm * 100 + ss), "")
    m = _SIZE_RE.match(s)
    if m:
        mul = {"b": 1, "kb": 1024, "mb": 1024**2, "gb": 1024**3}[m.group(2).lower()]
        return (0, float(m.group(1)) * mul, "")
    m = _SUM_RE.match(s)
    if m:
        return (0, float(int(m.group(1)) + int(m.group(2))), "")
    m = _LEAD_NUM_RE.match(s)
    if m:
        try:
            return (0, float(m.group(1).replace(" ", "").replace("\u00a0", "")), "")
        except ValueError:
            pass
    return (1, 0.0, s.lower())


class Table(ttk.Frame):
    """Treeview + auto-hiding scrollbars with sortable columns. tree=True shows a first tree column.

    The tabs refill their tables after every edit. clear() remembers the selection, scroll position, sort order and
    expanded rows, and puts them back once the refill is done, so an edit does not throw the user back to the top.

    `height` is the number of rows the table asks for; the tables expand anyway, so a small value keeps the notes
    and buttons below them visible in a small window."""

    def __init__(self, master, columns, widths, height=4, tree=None, multi=False, icon=False):
        super().__init__(master)
        self._pending = None
        self._sort = None        # (column, reverse) of the last header click, re-applied after a refill
        cols = [c for c, _ in columns]
        self._cols = cols
        self._icons = icon       # a small picture at the start of each row, see add()
        self._labels = {c: label for c, label in columns}
        self._is_tree = bool(tree)
        self.tv = ttk.Treeview(self, columns=cols, show="tree headings" if tree or icon else "headings",
                               style="Icons.Treeview" if icon else "Treeview",
                               height=height, selectmode="extended" if multi else "browse")
        if tree:
            label, w = tree
            self.tv.heading("#0", text=label, anchor="w")
            self.tv.column("#0", width=theme.px(w), stretch=True)
        elif icon:
            self.tv.column("#0", width=theme.px(36), minwidth=theme.px(36), stretch=False)
        for (cid, label), w in zip(columns, widths):
            self.tv.heading(cid, text=label, command=(lambda c=cid: self.sort(c)) if not tree else "")
            anchor = "e" if w < 0 else "w"          # numbers to the right; the header sits over its data
            self.tv.heading(cid, anchor=anchor)
            self.tv.column(cid, width=theme.px(abs(w)), minwidth=theme.px(44), anchor=anchor, stretch=(w > 200))
        sb = ttk.Scrollbar(self, orient="vertical", command=self.tv.yview)
        hsb = ttk.Scrollbar(self, orient="horizontal", command=self.tv.xview)

        def scrolled(a, b):
            if (a, b) != getattr(self, "_view", None):
                self._view = (a, b)
                anim.drop_row_flash(self.tv)
            sb.set(a, b)

        def hscrolled(a, b):
            hsb.set(a, b)
            try:
                if float(a) <= 0.001 and float(b) >= 0.999:
                    hsb.grid_remove()
                else:
                    hsb.grid(row=1, column=0, sticky="ew")
            except (ValueError, tk.TclError):
                pass
        self.tv.configure(yscrollcommand=scrolled, xscrollcommand=hscrolled)
        self.tv.grid(row=0, column=0, sticky="nsew")
        sb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        hsb.grid_remove()
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.tv.tag_configure("odd", background=theme.ROW_ALT)
        self.tv.tag_configure("muted", foreground=theme.MUTED)
        self.tv.tag_configure("miss", foreground=theme.GOLD)
        self.tv.tag_configure("cur", foreground=theme.BRIGHT)
        self.tv.tag_configure("hover", background=theme.HOVER)
        self.tv.tag_configure("news", background=theme.PANEL)
        self._before, self._news_n = {}, 0
        self._rev = {}
        self._hover = None
        self._menu = None
        self.tv.bind("<Motion>", lambda e: self._set_hover(self.tv.identify_row(e.y)), add="+")
        self.tv.bind("<Leave>", lambda e: self._set_hover(None), add="+")
        self.tv.bind("<Button-1>", self._clicked, add="+")
        if multi:
            self.tv.bind("<Control-KeyPress>", self._select_all_key, add="+")

    def on_activate(self, fn):
        """Run `fn()` on row double-click (ignoring header double-clicks) or Enter."""
        def dbl(e):
            if self.tv.identify_region(e.x, e.y) in ("cell", "tree") and self.selected() is not None:
                fn()

        def ret(_e):
            if self.selected() is not None:
                fn()
                return "break"
            return None
        self.tv.bind("<Double-1>", dbl, add="+")
        self.tv.bind("<Return>", ret, add="+")

    def _clicked(self, e):
        if self.tv.identify_region(e.x, e.y) in ("cell", "tree"):
            anim.flash_row(self.tv, self.tv.identify_row(e.y))

    def _set_hover(self, iid):
        """Light up the row under the mouse."""
        iid = iid or None
        if iid == self._hover:
            return
        for row, on in ((self._hover, False), (iid, True)):
            if row and self.tv.exists(row):
                tags = [tg for tg in self.tv.item(row, "tags") if tg != "hover"]
                self.tv.item(row, tags=(["hover"] if on else []) + tags)
        self._hover = iid

    def _select_all_key(self, e):
        """Ctrl+A (by key code on Windows, so it works with a Cyrillic layout too)."""
        if (e.keycode == 65) if sys.platform == "win32" else (e.keysym.lower() == "a"):
            self.tv.selection_set(self.tv.get_children())
            return "break"
        return None

    def on_menu(self, build):
        """Right-click or keyboard Menu/Shift+F10 context menu. build() returns the entries for the current
        selection: (label, command) or (label, command, enabled), None for a separator."""
        def show(e):
            row = self.tv.identify_row(e.y)
            if not row:
                return
            if row not in self.tv.selection():
                self.tv.selection_set(row)
            self.tv.focus(row)
            self.tv.focus_set()
            self.update_idletasks()
            self._menu = popup(self.tv, build(), e.x_root, e.y_root, self._menu)

        def show_key(_e):
            row = self.selected()
            if not row:
                return "break"
            box = self.tv.bbox(row)
            x = self.tv.winfo_rootx() + (box[0] + 24 if box else 40)
            y = self.tv.winfo_rooty() + (box[1] + box[3] if box else 40)
            self._menu = popup(self.tv, build(), x, y, self._menu)
            return "break"
        self.tv.bind("<Button-3>", show)
        self.tv.bind("<Menu>", show_key)
        self.tv.bind("<Shift-F10>", show_key)

    def clear(self):
        tv = self.tv
        self._hover = None
        anim.drop_row_flash(tv)
        if self._pending is None:
            keys = []
            for iid in tv.selection():
                it = tv.item(iid)
                keys.append((iid, it.get("text"), tuple(it.get("values") or ())[:1]))
            opened = [i for i in tv.get_children() if tv.item(i, "open")]
            rows = tv.get_children()
            self._before = {i: tuple(str(v) for v in tv.item(i, "values")) for i in rows} if len(rows) <= 600 else {}
            self._pending = (keys, tv.yview()[0], len(rows), opened)
            self.after_idle(self._restore)
        tv.delete(*tv.get_children())

    def _restore(self):
        """After a refill: sort order, expanded rows, selection and scroll position as they were before clear()."""
        if self._pending is None or not self.winfo_exists():
            return
        keys, top, count, opened = self._pending
        self._pending = None
        tv = self.tv
        if self._sort is not None:
            self._apply_sort(*self._sort)
        for i in opened:
            if tv.exists(i):
                tv.item(i, open=True)
        self._find_news()
        if tv.selection():          # the tab selected a row itself (e.g. "Teleport to this zone")
            return
        keep = []
        for key in keys:
            if tv.exists(key[0]):
                it = tv.item(key[0])
                # the same iid may be another row after a new search: keep it only if it shows the same thing
                if (it.get("text"), tuple(it.get("values") or ())[:1]) == key[1:]:
                    keep.append(key[0])
        if keep:
            tv.selection_set(keep)
        if len(tv.get_children()) == count:
            tv.yview_moveto(top)
        elif tv.selection():
            tv.see(tv.selection()[0])

    def _find_news(self):
        """Light up the few rows an edit has changed: the same row and name, another value beside it."""
        old, self._before, tv = self._before, {}, self.tv
        if not old or not anim.enabled():
            return
        news = [i for i in tv.get_children() if i in old and old[i][:1] == tuple(map(str, tv.item(i, "values")[:1]))
                and old[i] != tuple(str(v) for v in tv.item(i, "values"))]
        if not news or len(news) > 20:
            return
        self._news_n = n = self._news_n + 1
        for i in news:
            tv.item(i, tags=("news",) + tuple(x for x in tv.item(i, "tags") if x != "odd"))

        def done():
            if n == self._news_n:
                for i, row in enumerate(tv.get_children()):
                    tags = tuple(x for x in tv.item(row, "tags"))
                    if "news" in tags:
                        tv.item(row, tags=(("odd",) if i % 2 else ()) + tuple(x for x in tags if x != "news"))
        start = theme.mix(theme.PANEL, theme.GOLD, 0.35)
        anim.animate(tv, 1300, lambda p: tv.tag_configure("news", background=theme.mix(start, theme.PANEL, p)), done,
                     anim.ease_in_out)

    def show_columns(self, hidden=()):
        """Hide some columns (e.g. technical ones) without changing the data."""
        self.tv.configure(displaycolumns=[c for c in self._cols if c not in hidden])

    def add(self, iid, values, tags=(), icon=None):
        """`icon`: name of a picture in icons.ICONS (tables made with icon=True)."""
        odd = len(self.tv.get_children()) % 2
        pic = {}
        if self._icons and icon:
            pic["image"] = icons.photo(self, icon, theme.px(18), theme.PANEL if "muted" in tags else None)
        self.tv.insert("", "end", iid=str(iid), values=values, tags=(("odd",) if odd else ()) + tuple(tags), **pic)

    def selected(self):
        s = self.tv.selection()
        return s[0] if s else None

    def selected_all(self):
        """All selected rows (several when the table was made with multi=True), in display order."""
        return list(self.tv.selection())

    def select(self, iid):
        iid = str(iid)
        if self.tv.exists(iid):
            self.tv.selection_set(iid)
            self.tv.see(iid)

    def sort(self, col):
        rev = self._rev.get(col, False)
        self._apply_sort(col, rev)
        self._rev[col] = not rev
        self._sort = (col, rev)
        if not self._is_tree:
            for c, label in self._labels.items():
                mark = (" ▼" if rev else " ▲") if c == col else ""
                self.tv.heading(c, text=label + mark)

    def _apply_sort(self, col, rev):
        rows = [(self.tv.set(k, col), k) for k in self.tv.get_children("")]
        rows.sort(key=lambda x: _sort_key(x[0]), reverse=rev)
        for i, (_, k) in enumerate(rows):
            self.tv.move(k, "", i)
            tags = [tg for tg in self.tv.item(k, "tags") if tg != "odd"]
            self.tv.item(k, tags=(["odd"] if i % 2 else []) + tags)


class Tooltip:
    """A small dark hint under the mouse after a short hover (no window border, never takes focus)."""

    DELAY_MS = 550

    def __init__(self, widget, text, delay=DELAY_MS, wrap=360):
        self.widget, self.text, self.tip, self.job = widget, text, None, None
        self.delay, self.wrap = delay, wrap
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")
        widget.bind("<Destroy>", self._hide, add="+")
        widget.bind("<Unmap>", self._hide, add="+")

    def _schedule(self, _e=None):
        self._cancel()
        self.job = self.widget.after(self.delay, self._show)

    def _cancel(self):
        if self.job is not None:
            try:
                self.widget.after_cancel(self.job)
            except tk.TclError:
                pass
            self.job = None

    def _show(self):
        self.job = None
        if self.tip is not None or not self.widget.winfo_exists():
            return
        x = self.widget.winfo_pointerx() + 14
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
        tw = tk.Toplevel(self.widget)
        anim.appear(tw)
        tw.wm_overrideredirect(True)
        try:
            tw.attributes("-topmost", True)
        except tk.TclError:
            pass
        frame = tk.Frame(tw, bg=theme.BORDER, bd=0)
        frame.pack()
        tk.Label(frame, text=self.text, justify="left", bg=theme.PANEL2, fg=theme.TEXT, font=theme.FONT_SUB,
                 wraplength=theme.px(self.wrap), padx=10, pady=6).pack(padx=1, pady=1)
        tw.update_idletasks()
        rw, rh = tw.winfo_reqwidth(), tw.winfo_reqheight()
        sw, sh = tw.winfo_screenwidth(), tw.winfo_screenheight()
        if y + rh > sh - 44:
            y = max(8, self.widget.winfo_rooty() - rh - 6)
        x = max(8, min(x, sw - rw - 8))
        tw.wm_geometry("+%d+%d" % (x, y))
        self.tip = tw

    def _hide(self, _e=None):
        self._cancel()
        if self.tip is not None:
            try:
                self.tip.destroy()
            except tk.TclError:
                pass
            self.tip = None


def set_tooltip(widget, text):
    """Attach an explicit tooltip to `widget`, taking precedence over label-based TOOLTIPS."""
    widget._has_tip = True
    return Tooltip(widget, text)


def help_mark(parent, text):
    """A round ? that shows a longer explanation when the mouse is on it or it is clicked."""
    n = theme.px(20)
    pics = [tk.PhotoImage(master=parent, data=shapes.box(n, n, n / 2.0, fill, line, max(1.0, theme.SCALE)))
            for fill, line in ((theme.PANEL2, theme.BORDER), (theme.RAISED, theme.DIM))]
    w = tk.Label(parent, text="?", image=pics[0], compound="center", bg=theme.BG, fg=theme.MUTED, font=theme.FONT_B,
                 bd=0, cursor="question_arrow")
    w._pictures = pics
    w._has_tip = True
    tip = Tooltip(w, text, delay=120, wrap=460)
    w.bind("<Enter>", lambda e: w.configure(image=pics[1], fg=theme.BRIGHT), add="+")
    w.bind("<Leave>", lambda e: w.configure(image=pics[0], fg=theme.MUTED), add="+")
    w.bind("<ButtonRelease-1>", lambda e: tip._show(), add="+")
    return w


# hints for buttons and checkboxes, matched by their (translated) label: label key -> hint key
TOOLTIPS = {
    "launch_btn": "tip_launch", "open": "tip_open", "reload": "tip_reload", "save": "tip_save", "undo": "tip_undo",
    "redo": "tip_redo", "backups": "tip_backups",
    "set_xp": "tip_set_xp", "max_level": "tip_max_level", "edit": "tip_res_edit", "res_all_btn": "tip_res_all",
    "build_mine_btn": "tip_build_mine", "build_open_btn": "tip_build_open",
    "mb_btn": "tip_mb", "mb_spread": "tip_mb_spread", "qty_btn": "tip_qty", "level_btn": "tip_level", "inv_max_btn": "tip_inv_max", "del_btn": "tip_del", "qi_btn": "tip_qi",
    "trait_level_btn": "tip_trait_level", "trait_add_btn": "tip_trait_add",
    "tab_add": "tip_inv_add", "add_selected": "tip_add_selected", "add_set": "tip_add_set", "remove_selected": "tip_remove_selected",
    "tp_btn": "tip_tp", "stone_open_btn": "tip_stone_open", "stone_open_all_btn": "tip_stone_open_all",
    "bm_btn": "tip_bm", "bm_reset_btn": "tip_bm_reset", "an_to_tp": "tip_an_to_tp", "an_copy_btn": "tip_an_copy",
    "show_tech": "tip_show_tech", "show_unvisited": "tip_show_unvisited", "show_links": "tip_show_links",
    "hide_owned": "tip_hide_owned", "only_missing": "tip_only_missing",
}


def attach_tooltips(root):
    """Give every button / checkbox under `root` whose label is in TOOLTIPS its hint (called after (re)building)."""
    by_label = {t(k): t(v) for k, v in TOOLTIPS.items() if k in i18n.S and v in i18n.S}

    def walk(w):
        for c in w.winfo_children():
            if isinstance(c, (ttk.Button, ttk.Checkbutton)) and not getattr(c, "_has_tip", False):
                try:
                    hint = by_label.get(str(c.cget("text")))
                except tk.TclError:
                    hint = None
                if hint:
                    Tooltip(c, hint)
                    c._has_tip = True
            walk(c)
    walk(root)


class DarkWindow(tk.Toplevel):
    def __init__(self, master, title, size="820x480"):
        super().__init__(master)
        self.withdraw()
        self.title(title)
        self.configure(bg=theme.BG)
        self.transient(master)
        self._prev_grab = self.grab_current()
        # sizes are given for 100 % display scaling; at 125 % / 150 % the text is bigger, so scale the window too
        sw, sh = master.winfo_screenwidth(), master.winfo_screenheight()
        w, h = 820, 480
        try:
            k = max(1.0, master.winfo_fpixels("1i") / 96.0)
            w, h = (int(v) for v in size.split("x"))
            w = min(int(w * k), sw - 40)
            h = min(int(h * k), sh - 80)
            size = "%dx%d" % (w, h)
        except (ValueError, tk.TclError):
            pass
        self.geometry(size)
        tk.Frame(self, bg=theme.RED, height=3).pack(fill="x")
        self.body = ttk.Frame(self, padding=14)
        self.body.pack(fill="both", expand=True)
        self.bind("<Escape>", lambda e: self.destroy())
        try:
            x = max(8, min(master.winfo_rootx() + 60, sw - w - 8))
            y = max(8, min(master.winfo_rooty() + 60, sh - h - 48))
            self.geometry("+%d+%d" % (x, y))
        except Exception:
            pass
        anim.appear(self)
        self.deiconify()
        theme.dark_titlebar(self)
        self.grab_set()

    def destroy(self):
        prev = getattr(self, "_prev_grab", None)
        self._prev_grab = None
        try:
            self.grab_release()
        except tk.TclError:
            pass
        super().destroy()
        if prev is not None and prev is not self:
            try:
                if prev.winfo_exists():
                    prev.grab_set()
            except tk.TclError:
                pass


__all__ = [n for n in dir() if not n.startswith("__")]
