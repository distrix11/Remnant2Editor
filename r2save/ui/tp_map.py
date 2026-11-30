"""Schematic map for the Teleport tab: zones as boxes, transitions as lines, the zone's world stones / checkpoints
(and transitions, when shown) as clickable marks inside each box.

This is not the game's map: the save has no coordinates and the game draws no fixed map, so the layout comes from
the transitions alone (layers from Ward 13 / the first zone outwards). A mark is the same thing as a row of the
teleport table: clicking it selects that row, so every button of the tab works the same way in both views.
"""
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from .. import theme
from ..i18n import t

NODE_W, HEAD_H, MARK, MARK_GAP, MARKS_PER_ROW = 196, 40, 18, 6, 7
COL_GAP, ROW_GAP, PAD = 50, 18, 24


def zone_graph(world):
    """Edges between zones of a world from its transitions: {zone_id: set(neighbour ids)}.
    A transition names the link it arrives at (DestinationLink); that link's zone is the neighbour."""
    zones = world.zones()
    link_zone = {}
    for z in zones:
        for l in z.links():
            link_zone.setdefault(l.name_id, z.id)
    adj = {z.id: set() for z in zones}
    for z in zones:
        for l in z.links():
            if l.type != "Link":
                continue
            dl = l._v("DestinationLink")
            dl = getattr(dl, "name", dl)
            other = link_zone.get(dl)
            if other is not None and other != z.id:
                adj[z.id].add(other)
                adj[other].add(z.id)
    return adj


