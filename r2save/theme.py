"""Remnant-style themes for ttk (dark, winter, light) + matching replacements for messagebox/simpledialog.

The dialog functions keep the tkinter API (showinfo/showerror/askyesno/askstring/askfloat),
so the GUI can use them as drop-in replacements.
"""
import datetime
import math
import os
import sys
import tkinter as tk
from tkinter import ttk
from tkinter import font as tkfont

from . import shapes
from . import i18n
from .i18n import t

# --- palette -----------------------------------------------------------------
# Warm dark greys in clear steps (window < panel < button < hover). Red means "action" or "selected", gold means
# "worth a look" (loot still missing, an item the current roll has), so neither has to shout over the other.
BG = "#131110"        # window
PANEL = "#1b1816"     # tables, cards
ROW_ALT = "#1e1b19"   # alternate rows
PANEL2 = "#26211f"    # buttons, headers
RAISED = "#332c29"    # hover
HOVER = "#282220"     # table row under the mouse
FIELD = "#171413"     # entries
BORDER = "#372f2c"
TEXT = "#e6ddd1"      # bone
BRIGHT = "#fff6ee"    # text that stands out
ON_RED = "#fff6ee"    # text on red, the same in every theme
MUTED = "#a4988d"
DIM = "#7e736b"
RED = "#a3281f"       # blood red
RED_HI = "#c73a2e"
RED_GLOW = "#ec6655"
RED_DK = "#482019"
RED_PRESS = "#482019" # the red button held down
SEL = "#482019"       # selected rows
GOLD = "#dcb16c"
OK_GREEN = "#7fc48c"

RADIUS = 6            # corner radius at 100 % display scaling
SCALE = 1.0           # display scaling, set by apply()

_DARK = {n: globals()[n] for n in (
    "BG", "PANEL", "ROW_ALT", "PANEL2", "RAISED", "HOVER", "FIELD", "BORDER", "TEXT", "BRIGHT", "MUTED", "DIM", "RED",
    "RED_HI", "RED_GLOW", "RED_DK", "RED_PRESS", "SEL", "GOLD", "OK_GREEN")}
# In winter the greys turn cold and selections icy; red and gold stay.
_WINTER = {"BG": "#0f1419", "PANEL": "#161d24", "ROW_ALT": "#192129", "PANEL2": "#212b35", "RAISED": "#2d3a47",
           "HOVER": "#1f2933", "FIELD": "#121920", "BORDER": "#32404d", "TEXT": "#e1e8ed", "MUTED": "#98a8b5",
           "DIM": "#738594", "SEL": "#26475f"}
# Paper instead of stone: the accents get darker, so that they can still be read as text.
_LIGHT = {"BG": "#f3efe9", "PANEL": "#fcfaf7", "ROW_ALT": "#f5f1eb", "PANEL2": "#e7e0d7", "RAISED": "#dad1c6",
          "HOVER": "#ece5dc", "FIELD": "#ffffff", "BORDER": "#c9bfb3", "TEXT": "#2b2522", "BRIGHT": "#120d0b",
          "MUTED": "#665c54", "DIM": "#93887e", "RED": "#b02e24", "RED_HI": "#c73a2e", "RED_GLOW": "#b5342a",
          "RED_DK": "#efc6c0", "RED_PRESS": "#852018", "SEL": "#f0ccc6", "GOLD": "#8a5f10", "OK_GREEN": "#2c7a41"}
PALETTES = {"winter": dict(_DARK, **_WINTER), "dark": _DARK, "light": dict(_DARK, **_LIGHT)}
NAME = "dark"         # the theme in use, set by apply()
WINTER = LIGHT = False


def chosen(day=None):
    """The theme the player picked. Before the first pick: winter from December to February, else dark."""
    from . import settings
    name = settings.get("theme")
    if name in PALETTES:
        return name
    day = day or datetime.date.today()              # "winter" is the switch of the versions before the themes
    return "winter" if day.month in (12, 1, 2) and settings.get("winter") is not False else "dark"


def windows_is_light():
    """Whether Windows shows apps in light colours."""
    if sys.platform != "win32":
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
            return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 1
    except (OSError, ImportError):
        return False


def first_start():
    """A fresh install follows Windows once; from then on only the player's own choice counts."""
    from . import settings
    if windows_is_light():
        settings.set("theme", "light")


