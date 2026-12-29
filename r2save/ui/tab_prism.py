"""Prism tab, arranged like the game's own prism screen: the crystal in its ring of experience, the 45 bonuses around
it, the lists on the left and the owned prisms on the right. Every click is one undoable change."""
import math

from .common import *  # noqa: F401,F403
from .. import icons, prism, shapes
from ..loadout import Loadout, entry_of
from .common import _ask_int
from .tab_loadout import Cell, LoadoutView
from .tiles import TileGrid

TINT = {"Red": "#d8453b", "Blue": "#4f8fd6", "Yellow": "#cdb83f"}
OUTER = 24                                      # of the 45 bonuses; the other 21 are in the inner circle
START = {"Red": -165, "Blue": -15, "Yellow": 100}       # where each colour begins, degrees clockwise from the right
PANEL_W, SIDE_W, ROW_H, STONE = 300, 170, 25, 27          # at 100 % display scaling
# the owned prisms: two arcs like in the game, (how far right, how far down)
PLACES = ((0.62, 0.02), (0.2, 0.18), (0.72, 0.34), (0.27, 0.5), (0.72, 0.66), (0.2, 0.82), (0.62, 0.98))
SHAPES = (
    ((50, 2), (88, 24), (96, 58), (62, 98), (22, 82), (6, 40)),
    ((38, 4), (82, 10), (94, 50), (70, 88), (40, 97), (8, 62), (12, 28)),
    ((58, 3), (92, 36), (80, 74), (44, 97), (10, 70), (18, 26)))
CRYSTAL = (                                                  # facets on a 100 x 150 grid, with their brightness
    (((38, 3), (62, 14), (50, 48), (22, 40)), 0.62), (((62, 14), (88, 56), (50, 48)), 0.48),
    (((22, 40), (50, 48), (42, 98), (10, 92)), 0.4), (((50, 48), (88, 56), (96, 78), (72, 104), (42, 98)), 0.74),
    (((10, 92), (42, 98), (48, 146), (24, 128)), 0.27), (((42, 98), (72, 104), (48, 146)), 0.52),
    (((72, 104), (96, 78), (66, 130), (48, 146)), 0.34), (((38, 3), (22, 40), (10, 92), (12, 52)), 0.8))


def colors_of(row_id):
    """The colours of a bonus; two for a fused one, gold for a legendary one."""
    row = prism.table()["by_id"].get(row_id, {})
    if row.get("kind") == "legendary":
        return [theme.GOLD]
    own = [prism.table()["by_id"][i]["color"] for i in (row.get("parts") or [row_id]) if i in prism.table()["by_id"]]
    return [TINT[c] for c in own] or [theme.MUTED]


def circle_places():
    """[(bonus id, outer circle?, degrees)]: every colour keeps to its own side, as in the game."""
    singles = [r for r in prism.table()["rows"] if r["kind"] == "single"]
    ordered = [r["id"] for color in START for r in singles if r["color"] == color]
    out, n_out, n_in = [], 0, 0
    for n, i in enumerate(ordered):                          # spread evenly over both circles
        if n_out * len(ordered) <= n * OUTER and n_out < OUTER:
            out.append((i, True, START["Red"] + 360.0 * n_out / OUTER))
            n_out += 1
        else:
            out.append((i, False, START["Red"] + 360.0 * (n_in + 0.5) / (len(ordered) - OUTER)))
            n_in += 1
    return out


