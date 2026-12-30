"""Small animations for the Tk GUI: startup splash, tab underline that glides, pages that dissolve into each other, and the
answer to a click (buttons, check boxes, cards, tiles, table rows).

Tk has no per-widget transparency, so everything here is drawn on a Canvas or done with geometry / window alpha.
All of it can be switched off in the settings ("animations": false in settings.json); the GUI then behaves exactly
as before.
"""
import math
import sys
import time
import tkinter as tk
from tkinter import ttk

from .. import settings
from .. import theme
from ..i18n import t
from .veil import Veil

FRAME_MS = 12


def enabled():
    return settings.get("animations") is not False


def ease_out(p):
    """Cubic ease-out: fast start, soft landing."""
    p = min(max(p, 0.0), 1.0)
    return 1 - (1 - p) ** 3


_mix = mix = theme.mix


def ease_in_out(p):
    """Gentle start and gentle stop."""
    p = min(max(p, 0.0), 1.0)
    return p * p * (3 - 2 * p)


class _Clock:
    """Runs the steps of all animations once per screen refresh.

    after() on Windows cannot do better than about 64 calls a second at uneven intervals, which looks jerky on a
    120-360 Hz screen. While something moves, this waits for the next refresh (DwmFlush) instead; nothing runs
    between animations."""

    def __init__(self):
        self.jobs, self.running = [], False
        self.flush = None
        if sys.platform == "win32":
            try:
                import ctypes
                self.flush = ctypes.windll.dwmapi.DwmFlush
            except (OSError, AttributeError):
                pass

    def next(self, widget, step):
        """Call step() at the next frame."""
        self.jobs.append(step)
        if not self.running:
            self.running = True
            self._arm(widget)

    def _arm(self, widget):
        root = widget._root()           # widgets come and go, the main window stays
        root.after(1 if self.flush else FRAME_MS, self._frame, root)

    def _frame(self, root):
        start = time.perf_counter()
        jobs, self.jobs = self.jobs, []
        try:
            for step in jobs:
                try:
                    step()
                except tk.TclError:     # its widget is gone
                    pass
            root.update_idletasks()     # draw now, before the refresh
        finally:
            self.running = bool(self.jobs)
            if self.running:
                try:
                    root.after(0 if self.flush else FRAME_MS, self._frame, root)
                except tk.TclError:     # the window was closed in the middle of an animation
                    self.running = False
                    self.jobs.clear()
        if self.running and self.flush:
            if self.flush() != 0 or time.perf_counter() - start < 0.001:
                time.sleep(0.002)       # no desktop composition to wait for: do not spin


_clock = _Clock()


def next_frame(widget, step):
    """Call step() once at the next screen refresh."""
    _clock.next(widget, step)


def animate(widget, ms, step, done=None, ease=ease_out):
    """Call step(eased progress 0..1) every frame for `ms` milliseconds, then done(). A late frame (the click also
    made the page redraw) delays the animation instead of making it jump."""
    state = [time.perf_counter(), 0.0]        # last frame, time spent moving

    def tick():
        try:
            if not widget.winfo_exists():
                return
        except tk.TclError:
            return
        now = time.perf_counter()
        state[1] += min(now - state[0], 0.020)
        state[0] = now
        p = state[1] * 1000.0 / ms
        step(ease(p))
        if p < 1:
            _clock.next(widget, tick)
        elif done is not None:
            done()
    tick()


def fade_in(win, ms=220):
    """Window opacity 0 -> 1 (Windows / macOS; elsewhere it simply appears)."""
    try:
        win.attributes("-alpha", 0.0)
    except tk.TclError:
        return
    win._fade = job = getattr(win, "_fade", 0) + 1      # only the last one asked for runs
    animate(win, ms, lambda p: win.attributes("-alpha", p) if win._fade == job else None)


def appear(win):
    """A dialog is about to be shown: let it fade in quickly."""
    if enabled():
        fade_in(win, 130)


