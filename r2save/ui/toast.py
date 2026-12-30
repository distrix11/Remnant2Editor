"""A short message that slides up in the lower right corner, says what has just happened and goes away by itself."""
import tkinter as tk
from tkinter import font as tkfont

from .. import theme
from ..i18n import t
from . import anim

STAY_MS, SLIDE_MS = 2600, 260


class Toast(tk.Frame):
    """One per main window. show() while it is up only changes the text, so that quick edits do not make it jump."""

    def __init__(self, master):
        super().__init__(master, bg=theme.BORDER, bd=0)
        k = theme.px
        self._stripe = tk.Frame(self, bg=theme.RED_HI, width=k(3))
        self._stripe.pack(side="left", fill="y")
        box = tk.Frame(self, bg=theme.PANEL2)
        box.pack(side="left", padx=(0, 1), pady=1)
        self._text = tk.Label(box, bg=theme.PANEL2, fg=theme.TEXT, font=theme.FONT, padx=k(12), pady=k(7))
        self._text.pack(side="left")
        self._link = tk.Label(box, text=t("undo"), bg=theme.PANEL2, fg=theme.RED_GLOW, font=theme.FONT_B, padx=k(12),
                              cursor="hand2")
        self._link.bind("<Enter>", lambda e: self._link.configure(fg=theme.BRIGHT))
        self._link.bind("<Leave>", lambda e: self._link.configure(fg=theme.RED_GLOW))
        self._link.bind("<Button-1>", self._undo)
        for w in (self, box, self._text):
            w.bind("<Button-1>", lambda e: self.hide())
            w.bind("<Enter>", lambda e: self._wait(None))       # it stays while the mouse is on it
        self.bind("<Leave>", lambda e: self._wait(STAY_MS))
        self._shown, self._job, self._timer, self._command = 0.0, 0, None, None

    def show(self, text, ok=False, undo=None):
        """`ok`: the green stripe of something finished; `undo`: called by the link in the message."""
        f, room = tkfont.Font(root=self, font=theme.FONT), theme.px(440)
        text = " ".join(text.split())
        if f.measure(text) > room:
            while text and f.measure(text + "…") > room:
                text = text[:-1]
            text = text.rstrip() + "…"
        self._text.configure(text=text)
        self._stripe.configure(bg=theme.OK_GREEN if ok else theme.RED_HI)
        self._command = undo
        if undo is None:
            self._link.pack_forget()
        else:
            self._link.pack(side="left", fill="y")
        self._slide(1.0)
        self._wait(STAY_MS)

    def hide(self):
        self._wait(None)
        self._slide(0.0)

    def _undo(self, _e):
        do = self._command
        self.hide()
        if do is not None:
            do()

    def _wait(self, ms):
        if self._timer is not None:
            self.after_cancel(self._timer)
        self._timer = self.after(ms, self.hide) if ms else None

    def _put(self, p):
        self._shown = p
        if p <= 0:
            return self.place_forget()
        self.place(relx=1.0, rely=1.0, anchor="se", x=-theme.px(14),
                   y=int(-theme.px(8) + (1 - p) * (self.winfo_reqheight() + theme.px(12))))
        return self.lift()

    def _slide(self, to):
        self._job = job = self._job + 1
        start = self._shown
        if not anim.enabled() or start == to:
            return self._put(to)
        self.update_idletasks()
        return anim.animate(self, SLIDE_MS, lambda p: self._put(start + (to - start) * p) if job == self._job else None)