class PrismView(LoadoutView):
    """cells: Cell(slot=what a click is about, kind=stone, slot, legend, btn, prism or frag). `info`: see fill_prism."""

    def _photo(self, key, w, h, layers):
        cache = self._root().__dict__.setdefault("_prism_art", {})
        key += (w, h, theme.BG)
        if key not in cache:
            if len(cache) > 260:
                cache.clear()
            cache[key] = tk.PhotoImage(master=self._root(), data=shapes.picture(w, h, layers))
        return cache[key]

    def _stone(self, tint, state, form):
        """A bonus stone: "on", "part" (inside a fused bonus) or "off"; "+h" with the mouse over it."""
        d = int(STONE * self.k * self._u) // 2 * 2
        base = {"on": tint, "part": theme.mix(tint, theme.BG, 0.45)}.get(
            state.split("+")[0], theme.mix(theme.PANEL2, tint, 0.13))
        if state.endswith("+h"):
            base = theme.mix(base, theme.BRIGHT, 0.3)
        pts = [(x * d / 100.0, y * d / 100.0) for x, y in SHAPES[form]]
        mid = (d * 0.46, d * 0.44)
        layers = [(pts, theme.mix(base, "#0f1012", 0.25 if theme.LIGHT else 0.5), 1)]
        inner = [(x * 0.86 + mid[0] * 0.14, y * 0.86 + mid[1] * 0.14) for x, y in pts]
        dark = 0.6 if theme.LIGHT else 1.0
        for n, (a, b) in enumerate(zip(inner, inner[1:] + inner[:1])):
            layers.append(([a, b, mid], theme.mix(base, "#fffaf4" if n in (0, 5) else "#0f1012",
                                                  (0.22, 0.06, 0.3, 0.36, 0.2, 0.06, 0.12)[n] * dark), 1))
        return self._photo(("stone", tint, state, form), d, d, layers)

    def _mark(self, tints):
        """The dot before a bonus: its colour, two halves for a fused one, an empty circle for a free place."""
        d = int(round(10 * self.k))
        r = d / 2.0

        def arc(rad, a0, a1):
            return [(r + rad * math.sin(math.radians(a)), r - rad * math.cos(math.radians(a))) for a in range(a0, a1 + 1, 10)]
        if not tints:
            layers = [(arc(r, 0, 350), theme.DIM, 1), (arc(r - 1.2 * self.k, 0, 350), theme.BG, 1)]
        elif len(tints) == 2:
            layers = [(arc(r, 180, 360), tints[0], 1), (arc(r, 0, 180), tints[1], 1)]
        else:
            layers = [(arc(r, 0, 350), tints[0], 1)]
        return self._photo(("mark", tints), d, d, layers)

    def _crystal(self, h, lit=1.0):
        h = max(24, int(h) // 6 * 6)
        s = h / 150.0
        return self._photo(("crystal", lit), int(100 * s) + 1, h, [
            ([(x * s, y * s) for x, y in pts], theme.mix(theme.BG, "#3d4b57", (1 - shade) * 0.8 * lit + 0.06)
             if theme.LIGHT else theme.mix(theme.BG, "#dfe6ea", 0.08 + shade * 0.8 * lit), 1) for pts, shade in CRYSTAL])

    # --- layout --------------------------------------------------------------------------------------------------

    def _place(self):
        k, w, h = self.k, self.c.winfo_width(), self.c.winfo_height()
        panel, side = PANEL_W * k, SIDE_W * k
        mid = (panel + w - side) / 2.0
        room = min(mid - panel, w - side - mid) - 10 * k
        full = max(150 * k, min((h - 4) / 2.0, room, 300 * k))              # to the outer edge of the stones
        self._u = u = min(1.7, full / (165 * k))
        stone = STONE * k * u
        outer = full - stone / 2 - 2
        inner, ring = outer - stone * 1.32, outer - stone * 2.35
        y, rows = 0.0, {}
        for c in self.cells:
            if c.kind in ("frag", "slot", "legend"):
                rows.setdefault("frag" if c.kind == "frag" else "slot", []).append(c)
        heads = []
        for kind, title in (("frag", t("lo_fragments")), ("slot", t("pr_bonuses"))):
            if rows.get(kind):
                heads.append((y, title))
                y += 19 * k
                for c in rows[kind]:
                    c.box = (0, y, panel - 14 * k, y + ROW_H * k)
                    y += (ROW_H + 3) * k
                y += 9 * k
        rolls = y
        if self.info["feed"]:
            heads.append((y, t("pr_rolls")))
            y += (19 + 17 * len(self.info["feed"])) * k
        total = max(y, 2 * full + 4)
        cy = max(total, h) / 2.0 if total <= h else full + 2
        off = max(0.0, (h - y) / 2.0) if y < h else 0.0                     # the lists stand in the middle, too
        heads = [(a + off, b) for a, b in heads]
        for c in self.cells:
            if c.kind in ("frag", "slot", "legend"):
                c.box = (c.box[0], c.box[1] + off, c.box[2], c.box[3] + off)
        by = {c.slot: c.box for c in self.cells if c.kind in ("slot", "legend")}
        for c in self.cells:
            if c.kind == "btn":
                n, what = c.slot
                x0, y0, x1, y1 = by[n]
                right = x1 - {"x": 0, "+": 25, "-": 78}[what] * k
                c.box = (right - 22 * k, y0 + 2 * k, right, y1 - 2 * k)
            elif c.kind == "stone":
                out, deg = c.level
                r, a = outer if out else inner, math.radians(deg)
                x, yy = mid + r * math.cos(a), cy + r * math.sin(a)
                c.box = (x - stone / 2, yy - stone / 2, x + stone / 2, yy + stone / 2)
            elif c.kind == "prism":
                px, py = PLACES[c.level]
                r = 27 * k * min(1.35, u)
                high = min(h, 2 * full) - 2 * r - 22 * k          # room for the level below the last one
                x, yy = w - side + 12 * k + px * (side - 24 * k), cy - 8 * k - high / 2 + py * high
                x = max(w - side + r, min(w - r - 3, x))
                c.box = (x - r, yy - r, x + r, yy + r)
        return {"mid": mid, "cy": cy, "ring": ring, "outer": outer, "inner": inner, "heads": heads,
                "rolls": rolls + off, "total": total, "panel": panel}

    # --- drawing -------------------------------------------------------------------------------------------------

    def _draw_panels(self, m):
        c, k = self.c, self.k
        for y, title in m["heads"]:
            c.create_text(2 * k, y, anchor="nw", text=title, font=theme.FONT_SUB, fill=theme.MUTED)
        y, x1 = m["rolls"] + 19 * k, m["panel"] - 14 * k
        for name, share in self.info["feed"]:
            c.create_text(2 * k, y, anchor="nw", text=TileGrid._fit(self, name, theme.FONT_SUB, x1 - 96 * k),
                          font=theme.FONT_SUB, fill=theme.TEXT)
            c.create_rectangle(x1 - 88 * k, y + 5 * k, x1, y + 10 * k, fill=theme.PANEL2, outline="")
            c.create_rectangle(x1 - 88 * k, y + 5 * k, x1 - 88 * k * (1 - share), y + 10 * k, fill=theme.TEXT, outline="")
            y += 17 * k

    def _draw_middle(self, m):
        """The circles, the ring that fills with experience, the crystal and the level above it."""
        c, k, x, y, r, info = self.c, self.k, m["mid"], m["cy"], m["ring"], self.info
        for rad in (m["outer"], m["inner"]):
            c.create_oval(x - rad, y - rad, x + rad, y + rad, outline=theme.PANEL2, width=max(1, k))
        c.create_oval(x - r, y - r, x + r, y + r, outline=theme.BORDER, width=max(2, 4 * k))
        if info["xp"] >= 0.999:
            c.create_oval(x - r, y - r, x + r, y + r, outline=theme.TEXT, width=max(2, 4 * k))
        elif info["xp"] > 0.002:
            c.create_arc(x - r, y - r, x + r, y + r, start=90, extent=-360 * info["xp"], style="arc", outline=theme.TEXT,
                         width=max(2, 4 * k))
        if info["name"] is None:
            c.create_text(x, y, text=t("pr_none"), width=r * 1.5, justify="center", font=theme.FONT, fill=theme.MUTED)
            return
        c.create_image(x, y - 6 * k, image=self._crystal(r * 1.32))
        b = 14 * k
        c.create_oval(x - b, y - r - b, x + b, y - r + b, fill=theme.PANEL, outline=theme.BORDER)
        c.create_text(x, y - r, text=str(info["level"]), font=theme.FONT_B, fill=theme.BRIGHT)
        c.create_text(x, y + r - 20 * k, text="", width=r * 1.35, justify="center", font=theme.FONT_SUB, fill=theme.TEXT,
                      tags="middle")
        self._say(None)

    def _say(self, n):
        """The name of what is under the mouse, below the crystal."""
        cell = self.cells[n] if n is not None and n < len(self.cells) else None
        text = cell.name if cell is not None and cell.kind == "stone" else ""
        self.c.itemconfigure("middle", text=text)

    def _on_motion(self, e):
        super()._on_motion(e)
        self._say(self.at(e.x, e.y))

    def _paint(self, n):
        if n is not None and n < len(self.cells):
            self.c.delete("cell%d" % n)
            self._draw_cell(n)
            if self.cells[n].kind in ("slot", "legend"):           # its buttons and level lie on top of the row
                for m, cell in enumerate(self.cells):
                    if cell.kind == "btn" and cell.slot[0] == self.cells[n].slot:
                        self.c.tag_raise("cell%d" % m)

    def _draw_cell(self, n):
        c, k, cell, tag = self.c, self.k, self.cells[n], "cell%d" % n
        x0, y0, x1, y1 = cell.box
        mid, hot = (y0 + y1) / 2.0, n == self._hover
        if cell.kind == "stone":
            tint = colors_of(cell.slot)[0]
            pic = self._stone(tint, cell.icon + ("+h" if hot else ""), (n * 7) % len(SHAPES))
            c.create_image((x0 + x1) / 2.0, mid, image=pic, tags=tag)
            if cell.icon == "on":
                c.create_oval(x0 - 3 * k, y0 - 3 * k, x1 + 3 * k, y1 + 3 * k, outline=theme.mix(tint, theme.BG, 0.35),
                              width=max(1, 1.5 * k), tags=tag)
            return
        fill, line = self._colors(n)
        if cell.kind == "prism":
            chosen = cell.icon == "chosen"
            c.create_oval(x0, y0, x1, y1, fill=fill if cell.edit else theme.BG, width=max(1, (2 if chosen else 1) * k),
                          outline=theme.TEXT if chosen else line if cell.edit else theme.PANEL2, tags=tag)
            c.create_image((x0 + x1) / 2.0, mid, image=self._crystal((y1 - y0) * 0.72, 1.0 if cell.edit else 0.08),
                           tags=tag)
            if cell.edit:
                c.create_text((x0 + x1) / 2.0, y1 + 2 * k, anchor="n", text=cell.note, font=theme.FONT_SUB,
                              fill=theme.TEXT if chosen else theme.MUTED, tags=tag)
            return
        if cell.kind == "btn":
            if cell.icon == "+" and cell.item is not None:            # the level stands between − and +
                c.create_text(x0 - 15 * k, mid, text="+%d" % cell.item, font=theme.FONT_SUB, fill=theme.TEXT, tags=tag)
            if hot:
                theme.rounded(c, x0, y0, x1, y1, fill=theme.RAISED, outline=theme.BORDER, tags=tag)
            c.create_text((x0 + x1) / 2.0, mid, text={"-": "−", "+": "+", "x": "✕"}[cell.icon], font=theme.FONT,
                          fill=theme.BRIGHT if hot else theme.MUTED if cell.edit else theme.BORDER, tags=tag)
            return
        empty = cell.item is None
        theme.rounded(c, x0, y0, x1, y1, fill=fill if hot or not empty else theme.BG, outline=line if not empty or hot
                      else theme.PANEL2, tags=tag)
        cx = x0 + 13 * k
        tints = colors_of(cell.item) if not empty and cell.kind != "frag" else []
        if cell.kind == "frag":
            c.create_image(cx, mid, image=icons.photo(c, "fragment", int(16 * k)), tags=tag)
        else:
            c.create_image(cx, mid, image=self._mark(tuple(tints)), tags=tag)
        right = x1 - 9 * k
        if cell.kind == "frag":
            note = c.create_text(right, mid, anchor="e", text=cell.note, font=theme.FONT_SUB, fill=theme.MUTED, tags=tag)
            right = c.bbox(note)[0] - 6 * k
        elif not empty:
            right = x1 - (104 if cell.kind == "slot" else 26) * k
        bold = not empty and prism.kind_of(cell.item) in ("fusion", "legendary")
        font = (theme.FONT_SUB[0], theme.FONT_SUB[1], "bold") if bold else theme.FONT_SUB
        c.create_text(x0 + 24 * k, mid, anchor="w", text=TileGrid._fit(self, cell.name, font, right - x0 - 24 * k),
                      font=font, fill=theme.DIM if empty else theme.TEXT, tags=tag)


class PrismTab:
    def _tab_prism(self):
        f = self._frame(t("tab_prism"), "prism")
        self._pr_id = None                                       # the prism looked at, by item id
        bar = ttk.Frame(f)
        bar.pack(side="bottom", fill="x", pady=(10, 0))
        self.pr_max_btn = ttk.Button(bar, text=t("pr_max"), command=self._pr_all_max)
        self.pr_max_btn.pack(side="left")
        self.pr_fill_btn = ttk.Button(bar, text=t("pr_xp_next"), command=self._pr_fill_xp)
        self.pr_fill_btn.pack(side="left", padx=6)
        self.pr_xp_btn = ttk.Button(bar, text=t("pr_set_xp"), command=self._pr_ask_xp)
        self.pr_xp_btn.pack(side="left")
        self.pr_xp_lbl = ttk.Label(bar, style="Muted.TLabel")
        self.pr_xp_lbl.pack(side="left", padx=(10, 0))
        self.pr_view = PrismView(f, self._pr_open, self._pr_menu)
        self.pr_view.pack(fill="both", expand=True)

    def show_prism(self, item):
        """Open the tab with this prism (from the inventory or the Loadout)."""
        self._pr_id = item.id
        self._stale.add(TAB_PRISM)
        self.open_tab(TAB_PRISM)

    def _pr_owned(self):
        return [i for i in self.char.items() if prism.is_prism(i)] if self.char is not None else []

    def _pr_now(self):
        """The prism looked at: the chosen one, else the one in the worn relic, else the highest."""
        owned = self._pr_owned()
        item = next((i for i in owned if i.id == self._pr_id), None)
        if item is None and owned:
            lo = Loadout(self.char)
            relic = lo.worn.get(10)
            on = next((s.item for s in lo.subs(relic) if s.type == "prism" and s.item), None) if relic is not None else None
            item = next((i for i in owned if on is not None and i.id == on.id), None) or max(
                owned, key=lambda i: prism.Prism(i).level)
        return prism.Prism(item) if item is not None else None

    @staticmethod
    def _pr_parts(pr):
        """(usual bonuses, the legendary one or None)"""
        bonuses = pr.bonuses if pr is not None else []
        n = next((n for n, b in enumerate(bonuses) if prism.kind_of(b[0]) == "legendary"), None)
        # a second legendary one, as other tools can write it, is listed with the usual ones and so not lost
        return [b for m, b in enumerate(bonuses) if m != n], None if n is None else bonuses[n][0]

    @staticmethod
    def _pr_name(item):
        e = entry_of(item)
        return db().item_name(e) if e is not None else item.name

    def fill_prism(self):
        pr, cells = self._pr_now(), []
        usual, legend = self._pr_parts(pr)
        ids = {i for i, _l in usual}
        inside = {p for i in ids for p in prism.parts_of(i)}
        lo = Loadout(self.char)
        relic = lo.worn.get(10)
        for s in lo.subs(relic) if relic is not None else ():
            if s.type == "fragment" and s.item is not None:
                cells.append(Cell("frag", None, s.item, None, db().item_name(s.entry), fragment_rank(s.item.level or 1),
                                  True, "frag"))
        if pr is not None:
            for n in range(max(prism.MAX_BONUSES, len(usual))):
                i, level = usual[n] if n < len(usual) else (None, None)
                cells.append(Cell(n, None, i, None, prism.bonus_name(i) if i else t("pr_empty"),
                                  prism.describe(i) if i else "", True, "slot"))
                if i:
                    for what, on in (("-", level > 1), ("+", level < (prism.MAX_LEVEL if prism.kind_of(i) != "legendary" else 1)), ("x", True)):
                        cells.append(Cell((n, what), None, level, what, None, "", on, "btn"))
            cells.append(Cell("legend", None, legend, None, prism.bonus_name(legend) if legend else t("pr_legend"),
                              prism.describe(legend) if legend else t("pr_legend_lock"), True, "legend"))
            if legend:
                cells.append(Cell(("legend", "x"), None, None, "x", None, "", True, "btn"))
        for i, out, deg in circle_places():
            cells.append(Cell(i, None, None, "on" if i in ids else "part" if i in inside else "off", prism.bonus_name(i),
                              "", pr is not None, "stone", (out, deg)))
        owned = {(entry_of(i) or {}).get("Id"): i for i in self._pr_owned()}
        if pr is not None:                                       # should two of a kind be owned, show the chosen one
            owned[(entry_of(pr.item) or {}).get("Id")] = pr.item
        kinds = sorted((e for e in db().by_path.values() if e.get("Type") == "prism"), key=lambda e: e["Id"])
        for n, e in enumerate(kinds[:len(PLACES)]):
            item = owned.get(e["Id"])
            mine = item is not None
            cells.append(Cell(item if mine else e["Id"], None, item, "chosen" if mine and item.id == pr.item.id else "",
                              db().item_name(e), "+%d" % prism.Prism(item).level if mine else "", mine, "prism", n))
        level = pr.level if pr is not None else 0
        need = prism.xp_needed(level)
        feed = pr._prop("CurrentFeedData") if pr is not None else None
        rolls = [(prism.bonus_name(b["RowName"].value.name), max(0.0, min(1.0, b["FedLevel"].value / 31.0)))
                 for b in feed.value.items] if feed is not None else []
        self.pr_view.show(cells, {"name": self._pr_name(pr.item) if pr is not None else None, "level": level,
                                  "xp": min(1.0, pr.xp / float(need)) if pr is not None and need else
                                  1.0 if pr is not None else 0.0, "feed": rolls})
        big = lambda v: "{:,}".format(v).replace(",", " ")
        self.pr_xp_lbl.config(text="" if pr is None else "%s   %s" % (self._pr_name(pr.item), "%s: %s %s" % (
            t("pr_xp"), big(pr.xp), t("pr_xp_of", big(need))) if need else t("pr_xp_full")))
        on = pr is not None and not self.pd.read_only
        self.pr_max_btn.state(["!disabled" if on and any(
            lv < prism.MAX_LEVEL and prism.kind_of(i) != "legendary" for i, lv in usual) else "disabled"])
        self.pr_fill_btn.state(["!disabled" if on and need and pr.xp < need else "disabled"])
        self.pr_xp_btn.state(["!disabled" if on else "disabled"])

    # --- changing ------------------------------------------------------------------------------------------------

    def _pr_write(self, usual, legend, text):
        """Write the bonuses of the prism looked at; `text` tells what changed."""
        pr = self._pr_now()
        new = list(usual) + ([(legend, dict(pr.bonuses).get(legend, 1))] if legend else [])
        try:
            prism.check(new, pr.bonuses)
        except prism.PrismError as e:
            return self.set_status(t("pr_leg_first") if e.reason == "legendary" else t("pr_full"))
        self._pr_id = pr.item.id
        self._edit(self.pd, "%s: %s" % (self._pr_name(pr.item), text), lambda: pr.set_bonuses(new))

    def _pr_level(self, n, level):
        usual, legend = self._pr_parts(self._pr_now())
        level = max(1, min(max(prism.MAX_LEVEL, usual[n][1]), level))
        if usual[n][1] != level:
            usual[n] = (usual[n][0], level)
            self._pr_write(usual, legend, "%s +%d" % (prism.bonus_name(usual[n][0]), level))

    def _pr_remove(self, n):
        usual, legend = self._pr_parts(self._pr_now())
        if n == "legend":
            return self._pr_write(usual, None, "− " + prism.bonus_name(legend))
        name = prism.bonus_name(usual.pop(n)[0])
        self._pr_write(usual, legend, "− " + name)

    def _pr_put(self, n, i):
        """Bonus i on place n (after the last one when that is free)."""
        usual, legend = self._pr_parts(self._pr_now())
        if n < len(usual):
            usual[n] = (i, usual[n][1])
        else:
            usual.append((i, 1))
        parts = prism.parts_of(i)                               # a fused bonus takes the place of the two it is made of
        usual = [b for b in usual if b[0] not in parts]
        self._pr_write(usual, legend, "%s +%d" % (prism.bonus_name(i), dict(usual)[i]))

    def _pr_all_max(self):
        usual, legend = self._pr_parts(self._pr_now())
        self._pr_write([(i, max(level, prism.MAX_LEVEL) if prism.kind_of(i) != "legendary" else level) for i, level in usual], legend, t("pr_max"))

    def _pr_xp(self, value):
        pr = self._pr_now()
        if value is None or value == pr.xp:
            return
        self._pr_id = pr.item.id
        self._edit(self.pd, "%s: %s %d → %d" % (self._pr_name(pr.item), t("pr_xp"), pr.xp, value),
                   lambda: pr.set_xp(value))

    def _pr_fill_xp(self):
        self._pr_xp(prism.xp_needed(self._pr_now().level))

    def _pr_ask_xp(self):
        pr = self._pr_now()
        self._pr_xp(_ask_int(self, self._pr_name(pr.item), t("pr_xp"), pr.xp, 0, prism.MAX_XP))

    def _pr_open(self, cell):
        """A click on the picture."""
        if cell.kind == "frag":
            return self.ask_level(cell.item)
        if not cell.edit:
            return None
        if cell.kind == "prism":
            self._pr_id = cell.item.id
            return self.fill_prism()
        if self.pd is not None and self.pd.read_only:
            return messagebox.showinfo(TITLE, t("ro_edit", self.pd.name))
        usual, legend = self._pr_parts(self._pr_now())
        if cell.kind == "btn":
            n, what = cell.slot
            return self._pr_remove(n) if what == "x" else self._pr_level(n, usual[n][1] + (1 if what == "+" else -1))
        if cell.kind == "stone":
            n = next((n for n, (i, _l) in enumerate(usual) if i == cell.slot or cell.slot in prism.parts_of(i)), None)
            if n is not None:
                return self._pr_level(n, usual[n][1] + 1)
            if len(usual) >= prism.MAX_BONUSES:
                return self.set_status(t("pr_full"))
            return self._pr_put(len(usual), cell.slot)
        rows = prism.table()["rows"]
        if cell.kind == "legend":
            if not legend and (len(usual) < prism.MAX_BONUSES or any(lv < prism.MAX_LEVEL for _i, lv in usual)):
                return self.set_status("%s %s" % (t("pr_legend"), t("pr_legend_lock")))
            return self._prism_pick([r["id"] for r in rows if r["kind"] == "legendary"], legend,
                                    lambda i: self._pr_write(usual, i, prism.bonus_name(i)))
        n = cell.slot
        taken = {i for m, (i, _l) in enumerate(usual) if m != n}
        inside = {p for i in taken for p in prism.parts_of(i)}
        return self._prism_pick([r["id"] for r in rows if r["kind"] != "legendary" and r["id"] not in taken | inside],
                                cell.item, lambda i: self._pr_put(n, i))

    def _pr_menu(self, cell):
        usual, _legend = self._pr_parts(self._pr_now())
        n = cell.slot if cell.kind in ("slot", "legend") else cell.slot[0] if cell.kind == "btn" else None
        if cell.kind == "stone":
            n = next((n for n, (i, _l) in enumerate(usual) if i == cell.slot or cell.slot in prism.parts_of(i)), None)
        if n is None or (n != "legend" and n >= len(usual)) or (n == "legend" and not _legend):
            return []
        slot = next(c for c in self.pr_view.cells if c.kind in ("slot", "legend") and c.slot == n)
        out = [(t("lo_change"), lambda: self._pr_open(slot))]
        if n != "legend":
            out += [("+%d" % prism.MAX_LEVEL, lambda: self._pr_level(n, prism.MAX_LEVEL), usual[n][1] < prism.MAX_LEVEL),
                    ("+1", lambda: self._pr_level(n, 1), usual[n][1] > 1)]
        return out + [None, (t("lo_take_off"), lambda: self._pr_remove(n))]

    def _prism_pick(self, ids, current, done):
        """A list of bonuses to pick one from, with a search field."""
        win = DarkWindow(self, t("pr_pick"), "860x560")
        q = tk.StringVar()
        top = ttk.Frame(win.body)
        top.pack(fill="x", pady=(0, 8))
        ttk.Label(top, text=t("search")).pack(side="left")
        bar = ttk.Frame(win.body)
        bar.pack(side="bottom", fill="x", pady=(10, 0))
        tbl = Table(win.body, [("name", t("pr_col_bonus")), ("kind", t("col_kind")), ("what", t("pr_col_what"))],
                    [230, 120, 450], height=12)
        about = ttk.Label(win.body, style="Muted.TLabel", wraplength=theme.px(820), justify="left")

        def fill():
            text = q.get().strip().lower()
            tbl.clear()
            for i in ids:
                name, what = prism.bonus_name(i), prism.describe(i)
                if text in ("%s %s %s" % (name, prism.english_name(i), what)).lower():
                    tbl.add(i, (name, t("pr_kind_" + prism.kind_of(i)), what))
            if current in ids:
                tbl.select(current)
            picked()

        def picked(*_):
            i = tbl.selected()
            use.state(["!disabled" if i else "disabled"])
            about.config(text=prism.describe(i) if i else "")

        def use_it(*_):
            i = tbl.selected()
            if i:
                win.destroy()
                if i != current:
                    done(i)
        srch = SearchEntry(top, q, width=30, on_change=fill)
        srch.pack(side="left", padx=(8, 0))
        use = ttk.Button(bar, text=t("pr_choose"), style="Accent.TButton", command=use_it)
        use.pack(side="left")
        ttk.Button(bar, text=t("close"), command=win.destroy).pack(side="right")
        about.pack(side="bottom", anchor="w", pady=(8, 0))
        tbl.pack(fill="both", expand=True)
        tbl.tv.bind("<<TreeviewSelect>>", picked, add="+")
        tbl.on_activate(use_it)
        fill()
        srch.entry.focus_set()
        self._prism_list = (win, tbl, use, q)
        return win
