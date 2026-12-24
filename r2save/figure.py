"""The traveller in the middle of the Loadout tab: a plain silhouette drawn for this editor (no game art).

Shapes are given on a 200 x 400 grid; `half` ones are mirrored at x = 100."""
import tkinter as tk

from . import shapes, theme


def _half(*pts):
    """A closed outline from its right half, listed top to bottom."""
    return list(pts) + [(200 - x, y) for x, y in reversed(pts)]


def _flip(pts):
    return [(200 - x, y) for x, y in pts]


_LEG = [(103, 246), (127, 244), (128, 290), (123, 330), (122, 366), (106, 366), (105, 330), (102, 290)]
_BOOT = [(104, 326), (125, 324), (125, 352), (128, 366), (138, 376), (137, 382), (105, 382), (104, 352)]
_ARM = [(126, 92), (141, 97), (149, 116), (153, 150), (158, 184), (160, 208), (149, 212), (143, 190), (136, 158),
        (128, 128)]
_GLOVE = [(146, 196), (160, 194), (163, 212), (160, 228), (151, 230), (146, 214)]
_COAT = _half((100, 80), (122, 84), (134, 96), (131, 130), (125, 160), (129, 200), (139, 250), (147, 306), (133, 312),
              (120, 300), (108, 240), (100, 226))
_CHEST = _half((100, 84), (117, 89), (120, 120), (115, 156), (100, 160))
_HOOD = _half((100, 22), (113, 26), (122, 41), (124, 62), (130, 80), (124, 92), (100, 98))
_FACE = _half((100, 38), (109, 43), (112, 58), (108, 73), (100, 80))
_BELT = [(74, 160), (126, 160), (127, 170), (73, 170)]


def _layers():
    dark, mid = theme.mix(theme.PANEL2, theme.RAISED, 0.4), theme.RAISED
    light = theme.mix(theme.RAISED, theme.MUTED, 0.22)
    c = shapes.curve
    gem = [(100, 158), (107, 165), (100, 172), (93, 165)]
    rifle = [[(150, 44), (156, 48), (60, 226), (53, 222)], [(66, 196), (80, 204), (56, 250), (40, 242)],
             [(112, 104), (124, 110), (112, 132), (100, 126)]]
    out = [(r, theme.mix(theme.BG, theme.MUTED, 0.42), 1) for r in rifle]
    out += [(c(s), dark, 1) for s in (_LEG, _flip(_LEG))]
    out += [(c(s), mid, 1) for s in (_BOOT, _flip(_BOOT))]
    out += [(c(s), dark, 1) for s in (_ARM, _flip(_ARM))]
    out += [(c(s), light, 1) for s in (_GLOVE, _flip(_GLOVE))]
    out += [(c(_COAT), mid, 1), (c(_CHEST), dark, 1), (_BELT, light, 1), (c(_HOOD), light, 1),
            (c(_FACE), theme.BG, 1), (gem, theme.RED_HI, 1)]
    return out


def photo(widget, height):
    """PhotoImage of the figure, about `height` pixels high (rendered once per size and colours)."""
    root = widget._root()
    h = max(120, int(height) // 24 * 24)
    cache = root.__dict__.setdefault("_figures", {})
    key = (h, theme.BG)
    if key not in cache:
        s = h / 400.0
        cache[key] = tk.PhotoImage(master=root, data=shapes.picture(h // 2, h, [
            ([(x * s, y * s) for x, y in pts], color, a) for pts, color, a in _layers()]))
    return cache[key]
