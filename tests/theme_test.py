"""The themes: which one is used when, that their texts can be read, and that every rounded element can be built (more
than once: another theme or language rebuilds the window) on the Tk version at hand."""
import datetime
import os
import sys
import tempfile
import tkinter as tk
from tkinter import ttk

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from r2save import settings  # noqa: E402

tmp = tempfile.mkdtemp()
settings.PATH = os.path.join(tmp, "settings.json")
from r2save import theme  # noqa: E402

# Tk 8.6.9 (Python 3.8 and 3.9) knows no user4 to user6: the whole program would not start there
assert len(theme.FLASH) == 6 and {s.lstrip("!") for f in theme.FLASH for s in f} == {"user1", "user2", "user3", "invalid"}
# Tk 8.6.9 knows no user4; the steps of the hover and of the flash must not be mistaken for each other
assert len(theme.GLOW) == 7 and {s.lstrip("!") for f in theme.GLOW for s in f} == {"user1", "user2", "user3", "invalid"}
def day(month):
    return datetime.date(2027, month, 15)


assert [m for m in range(1, 13) if theme.chosen(day(m)) == "winter"] == [1, 2, 12], "nothing picked: by the date"
settings.set("winter", False)
assert theme.chosen(day(1)) == "dark", "the switch of the older versions still counts"
settings.set("winter", True)
real = theme.windows_is_light
assert real() in (True, False)
theme.windows_is_light = lambda: False
theme.first_start()
assert settings.get("theme") == "" and theme.chosen(day(7)) == "dark"
theme.windows_is_light = lambda: True
theme.first_start()
assert theme.chosen(day(1)) == theme.chosen(day(7)) == "light"
for name in theme.PALETTES:                 # the player's own pick wins over Windows and the date
    settings.set("theme", name)
    assert theme.chosen(day(1)) == theme.chosen(day(7)) == name
settings.set("theme", "no such theme")
assert theme.chosen(day(7)) == "dark"
theme.windows_is_light = real


def contrast(a, b):
    def lum(c):
        v = [int(c[i:i + 2], 16) / 255.0 for i in (1, 3, 5)]
        v = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
        return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


for name, p in theme.PALETTES.items():
    assert set(p) == set(theme.PALETTES["dark"])
    for fg, bg in (("TEXT", "BG"), ("TEXT", "PANEL"), ("TEXT", "PANEL2"), ("BRIGHT", "SEL"), ("BRIGHT", "RED_DK"),
                   ("MUTED", "BG"), ("MUTED", "PANEL"), ("RED_GLOW", "BG"), ("GOLD", "PANEL"), ("OK_GREEN", "PANEL")):
        assert contrast(p[fg], p[bg]) >= 4.5, (name, fg, bg, round(contrast(p[fg], p[bg]), 2))
    assert contrast(theme.ON_RED, p["RED"]) >= 4.5, name

root = tk.Tk()
root.withdraw()
seen = []
for name in ("dark", "winter", "light", "dark"):
    settings.set("theme", name)
    theme.apply(root)
    assert theme.NAME == name and theme.Night().BG == theme.PALETTES["winter" if name == "winter" else "dark"]["BG"]
    seen.append(theme.BG)
    f = ttk.Frame(root)
    for w in (ttk.Button(f, text="a"), ttk.Button(f, text="a", style="Accent.TButton"),
              ttk.Button(f, text="a", style="Panel.Accent.TButton"), ttk.Button(f, text="a", style="Link.TButton"),
              ttk.Entry(f), ttk.Combobox(f, state="readonly", values=["a"]), ttk.Checkbutton(f, text="a"),
              ttk.Radiobutton(f, text="a"), ttk.Radiobutton(f, text="a", style="Seg.TRadiobutton"),
              ttk.Scrollbar(f), ttk.Frame(f, style="Card.TFrame", padding=4),
              ttk.Scale(f, style="Level.Horizontal.TScale"), ttk.Notebook(f), ttk.Treeview(f, columns=("a",))):
        w.pack()
        for frame in theme.FLASH:           # the frames of the click flash
            w.state(frame)
            root.update_idletasks()
            assert [n for n, f2 in enumerate(theme.FLASH) if w.instate(f2)] == [theme.FLASH.index(frame)]
        w.state(theme.NO_FLASH)
        assert not any(w.instate(f2) for f2 in theme.FLASH)
        for frame in theme.GLOW:            # and those of the hover colour
            w.state(frame)
            assert [f2 for f2 in theme.FLASH + theme.GLOW if w.instate(f2)] == [frame]
        w.state(theme.NO_GLOW)
        assert not any(w.instate(f2) for f2 in theme.FLASH + theme.GLOW)
    root.update_idletasks()
    f.destroy()
assert seen[0] == seen[3] and len(set(seen)) == 3, seen
root.destroy()
os.remove(settings.PATH)
os.rmdir(tmp)

from r2save import figure, icons  # noqa: E402
assert set(figure.FIGURES) == set(icons.ARCHETYPES), "every archetype has a figure and an emblem"
for name in list(figure.FIGURES) + ["", "someone new"]:
    whole, half = figure.layers(name), figure.layers(name, "hunter")
    assert len(whole) > 10 and all(len(p) > 2 and c.startswith("#") for p, c, _a in whole + half), name
left = [p for p, _c, _a in figure.layers("medic", "medic")]
assert min(x for p in left for x, _y in p) >= 0 and any(x > 150 for p in left for x, _y in p)
print("theme OK")