def when_seen(widget, fn):
    """Call fn() once the widget is on the screen, so that nothing moves behind the splash or on a hidden tab."""
    widget._seen_job = job = getattr(widget, "_seen_job", 0) + 1

    def look():
        try:
            if widget._seen_job != job or not widget.winfo_exists():
                return
            if widget.winfo_viewable() and float(widget.winfo_toplevel().attributes("-alpha")) > 0.6:
                fn()
            else:
                widget.after(80, look)
        except tk.TclError:
            pass
    look()


class Glide:
    """Smooth scrolling of a canvas: every turn of the wheel moves the goal, the view follows softly."""

    def __init__(self, canvas, place, moved=None):
        self.c, self.place, self.moved = canvas, place, moved       # place(y) scrolls there
        self.goal, self._y, self._last = None, 0.0, 0.0

    def stop(self):
        self.goal = None

    def by(self, dy, limit):
        """Scroll on by `dy` px; `limit` is the lowest place there is."""
        if not enabled():
            self.place(min(max(0.0, self.c.canvasy(0) + dy), limit))
            if self.moved:
                self.moved()
            return
        fresh = self.goal is None
        if fresh:
            self._y, self._last = self.c.canvasy(0), time.perf_counter()
        self.goal = min(max(0.0, (self._y if fresh else self.goal) + dy), limit)
        if fresh:
            _clock.next(self.c, self._step)

    def _step(self):
        if self.goal is None or not self.c.winfo_exists():
            return
        now = time.perf_counter()
        dt, self._last = min(0.04, now - self._last), now
        self._y += (self.goal - self._y) * (1 - math.exp(-16 * dt))
        end = abs(self.goal - self._y) < 0.7
        self.place(self.goal if end else self._y)
        if end:
            self.goal = None
            if self.moved:
                self.moved()
        else:
            _clock.next(self.c, self._step)


def count(label, start, end, show, ms=650):
    """Let a number run up (or down) to its new value; show(number) gives the text."""
    label._count = job = getattr(label, "_count", 0) + 1
    if not enabled() or start == end:
        label.configure(text=show(end))
        return
    animate(label, ms, lambda p: label.configure(text=show(int(round(start + (end - start) * p))))
            if label._count == job else None)


def reveal(win, rows, first_delay=120, step_ms=70, ms=260):
    """Show a dialog softly: the window fades in, then the text of each row in `rows` comes up from the background
    colour one after another (top to bottom). Only colours change, so the layout never moves. Does nothing when
    animations are off."""
    if not enabled():
        return
    fade_in(win, 200)
    try:
        bg = win.cget("bg") or theme.BG
        if not bg.startswith("#") or len(bg) != 7:
            bg = theme.BG
    except tk.TclError:
        bg = theme.BG
    style = None

    def labels(w):
        for c in w.winfo_children():
            if isinstance(c, (tk.Label, ttk.Label)) and c.cget("text"):
                yield c
            yield from labels(c)

    def final_colour(w):
        nonlocal style
        if isinstance(w, ttk.Label):
            fg = str(w.cget("foreground") or "")
            if not fg:
                if style is None:
                    style = ttk.Style(win)
                fg = style.lookup(w.cget("style") or "TLabel", "foreground") or theme.TEXT
            return fg, "foreground"
        return str(w.cget("fg")), "fg"

    for i, row in enumerate(rows):
        for w in labels(row):
            try:
                fg, opt = final_colour(w)
                if not (fg.startswith("#") and len(fg) == 7):
                    continue
                orig = str(w.cget(opt))      # "" for a ttk label coloured by its style
                w.configure(**{opt: bg})
            except tk.TclError:
                continue

            def start(w=w, fg=fg, opt=opt, orig=orig):
                def step(p):
                    try:
                        w.configure(**{opt: _mix(bg, fg, p)})
                    except tk.TclError:
                        pass

                def done():
                    try:       # back to exactly what it was (a ttk label: its style colour)
                        w.configure(**{opt: orig})
                    except tk.TclError:
                        pass
                animate(w, ms, step, done)
            win.after(first_delay + i * step_ms, start)