def layout(zone_ids, adj):
    """{zone_id: (column, row)}: one block per connected part, laid out in layers from its first zone (Ward 13 when
    it is part of it), rows ordered by their neighbours in the previous layer so lines cross less. Zones without any
    transition go into a last block, several per row."""
    ids = list(zone_ids)
    shown = set(ids)
    seen, pos, top = set(), {}, 0
    singles = [z for z in ids if not (adj.get(z, set()) & shown)]
    for root in sorted(z for z in ids if z not in singles):
        if root in seen:
            continue
        # BFS layers of this connected part
        layers, frontier = [], [root]
        seen.add(root)
        while frontier:
            layers.append(frontier)
            nxt = []
            for z in frontier:
                for n in sorted(adj.get(z, ())):
                    if n in shown and n not in seen:
                        seen.add(n)
                        nxt.append(n)
            frontier = nxt
        # order each layer by the mean row of its neighbours in the layer before (barycenter)
        row_of = {z: i for i, z in enumerate(layers[0])}
        for li in range(1, len(layers)):
            def key(z):
                prev = [row_of[n] for n in adj.get(z, ()) if n in row_of and n in layers[li - 1]]
                return (sum(prev) / len(prev)) if prev else 0
            layers[li].sort(key=key)
            for i, z in enumerate(layers[li]):
                row_of[z] = i
        height = max(len(layer) for layer in layers)
        for col, layer in enumerate(layers):
            off = (height - len(layer)) / 2.0           # centre short layers against the tallest one
            for i, z in enumerate(layer):
                pos[z] = (col, top + off + i)
        top += height + 0.6
    if singles:
        per_row = 5
        for i, z in enumerate(sorted(singles)):
            pos[z] = (i % per_row, top + 0.4 + i // per_row)
    return pos


class TeleportMap(ttk.Frame):
    """Canvas with scrollbars. `on_pick(iid)` selects a table row, `on_activate(iid)` teleports (double-click)."""

    def __init__(self, master, on_pick, on_activate, zone_label):
        super().__init__(master)
        self.on_pick, self.on_activate, self.zone_label = on_pick, on_activate, zone_label
        self.k = max(1.0, master.winfo_fpixels("1i") / 96.0)
        self.c = tk.Canvas(self, bg=theme.PANEL, highlightthickness=0, bd=0)
        ys = ttk.Scrollbar(self, orient="vertical", command=self.c.yview)
        xs = ttk.Scrollbar(self, orient="horizontal", command=self.c.xview)
        self.c.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
        self.c.grid(row=0, column=0, sticky="nsew")
        ys.grid(row=0, column=1, sticky="ns")
        xs.grid(row=1, column=0, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.info = ttk.Label(self, text="", style="Muted.TLabel")
        self.info.grid(row=2, column=0, columnspan=2, sticky="w", pady=(4, 0))
        self.marks = []            # (x1, y1, x2, y2, iid, text)
        self.selected = None
        self._drag = None
        c = self.c
        c.bind("<ButtonPress-1>", self._press)
        c.bind("<B1-Motion>", self._motion)
        c.bind("<ButtonRelease-1>", self._release)
        c.bind("<Double-1>", self._double)
        c.bind("<Motion>", self._hover)
        c.bind("<Enter>", lambda e: c.bind_all("<MouseWheel>", self._wheel))
        c.bind("<Leave>", lambda e: (c.unbind_all("<MouseWheel>"), self._show_info(None)))
        self._legend = t("map_legend")
        self._view_key = None      # world shown last: a new one is centred on the current spawn point
        self._cur_box = None

    # --- drawing ------------------------------------------------------------------------------------------------

    def render(self, world, rows, current, selected_iid=None):
        """world: the World; rows: the teleport table's links (index = row iid); current: (zone_id, name_id).
        The first time a world is shown the view is centred on the zone the game loads into."""
        c, k = self.c, self.k
        c.delete("all")
        self.marks = []
        self.selected = selected_iid
        if world is None:
            return
        by_zone = {}
        for i, l in enumerate(rows):
            by_zone.setdefault(l.zone.id, []).append((i, l))
        zones = {z.id: z for z in world.zones()}
        # zones on the map: the ones with points in the table, plus visited ones (context, and lines between them)
        shown = [zid for zid, z in zones.items() if zid in by_zone or z.visited]
        adj = zone_graph(world)
        pos = layout(shown, adj)
        nw, m, mg = NODE_W * k, MARK * k, MARK_GAP * k
        title_w = nw - 52 * k
        fnt = tkfont.Font(root=c, font=theme.FONT_B)
        line_h = fnt.metrics("linespace")

        def title_lines(text):
            """Lines the zone name takes when wrapped to the box (word by word, like the canvas does)."""
            lines, cur = 1, ""
            for word in text.split():
                trial = (cur + " " + word).strip()
                if cur and fnt.measure(trial) > title_w:
                    lines, cur = lines + 1, word
                else:
                    cur = trial
            return lines

        head, heights = {}, {}
        for zid in shown:
            head[zid] = 12 * k + title_lines(self.zone_label(zones[zid].label)) * line_h + 8 * k
            n = len(by_zone.get(zid, ()))
            r = (n + MARKS_PER_ROW - 1) // MARKS_PER_ROW
            heights[zid] = head[zid] + (r * (m + mg) + mg if r else 0)
        hh = HEAD_H * k
        row_h = max(heights.values() or [hh]) + ROW_GAP * k
        col_w = nw + COL_GAP * k
        box = {}
        for zid, (col, row) in pos.items():
            x, y = PAD * k + col * col_w, PAD * k + row * row_h
            box[zid] = (x, y, x + nw, y + heights[zid])
        # lines first, under the boxes
        drawn = set()
        for a in shown:
            for b in adj.get(a, ()):
                if b in box and (b, a) not in drawn:
                    drawn.add((a, b))
                    ax1, ay1, ax2, ay2 = box[a]
                    bx1, by1, bx2, by2 = box[b]
                    if ax1 > bx1:
                        ax1, ay1, ax2, ay2, bx1, by1, bx2, by2 = bx1, by1, bx2, by2, ax1, ay1, ax2, ay2
                    sx, sy = ax2, ay1 + hh / 2
                    ex, ey = (bx1, by1 + hh / 2) if bx1 > ax2 else (bx1 + nw / 2, by1)
                    mx = (sx + ex) / 2
                    c.create_line(sx, sy, mx, sy, mx, ey, ex, ey, smooth=True, fill=theme.BORDER, width=max(1, int(2 * k)))
        # boxes with their marks
        cur_zone = current[0] if current else None
        for zid, (x1, y1, x2, y2) in box.items():
            z = zones[zid]
            is_cur = zid == cur_zone
            c.create_rectangle(x1, y1, x2, y2, fill=theme.PANEL2 if z.visited else theme.BG,
                               outline=theme.RED_HI if is_cur else theme.BORDER, width=2 if is_cur else 1)
            c.create_text(x1 + 10 * k, y1 + 7 * k, text=self.zone_label(z.label), anchor="nw", width=title_w,
                          fill=theme.TEXT if z.visited else theme.DIM, font=theme.FONT_B)
            if z.level is not None:
                c.create_text(x2 - 8 * k, y1 + 8 * k, text=str(z.level), anchor="ne", fill=theme.MUTED,
                              font=theme.FONT_SUB)
            for j, (iid, l) in enumerate(by_zone.get(zid, ())):
                r, col = divmod(j, MARKS_PER_ROW)
                mx = x1 + 10 * k + col * (m + mg)
                my = y1 + head[zid] + r * (m + mg)
                self._mark(mx, my, m, l, iid, (zid, l.name_id) == current, iid == selected_iid, z)
        bb = c.bbox("all")
        if bb:
            c.configure(scrollregion=(0, 0, bb[2] + PAD * k, bb[3] + PAD * k))
        self._show_info(None)
        self._cur_box = box.get(cur_zone)
        key = (world.slot, world.class_name)
        if key != self._view_key:
            self._view_key = key
            self.after(60, self._center_current)       # once the canvas has its size

    def _center_current(self):
        if self._cur_box is None:
            return
        x1, y1, x2, y2 = self._cur_box
        self._center_on((x1 + x2) / 2, (y1 + y2) / 2)

    def _center_on(self, x, y):
        """Scroll so that canvas point (x, y) is in the middle of the view (as far as the map allows)."""
        try:
            sr = [float(v) for v in str(self.c.cget("scrollregion")).split()]
        except ValueError:
            return
        if len(sr) != 4:
            return
        w, h = max(1.0, sr[2] - sr[0]), max(1.0, sr[3] - sr[1])
        vw, vh = self.c.winfo_width(), self.c.winfo_height()
        self.c.xview_moveto(min(max(0.0, (x - vw / 2) / w), max(0.0, 1 - vw / w)))
        self.c.yview_moveto(min(max(0.0, (y - vh / 2) / h), max(0.0, 1 - vh / h)))

    def _mark(self, x, y, s, link, iid, is_cur, is_sel, zone):
        c = self.c
        col = theme.RED_GLOW if is_cur else (theme.TEXT if link.discovered else theme.DIM)
        if link.undiscovered_stone:
            col = theme.RED
        cx, cy, r = x + s / 2, y + s / 2, s / 2 - 1
        if is_sel:
            c.create_rectangle(x - 3, y - 3, x + s + 3, y + s + 3, outline=theme.RED_HI, width=2)
        if link.type == "Waypoint":
            c.create_polygon(cx, cy - r, cx + r, cy, cx, cy + r, cx - r, cy, fill=col, outline="")
        elif link.type == "Checkpoint":
            c.create_oval(cx - r * 0.8, cy - r * 0.8, cx + r * 0.8, cy + r * 0.8, fill=col, outline="")
        else:
            c.create_polygon(cx - r * 0.8, cy + r * 0.7, cx + r * 0.8, cy + r * 0.7, cx, cy - r * 0.8,
                             fill="", outline=col, width=2)
        if is_cur:
            c.create_oval(cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 3, outline=theme.RED_GLOW, width=1)
        self.marks.append((x - 2, y - 2, x + s + 2, y + s + 2, iid, link, zone))

    # --- interaction --------------------------------------------------------------------------------------------

    def _hit(self, e):
        x, y = self.c.canvasx(e.x), self.c.canvasy(e.y)
        for x1, y1, x2, y2, iid, link, zone in self.marks:
            if x1 <= x <= x2 and y1 <= y <= y2:
                return iid, link, zone
        return None

    def _press(self, e):
        self._drag = (e.x, e.y, False)
        self.c.scan_mark(e.x, e.y)

    def _motion(self, e):
        if self._drag is None:
            return
        x0, y0, moved = self._drag
        if moved or abs(e.x - x0) + abs(e.y - y0) > 4:
            self._drag = (x0, y0, True)
            self.c.scan_dragto(e.x, e.y, gain=1)
            self.c.configure(cursor="fleur")

    def _release(self, e):
        moved = self._drag is not None and self._drag[2]
        self._drag = None
        self.c.configure(cursor="")
        if moved:
            return
        hit = self._hit(e)
        if hit is not None:
            self.on_pick(hit[0])

    def _double(self, e):
        hit = self._hit(e)
        if hit is not None:
            self.on_pick(hit[0])
            self.on_activate(hit[0])

    def _hover(self, e):
        hit = self._hit(e)
        self.c.configure(cursor="hand2" if hit else "")
        self._show_info(hit)

    def _wheel(self, e):
        if e.state & 0x0001:                           # Shift: sideways
            self.c.xview_scroll(int(-e.delta / 120) * 3, "units")
        else:
            self.c.yview_scroll(int(-e.delta / 120) * 3, "units")

    def _show_info(self, hit):
        if hit is None:
            self.info.config(text=self._legend)
            return
        iid, link, zone = hit
        self.info.config(text="%s — %s" % (self.zone_label(zone.label), self.point_text(link)))

    def point_text(self, link):
        """Replaced by the tab with its own point label (stone names, hints)."""
        return link.name_id

    def scroll_to(self, iid):
        for x1, y1, x2, y2, i, link, zone in self.marks:
            if i == iid:
                self._center_on((x1 + x2) / 2, (y1 + y2) / 2)
                return
