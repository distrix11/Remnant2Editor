"""The logo in the header, which answers to the mouse: a click turns the emblem over like a coin, sends rings and
sparks out (snowflakes in winter) and runs a light over the name. Five quick clicks make a bigger show of it."""
import math
import os
import random
import time
import tkinter as tk
from tkinter import font as tkfont

from .. import shapes, theme
from . import anim

TURN_S, LIGHT_S, RING_S = 0.9, 0.75, 0.7
COMBO, COMBO_S = 5, 2.5              # so many clicks within so many seconds
MAX_SPARKS = 220
SIZES, SNOW = (5, 7, 10), ("#e8f3fa", "#b4d2e4", "#7f9fb4")
FADE = 6                             # steps in which a spark goes out


class Logo:
    """Draws on the header canvas. `end`: x where the title ends."""

    def __init__(self, canvas, x, mid, k):
        self.c, self.k, self.mid = canvas, k, mid
        self.size = size = int(round(36 * k))
        self._pixels, self._frames = None, {}
        try:
            self._pixels = shapes.read_png(os.path.join(theme.ASSETS, "emblem_64.png"))
        except (OSError, ValueError):       # no picture: the name alone
            pass
        self.cx = x + size / 2.0
        self.emblem = canvas.create_image(self.cx, mid, image=self._frame(size), tags=("top", "logo")) \
            if self._pixels else None
        x += size + int(12 * k)
        self.letters = []                   # [item, x, colour at rest]
        f = tkfont.Font(root=canvas, font=theme.FONT_H)
        for text, color, gap in (("REMNANT", theme.RED_GLOW, 8), ("II", theme.TEXT, 20)):
            for n, ch in enumerate(text):
                at = x + f.measure(text[:n])
                self.letters.append([canvas.create_text(at, mid, text=ch, fill=color, font=theme.FONT_H, anchor="w",
                                                        tags=("top", "logo")), at, color])
            x += f.measure(text) + int(gap * k)
        self.end = x
        self._sparks, self._rings, self._clicks = [], [], []
        self._turn = self._light = None     # when they began
        self._hot, self._glow, self._running, self._last = False, 0.0, False, 0.0
        self._halo = canvas.create_polygon(0, 0, 0, 0, 0, 0, fill="", outline="", tags="logo_fx",
                                           width=max(1, int(1.5 * k)))
        canvas.tag_lower(self._halo)
        if anim.enabled():
            canvas.after(1500, self._prepare)
        canvas.tag_bind("logo", "<Enter>", lambda e: self._hover(True))
        canvas.tag_bind("logo", "<Leave>", lambda e: self._hover(False))
        canvas.tag_bind("logo", "<Button-1>", self.click)

    def _frame(self, width):
        """The emblem `width` px wide (narrower while it turns), scaled from the big picture."""
        width = max(2, min(self.size, int(width) // 2 * 2 + self.size % 2))
        if width not in self._frames:
            self._frames[width] = tk.PhotoImage(master=self.c, data=shapes.scaled(self._pixels, width, self.size))
        return self._frames[width]

    def _prepare(self, todo=None):
        """Draw the pictures ahead of the first click, one at a time while nothing else happens."""
        if todo is None:
            todo = [lambda w=w: self._frame(w) for w in range(self.size, 1, -2)] if self._pixels else []
            kinds = [(c, False) for c in (theme.RED_GLOW, theme.RED_HI, theme.GOLD)]
            if theme.WINTER:
                kinds += [(c, True) for c in SNOW]
            todo += [lambda a=(size, c, step, snow): self._spark(*a)
                     for c, snow in kinds for size in SIZES for step in range(FADE)]
        try:
            if todo and self.c.winfo_exists():
                todo.pop(0)()
                self.c.after(15, self._prepare, todo)
        except tk.TclError:                 # closed or rebuilt in the meantime
            pass

    # --- mouse --------------------------------------------------------------------------------------------------

    def _hover(self, on):
        self._hot = on
        self.c.configure(cursor="hand2" if on else "")
        self._start()

    def click(self, _e=None):
        if not anim.enabled():
            return
        now = time.perf_counter()
        self._clicks = [t for t in self._clicks if now - t < COMBO_S] + [now]
        big = len(self._clicks) >= COMBO
        if big:
            self._clicks = []
        if self._turn is None or now - self._turn > TURN_S / 2:
            self._turn = now
        self._light = now
        for n in range(6 if big else 3):
            ring = self.c.create_polygon(0, 0, 0, 0, 0, 0, fill="", outline="", width=max(1, int(1.5 * self.k)),
                                         tags="logo_fx")
            self.c.tag_lower(ring)          # behind the name
            self._rings.append([now + n * 0.09, ring, big])
        self._burst(90 if big else 18, big)
        self._start()

    def _burst(self, n, big):
        k = self.k
        snow = theme.WINTER and not big
        colors = SNOW if snow else (theme.RED_GLOW, theme.RED_HI, theme.GOLD)
        for _ in range(min(n, MAX_SPARKS - len(self._sparks))):
            a, v = random.uniform(0, 2 * math.pi), random.uniform(60, 420 if big else 190) * k
            size, color = random.choice(SIZES), random.choice(colors)
            i = self.c.create_image(self.cx, self.mid, image=self._spark(size, color, 0, snow), tags="logo_fx")
            self.c.tag_lower(i)
            # [item, x, y, speed x, speed y, age, life, picture]
            self._sparks.append([i, self.cx, self.mid, math.cos(a) * v, math.sin(a) * v * 0.45, 0.0,
                                 random.uniform(0.5, 1.6 if big else 1.1), [size, color, 0, snow]])

    def _spark(self, size, color, step, snow):
        """A small diamond or snowflake; `step` of FADE towards the background."""
        key = (size, color, step, snow)
        if key not in self._frames:
            n = max(4, int(round(size * self.k * (1 - 0.35 * step / FADE))))
            color = anim.mix(color, theme.BG, (step / float(FADE)) ** 2)
            data = shapes.flake(n, color) if snow else shapes.picture(n, n, [
                ([(n / 2.0, 0), (n * 0.85, n / 2.0), (n / 2.0, n), (n * 0.15, n / 2.0)], color, 1.0)])
            self._frames[key] = tk.PhotoImage(master=self.c, data=data)
        return self._frames[key]

    # --- frames -------------------------------------------------------------------------------------------------

    def _start(self):
        if self._running or not anim.enabled():
            return
        self._running, self._last = True, time.perf_counter()
        anim.next_frame(self.c, self._step)

    def _diamond(self, item, r, color):
        x, y, r = int(self.cx), int(self.mid), int(round(r))        # whole pixels: clean slopes
        self.c.coords(item, x, y - r, x + r, y, x, y + r, x - r, y)
        self.c.itemconfigure(item, outline=color)

    def _step(self):
        try:
            if not self.c.winfo_exists():
                return
        except tk.TclError:
            return
        c, k, now = self.c, self.k, time.perf_counter()
        dt, self._last = min(0.05, now - self._last), now
        busy = False
        # the glow around the emblem while the mouse is on the logo
        want = 1.0 if self._hot else 0.0
        self._glow += (want - self._glow) * min(1.0, dt * 12)
        if abs(want - self._glow) < 0.02:
            self._glow = want
        busy |= self._glow != want
        self._diamond(self._halo, self.size * (0.5 + 0.09 * self._glow),
                      anim.mix(theme.BG, theme.RED_GLOW, self._glow * 0.8) if self._glow else "")
        # the turn
        if self._turn is not None and self.emblem is not None:
            p = (now - self._turn) / TURN_S
            if p >= 1:
                self._turn = None
            busy |= p < 1
            c.itemconfigure(self.emblem, image=self._frame(
                self.size if p >= 1 else self.size * abs(math.cos(2 * math.pi * anim.ease_out(p)))))
        # the light that runs over the letters
        if self._light is not None:
            p = (now - self._light) / LIGHT_S
            x0, x1 = self.letters[0][1], self.letters[-1][1]
            at = x0 + (x1 - x0) * (p * 1.5 - 0.25)
            for item, x, color in self.letters:
                g = math.exp(-((x - at) / (26.0 * k)) ** 2) if p < 1 else 0.0
                c.itemconfigure(item, fill=anim.mix(color, theme.GOLD if theme.LIGHT else theme.BRIGHT, g))
                c.coords(item, x, self.mid - 3 * k * g)
            if p >= 1:
                self._light = None
            busy |= p < 1
        # rings
        for ring in self._rings[:]:
            p = (now - ring[0]) / RING_S
            if p >= 1:
                c.delete(ring[1])
                self._rings.remove(ring)
            elif p > 0:
                q = anim.ease_out(p)
                self._diamond(ring[1], self.size * (0.45 + (2.6 if ring[2] else 1.1) * q),
                              anim.mix(theme.RED_GLOW, theme.BG, p))
        # sparks
        slow = math.exp(-2.2 * dt)
        for s in self._sparks[:]:
            s[5] += dt
            p = s[5] / s[6]
            if p >= 1:
                c.delete(s[0])
                self._sparks.remove(s)
                continue
            s[3] *= slow
            s[4] = s[4] * slow + 26 * k * dt                # they sink a little
            s[1] += s[3] * dt
            s[2] += s[4] * dt
            c.coords(s[0], s[1], s[2])
            step = int(p * FADE)
            if step != s[7][2]:
                s[7][2] = step
                c.itemconfigure(s[0], image=self._spark(*s[7]))
        self._running = bool(busy or self._rings or self._sparks)
        if self._running:
            anim.next_frame(c, self._step)