class Night:
    """The theme for what lies above the game: always dark, a bright window would dazzle there."""

    def __getattr__(self, name):
        if name in _DARK:
            return PALETTES["winter" if WINTER else "dark"][name]
        return globals()[name]


ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
FONTS_DIR = os.path.join(ASSETS, "fonts")

FONT = ("Segoe UI", 10)
FONT_M = ("Segoe UI", 10)
FONT_B = ("Segoe UI Semibold", 10)
FONT_H = ("Segoe UI Semibold", 16)
FONT_SUB = ("Segoe UI", 9)
FONT_INFO = ("Segoe UI", 11)
FONT_TAB = ("Segoe UI Semibold", 10)

_images = {}


def register_fonts():
    """Make the bundled Montserrat (SIL OFL) available to this process only (Windows).
    Elsewhere the font is used if it is installed."""
    if sys.platform != "win32" or not os.path.isdir(FONTS_DIR):
        return
    try:
        import ctypes
        add = ctypes.windll.gdi32.AddFontResourceExW
        for n in os.listdir(FONTS_DIR):
            if n.lower().endswith(".ttf"):
                add(os.path.join(FONTS_DIR, n), 0x10, 0)  # FR_PRIVATE
    except Exception:
        pass


# Montserrat has no Chinese, Japanese or Korean letters: these languages use the fonts of Windows
CJK_FONTS = {
    "zh": (("Microsoft YaHei UI", None), ("Microsoft YaHei", None), ("Noto Sans CJK SC", None)),
    "ja": (("Yu Gothic UI", "Yu Gothic UI Semibold"), ("Meiryo UI", None), ("MS UI Gothic", None),
           ("Noto Sans CJK JP", None)),
    "ko": (("Malgun Gothic", None), ("Noto Sans CJK KR", None)),
}


def _set_fonts(name, medium, semi, size):
    global FONT, FONT_M, FONT_B, FONT_H, FONT_SUB, FONT_INFO, FONT_TAB
    FONT = (name, size)
    FONT_M = (medium or name, size)
    FONT_B = FONT_TAB = (semi, size) if semi else (name, size, "bold")
    FONT_H = (name, 16, "bold")
    FONT_SUB = (name, size - 1)
    FONT_INFO = (name, size + 1)


def _resolve_fonts(root):
    try:
        fam = set(tkfont.families(root))
    except Exception:
        fam = set()
    for name, semi in CJK_FONTS.get(i18n.get_lang(), ()):
        if name in fam:
            _set_fonts(name, None, semi if semi in fam else None, 9)
            return True
    if "Montserrat" not in fam:
        _set_fonts("Segoe UI", None, "Segoe UI Semibold", 10)
        return False
    _set_fonts("Montserrat", "Montserrat Medium" if "Montserrat Medium" in fam else None,
               "Montserrat SemiBold" if "Montserrat SemiBold" in fam else None, 9)
    return True


def image(name):
    """PhotoImage from assets/<name>.png (cached; None if missing)."""
    if name in _images:
        return _images[name]
    p = os.path.join(ASSETS, name + ".png")
    img = None
    if os.path.exists(p):
        try:
            img = tk.PhotoImage(file=p)
        except tk.TclError:
            img = None
    _images[name] = img
    return img


def tab_image(name):
    """Image spec for a notebook tab: muted icon, standing out when selected."""
    a, b = image("tab_" + name), image("tab_%s_%s" % (name, "ink" if LIGHT else "on"))
    if a is None:
        return None
    return (a, "selected", b) if b is not None else a


def section(parent, text):
    """Section title with a thin divider:  TITLE  ─────────"""
    f = ttk.Frame(parent)
    ttk.Label(f, text=text, style="Section.TLabel").pack(side="left")
    tk.Frame(f, bg=BORDER, height=1).pack(side="left", fill="x", expand=True, padx=(12, 0))
    return f


def card(parent, style="Info.TLabel", **label_kw):
    """Rounded panel with a text in it. Returns (frame, label)."""
    f = ttk.Frame(parent, style="Card.TFrame", padding=(px(16), px(11)))
    lbl = ttk.Label(f, style=style, **label_kw)
    lbl.pack(side="left", fill="both", expand=True)
    return f, lbl


def px(n):
    """Pixels at 100 % display scaling -> pixels on this display."""
    return int(round(n * SCALE))