# --- clicks ---------------------------------------------------------------------------------------------------

CLICK_MS = 220
FLASH_MS = 160           # ttk widgets have only six frames: any longer and the steps show


def _set_frame(w, i):
    """Show frame `i` of the click flash on a ttk widget (None: none). See theme.FLASH."""
    w.state(theme.NO_FLASH if i is None else theme.FLASH[i])


def flash(w, ms=FLASH_MS):
    """Light a ttk widget up and let it fade back."""
    if not enabled():
        return
    w._flash = job = getattr(w, "_flash", 0) + 1       # a new click restarts it
    w._hover_job = getattr(w, "_hover_job", 0) + 1      # both use the same states: the last one wins
    start = time.perf_counter()
    last = [None]

    def tick():
        try:
            if w._flash != job or not w.winfo_exists():
                return
            i = int((time.perf_counter() - start) * 1000.0 / ms * len(theme.FLASH))
            if i >= len(theme.FLASH):
                _set_frame(w, None)
                return
            if i != last[0]:
                last[0] = i
                _set_frame(w, i)
            _clock.next(w, tick)
        except tk.TclError:             # the click closed the window or rebuilt the interface
            pass
    tick()


def _pressed(w, mouse):
    """A button went down: flash once it is released over the widget. This waits by timer and not for the release
    event, because that one only comes back here after the command, which may be a whole dialog."""
    if not enabled():
        return

    def wait():
        try:
            if w.instate(["pressed"]):
                w.after(FRAME_MS, wait)
            elif not mouse or w.instate(["active"]):       # else: moved off the button to cancel
                flash(w)
        except tk.TclError:
            pass
    try:
        if not w.instate(["disabled"]):
            w.after(1, wait)
    except tk.TclError:
        pass


HOVER_IN, HOVER_OUT = 130, 220


def _hovered(w, on):
    """The hover colour of a button comes up and dies away in the steps of theme.GLOW."""
    if not enabled():
        return
    try:
        if on and w.instate(["disabled"]):
            return
    except tk.TclError:
        return
    n = len(theme.GLOW)
    w._flash = getattr(w, "_flash", 0) + 1
    w._hover_job = job = getattr(w, "_hover_job", 0) + 1
    state = [getattr(w, "_hover_at", 0.0), time.perf_counter()]
    last = [None]

    def tick():
        try:
            if w._hover_job != job or not w.winfo_exists():
                return
            now = time.perf_counter()
            d, state[1] = min(0.03, now - state[1]) * 1000.0, now
            state[0] = min(1.0, state[0] + d / HOVER_IN) if on else max(0.0, state[0] - d / HOVER_OUT)
            w._hover_at = state[0]
            i = None if state[0] in (0.0, 1.0) else min(n - 1, int(state[0] * n))
            if i != last[0] or last[0] is None:
                last[0] = i
                w.state(theme.NO_GLOW if i is None else theme.GLOW[i])
            if state[0] != (1.0 if on else 0.0):
                _clock.next(w, tick)
        except tk.TclError:             # closed in the meantime
            pass
    state[0] = max(state[0], 0.01) if on else min(state[0], 0.99)
    tick()


