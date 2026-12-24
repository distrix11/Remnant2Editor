"""Item icons: simple line drawings made for this editor (no game art), one per kind of item.

Each icon is a list of polylines on a 24 x 24 grid; shapes.strokes() renders them at the size the display needs."""
import math
import tkinter as tk

from . import shapes


def _arc(cx, cy, r, a0=0, a1=360, n=24):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / float(n))),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / float(n)))) for i in range(n + 1)]


_HEX = _arc(12, 12, 9.5, -90, 270, 6)

ICONS = {
    "long_gun": [[(9, 9), (22, 9)], [(2, 9), (14, 9), (14, 13), (9, 13), (5, 16.5), (2, 16.5), (2, 9)],
                 [(10, 13), (11, 18.5), (14, 18.5), (13, 13)], [(7, 9), (7, 6.5), (12, 6.5), (12, 9)]],
    "hand_gun": [[(3, 7), (21, 7), (21, 12), (11, 12), (9, 19), (4, 19), (6, 12), (3, 12), (3, 7)],
                 [(11, 12), (12, 15), (14.5, 15), (15, 12)]],
    "melee": [[(20.5, 3.5), (20.5, 7), (10.5, 17), (7, 13.5), (17, 3.5), (20.5, 3.5)], [(5, 12), (12, 19)],
              [(7.7, 16.3), (3.5, 20.5)]],
    "ring": [_arc(12, 15, 6.5), [(8.5, 4.8), (10, 2.5), (14, 2.5), (15.5, 4.8), (12, 8.3), (8.5, 4.8)]],
    "amulet": [[(4, 2.5), (6, 8), (9, 11.5), (12, 13), (15, 11.5), (18, 8), (20, 2.5)], _arc(12, 17.4, 4.2),
               _arc(12, 17.4, 1.2, n=8)],
    "head": [_arc(12, 11.5, 8, 180, 360) + [(20, 20), (15, 20), (15, 13.5), (9, 13.5), (9, 20), (4, 20), (4, 11.5)],
             [(12, 3.5), (12, 9)]],
    "body": [[(8, 3), (4, 5), (2.5, 11), (6, 12), (6, 21), (18, 21), (18, 12), (21.5, 11), (20, 5), (16, 3),
              (14, 6), (10, 6), (8, 3)], [(12, 10), (12, 17)]],
    "legs": [[(7, 3), (17, 3), (18.5, 21), (14, 21), (12, 10), (10, 21), (5.5, 21), (7, 3)], [(6.6, 6.5), (17.4, 6.5)]],
    "gloves": [[(8, 21), (8, 16), (4, 11.5), (5.5, 9.8), (8.5, 12), (8.5, 4.5), (11, 4.5), (11, 3), (13.5, 3),
                (13.5, 4.5), (16, 4.5), (16, 7), (18, 7), (18, 16), (17, 21), (8, 21)], [(8, 17.8), (17.6, 17.8)]],
    "relic": [[(12, 20.5), (4.5, 13), (3.3, 9.5), (4.5, 6), (7.5, 4.5), (10.3, 5.5), (12, 8), (13.7, 5.5), (16.5, 4.5),
               (19.5, 6), (20.7, 9.5), (19.5, 13), (12, 20.5)]],
    "fragment": [[(12, 2), (18, 9), (14, 22), (7, 15), (12, 2)], [(12, 2), (13, 12), (14, 22)],
                 [(7, 15), (13, 12), (18, 9)]],
    "engram": [_HEX, [(12, 7), (16, 12), (12, 17), (8, 12), (12, 7)]],
    "consumable": [[(8.5, 3), (15.5, 3)], [(10, 3), (10, 9), (5, 18), (6.5, 21), (17.5, 21), (19, 18), (14, 9), (14, 3)],
                   [(7, 15), (17, 15)]],
    "concoction": [[(9, 2.5), (15, 2.5), (15, 6), (17.5, 9), (17.5, 21), (6.5, 21), (6.5, 9), (9, 6), (9, 2.5)],
                   [(6.5, 13), (17.5, 13)]],
    "currency": [_arc(12, 12, 9), [(12, 7.5), (15.5, 12), (12, 16.5), (8.5, 12), (12, 7.5)]],
    "material": [_HEX, [(12, 12), (12, 21.5)], [(12, 12), (3.8, 7.3)], [(12, 12), (20.2, 7.3)]],
    "mutator": [_arc(12, 12, 9), _arc(12, 12, 2.6, n=14), [(12, 3), (12, 9.4)], [(9.8, 13.3), (4.2, 16.5)],
                [(14.2, 13.3), (19.8, 16.5)]],
    "mod": [[(13.5, 2), (5, 13.5), (11, 13.5), (10, 22), (19, 10), (13, 10), (13.5, 2)]],
    "trait": [[(5, 12.5), (12, 5.5), (19, 12.5)], [(5, 19), (12, 12), (19, 19)]],
}

COLORS = {
    "long_gun": "#b9c4cf", "hand_gun": "#b9c4cf", "melee": "#b9c4cf", "ring": "#e0b566", "amulet": "#c49be0",
    "head": "#8fb4d9", "body": "#8fb4d9", "legs": "#8fb4d9", "gloves": "#8fb4d9", "relic": "#e87a76",
    "fragment": "#ef9f6c", "engram": "#74cdb8", "consumable": "#9ccf7c", "concoction": "#9ccf7c",
    "currency": "#e0c76a", "material": "#c2a98c", "mutator": "#d98bb4", "mod": "#7fc4e6", "trait": "#a9b3f0",
}

_ARMOR = {"head": "head", "body": "body", "legs": "legs", "gloves": "gloves"}
_WEAPON = {"Melee Weapon": "melee", "Hand Gun": "hand_gun"}


def kind_of(e):
    """Icon name for an item database entry."""
    typ = e.get("Type")
    if typ == "weapon":
        return _WEAPON.get(e.get("Subtype"), "long_gun")
    if typ == "armor":
        parts = e["Id"].lower().split("_")
        return next((_ARMOR[p] for p in parts if p in _ARMOR), "body")
    return typ if typ in ICONS else "material"


def _mix(a, b, p):
    a, b = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (a, b))
    return "#%02x%02x%02x" % tuple(int(round(x + (y - x) * p)) for x, y in zip(a, b))


def photo(widget, kind, size, dim=None):
    """PhotoImage of an icon, rendered once per size. `dim`: a background colour to fade it into (owned items)."""
    root = widget.winfo_toplevel() if widget.master is None else widget._root()
    cache = root.__dict__.setdefault("_item_icons", {})
    key = (kind, size, dim)
    if key not in cache:
        color = COLORS[kind] if dim is None else _mix(COLORS[kind], dim, 0.55)
        lines = [[(x * size / 24.0, y * size / 24.0) for x, y in ln] for ln in ICONS[kind]]
        cache[key] = tk.PhotoImage(master=root, data=shapes.strokes(size, lines, color, 1.5 * size / 24.0))
    return cache[key]
