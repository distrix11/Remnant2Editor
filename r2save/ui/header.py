"""The strip at the top of the main window: logo, title, path of the open file; snow falls behind it in winter."""
import random
import time
import tkinter as tk

from .. import shapes
from .. import theme
from . import anim

FRAME_MS = 40          # snow is slow: 25 frames per second are enough
FLAKES = 40


class Header(tk.Canvas):
    """Drawn on a canvas, so the snow can pass behind the text. `right` is a frame with the buttons."""

    def __init__(self, master, make_right):
        k = theme.SCALE
        self.k = k
        super().__init__(master, height=int(50 * k), bg=theme.BG, highlightthickness=0, bd=0)
        self._flakes = []
        self._last = time.perf_counter()
        self._path = ""
        mid = int(26 * k)
        x = int(14 * k)
        em = theme.image("emblem_36")
        if em is not None:
            self.create_image(x, mid, image=em, anchor="w", tags="top")
            x += em.width() + int(12 * k)
        for text, color, font, gap in (("REMNANT", theme.RED_GLOW, theme.FONT_H, 8), ("II", theme.TEXT, theme.FONT_H, 20),
                                       ("S A V E   E D I T O R", theme.MUTED, theme.FONT_SUB, 0)):
            i = self.create_text(x, mid + (int(3 * k) if font is theme.FONT_SUB else 0), text=text, fill=color,
                                 font=font, anchor="w", tags="top")
            x = self.bbox(i)[2] + int(gap * k)
        self._title_end = x
        self.right = make_right(self)
        self._right = self.create_window(0, mid, window=self.right, anchor="e")
        self._label = self.create_text(0, mid + int(3 * k), text="", fill=theme.MUTED, font=theme.FONT_SUB,
                                       anchor="e", tags="top")
        self.bind("<Configure>", self._layout)
        if theme.WINTER:
            self._make_snow()

    def set_path(self, text):
        self._path = text
        self._layout()

    def _layout(self, _e=None):
        w, k = self.winfo_width(), self.k
        y = self.coords(self._right)[1]
        self.coords(self._right, w - int(14 * k), y)
        x = w - int(14 * k) - self.right.winfo_reqwidth() - int(14 * k)
        self.coords(self._label, x, self.coords(self._label)[1])
        # shorten the path from the left until it fits between the title and the buttons
        text = self._path
        self.itemconfigure(self._label, text=text)
        while len(text) > 8 and self.bbox(self._label)[0] < self._title_end + int(20 * k):
            text = "…" + text[4:]
            self.itemconfigure(self._label, text=text)

    # --- snow ---------------------------------------------------------------------------------------------------

    def _make_snow(self):
        k = self.k
        # (picture, falling speed in px/s): far flakes are small, dim and slow, near ones are drawn as crystals
        self._kinds = []
        for size, color, crystal, speed in ((3, "#4d6272", False, 9), (4, "#6f8a9c", False, 14),
                                            (9, "#7f9fb4", True, 19), (13, "#b4d2e4", True, 25)):
            n = max(3, int(round(size * k)))
            data = shapes.flake(n, color) if crystal else shapes.box(n, n, n / 2.0, color)
            self._kinds.append((tk.PhotoImage(master=self, data=data), speed * k))
        rnd = random.Random()
        for _ in range(FLAKES):
            kind = rnd.choices(range(4), weights=(5, 5, 3, 2))[0]
            img, speed = self._kinds[kind]
            i = self.create_image(-50, -50, image=img)
            self.tag_lower(i)                        # behind the logo and the text
            # [item, x as a share of the free width right of the title, y, speed, sideways drift in px/s]
            self._flakes.append([i, rnd.random(), rnd.uniform(0, 50 * k), speed * rnd.uniform(0.8, 1.2),
                                 rnd.uniform(-5, 5) * k])
        self.after(60, self._snow)

    def _snow(self):
        try:
            if not self.winfo_exists():
                return
            visible = self.winfo_viewable()
        except tk.TclError:
            return
        now = time.perf_counter()
        dt, self._last = min(0.1, now - self._last), now
        moving = anim.enabled()
        if visible:
            x0 = self._title_end + 14 * self.k          # not under the title
            w, h, margin = max(1, self.winfo_width() - x0), self.winfo_height(), 10 * self.k
            for f in self._flakes:
                if moving:
                    f[1] = (f[1] + f[4] * dt / w) % 1.0
                    f[2] += f[3] * dt
                    if f[2] > h + margin:
                        f[1], f[2] = random.random(), -margin
                self.coords(f[0], x0 + f[1] * w, f[2])
        # animations off: the flakes hang still, only look again now and then (resize, setting changed)
        self.after(FRAME_MS if visible and moving else 600, self._snow)
