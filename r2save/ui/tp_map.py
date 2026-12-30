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
from .common import bind_wheel, wheel_delta, popup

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
    """Canvas with scrollbars, zoom, center button, tooltips, and context menu."""

    def __init__(self, master, on_pick, on_activate, zone_label, menu=None):
        super().__init__(master)
        self.on_pick, self.on_activate, self.zone_label, self._menu_cb = on_pick, on_activate, zone_label, menu
        self.k = max(1.0, master.winfo_fpixels("1i") / 96.0)
        self._zoom = 1.0
        self._last_args = None
        self._font_cache = None
        self._popup = None
        self._tip_win = None
        self._tip_iid = None
        self.c = tk.Canvas(self, bg=theme.PANEL, highlightthickness=0, bd=0, height=theme.px(120))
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
        bar = ttk.Frame(self, style="Card.TFrame", padding=theme.px(4))      # over the corner of the map: no height lost
        bar.place(in_=self.c, relx=1.0, rely=0.0, x=-theme.px(8), y=theme.px(8), anchor="ne")
        ttk.Button(bar, text="+", width=3, style="Panel.TButton", command=lambda: self._set_zoom(self._zoom + 0.15)).pack(side="right", padx=(4, 0))
        ttk.Button(bar, text="100%", width=5, style="Panel.TButton", command=lambda: self._set_zoom(1.0)).pack(side="right", padx=(4, 0))
        ttk.Button(bar, text="−", width=3, style="Panel.TButton", command=lambda: self._set_zoom(self._zoom - 0.15)).pack(side="right", padx=(4, 0))
        ttk.Button(bar, text=t("map_center"), width=-1, style="Panel.TButton", command=self._center_current).pack(side="right", padx=(8, 0))
        self.marks = []            # (x1, y1, x2, y2, iid, link, zone)
        self._mark_boxes = {}      # iid -> (x, y, s)
        self.selected = None
        self._drag = None
        c = self.c
        c.bind("<ButtonPress-1>", self._press)
        c.bind("<B1-Motion>", self._motion)
        c.bind("<ButtonRelease-1>", self._release)
        c.bind("<Double-1>", self._double)
        c.bind("<Button-3>", self._right)
        c.bind("<Motion>", self._hover)
        c.bind("<Leave>", lambda e: (self._show_info(None), self._hide_tip()))
        c.bind("<Destroy>", lambda e: self._hide_tip())
        bind_wheel(c, self._wheel)
        self._legend = t("map_legend")
        self._view_key = None      # world shown last: a new one is centred on the current spawn point
        self._cur_box = None
        self._to_center = False
        c.bind("<Configure>", lambda e: self.after_idle(self._center_new), add="+")
        c.bind("<Map>", lambda e: self.after_idle(self._center_new), add="+")

    def _set_zoom(self, z):
        z = round(max(0.65, min(1.5, z)), 2)
        if z != self._zoom:
            self._zoom = z
            if self._last_args is not None:
                self.render(*self._last_args)

    def set_selected(self, selected_iid):
        """Update selection rectangle on canvas in O(1) without recomputing graph/layout."""
        self.selected = selected_iid
        if self._last_args is not None:         # zooming draws the map again from these
            self._last_args = self._last_args[:3] + (selected_iid,)
        self.c.delete("sel_mark")
        b = self._mark_boxes.get(selected_iid)
        if b is not None:
            x, y, s = b
            self.c.create_rectangle(x - 3, y - 3, x + s + 3, y + s + 3, outline=theme.GOLD, width=2, tags="sel_mark")

    # --- drawing ------------------------------------------------------------------------------------------------

    def render(self, world, rows, current, selected_iid=None):
        """world: the World; rows: the teleport table's links (index = row iid); current: (zone_id, name_id).
        The first time a world is shown the view is centred on the zone the game loads into."""
        self._last_args = (world, rows, current, selected_iid)
        c, k = self.c, self.k * self._zoom
        c.delete("all")
        self.marks = []
        self._mark_boxes = {}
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
        if self._font_cache is None:
            self._font_cache = tkfont.Font(root=c, font=theme.FONT_B)
        fnt = self._font_cache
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
        # compact vertical spacing: compute per-row max height instead of inflating every row globally
        row_buckets = {}
        for zid, (_col, row) in pos.items():
            rk = round(row, 2)
            row_buckets[rk] = max(row_buckets.get(rk, hh), heights[zid])
        sorted_rows = sorted(row_buckets)
        row_y = {}
        cur_y = PAD * k
        prev_r = None
        for rk in sorted_rows:
            if prev_r is not None:
                gap_mul = 1.6 if (rk - prev_r) > 1.05 else 1.0
                cur_y += row_buckets[prev_r] + ROW_GAP * k * gap_mul
            row_y[rk] = cur_y
            prev_r = rk
        col_w = nw + COL_GAP * k
        box = {}
        for zid, (col, row) in pos.items():
            x, y = PAD * k + col * col_w, row_y[round(row, 2)]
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
                    if bx1 > ax2:
                        sx, sy = ax2, ay1 + hh / 2
                        ex, ey = bx1, by1 + hh / 2
                        mx = (sx + ex) / 2
                        c.create_line(sx, sy, mx, sy, mx, ey, ex, ey, smooth=True, fill=theme.BORDER,
                                      width=max(1, int(2 * k)))
                    else:
                        if ay1 > by1:
                            ax1, ay1, ax2, ay2, bx1, by1, bx2, by2 = bx1, by1, bx2, by2, ax1, ay1, ax2, ay2
                        sx, sy = (ax1 + ax2) / 2, ay2
                        ex, ey = (bx1 + bx2) / 2, by1
                        my = (sy + ey) / 2
                        c.create_line(sx, sy, sx, my, ex, my, ex, ey, smooth=True, fill=theme.BORDER,
                                      width=max(1, int(2 * k)))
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
            self._to_center = True
            self.after(60, self._center_new)           # once the canvas has its size

    def _center_new(self):
        """Centre a world shown for the first time; a map that is hidden or has no size yet does it when it gets one."""
        if self._to_center and self.c.winfo_ismapped() and self.c.winfo_width() > 1:
            self._to_center = False
            self._center_current()

    def _center_current(self):
        if self._cur_box is None or not self.c.winfo_exists() or self.c.winfo_width() <= 1:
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
        self._mark_boxes[iid] = (x, y, s)
        if is_sel:
            c.create_rectangle(x - 3, y - 3, x + s + 3, y + s + 3, outline=theme.GOLD, width=2, tags="sel_mark")
        if link.type == "Waypoint":
            c.create_polygon(cx, cy - r, cx + r, cy, cx, cy + r, cx - r, cy, fill=col, outline="")
        elif link.type == "Checkpoint":
            c.create_oval(cx - r * 0.8, cy - r * 0.8, cx + r * 0.8, cy + r * 0.8, fill=col, outline="")
        else:
            c.create_polygon(cx - r * 0.8, cy + r * 0.7, cx + r * 0.8, cy + r * 0.7, cx, cy - r * 0.8,
                             fill="", outline=col, width=2)
        if is_cur:
            c.create_oval(cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 3, outline=theme.RED_GLOW, width=1.5)
        self.marks.append((x - 2, y - 2, x + s + 2, y + s + 2, iid, link, zone))

    # --- interaction --------------------------------------------------------------------------------------------

    def _hit(self, e):
        x, y = self.c.canvasx(e.x), self.c.canvasy(e.y)
        for x1, y1, x2, y2, iid, link, zone in self.marks:
            if x1 <= x <= x2 and y1 <= y <= y2:
                return iid, link, zone
        return None

    def _press(self, e):
        self._hide_tip()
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

    def _right(self, e):
        self._hide_tip()
        hit = self._hit(e)
        if hit is None or self._menu_cb is None:
            return
        self.on_pick(hit[0])
        self.update_idletasks()
        self._popup = popup(self.c, self._menu_cb(), e.x_root, e.y_root, self._popup)

    def _hide_tip(self):
        self._tip_iid = None
        if self._tip_win is not None:
            try:
                self._tip_win.destroy()
            except tk.TclError:
                pass
            self._tip_win = None

    def _show_tip(self, hit, e):
        iid, link, zone = hit
        if iid == self._tip_iid and self._tip_win is not None:
            return
        self._hide_tip()
        self._tip_iid = iid
        txt = "%s\n%s" % (self.zone_label(zone.label), self.point_text(link))
        tw = tk.Toplevel(self.c)
        tw.wm_overrideredirect(True)
        try:
            tw.attributes("-topmost", True)
        except tk.TclError:
            pass
        fr = tk.Frame(tw, bg=theme.BORDER, bd=0)
        fr.pack()
        tk.Label(fr, text=txt, justify="left", bg=theme.PANEL2, fg=theme.TEXT, font=theme.FONT_SUB,
                 padx=10, pady=6).pack(padx=1, pady=1)
        tw.update_idletasks()
        sw, sh = tw.winfo_screenwidth(), tw.winfo_screenheight()
        rw, rh = tw.winfo_reqwidth(), tw.winfo_reqheight()
        x = max(8, min(e.x_root + 14, sw - rw - 8))
        y = e.y_root + 18
        if y + rh > sh - 44:
            y = max(8, e.y_root - rh - 10)
        tw.wm_geometry("+%d+%d" % (x, y))
        self._tip_win = tw

    def _hover(self, e):
        hit = self._hit(e)
        self.c.configure(cursor="hand2" if hit else "")
        self._show_info(hit)
        if hit is not None:
            self._show_tip(hit, e)
        else:
            self._hide_tip()

    def _wheel(self, e):
        d = wheel_delta(e)
        if not d:
            return "break"
        step = -1 if d > 0 else 1
        units = max(1, int(round(abs(d) * 3))) * step
        if e.state & 0x0001:                           # Shift: sideways
            self.c.xview_scroll(units, "units")
        else:
            self.c.yview_scroll(units, "units")
        return "break"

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