class Glow:
    """How much of the hover colour each thing on a canvas shows: it comes and goes softly. paint(key) draws one."""

    def __init__(self, canvas, paint):
        self.c, self.paint, self.levels, self.hot, self._last = canvas, paint, {}, None, None

    def level(self, key):
        return self.levels.get(key, 0.0)

    def clear(self):
        self.levels, self.hot = {}, None

    def set(self, key):
        old, self.hot = self.hot, key
        for k in (old, key):
            if k is not None:
                self.levels.setdefault(k, 0.0)
        if self._last is None:
            self._last = time.perf_counter()
            self._step()

    def _step(self):
        now = time.perf_counter()
        d = max(0.004, min(0.04, now - self._last)) / 0.12 if enabled() else 1.0
        self._last, moving = now, False
        for k, v in list(self.levels.items()):
            want = 1.0 if k == self.hot else 0.0
            v = min(want, v + d) if want > v else max(want, v - d)
            moving |= v != want
            if v == want == 0.0:
                del self.levels[k]
            else:
                self.levels[k] = v
            self.paint(k)
        self._last = now if moving else None
        if moving:
            _clock.next(self.c, self._step)


def install_clicks(root):
    """Click feedback for every ttk button, check box and radio button of the application, dialogs included."""
    for cls in ("TButton", "TCheckbutton", "TRadiobutton"):
        root.bind_class(cls, "<ButtonPress-1>", lambda e: _pressed(e.widget, True), add="+")
        root.bind_class(cls, "<KeyPress-space>", lambda e: _pressed(e.widget, False), add="+")
        if cls != "TCheckbutton":
            root.bind_class(cls, "<Enter>", lambda e: _hovered(e.widget, True), add="+")
            root.bind_class(cls, "<Leave>", lambda e: _hovered(e.widget, False), add="+")


def flash_box(canvas, x0, y0, x1, y1, end, ms=CLICK_MS):
    """A glowing frame around a rounded box on a canvas that fades to the colour `end`."""
    if not enabled():
        return
    canvas.delete("flash")
    item = theme.rounded(canvas, x0, y0, x1, y1, fill="", outline=theme.RED_GLOW, width=max(1, theme.px(1.5)),
                         tags="flash")
    animate(canvas, ms, lambda p: canvas.itemconfigure(item, outline=_mix(theme.RED_GLOW, end, p)),
            lambda: canvas.delete(item))


