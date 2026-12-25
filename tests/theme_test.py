"""The theme: winter months, the switch, and that every rounded element can be built (twice: the winter switch and
the language menu rebuild the window) on the Tk version at hand."""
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
assert len(theme.FLASH) == 6 and {s.lstrip("!") for f in theme.FLASH for s in f} == {"user1", "user2", "user3"}
months = [m for m in range(1, 13) if theme.is_winter(datetime.date(2027, m, 15))]
assert months == [1, 2, 12], months
settings.set("winter", False)
assert not theme.is_winter(datetime.date(2027, 1, 15)), "the switch must win over the date"

root = tk.Tk()
root.withdraw()
real = theme.is_winter
seen = []
for winter in (False, True, False):
    theme.is_winter = lambda day=None, w=winter: w
    theme.apply(root)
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
    root.update_idletasks()
    f.destroy()
theme.is_winter = real
assert seen[0] == seen[2] != seen[1], seen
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
