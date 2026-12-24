"""Shared pieces of the GUI: constants, dialogs aliases, Table, DarkWindow."""
import datetime
import os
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
from ..itemdb import MAX_LEVEL_FRAGMENT, fragment_rank, db, ADD_RULES, world_label, localized, archetype_label
from ..analyzer import analyze
from . import anim

messagebox = theme
simpledialog = theme

TITLE = "Remnant 2 Save Editor"
LOG_HINT = r"%APPDATA%\Remnant2SaveEditor\editor.log"
RAW_LIMIT = 3000
TAB_LOAD = 1
TAB_INV = 3
TAB_TRAITS = 4
TAB_TP = 5
TAB_AN = 6
TAB_COL = 7
TAB_RAW = 8
TAB_IDS = ("character", "loadout", "resources", "inventory", "traits", "teleport", "analysis", "collection", "raw")
PROFILE_TABS = (0, TAB_LOAD, 2, TAB_INV, TAB_TRAITS, TAB_COL)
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


class Table(ttk.Frame):
    """Treeview + scrollbar with sortable columns. tree=True shows a first tree column.

    The tabs refill their tables after every edit. clear() remembers the selection, scroll position, sort order and
    expanded rows, and puts them back once the refill is done, so an edit does not throw the user back to the top.

    `height` is the number of rows the table asks for; the tables expand anyway, so a small value keeps the notes
    and buttons below them visible in a small window."""

    def __init__(self, master, columns, widths, height=4, tree=None, multi=False):
        super().__init__(master)
        self._pending = None
        self._sort = None        # (column, reverse) of the last header click, re-applied after a refill
        cols = [c for c, _ in columns]
        self._cols = cols
        self.tv = ttk.Treeview(self, columns=cols, show="tree headings" if tree else "headings",
                               height=height, selectmode="extended" if multi else "browse")
        if tree:
            label, w = tree
            self.tv.heading("#0", text=label, anchor="w")
            self.tv.column("#0", width=w, stretch=True)
        for (cid, label), w in zip(columns, widths):
            self.tv.heading(cid, text=label, command=(lambda c=cid: self.sort(c)) if not tree else "")
            anchor = "e" if w < 0 else "w"          # numbers to the right; the header sits over its data
            self.tv.heading(cid, anchor=anchor)
            self.tv.column(cid, width=abs(w), anchor=anchor, stretch=(w > 200))
        sb = ttk.Scrollbar(self, orient="vertical", command=self.tv.yview)
        def scrolled(a, b):
            if (a, b) != getattr(self, "_view", None):
                self._view = (a, b)
                anim.drop_row_flash(self.tv)
            sb.set(a, b)
        self.tv.configure(yscrollcommand=scrolled)
        self.tv.grid(row=0, column=0, sticky="nsew")
        sb.grid(row=0, column=1, sticky="ns")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.tv.tag_configure("odd", background=theme.ROW_ALT)
        self.tv.tag_configure("muted", foreground=theme.MUTED)
        self.tv.tag_configure("miss", foreground=theme.GOLD)
        self.tv.tag_configure("cur", foreground=theme.BRIGHT)
        self.tv.tag_configure("hover", background=theme.HOVER)
        self._rev = {}
        self._hover = None
        self._menu = None
        self.tv.bind("<Motion>", lambda e: self._set_hover(self.tv.identify_row(e.y)), add="+")
        self.tv.bind("<Leave>", lambda e: self._set_hover(None), add="+")
        self.tv.bind("<Button-1>", self._clicked, add="+")
        if multi:
            self.tv.bind("<Control-KeyPress>", self._select_all_key, add="+")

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
        """Right-click menu. build() returns the entries for the current selection: (label, command) or
        (label, command, enabled), None for a separator. A row outside the selection is selected first."""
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
        self.tv.bind("<Button-3>", show)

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
            self._pending = (keys, tv.yview()[0], len(tv.get_children()), opened)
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

    def show_columns(self, hidden=()):
        """Hide some columns (e.g. technical ones) without changing the data."""
        self.tv.configure(displaycolumns=[c for c in self._cols if c not in hidden])

    def add(self, iid, values, tags=()):
        odd = len(self.tv.get_children()) % 2
        self.tv.insert("", "end", iid=str(iid), values=values, tags=(("odd",) if odd else ()) + tuple(tags))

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

    def _apply_sort(self, col, rev):
        rows = [(self.tv.set(k, col), k) for k in self.tv.get_children("")]

        def key(x):
            v = x[0].lstrip("x+▶ ").replace(" ", "")
            try:
                return (0, float(v), "")
            except ValueError:
                return (1, 0.0, x[0].lower())
        rows.sort(key=key, reverse=rev)
        for i, (_, k) in enumerate(rows):
            self.tv.move(k, "", i)
            tags = [tg for tg in self.tv.item(k, "tags") if tg != "odd"]
            self.tv.item(k, tags=(["odd"] if i % 2 else []) + tags)