def rounded_points(x0, y0, x1, y1, r=None):
    """Corner points of a rounded rectangle for a smoothed canvas polygon."""
    r = min(px(RADIUS) if r is None else r, (x1 - x0) / 2.0, (y1 - y0) / 2.0)
    return (x0 + r, y0, x0 + r, y0, x1 - r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y0 + r, x1, y1 - r, x1, y1 - r,
            x1, y1, x1 - r, y1, x1 - r, y1, x0 + r, y1, x0 + r, y1, x0, y1, x0, y1 - r, x0, y1 - r, x0, y0 + r,
            x0, y0 + r, x0, y0)


def rounded(canvas, x0, y0, x1, y1, r=None, **kw):
    """Rounded rectangle on a canvas (a smoothed polygon); returns the item id."""
    return canvas.create_polygon(rounded_points(x0, y0, x1, y1, r), smooth=True, **kw)


def menu(parent):
    """Empty context menu in the colours of the theme."""
    return tk.Menu(parent, tearoff=0, bg=PANEL2, fg=TEXT, activebackground=RED, activeforeground=ON_RED,
                   disabledforeground=DIM, bd=0, activeborderwidth=0, relief="flat", font=FONT_M)


# Frames of the click flash, brightest first, each a combination of three states: Tk 8.6.9 (Python 3.8 and 3.9) has
# only user1 to user3 and refuses to build a style that names user4.
FLASH = tuple(tuple(("" if n >> bit & 1 else "!") + "user%d" % (bit + 1) for bit in range(3)) + ("!invalid",)
              for n in range(1, 7))
NO_FLASH = ("!user1", "!user2", "!user3")
# the same for the hover colour of a button that comes and goes
# (Tk 8.6.9 of Python 3.8 has only three free states; "invalid" means nothing to a button and tells the two apart)
GLOW = tuple(tuple(("" if n >> bit & 1 else "!") + "user%d" % (bit + 1) for bit in range(3)) + ("invalid",)
             for n in range(1, 8))
NO_GLOW = NO_FLASH + ("!invalid",)


def mix(c1, c2, p):
    """Colour between c1 and c2 ('#rrggbb'), p in 0..1."""
    p = min(max(p, 0.0), 1.0)
    return "#" + "".join("%02x" % int(int(c1[i:i + 2], 16) + (int(c2[i:i + 2], 16) - int(c1[i:i + 2], 16)) * p)
                         for i in (1, 3, 5))