def flash_row(tv, row, ms=CLICK_MS):
    """A short bar at the left end of a clicked table row that grows from its middle and fades."""
    drop_row_flash(tv)
    box = tv.bbox(row) if enabled() else None
    if not box:
        return
    y, h, w = box[1], box[3], max(2, theme.px(3))
    bar = tv._row_bar = tk.Frame(tv, bg=theme.RED_GLOW, bd=0, highlightthickness=0)

    def step(p):
        n = max(2, int(h * min(1.0, p * 1.4)))
        bar.place(x=0, y=y + (h - n) // 2, width=w, height=n)
        bar.configure(bg=_mix(theme.RED_GLOW, theme.SEL, (p - 0.6) / 0.4))
    animate(bar, ms, step, bar.destroy)


def drop_row_flash(tv):
    """Remove the bar at once: the rows under it are about to move."""
    bar = getattr(tv, "_row_bar", None)
    tv._row_bar = None
    if bar is not None:
        bar.destroy()


# --- splash ------------------------------------------------------------------------------------------------------

class Splash(tk.Toplevel):
    """Borderless startup window: the emblem with a pulsing, slowly turning diamond frame, the title, and a
    progress bar that eases towards the real loading steps (step()), then fades out (finish())."""

    W, H = 460, 290

    def __init__(self, master, version):
        super().__init__(master)
        self.withdraw()
        self.overrideredirect(True)
        self.configure(bg=theme.BORDER)
        try:
            self.attributes("-topmost", True)
        except tk.TclError:
            pass
        s = max(1.0, master.winfo_fpixels("1i") / 96.0)
        self.s = s
        w, h = int(self.W * s), int(self.H * s)
        self.w, self.h = w, h
        x = (self.winfo_screenwidth() - w) // 2
        y = (self.winfo_screenheight() - h) // 2 - int(40 * s)
        self.geometry("%dx%d+%d+%d" % (w, h, x, y))
        c = tk.Canvas(self, width=w - 2, height=h - 2, bg=theme.BG, highlightthickness=0, bd=0)
        c.pack(padx=1, pady=1)
        self.c = c
        cx, cy = w // 2, int(96 * s)
        self.cx, self.cy = cx, cy
        c.create_rectangle(0, 0, w, int(3 * s), fill=theme.RED, outline="")
        # glow diamonds (redrawn every frame) under the emblem
        self.rings = [c.create_polygon(0, 0, 0, 0, 0, 0, outline="", fill="", width=max(1, int(s)))
                      for _ in range(3)]
        em = theme.image("emblem_64")
        if em is not None:
            self.em = c.create_image(cx, cy, image=em)
        c.create_text(cx, int(166 * s), text="REMNANT II", fill=theme.RED_GLOW, font=(theme.FONT_H[0], 18, "bold"))
        c.create_text(cx, int(190 * s), text="S A V E    E D I T O R", fill=theme.MUTED, font=theme.FONT_SUB)
        self.bx0, self.bx1 = int(60 * s), w - int(60 * s)
        self.by = int(228 * s)
        bh = max(3, int(4 * s))
        c.create_rectangle(self.bx0, self.by, self.bx1, self.by + bh, fill=theme.PANEL2, outline="")
        self.bar = c.create_rectangle(self.bx0, self.by, self.bx0, self.by + bh, fill=theme.RED_HI, outline="")
        self.shine = c.create_rectangle(0, self.by, 0, self.by + bh, fill=theme.RED_GLOW, outline="")
        self.status = c.create_text(self.bx0, self.by + int(20 * s), anchor="w", text="", fill=theme.MUTED,
                                    font=theme.FONT_SUB)
        c.create_text(self.bx1, self.by + int(20 * s), anchor="e", text="v" + version, fill=theme.DIM,
                      font=theme.FONT_SUB)
        self.shown = 0.0       # drawn progress (eases towards target)
        self.target = 0.0
        self.t0 = time.perf_counter()
        self._closing = False
        self.deiconify()
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            pass
        self._tick()
        self.update()

    def _tick(self):
        if not self.winfo_exists():
            return
        now = time.perf_counter() - self.t0
        c, s = self.c, self.s
        try:                   # fade in over the first 0.25 s
            if not self._closing:
                self.attributes("-alpha", min(1.0, now / 0.25))
        except tk.TclError:
            pass
        # diamonds: breathe in size, turn slowly, glow from dark red to bright red
        for i, ring in enumerate(self.rings):
            phase = now * 2.2 - i * 0.7
            r = (46 + i * 9 + 3 * math.sin(phase)) * s
            ang = now * 0.6 + i * 0.35
            pts = []
            for k in range(4):
                a = ang + k * math.pi / 2
                pts += [self.cx + r * math.cos(a), self.cy + r * math.sin(a)]
            glow = (math.sin(phase) + 1) / 2
            col = _mix(theme.RED_DK, theme.RED_GLOW if i == 0 else theme.RED, glow * (1 - i * 0.3))
            c.coords(ring, *pts)
            c.itemconfigure(ring, outline=col)
        # progress bar eases towards the target, a highlight runs along the filled part
        self.shown += (self.target - self.shown) * 0.18
        x = self.bx0 + (self.bx1 - self.bx0) * self.shown
        c.coords(self.bar, self.bx0, self.by, x, c.coords(self.bar)[3])
        span = max(1.0, x - self.bx0)
        sx = self.bx0 + (now * 260 * s) % (span + 60 * s) - 30 * s
        c.coords(self.shine, max(self.bx0, sx), self.by, min(x, sx + 30 * s), c.coords(self.bar)[3])
        self.after(FRAME_MS, self._tick)

    def step(self, progress, text):
        """A loading step: move the bar to `progress` (0..1) and show what is being done. Pumps the event loop so
        the animation keeps running between the (blocking) loading steps."""
        self.target = max(self.target, progress)
        self.c.itemconfigure(self.status, text=text)
        self.update()

    def finish(self, done, min_total=0.45):
        """Fill the bar, keep the splash up at least `min_total` seconds in total, fade out, then done()."""
        self.step(1.0, t("sp_ready"))

        def wait():
            if time.perf_counter() - self.t0 < min_total or self.shown < 0.985:
                self.after(FRAME_MS, wait)
                return
            self._closing = True
            done()

            def out(p):
                try:
                    self.attributes("-alpha", 1 - p)
                except tk.TclError:
                    pass
            animate(self, 200, out, self.destroy)
        wait()


# --- tabs -----------------------------------------------------------------------------------------------------

class TabMotion:
    """A red underline that glides to the selected tab, while the old page dissolves into the new one."""

    GLIDE_MS, FADE_MS = 320, 280

    def __init__(self, nb):
        self.nb = nb
        # a thin canvas along the whole tab row with the line drawn on it: a small window gliding over the tabs
        # would make them repaint at every step
        self.strip = tk.Canvas(nb, bg=theme.BG, height=2, bd=0, highlightthickness=0)
        self.line = self.strip.create_rectangle(0, 0, 0, 0, fill=theme.RED_HI, outline="")
        self._x = None            # (x0, x1) of the underline as drawn now
        self._job = 0
        # a paler line grows under the tab the mouse is on
        self.hint = self.strip.create_rectangle(0, 0, 0, 0, fill=theme.DIM, outline="")
        self.strip.tag_lower(self.hint)
        self._over, self._spans = None, {}
        self._glow = Glow(self.strip, self._draw_hint)
        nb.bind("<Motion>", self._moved, add="+")
        nb.bind("<Leave>", lambda e: self._point(None), add="+")
        self._veil, self._veil_job = None, 0
        nb.bind("<Configure>", lambda e: nb.after_idle(self.snap), add="+")
        nb.bind("<ButtonPress-1>", self._press, add="+")        # comes before the tab changes
        choose = nb.select

        def select(tab=None):
            """The same as before, but with a look at the old page first."""
            if tab is not None:
                try:
                    if nb.index(tab) != nb.index("current"):
                        self._hold()
                except tk.TclError:
                    pass
            return choose(tab)
        nb.select = select

    def _moved(self, e):
        try:
            i = self.nb.index("@%d,%d" % (e.x, e.y))
            i = None if i == self.nb.index("current") or str(self.nb.tab(i, "state")) != "normal" else i
        except tk.TclError:             # not on a tab
            i = None
        self._point(i)

    def _point(self, i):
        if i == self._over or not enabled():
            return
        self._over = i
        if i is not None:
            self._spans[i] = self._tab_span(i)
        self._glow.set(i)

    def _draw_hint(self, i):
        """Only the line of the tab under the mouse is drawn, or of the one it has just left."""
        span, p = self._spans.get(i), self._glow.level(i)
        if not span or i != (self._over if self._over is not None else i):
            return
        mid, half = (span[0] + span[1]) / 2.0, (span[1] - span[0]) / 2.0 * ease_out(p)
        self.strip.coords(self.hint, round(mid - half), 0, round(mid + half), 2 if half >= 1 else 0)

    def _press(self, e):
        self._point(None)
        try:
            i = self.nb.index("@%d,%d" % (e.x, e.y))
            if i != self.nb.index("current") and str(self.nb.tab(i, "state")) == "normal":
                self._hold()
        except tk.TclError:             # not on a tab
            pass

    def _hold(self):
        """Keep the picture of the page that is about to go."""
        nb = self.nb
        if not enabled() or not nb.winfo_viewable():
            return
        try:
            old, self._veil = self._veil, Veil(nb.nametowidget(nb.tabs()[nb.index("current")]))
        except (OSError, KeyError, IndexError, tk.TclError):
            old, self._veil = self._veil, None
        if old is not None:
            old.close()
        self._veil_job = job = self._veil_job + 1
        nb._root().after(1000, lambda: self._drop(job))         # in case the tab does not change after all

    def _drop(self, job):
        if job == self._veil_job and self._veil is not None:
            self._veil.close()
            self._veil = None

    def _dissolve(self):
        """Fade the old page out once the new one is drawn."""
        if self._veil is None:
            return
        self._veil_job = job = self._veil_job + 1
        veil, root = self._veil, self.nb._root()                # the root stays when the interface is rebuilt
        root.update_idletasks()

        def step(p):
            if job == self._veil_job:
                veil.fade(1 - p)
        # two frames for the new page to get onto the screen
        next_frame(root, lambda: next_frame(root, lambda: animate(
            root, self.FADE_MS, step, lambda: self._drop(job), ease_in_out)))

    def _tab_span(self, index):
        """Pixel range of tab `index` in the tab row (ttk has no bbox for tabs: probe with index('@x,y'))."""
        nb = self.nb
        y = self._row_y()
        if y is None:
            return None
        xs = []
        step = 3
        for x in range(0, nb.winfo_width(), step):
            try:
                if nb.index("@%d,%d" % (x, y)) == index:
                    xs.append(x)
            except tk.TclError:
                pass
        return (xs[0], xs[-1] + step) if xs else None

    def _row_y(self):
        """y in the middle of the tab row, and remember its bottom for the underline."""
        nb = self.nb
        x = 6
        top = bottom = None
        for y in range(0, min(120, nb.winfo_height())):
            try:
                nb.index("@%d,%d" % (x, y))
                hit = True
            except tk.TclError:
                hit = False
            if hit and top is None:
                top = y
            if hit:
                bottom = y
            elif top is not None:
                break
        if top is None:
            return None
        self._bottom = bottom
        return (top + bottom) // 2

    def snap(self):
        """Put the underline under the selected tab without animation (startup, resize, language switch)."""
        try:
            span = self._tab_span(self.nb.index("current"))
        except tk.TclError:
            return
        if span is None:
            return
        self._job += 1            # stops a glide that is still running
        self.strip.place(x=0, y=self._bottom - 1, relwidth=1, height=2)
        self._show(*span)

    def _show(self, x0, x1):
        self._x = (x0, x1)
        self.strip.coords(self.line, round(x0), 0, max(round(x0) + 2, round(x1)), 2)

    def _glide(self, to):
        """Move the underline to `to` from where it is now (also in the middle of another glide). It sets off once
        the new page is drawn (three quick frames in a row, 0.1 s at most), because drawing holds up the frames; if
        one is late after all, the glide goes on from where it was instead of jumping."""
        self._job += 1
        job, frm = self._job, self._x
        begin = time.perf_counter()
        state = [begin, 0.0]                      # last frame, time spent moving
        quick = [0]

        def tick():
            if job != self._job:
                return
            now = time.perf_counter()
            dt, state[0] = now - state[0], now
            if quick[0] < 3 and now - begin < 0.1:
                quick[0] = quick[0] + 1 if dt < 0.018 else 0
                _clock.next(self.strip, tick)
                return
            state[1] += min(dt, 0.020)
            p = state[1] * 1000.0 / self.GLIDE_MS
            q = ease_in_out(p)
            try:
                self._show(frm[0] + (to[0] - frm[0]) * q, frm[1] + (to[1] - frm[1]) * q)
                if p < 1:
                    _clock.next(self.strip, tick)
            except tk.TclError:             # the interface was rebuilt
                pass
        tick()

    def changed(self):
        """The selected tab changed: glide the underline, dissolve the old page."""
        if not enabled():
            self.snap()
            return
        try:
            span = self._tab_span(self.nb.index("current"))
        except tk.TclError:
            return
        if span is None:
            return
        if self._x is None:
            self.snap()
        else:
            self._glide(span)
        self._dissolve()