class Tooltip:
    """A small dark hint under the mouse after a short hover (no window border, never takes focus)."""

    DELAY_MS = 550

    def __init__(self, widget, text):
        self.widget, self.text, self.tip, self.job = widget, text, None, None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _schedule(self, _e=None):
        self._cancel()
        self.job = self.widget.after(self.DELAY_MS, self._show)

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
        tw.wm_overrideredirect(True)
        try:
            tw.attributes("-topmost", True)
        except tk.TclError:
            pass
        frame = tk.Frame(tw, bg=theme.BORDER, bd=0)
        frame.pack()
        tk.Label(frame, text=self.text, justify="left", bg=theme.PANEL2, fg=theme.TEXT, font=theme.FONT_SUB,
                 wraplength=360, padx=10, pady=6).pack(padx=1, pady=1)
        tw.update_idletasks()
        # keep it on screen
        x = min(x, tw.winfo_screenwidth() - tw.winfo_reqwidth() - 8)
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


# hints for buttons and checkboxes, matched by their (translated) label: label key -> hint key
TOOLTIPS = {
    "launch_btn": "tip_launch", "open": "tip_open", "reload": "tip_reload", "save": "tip_save", "undo": "tip_undo", "backups": "tip_backups",
    "set_xp": "tip_set_xp", "max_level": "tip_max_level", "edit": "tip_res_edit", "res_all_btn": "tip_res_all",
    "build_mine_btn": "tip_build_mine", "build_open_btn": "tip_build_open", "qty_btn": "tip_qty", "level_btn": "tip_level", "inv_max_btn": "tip_inv_max", "del_btn": "tip_del", "qi_btn": "tip_qi",
    "trait_level_btn": "tip_trait_level", "trait_add_btn": "tip_trait_add",
    "tab_add": "tip_inv_add", "add_selected": "tip_add_selected", "add_set": "tip_add_set", "remove_selected": "tip_remove_selected",
    "tp_btn": "tip_tp", "stone_open_btn": "tip_stone_open", "stone_open_all_btn": "tip_stone_open_all",
    "bm_btn": "tip_bm", "bm_reset_btn": "tip_bm_reset", "an_to_tp": "tip_an_to_tp", "an_copy_btn": "tip_an_copy",
    "show_tech": "tip_show_tech", "show_unvisited": "tip_show_unvisited", "show_links": "tip_show_links",
    "hide_owned": "tip_hide_owned", "only_missing": "tip_only_missing",
}


def attach_tooltips(root):
    """Give every button / checkbox under `root` whose label is in TOOLTIPS its hint (called after (re)building)."""
    by_label = {t(k): t(v) for k, v in TOOLTIPS.items()}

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
        # sizes are given for 100 % display scaling; at 125 % / 150 % the text is bigger, so scale the window too
        try:
            k = max(1.0, master.winfo_fpixels("1i") / 96.0)
            w, h = (int(v) for v in size.split("x"))
            size = "%dx%d" % (min(int(w * k), master.winfo_screenwidth() - 40),
                              min(int(h * k), master.winfo_screenheight() - 80))
        except (ValueError, tk.TclError):
            pass
        self.geometry(size)
        tk.Frame(self, bg=theme.RED, height=3).pack(fill="x")
        self.body = ttk.Frame(self, padding=14)
        self.body.pack(fill="both", expand=True)
        self.bind("<Escape>", lambda e: self.destroy())
        try:
            x = master.winfo_rootx() + 60
            y = master.winfo_rooty() + 60
            self.geometry("+%d+%d" % (x, y))
        except Exception:
            pass
        self.deiconify()
        theme.dark_titlebar(self)
        self.grab_set()


__all__ = [n for n in dir() if not n.startswith("__")]