def _rounded_elements(root, s):
    """Replace clam's square buttons, inputs, indicators and scrollbars with rounded ones drawn by shapes.py."""
    keep = root._theme_images = []          # Tk drops images nobody holds
    root._theme_n = n_theme = getattr(root, "_theme_n", 0) + 1      # elements can't be redefined: new names each time
    pre = "R%d." % n_theme
    r = px(RADIUS)

    def img(*a, **kw):
        im = tk.PhotoImage(master=root, data=shapes.box(*a, **kw))
        keep.append(im)
        return im

    def box(fill, border=None, w=170, h=44):
        """Image of a stretched element, about as large as the widget so that ttk need not tile it."""
        im = tk.PhotoImage(master=root, data=shapes.panel(px(w), px(h), r, fill, border, max(1.0, SCALE)))
        keep.append(im)
        return im

    def flash(fill, border, to_fill, to_border, **size):
        """The click flash as state images: from (fill, border) to the colours the widget settles on. ui/anim.py
        steps a clicked widget through the FLASH states; without animations they are never set."""
        return [st + (box(mix(fill, to_fill, i / 6.0), mix(border, to_border, i / 6.0), **size),)
                for i, st in enumerate(FLASH)]

    def glow(a, b):
        """From the colours at rest `a` to those under the mouse `b`."""
        n = len(GLOW) + 1.0
        return [st + (box(mix(a[0], b[0], (i + 1) / n), mix(a[1], b[1], (i + 1) / n)),) for i, st in enumerate(GLOW)]

    def element(name, default, *states, **kw):
        if "border" in kw:      # stretched images: the corners are the smallest size, not the whole picture
            kw.update(width=2 * r + 2, height=2 * r + 2, padding=0)
        s.element_create(name, "image", default, *states, **kw)

    def button(name, normal, hover, pressed, off, focus, lit):
        element(name, box(*normal), ("disabled", box(*off)), ("pressed", box(*pressed)), *flash(*(lit + hover)),
                *glow(normal, hover), ("active", box(*hover)), ("focus", box(*focus)), border=r + 1, sticky="nswe")
    button(pre + "button", (PANEL2, BORDER), (RAISED, DIM), (RED_DK, RED), (PANEL, PANEL2), (PANEL2, RED_HI),
           (RED, RED_GLOW))
    button(pre + "accent", (RED, RED_HI), (RED_HI, RED_GLOW), (RED_PRESS, RED), (PANEL, PANEL2), (RED, RED_GLOW),
           (RED_GLOW, mix(RED_GLOW, ON_RED, 0.6)))
    for style, el in (("TButton", pre + "button"), ("Accent.TButton", pre + "accent")):
        s.layout(style, [(el, {"sticky": "nswe", "children": [
            ("Button.padding", {"sticky": "nswe", "children": [("Button.label", {"sticky": "nswe"})]})]})])
    s.layout("Link.TButton", [("Button.padding", {"sticky": "nswe", "children": [
        ("Button.label", {"sticky": "nswe"})]})])

    # a card lights up only its border: the labels on it have a background of their own
    big = {"w": 560, "h": 100}
    element(pre + "card", box(PANEL, PANEL2, **big), *flash(PANEL, RED_GLOW, PANEL, PANEL2, **big), border=r + 1,
            sticky="nswe")
    s.layout("Card.TFrame", [(pre + "card", {"sticky": "nswe"})])

    element(pre + "field", box(FIELD, BORDER), ("focus", box(FIELD, RED_HI)), ("active", box(FIELD, DIM)),
            border=r + 1, sticky="nswe")
    s.layout("TEntry", [(pre + "field", {"sticky": "nswe", "children": [
        ("Entry.padding", {"sticky": "nswe", "children": [("Entry.textarea", {"sticky": "nswe"})]})]})])
    aw, ah, m = px(22), px(16), SCALE
    pts = [(aw / 2.0 - 7 * m, ah / 2.0 - 2 * m), (aw / 2.0 - 3 * m, ah / 2.0 + 2 * m),
           (aw / 2.0 + 1 * m, ah / 2.0 - 2 * m)]
    element(pre + "chevron", img(aw, ah, 0, None, stroke=pts, stroke_color=MUTED, stroke_width=1.5 * m),
            ("active", img(aw, ah, 0, None, stroke=pts, stroke_color=TEXT, stroke_width=1.5 * m)), sticky="")
    s.layout("TCombobox", [(pre + "field", {"sticky": "nswe", "children": [
        (pre + "chevron", {"side": "right", "sticky": ""}),
        ("Combobox.padding", {"sticky": "nswe", "expand": 1, "children": [
            ("Combobox.textarea", {"sticky": "nswe"})]})]})])

    # two buttons that switch between views, the chosen one is lit
    element(pre + "seg", box(PANEL, PANEL2), *flash(RED, RED_GLOW, SEL, RED_HI), ("selected", box(SEL, RED_HI)),
            *glow((PANEL, PANEL2), (RAISED, DIM)), ("active", box(RAISED, DIM)),
            border=r + 1, sticky="nswe")
    s.layout("Seg.TRadiobutton", [(pre + "seg", {"sticky": "nswe", "children": [
        ("Radiobutton.padding", {"sticky": "nswe", "children": [("Radiobutton.label", {"sticky": "nswe"})]})]})])

    n = px(16)
    tick = [(n * 0.27, n * 0.52), (n * 0.44, n * 0.69), (n * 0.75, n * 0.33)]

    def part(p):
        """The first `p` of the tick, as if drawn with a pen."""
        (ax, ay), (bx, by), (cx, cy) = tick
        if p >= 1:
            return tick
        if p <= 0.4:
            q = max(0.1, p / 0.4)
            return [tick[0], (ax + (bx - ax) * q, ay + (by - ay) * q)]
        q = (p - 0.4) / 0.6
        return [tick[0], tick[1], (bx + (cx - bx) * q, by + (cy - by) * q)]

    def check(fill, border, on=0):
        return img(n, n, px(4), fill, border, max(1.0, SCALE), stroke=part(on) if on else None,
                   stroke_color=ON_RED, stroke_width=1.8 * m, gap=px(7))

    def radio(fill, border, on=0):
        return img(n, n, n / 2.0, fill, border, max(1.0, SCALE), dot=(n * 0.2 * on, ON_RED) if on else None,
                   gap=px(7))
    grow = {"Checkbutton": (0.2, 0.4, 0.6, 0.8, 1, 1), "Radiobutton": (0.3, 0.8, 1.2, 1.45, 1.3, 1.1)}
    for kind, make in (("Checkbutton", check), ("Radiobutton", radio)):
        el = pre + kind.lower()
        lit = [("selected",) + st + (make(mix(RED_GLOW, RED_HI, i / 6.0), RED_GLOW, grow[kind][i]),)
               for i, st in enumerate(FLASH)]
        lit += [st + (make(mix(RED_DK, RAISED, i / 6.0), mix(RED_HI, MUTED, i / 6.0)),) for i, st in enumerate(FLASH)]
        element(el, make(FIELD, DIM), *lit, ("selected", "active", make(RED_HI, RED_GLOW, 1)),
                ("selected", make(RED, RED_HI, 1)), ("active", make(RAISED, MUTED)), sticky="")
        s.layout("T" + kind, [(kind + ".padding", {"sticky": "nswe", "children": [
            (el, {"side": "left", "sticky": ""}),
            (kind + ".label", {"side": "left", "sticky": "nswe"})]})])

    # slider: a round knob on a thin track
    kn, tr = px(18), px(6)
    s.element_create(pre + "Scale.trough", "image", img(tr * 4, tr, tr / 2.0, PANEL2), border=tr // 2, height=tr,
                     sticky="we")
    s.element_create(pre + "Scale.slider", "image", img(kn, kn, kn / 2.0, RED_HI, RED_GLOW, max(1.0, SCALE)),
                     ("active", img(kn, kn, kn / 2.0, RED_GLOW, BRIGHT, max(1.0, SCALE))), sticky="")
    s.layout("Level.Horizontal.TScale", [(pre + "Scale.trough", {"sticky": "we"}),
                                         (pre + "Scale.slider", {"side": "left", "sticky": ""})])

    # slim scrollbars without arrows
    b = px(12)
    for orient, sticky in (("Vertical", "ns"), ("Horizontal", "we")):
        w, h = (b, b * 3) if orient == "Vertical" else (b * 3, b)

        def thumb(c):
            return img(w, h, b / 2.0, c, PANEL, 1.5 * max(1.0, SCALE))
        el = pre + orient + ".thumb"
        s.element_create(el, "image", thumb(BORDER), ("pressed", thumb(RED_HI)), ("active", thumb(DIM)),
                         border=b // 2, width=b, height=b, sticky="nswe")
        s.layout(orient + ".TScrollbar", [(orient + ".Scrollbar.trough", {"sticky": sticky, "children": [
            (el, {"expand": "1", "sticky": "nswe"})]})])


def apply(root):
    global SCALE, NAME, WINTER, LIGHT
    NAME = chosen()
    WINTER, LIGHT = NAME == "winter", NAME == "light"
    globals().update(PALETTES[NAME])
    root.__dict__.pop("_item_icons", None)
    SCALE = max(1.0, root.winfo_fpixels("1i") / 96.0)
    _resolve_fonts(root)
    root.configure(bg=BG)
    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure(".", background=BG, foreground=TEXT, fieldbackground=FIELD, bordercolor=BORDER,
                lightcolor=BORDER, darkcolor=BORDER, troughcolor=BG, focuscolor=RED,
                selectbackground=SEL, selectforeground=TEXT, insertcolor=TEXT, font=FONT)
    s.map(".", foreground=[("disabled", DIM)])
    _rounded_elements(root, s)

    s.configure("TFrame", background=BG)
    s.configure("Panel.TFrame", background=PANEL)
    s.configure("Accent.TFrame", background=RED)
    s.configure("TLabel", background=BG, foreground=TEXT)
    s.configure("Muted.TLabel", foreground=MUTED, font=FONT_SUB)
    s.configure("Warn.TLabel", foreground=RED_GLOW, font=FONT_SUB)
    s.configure("Section.TLabel", foreground=TEXT, font=FONT_B)
    s.configure("Title.TLabel", foreground=TEXT, font=FONT_H)
    s.configure("Brand.TLabel", foreground=RED_GLOW, font=FONT_H)
    s.configure("Info.TLabel", background=PANEL, foreground=TEXT, font=FONT_INFO)
    s.configure("InfoWarn.TLabel", background=PANEL, foreground=RED_GLOW, font=FONT_INFO)
    s.configure("Banner.TLabel", background=RED_DK, foreground=BRIGHT, font=FONT, padding=(px(14), px(8)))
    s.configure("BannerKey.TLabel", background=PANEL, foreground=GOLD, font=FONT_B, padding=(px(14), px(7)))
    s.configure("CardMuted.TLabel", background=PANEL, foreground=MUTED, font=FONT_SUB)
    s.configure("CardText.TLabel", background=PANEL, foreground=TEXT, font=FONT_M)
    s.configure("CardTitle.TLabel", background=PANEL, foreground=TEXT, font=FONT_H)
    s.configure("Status.TLabel", background=PANEL, foreground=MUTED, font=FONT_SUB, padding=(px(14), px(5)))
    s.configure("Dirty.TLabel", background=PANEL, foreground=RED_GLOW, font=FONT_SUB, padding=(px(14), px(5)))
    s.configure("Ok.TLabel", background=PANEL, foreground=OK_GREEN, font=FONT_SUB, padding=(px(14), px(5)))

    # buttons (their shape comes from _rounded_elements; Panel.* are for buttons that sit on a card)
    s.configure("TButton", background=BG, foreground=TEXT, padding=(px(13), px(6)), font=FONT_M, anchor="center")
    s.map("TButton", background=[], foreground=[("disabled", DIM), ("active", BRIGHT)],
          padding=[("pressed", (px(13), px(6) + 1, px(13), px(6) - 1))])      # the label gives way by a pixel
    s.configure("Accent.TButton", foreground=ON_RED, font=FONT_B)
    s.map("Accent.TButton", background=[], foreground=[("disabled", DIM)])
    s.configure("Panel.TButton", background=PANEL)
    s.configure("Panel.Accent.TButton", background=PANEL)

    s.configure("Level.Horizontal.TScale", background=BG)

    # flat text button (fold / unfold a section)
    s.configure("Link.TButton", background=BG, foreground=MUTED, padding=(0, 4), font=FONT_B)
    s.map("Link.TButton", foreground=[("active", TEXT)])

    # notebook: flat tabs, the selected one is marked by the underline of ui/anim.py TabMotion
    s.configure("TNotebook", background=BG, borderwidth=0, tabmargins=(0, 2, 0, 0), bordercolor=BG, lightcolor=BG,
                darkcolor=BG)
    tab_pad = (px(7), px(8), px(7), px(9))
    s.configure("TNotebook.Tab", background=BG, foreground=MUTED, padding=tab_pad, bordercolor=BG,
                lightcolor=BG, darkcolor=BG, font=FONT_TAB)
    s.map("TNotebook.Tab",
          background=[],                  # under the mouse: a line, see TabMotion
          foreground=[("disabled", DIM), ("selected", BRIGHT), ("active", TEXT)],
          lightcolor=[("selected", BG)], bordercolor=[("selected", BG)],
          padding=[("selected", tab_pad)], expand=[("selected", (0, 0, 0, 0))])   # no jump when selected

    # tables
    s.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=TEXT, bordercolor=BORDER,
                lightcolor=PANEL, darkcolor=PANEL, rowheight=px(27), font=FONT)
    s.map("Treeview", background=[("selected", SEL)], foreground=[("selected", BRIGHT)])
    s.configure("Treeview.Heading", background=PANEL2, foreground=MUTED, bordercolor=PANEL2,
                lightcolor=PANEL2, darkcolor=PANEL2, relief="flat", font=FONT_SUB, padding=(px(8), px(6)))
    s.configure("Treeview.Cell", padding=(px(8), 0))
    s.map("Treeview.Heading", background=[("active", RAISED)], foreground=[("active", TEXT)],
          bordercolor=[("active", RAISED)], lightcolor=[("active", RAISED)], darkcolor=[("active", RAISED)])
    s.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])  # no inner border

    # tables with a picture in each row: no room kept for the triangle of a tree
    s.layout("Icons.Treeview.Item", [("Treeitem.padding", {"sticky": "nswe", "children": [
        ("Treeitem.image", {"side": "left", "sticky": ""})]})])
    s.configure("Icons.Treeview.Item", padding=(px(11), 0, 0, 0))

    # inputs
    s.configure("TEntry", foreground=TEXT, insertcolor=TEXT, padding=(px(9), px(5)))
    s.configure("TCombobox", foreground=TEXT, padding=(px(9), px(5), 0, px(5)))
    s.map("TCombobox", selectbackground=[("readonly", FIELD)], selectforeground=[("readonly", TEXT)],
          foreground=[("disabled", DIM), ("readonly", TEXT)])
    root.option_add("*TCombobox.font", FONT)
    root.option_add("*TEntry.font", FONT)
    root.option_add("*TCombobox*Listbox.background", PANEL)
    root.option_add("*TCombobox*Listbox.foreground", TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", SEL)
    root.option_add("*TCombobox*Listbox.selectForeground", BRIGHT)
    root.option_add("*TCombobox*Listbox.font", FONT)
    root.option_add("*TCombobox*Listbox.borderWidth", 0)

    for kind in ("TRadiobutton", "TCheckbutton"):
        s.configure(kind, background=BG, foreground=TEXT, padding=(px(2), px(4)))
        s.map(kind, background=[], foreground=[("disabled", DIM), ("active", BRIGHT)])
    s.configure("Seg.TRadiobutton", padding=(px(16), px(7)), font=FONT_B, foreground=MUTED)
    s.map("Seg.TRadiobutton", foreground=[("disabled", DIM), ("selected", BRIGHT), ("active", TEXT)])
    for orient in ("Vertical", "Horizontal"):
        s.configure("%s.TScrollbar" % orient, troughcolor=PANEL, bordercolor=PANEL, lightcolor=PANEL,
                    darkcolor=PANEL, background=PANEL)
    return s


def dark_titlebar(win):
    """Windows 10 20H1+/11: title bar in the colours of the theme, Win11: blood-red window border."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        win.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(win.winfo_id())
        dwm = ctypes.windll.dwmapi
        on = ctypes.c_int(0 if LIGHT else 1)
        if dwm.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(on), ctypes.sizeof(on)) != 0:
            dwm.DwmSetWindowAttribute(hwnd, 19, ctypes.byref(on), ctypes.sizeof(on))

        def colorref(h):
            h = h.lstrip("#")
            return ctypes.c_int(int(h[0:2], 16) | int(h[2:4], 16) << 8 | int(h[4:6], 16) << 16)
        for attr, col in ((35, BG), (34, RED), (36, TEXT)):  # caption, border, caption text
            c = colorref(col)
            dwm.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(c), ctypes.sizeof(c))
    except Exception:
        pass


# --- dialogs -------------------------------------------------------------------

class _Dialog(tk.Toplevel):
    def __init__(self, parent, title, message, kind="info", entry=None, buttons=(("OK", True),),
                 validate=None, default_idx=None, copyable=False):
        parent = parent or tk._default_root
        super().__init__(parent)
        self.withdraw()
        self.title(title)
        self.configure(bg=BG)
        long_msg = copyable or (kind == "error" and (len(message) > 500 or message.count("\n") > 10))
        self.resizable(long_msg, long_msg)
        self.transient(parent)
        self.result = None
        self._validate = validate
        self._prev_grab = self.grab_current()

        tk.Frame(self, bg=RED if kind != "error" else RED_GLOW, height=3).pack(fill="x")
        body = ttk.Frame(self, padding=(20, 16, 20, 8))
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)
        glyph = {"info": "◆", "error": "✕", "question": "?", "input": "✎"}.get(kind, "◆")
        tk.Label(body, text=glyph, bg=BG, fg=RED_GLOW, font=(FONT_H[0], 17, "bold")).grid(
            row=0, column=0, sticky="n", padx=(0, 14))
        ttk.Label(body, text=title, style="Section.TLabel").grid(row=0, column=1, sticky="w")
        if long_msg:
            body.rowconfigure(1, weight=1)
            tf = ttk.Frame(body)
            tf.grid(row=1, column=1, sticky="nsew", pady=(8, 0))
            txt = tk.Text(tf, wrap="word", width=66, height=14, bg=FIELD, fg=TEXT, insertbackground=TEXT,
                          relief="flat", bd=6, font=FONT_SUB, highlightthickness=1, highlightbackground=BORDER)
            sb = ttk.Scrollbar(tf, orient="vertical", command=txt.yview)
            txt.configure(yscrollcommand=sb.set)
            txt.insert("1.0", message)
            txt.configure(state="disabled")
            txt.pack(side="left", fill="both", expand=True)
            sb.pack(side="right", fill="y")
        else:
            ttk.Label(body, text=message, wraplength=px(440), justify="left").grid(row=1, column=1, sticky="w",
                                                                                   pady=(4, 0))
        self.var = None
        self.err = None
        if entry is not None:
            self.var = tk.StringVar(value=entry)
            e = ttk.Entry(body, textvariable=self.var, width=36)
            e.grid(row=2, column=1, sticky="we", pady=(12, 0))
            self.err = ttk.Label(body, text="", style="Warn.TLabel")
            self.err.grid(row=3, column=1, sticky="w", pady=(4, 0))
            e.focus_set()
            e.select_range(0, "end")
            e.icursor("end")
        bar = ttk.Frame(self, padding=(20, 6, 20, 16))
        bar.pack(fill="x")
        if long_msg:
            def copy_msg():
                self.clipboard_clear()
                self.clipboard_append(message)
            ttk.Button(bar, text=t("copy_btn"), command=copy_msg).pack(side="left")
        if default_idx is None:
            default_idx = len(buttons) - 1
        focus_btn = None
        for rev_i, (label, value) in enumerate(reversed(buttons)):
            orig_i = len(buttons) - 1 - rev_i
            b = ttk.Button(bar, text=label, style="Accent.TButton" if rev_i == 0 else "TButton",
                           command=lambda v=value: self._done(v))
            b.pack(side="right", padx=(8, 0))
            if orig_i == default_idx:
                focus_btn = b
        if entry is None and focus_btn is not None:
            focus_btn.focus_set()
        enter_val = buttons[default_idx][1]
        esc_val = None if entry is not None else (buttons[0][1] if len(buttons) > 1 else buttons[-1][1])
        self.bind("<Return>", lambda e: self._done(enter_val))
        self.bind("<Escape>", lambda e: self._done(esc_val))
        self.protocol("WM_DELETE_WINDOW", lambda: self._done(esc_val))
        self.update_idletasks()
        try:
            sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
            rw, rh = self.winfo_reqwidth(), self.winfo_reqheight()
            x = parent.winfo_rootx() + (parent.winfo_width() - rw) // 2
            y = parent.winfo_rooty() + (parent.winfo_height() - rh) // 3
            x = max(8, min(x, sw - rw - 8))
            y = max(8, min(y, sh - rh - 48))
            self.geometry("+%d+%d" % (x, y))
        except Exception:
            pass
        from .ui import anim
        anim.appear(self)
        self.deiconify()
        dark_titlebar(self)
        self.grab_set()
        self.wait_window(self)

    def _done(self, value):
        if self.var is not None and value is True:
            text = self.var.get()
            if self._validate is not None:
                ok, res = self._validate(text)
                if not ok:
                    self.err.config(text=res)
                    return
                self.result = res
            else:
                self.result = text
        elif self.var is not None:
            self.result = None
        else:
            self.result = value
        self.grab_release()
        prev = self._prev_grab
        self.destroy()
        if prev is not None and prev is not self:
            try:
                if prev.winfo_exists():
                    prev.grab_set()
            except tk.TclError:
                pass


def showinfo(title, message, parent=None, **_):
    _Dialog(parent, title, message, "info")


def showerror(title, message, parent=None, copyable=False, **_):
    _Dialog(parent, title, message, "error", copyable=copyable)


def askyesno(title, message, parent=None, safe_default=False, **_):
    return bool(_Dialog(parent, title, message, "question", buttons=((t("no"), False), (t("yes"), True)),
                        default_idx=0 if safe_default else 1).result)


def askyesnocancel(title, message, yes_label=None, no_label=None, cancel_label=None, parent=None):
    """Three-way dialog: returns True (yes/save), False (no/discard), or None (cancel)."""
    buttons = ((cancel_label or t("cancel"), None), (no_label or t("no"), False), (yes_label or t("yes"), True))
    return _Dialog(parent, title, message, "question", buttons=buttons, default_idx=2).result


def askstring(title, prompt, initialvalue="", parent=None, **_):
    return _Dialog(parent, title, prompt, "input", entry=initialvalue or "",
                   buttons=((t("cancel"), False), ("OK", True))).result


def askint(title, prompt, initialvalue=0, lo=None, hi=None, parent=None):
    def val(s):
        try:
            v = int(s.strip().replace(" ", "").replace("_", ""))
        except ValueError:
            return False, t("need_int")
        if (lo is not None and v < lo) or (hi is not None and v > hi):
            return False, t("range", lo, hi)
        return True, v
    return _Dialog(parent, title, prompt, "input", entry=str(initialvalue),
                   buttons=((t("cancel"), False), ("OK", True)), validate=val).result


def askfloat(title, prompt, initialvalue=None, parent=None, **_):
    def val(s):
        try:
            v = float(s.strip().replace(",", "."))
        except ValueError:
            return False, t("need_num")
        if not math.isfinite(v):
            return False, t("need_num")
        return True, v
    return _Dialog(parent, title, prompt, "input", entry="" if initialvalue is None else repr(initialvalue),
                   buttons=((t("cancel"), False), ("OK", True)), validate=val).result
