"""Challenges tab: how far the character is with every challenge and achievement, and what they unlock. Read only."""
from .common import *  # noqa: F401,F403
from .common import _fmt_local
from .. import challenges as chl
from .. import collection as coll
from .. import icons
from .mini import thousands as _num
from .tiles import Tile, TileGrid

VIEWS = ("all", "reward", "achievement")


class ChallengesTab:
    def _tab_challenges(self):
        f = self._frame(t("tab_ch"), "challenges")
        self._ch_goals, self._ch_shown, self._ch_sel, self._ch_pins = [], [], None, []
        top = ttk.Frame(f)
        top.pack(fill="x", pady=(0, 6))
        ttk.Label(top, text=t("search")).pack(side="left")
        self.ch_q = tk.StringVar()
        srch = self.ch_srch = SearchEntry(top, self.ch_q, width=24, on_change=self._ch_fill)
        srch.pack(side="left", padx=4)
        self.ch_q_entry = srch.entry
        self.ch_view = tk.StringVar(value="all")
        for v in VIEWS:
            ttk.Radiobutton(top, text=t("ch_view_" + v), value=v, variable=self.ch_view,
                            command=self._ch_fill).pack(side="left", padx=(12, 0))
        self.ch_hide = tk.BooleanVar(value=False)
        ttk.Checkbutton(top, text=t("ch_hide_done"), variable=self.ch_hide,
                        command=self._ch_fill).pack(side="left", padx=(24, 0))
        self.ch_count = ttk.Label(top, text="", style="Muted.TLabel")
        self.ch_count.pack(side="right")
        self.ch_when = ttk.Label(f, text="", style="Muted.TLabel")
        self.ch_when.pack(fill="x", pady=(0, 6))

        body = ttk.Frame(f)
        body.pack(fill="both", expand=True)
        side = ttk.Frame(body, style="Card.TFrame", width=theme.px(340), padding=(theme.px(14), theme.px(12)))
        side.pack(side="right", fill="y", padx=(8, 0))
        side.pack_propagate(False)
        self.ch_bar = tk.Canvas(side, height=theme.px(6), bg=theme.PANEL, highlightthickness=0, bd=0)
        self.ch_bar.bind("<Configure>", lambda e: self._ch_draw_bar())
        sb = ttk.Scrollbar(side, orient="vertical")
        d = self.ch_d = tk.Text(side, bg=theme.PANEL, fg=theme.TEXT, font=theme.FONT, wrap="word", bd=0, relief="flat",
                                highlightthickness=0, cursor="arrow", takefocus=0, width=10, height=4,
                                selectbackground=theme.PANEL, selectforeground=theme.TEXT, inactiveselectbackground="")

        def scrolled(a, b):
            sb.set(a, b)
            need = float(a) > 0 or float(b) < 1
            if need != bool(sb.winfo_manager()):
                if need:
                    sb.pack(side="right", fill="y", before=d)
                else:
                    sb.pack_forget()
        d.configure(yscrollcommand=scrolled)
        sb.configure(command=d.yview)
        self.ch_follow = ttk.Button(side, text=t("ch_follow_on"), style="Panel.TButton", command=self._ch_toggle)
        self.ch_follow.pack(side="bottom", fill="x", pady=(theme.px(10), 0))
        set_tooltip(self.ch_follow, t("tip_ch_follow"))
        self.ch_bar.pack(side="bottom", fill="x", pady=(theme.px(10), 0))
        d.pack(side="left", fill="both", expand=True)
        for tag, font, color in (("h", theme.FONT_B, theme.TEXT), ("sub", theme.FONT_SUB, theme.MUTED),
                                 ("have", theme.FONT, theme.MUTED), ("miss", theme.FONT, theme.TEXT),
                                 ("gold", theme.FONT, theme.GOLD), ("sec", theme.FONT_B, theme.MUTED)):
            d.tag_configure(tag, font=font, foreground=color)
        d.tag_configure("link", underline=True)
        d.tag_bind("link", "<Enter>", lambda e: d.configure(cursor="hand2"))
        d.tag_bind("link", "<Leave>", lambda e: d.configure(cursor="arrow"))
        self.ch_grid = TileGrid(body, self._ch_pick, self._ch_activate, self._ch_menu, tile_w=300)
        self.ch_grid.pack(side="left", fill="both", expand=True)
        self._ch_show()

    def fill_challenges(self):
        self._ch_goals = self._goals()
        at = self.pd.stamp if self.pd is not None else None
        self.ch_when.config(text=t("ch_when", _fmt_local(at[0] / 1e9)) if at else "")
        self._ch_owned = coll.owned_paths(self.char) if self.char is not None else set()
        self._ch_fill()

    def show_in_challenges(self, key):
        """Open the Challenges tab on one of them."""
        self.open_tab(TAB_CH)
        self.ch_srch.set("")
        self.ch_view.set("all")
        self.ch_hide.set(False)
        self._ch_sel = key
        self._ch_fill()
        at = next((i for i, g in enumerate(self._ch_shown) if g.key == key), None)
        if at is not None:
            self.ch_grid.update_idletasks()
            self.ch_grid.see(at)

    def _ch_fill(self):
        view, q = self.ch_view.get(), self.ch_q.get().strip().lower()

        def fits(g):
            if view == "reward" and not g.rewards or view == "achievement" and g.kind != chl.ACHIEVEMENT:
                return False
            if self.ch_hide.get() and g.done:
                return False
            words = [g.text, g.title, g.english] + [x for e in g.rewards for x in (db().item_name(e), db().english_name(e))]
            return not q or q in "\n".join(words).lower()
        self._ch_pins = chl.followed()
        self._ch_shown = sorted((g for g in self._ch_goals if fits(g)), key=lambda g: g.done or g.key not in self._ch_pins)
        self.ch_count.config(text=t("ch_count", sum(g.done for g in self._ch_shown), len(self._ch_shown)))
        self.ch_grid.set_items([self._ch_tile(g) for g in self._ch_shown], key=(view, q, self.ch_hide.get()))
        at = next((i for i, g in enumerate(self._ch_shown) if g.key == self._ch_sel), None)
        if at is None:
            at = 0 if self._ch_shown else None                  # never an empty panel
            self._ch_sel = self._ch_shown[0].key if self._ch_shown else None
        self.ch_grid.select([] if at is None else [at])
        self._ch_show()

    def _ch_tile(self, g):
        icon = icons.kind_of(g.rewards[0]) if g.rewards else "trophy"
        sub = t("ch_done") if g.done else "%s / %s" % (_num(g.have), _num(g.target))
        if g.rewards:
            sub += " · " + db().item_name(g.rewards[0]) + (" +%d" % (len(g.rewards) - 1) if len(g.rewards) > 1 else "")
        elif g.title:
            sub += " · " + g.title
        return Tile(g.text, sub, icon, g.done, bright=not g.done, star=not g.done and g.key in self._ch_pins, bar=None if g.done else g.share, id=g.key)

    def _ch_goal(self):
        return next((g for g in self._ch_shown if g.key == self._ch_sel), None)

    def _ch_pick(self, _rows, focus):
        self._ch_sel = self._ch_shown[focus].key if focus is not None else None
        self._ch_show()

    def _ch_draw_bar(self):
        c, g = self.ch_bar, self._ch_goal()
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if g is not None and w > 10:
            c.create_rectangle(0, 0, w, h, fill=theme.BG, outline="")
            if g.share:
                c.create_rectangle(0, 0, w * g.share, h, fill=theme.RED_HI, outline="")

    def _ch_show(self):
        """The panel on the right."""
        d, g = self.ch_d, self._ch_goal()
        self.ch_follow.config(text=t("ch_follow_off" if g is not None and g.key in self._ch_pins else "ch_follow_on"))
        self.ch_follow.state(["!disabled" if g is not None and not g.done else "disabled"])
        d.configure(state="normal")
        d.delete("1.0", "end")

        def put(text, *tags):
            d.insert("end", text, tags)
        if g is None:
            put(t("ch_pick"), "h")
        else:
            put(g.text + "\n", "h")
            put(t("ch_kind_" + g.kind) + (" · " + g.title if g.title else "") + "\n\n", "sub")
            put(t("ch_done") if g.done else t("ch_progress", _num(g.have), _num(g.target)), "have" if g.done else "gold")
            if g.account and g.have < g.target:
                put("\n" + t("ch_other_char", _num(g.have), _num(g.target)), "sub")
            # a long list goes last, so that the short one can be seen without scrolling
            parts = [self._ch_put_rewards, self._ch_put_steps]
            for part in parts if len(g.rewards) <= 3 else parts[::-1]:
                part(g, put)
        d.configure(state="disabled")
        d.yview_moveto(0)
        self._ch_draw_bar()

    def _ch_put_steps(self, g, put):
        if len(g.steps) > 1:
            put("\n\n" + t("ch_steps") + "\n", "sec")
            put("\n".join("%s %s" % ("✓" if s.done else "○", s.name) for s in g.steps if not s.done), "miss")
            done = [s for s in g.steps if s.done]
            if done:
                put(("\n" if len(done) < len(g.steps) else "") + "\n".join("✓ " + s.name for s in done), "have")

    def _ch_put_rewards(self, g, put):
        d = self.ch_d
        if g.rewards:
            put("\n\n" + t("ch_rewards") + "\n", "sec")
            for n, e in enumerate(g.rewards):
                path = e["ProfileId"]
                has = path.lower() in self._ch_owned
                if n:
                    put("\n")
                put("✓ " if has else "○ ", "have" if has else "miss")
                tags = ["have" if has else "miss"]
                if self.in_collection(path):
                    tag = "to%d" % n
                    d.tag_bind(tag, "<Button-1>", lambda _e, p=path: self.show_in_collection(p))
                    tags += ["link", tag]
                put(db().item_name(e), *tags)
                if e.get("Note") and len(g.rewards) <= 3:
                    put("\n" + e["Note"] + ("\n" if n < len(g.rewards) - 1 else ""), "sub")

    def _ch_links(self):
        g = self._ch_goal()
        return [e for e in g.rewards if self.in_collection(e["ProfileId"])] if g is not None else []

    def _ch_toggle(self):
        """Follow the selected challenge in the game, or stop it."""
        g = self._ch_goal()
        if g is not None and not g.done:
            self.follow_goal(g.key, g.key not in self._ch_pins)

    def _ch_activate(self):
        """Double click or Enter: the reward in the Collection."""
        links = self._ch_links()
        if links:
            self.show_in_collection(links[0]["ProfileId"])

    def _ch_menu(self):
        g = self._ch_goal()
        if g is None:
            return []
        links = self._ch_links()
        follow = t("ch_follow_off" if g.key in self._ch_pins else "ch_follow_on")
        return [(follow, self._ch_toggle, not g.done), (t("menu_collection"), self._ch_activate, bool(links))] + self.wish_menu(
            [e["ProfileId"] for e in links]) + [None, (t("menu_copy_name"), lambda: self.copy_text(g.text))]
