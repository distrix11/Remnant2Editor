"""Comprehensive tests for core fixes, ModLevel sync, caching, undo/redo, sorting, world/analyzer, and GUI smoke test."""
import os
import shutil
import sys
import tempfile
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from r2save import settings  # noqa: E402

TMP = tempfile.mkdtemp(prefix="r2save-features-test-")
settings.PATH = os.path.join(TMP, "settings.json")
os.environ["APPDATA"] = TMP             # and for its own files here
os.environ["USERPROFILE"] = TMP         # the editor looks for saves here: never open the real ones

from r2save.core import (SaveFile, SaveData, UObject, Component, Property, PropertyBag, ArrayProp,  # noqa: E402
                         ArrayStructProp, StructProp, ByteProp, FName, ObjectRef, SaveFormatError,
                         KNOWN_FILE_VERSIONS, PROFILE_CLASS, decompress, peek_header)
from r2save import storage, itemdb, build, updates, collection  # noqa: E402
from r2save.profile import Profile, archetype_level_for_xp  # noqa: E402
from r2save.loadout import Loadout, problems  # noqa: E402
from r2save.doc import Doc, MAX_HISTORY  # noqa: E402
from r2save.world import ticks_to_dt  # noqa: E402
from r2save.ui.common import _sort_key  # noqa: E402


def _make_prop(sd, name, typ, val, size=4):
    return Property(sd.fname(name), sd.fname(typ), val, size=size, index=0, pg=b"\0")


def _synthetic_profile():
    """Minimal valid profile.sav with 1 character (Inventory, Traits, Progression) and NO TraitPoints (avail=None)."""
    csd = SaveData()
    csd.pv = b"\x01\x02\x03\x04\x05\x06\x07\x08"
    csd.class_path = None
    csd.version = 1
    csd.names = ["None"]
    csd.extra = None

    master = UObject()
    master.path = "/Game/Characters/Player/Character_Master_Player"
    master.object_index = 0
    master.is_actor = 1

    # Inventory component with empty Items array + IDGen=1
    inv_arr = ArrayStructProp()
    inv_arr.outer_type = csd.fname("StructProperty")
    inv_arr.pg = b"\0"
    inv_arr.name_index = csd.fname("Items").index
    inv_arr.type_index = csd.fname("StructProperty").index
    inv_arr.size = 0
    inv_arr.index = 0
    inv_arr.struct_type = csd.fname("InventoryItem")
    inv_arr.guid = b"\0" * 16
    inv_arr.inner_pg = b"\0"
    inv_arr.items = []
    inv_comp = Component("Inventory")
    inv_comp.props = PropertyBag([
        Property(csd.fname("Items"), csd.fname("ArrayProperty"), inv_arr, size=0, index=0, pg=None),
        _make_prop(csd, "IDGen", "IntProperty", 1),
    ], terminator=csd.fname("None"))

    # Traits component with empty Traits array (no TraitPoints -> avail is None, tests Loadout crash fix)
    tr_arr = ArrayStructProp()
    tr_arr.outer_type = csd.fname("StructProperty")
    tr_arr.pg = b"\0"
    tr_arr.name_index = csd.fname("Traits").index
    tr_arr.type_index = csd.fname("StructProperty").index
    tr_arr.size = 0
    tr_arr.index = 0
    tr_arr.struct_type = csd.fname("TraitInfo")
    tr_arr.guid = b"\0" * 16
    tr_arr.inner_pg = b"\0"
    tr_arr.items = []
    tr_comp = Component("Traits")
    tr_comp.props = PropertyBag([
        Property(csd.fname("Traits"), csd.fname("ArrayProperty"), tr_arr, size=0, index=0, pg=None),
    ], terminator=csd.fname("None"))

    prog_comp = Component("Progression")
    prog_comp.props = PropertyBag([_make_prop(csd, "Experience", "IntProperty", 1000)], terminator=csd.fname("None"))

    master.components = [inv_comp, tr_comp, prog_comp]
    csd.objects = [master]

    # Profile outer SaveData
    psd = SaveData()
    psd.pv = b"\x01\x02\x03\x04\x05\x06\x07\x08"
    psd.class_path = (PROFILE_CLASS, "")
    psd.version = 1
    psd.names = ["None"]
    psd.extra = None

    char_obj = UObject()
    char_obj.was_loaded = 0
    char_obj.path = "/Script/Remnant.SavedCharacter"
    char_obj.name = psd.fname("SavedCharacter", 0)
    char_obj.outer_id = 0
    char_obj.object_index = 1
    char_obj.is_actor = 0
    char_obj.extra = b"\0\0\0\0"
    cd_blob = StructProp()
    cd_blob.type = psd.fname("PersistenceBlob")
    cd_blob.guid = b"\0" * 16
    cd_blob.pg = b"\0"
    cd_blob.value = csd
    char_obj.props = PropertyBag([
        Property(psd.fname("CharacterData"), psd.fname("StructProperty"), cd_blob, size=0, index=0, pg=None),
        _make_prop(psd, "PowerLevel", "IntProperty", 1),
    ], terminator=psd.fname("None"))

    root = UObject()
    root.object_index = 0
    chars_arr = ArrayProp()
    chars_arr.elem_type = psd.fname("ObjectProperty")
    chars_arr.pg = b"\0"
    chars_arr.items = [ObjectRef(1, [root, char_obj])]
    root.props = PropertyBag([
        Property(psd.fname("Characters"), psd.fname("ArrayProperty"), chars_arr, size=0, index=0, pg=None),
        _make_prop(psd, "ActiveCharacterIndex", "IntProperty", 0),
    ], terminator=psd.fname("None"))
    psd.objects = [root, char_obj]

    sf = SaveFile()
    sf.crc = sf.decomp_size = 0
    sf.version, sf.build, sf.data, sf.trailing = KNOWN_FILE_VERSIONS[0], 453438, psd, b""
    return SaveFile.from_buffer(sf.to_buffer())


try:
    # 1. Core bounds & corrupt file safety (must raise SaveFormatError, never raw struct/IndexError)
    for bad in (b"", b"1234", b"\x00" * 12, b"\x00" * 64):
        try:
            decompress(bad)
            raise SystemExit("accepted bad bytes %r" % (bad,))
        except SaveFormatError:
            pass
    try:
        SaveFile.from_buffer(b"\x00" * 16)
        raise SystemExit("accepted truncated buffer")
    except SaveFormatError:
        pass
    # FName 15-bit overflow guard
    sf_big_names = _synthetic_profile()
    sf_big_names.data.names.extend(["N%d" % i for i in range(0x8000)])
    try:
        FName("N32767", None, 0x8000).write(
            __import__("r2save.core", fromlist=["Writer"]).Writer(),
            __import__("r2save.core", fromlist=["Ctx"]).Ctx(sf_big_names.data.names, None))
        raise SystemExit("FName.write accepted index >= 0x8000")
    except SaveFormatError:
        pass

    # 2. Profile validation, ModLevel sync, and Loadout integrity
    sf = _synthetic_profile()
    prof = Profile(sf)
    ch = prof.active_character()
    assert ch is not None and ch.trait_budget() == (0, None)
    assert archetype_level_for_xp(-50) == 0
    assert archetype_level_for_xp(0) == 0

    d = itemdb.db()
    assert d.by_id_ci(None) is None
    assert "trait" in itemdb.LOOT_TYPES
    trait_drops = [e for lst in d.drops.values() for e in lst if e.get("Type") == "trait"]
    assert len(trait_drops) >= 15, "expected droppable traits in db.drops, got %d" % len(trait_drops)

    # Pick a standard ranged weapon and a ranged mutator from db.json
    weap_e = next(e for e in d.catalog() if e["Type"] == "weapon" and e.get("Subtype") == "Long Gun"
                  and not e.get("WeaponOrMod"))
    mut_e = next(e for e in d.catalog() if e["Type"] == "mutator" and e.get("Subtype") == "Ranged")
    weap = ch.add_item(weap_e["ProfileId"], None, "weapon")
    mut = ch.add_item(mut_e["ProfileId"], None, "EquipmentModInstanceData")

    # Case-insensitive duplicate detection
    assert ch.find_item(weap_e["ProfileId"].upper()) is not None
    try:
        ch.add_item(weap_e["ProfileId"].upper(), None, "weapon")
        raise SystemExit("allowed case-variant duplicate item")
    except ValueError:
        pass

    # Currency & fragment bounds validation
    for bad_qty in (0, -5, 2**31):
        try:
            ch.set_currency("/Game/World_Base/Items/Materials/Scraps/Material_Scraps.Material_Scraps_C", bad_qty)
            raise SystemExit("accepted invalid currency qty %r" % bad_qty)
        except ValueError:
            pass
    frag_e = next(e for e in d.catalog() if e["Type"] == "fragment")
    for bad_lvl in (0, 256):
        try:
            ch.add_fragment(frag_e["ProfileId"], level=bad_lvl)
            raise SystemExit("accepted invalid fragment level %r" % bad_lvl)
        except ValueError:
            pass

    # Attach mutator to weapon, upgrade mutator, verify host ModLevel syncs!
    lo = Loadout(ch)
    sub = next(s for s in lo.subs(weap) if s.type == "mutator")
    lo.attach(sub, mut)
    assert problems(ch) == [], problems(ch)
    mut.set_level(10)
    assert mut.level == 10
    assert problems(ch) == [], "ModLevel out of sync: %r" % (problems(ch),)
    # Verify byte-exact roundtrip after all profile & loadout edits
    buf = sf.to_buffer()
    assert SaveFile.from_buffer(buf).to_buffer() == buf

    # Built-in mods live in a folder of their own; weapons added with the old wrong path get their mod back
    from r2save.loadout import LOST_MODS, restore_own_mods, without_own_mod
    mods = [e for e in d.catalog() if e["Type"] == "mod"]
    for n, wid in enumerate(LOST_MODS):
        own = d.by_id_ci(d.by_id_ci(wid)["WeaponOrMod"])
        name = own["Id"]
        assert own["ProfileId"].endswith("/%s/%s.%s_C" % (name, name, name)), own["ProfileId"]
        gun = ch.add_item(d.by_id_ci(wid)["ProfileId"], None, "weapon")
        assert without_own_mod(ch) == [], "a new %s is fine" % wid
        elem = Loadout._mods(gun)[0]
        wrong = own["ProfileId"].replace("/%s/%s." % (name, name), "/%s." % name)
        elem["Mod"].value = ch.make_ref("Mod", ch._bp_index(wrong)).value        # as 1.7.0 to 1.11.0 added it
        assert [i.id for i in without_own_mod(ch)] == [gun.id]
        assert [i.id for i in restore_own_mods(ch)] == [gun.id] and without_own_mod(ch) == []
        gun.instance.props.props.remove(gun._iprop("Mods"))                       # the game dropped the unknown mod
        restore_own_mods(ch)
        assert without_own_mod(ch) == [] and problems(ch) == []
        gun.instance.props.props.remove(gun._iprop("Mods"))                       # and the player put another one in
        lo = Loadout(ch)
        other, mut2 = ch.add_item(mods[n]["ProfileId"], None, "EquipmentModInstanceData"), lo.by_id[mut.id]
        lo.reload()
        lo._link(lo.by_id[gun.id], 0, lo.by_id[other.id])
        lo.attach(next(s for s in lo.subs(lo.by_id[gun.id]) if s.type == "mutator"), mut2)
        assert problems(ch) == [] and len(without_own_mod(ch)) == 1
        restore_own_mods(ch)
        lo = Loadout(ch)
        slots = {s.type: s for s in lo.subs(lo.by_id[gun.id])}
        assert without_own_mod(ch) == [] and problems(ch) == [], problems(ch)
        assert slots["mod"].item is None and slots["mod"].fixed and slots["mutator"].item.id == mut.id
        assert lo.host_of(lo.by_id[other.id]) is None, "the other mod is back in the inventory"
    assert restore_own_mods(ch) == []
    buf = sf.to_buffer()
    assert SaveFile.from_buffer(buf).to_buffer() == buf

    # Fast collection.progress matches full collection.build
    built = collection.build(ch)
    assert collection.progress(ch) == (sum(x.owned for x in built), len(built))

    # 3. Storage: Game Pass detection, peek_header single-chunk read, restore type check
    assert storage._is_in_tasklist('"Remnant2-WinGDK-Shipping.exe","4321","Console","1","2,000 K"')
    assert storage._is_in_tasklist("Remnant2-WinGDK-Shipping.   4321 Console 1 2,000 K")
    p = os.path.join(TMP, "profile.sav")
    with open(p, "wb") as f:
        f.write(sf.to_bytes())
    assert peek_header(p) == (KNOWN_FILE_VERSIONS[0], 453438)

    # 4. Settings cache & atomic writes
    settings.set("language", "ru")
    assert settings.get("language") == "ru"
    assert not os.path.exists(settings.PATH + ".tmp")

    # 5. Doc undo / redo / history cap
    doc = Doc(p)
    for step in range(MAX_HISTORY + 5):
        before = doc.snapshot()
        doc.sf.data.objects[1].props["PowerLevel"].value = step + 2
        doc.push("pl %d" % (step + 2), before)
    assert len(doc.history) == MAX_HISTORY
    assert not doc.can_redo
    assert doc.undo() == "pl %d" % (MAX_HISTORY + 6)
    assert doc.can_redo
    assert doc.sf.data.objects[1].props["PowerLevel"].value == MAX_HISTORY + 5
    assert doc.redo() == "pl %d" % (MAX_HISTORY + 6)
    assert doc.sf.data.objects[1].props["PowerLevel"].value == MAX_HISTORY + 6

    # Past the limit the two oldest steps are merged: undoing everything must end at the file on disk
    disk = Doc(p).snapshot()
    while doc.history:
        doc.undo()
    assert doc.snapshot() == disk and not doc.dirty
    while doc.can_redo:
        doc.redo()
    assert doc.sf.data.objects[1].props["PowerLevel"].value == MAX_HISTORY + 6

    # Settings of a copy in a read-only folder go to %APPDATA% and are read back at the next start
    good_path, good_appdata = settings.PATH, os.environ.get("APPDATA")
    blocker = os.path.join(TMP, "not-a-folder")
    open(blocker, "w").close()
    os.environ["APPDATA"] = os.path.join(TMP, "appdata")
    settings.PATH = os.path.join(blocker, "settings.json")
    settings.set("language", "en")
    settings._cache = None              # a fresh start
    assert settings.get("language") == "en", "fallback settings are not read back"
    settings.PATH = os.path.join(TMP, "another-copy", "settings.json")
    settings._cache = None
    assert settings.get("language") != "en" or settings.DEFAULTS.get("language") == "en", "settings of another copy"
    assert "_settings_of" not in settings._read()
    settings.PATH, settings._cache = good_path, None
    if good_appdata is None:
        del os.environ["APPDATA"]
    else:
        os.environ["APPDATA"] = good_appdata
    assert settings.get("language") == "ru"

    # 6. Build regex DoS protection & version 0 rejection
    t0 = time.perf_counter()
    try:
        build.parse("R2BUILD1:" + " " * 12000 + "!")
        raise SystemExit("accepted junk build")
    except build.BuildError:
        pass
    assert time.perf_counter() - t0 < 0.2, "regex backtracking regression"
    try:
        build.parse("R2BUILD0:eJxjYGBgAAAABAAB.00000000")
        raise SystemExit("accepted R2BUILD0")
    except build.BuildError as e:
        assert e.reason == "broken"

    # 7. World ticks_to_dt overflow guard & updates clock skew
    assert ticks_to_dt(10**30) is None
    updates.mark_checked(10**12)
    assert updates.due(1000.0) is True
    assert updates.due(0.0) is True

    # 8. Smart Table sorting
    dates = ["15.01.2026 10:00:00", "02.02.2026 09:00:00", "01.01.2026 23:59:59"]
    assert sorted(dates, key=_sort_key) == ["01.01.2026 23:59:59", "15.01.2026 10:00:00", "02.02.2026 09:00:00"]
    sizes = ["120 KB", "2 MB", "20 KB", "512 B"]
    assert sorted(sizes, key=_sort_key) == ["512 B", "20 KB", "120 KB", "2 MB"]
    lvls = ["+10 / 20", "+2 / 20", "+0 / 20", "+20 / 20"]
    assert sorted(lvls, key=_sort_key) == ["+0 / 20", "+2 / 20", "+10 / 20", "+20 / 20"]

    # 9. Headless GUI smoke test: instantiate App, empty state, load profile (with avail=None), visit all tabs,
    #    perform edit + undo + redo, switch language, and destroy cleanly
    from r2save.ui.app import App
    app = App(path=None, splash=False)
    app.withdraw()
    app.update_idletasks()
    assert app.load(p, quiet=True) is True
    for tab_idx in range(len(app.nb.tabs())):
        if str(app.nb.tab(tab_idx, "state")) == "normal":
            app.nb.select(tab_idx)
            app.update_idletasks()
    # Test edit -> undo -> redo in GUI
    app._edit(app.pd, "test edit", lambda: app.char.set_currency(
        "/Game/World_Base/Items/Materials/Scraps/Material_Scraps.Material_Scraps_C", 500))
    assert app.dirty and len(app.log) == 1 and not app.redo_log
    app.undo_last()
    assert not app.dirty and len(app.redo_log) == 1
    app.redo_last()
    assert app.dirty and len(app.log) == 1
    # Test language rebuild preserving state
    app.switch_lang("en")
    # Chinese, Japanese and Korean need fonts of Windows; the other languages get the old font back
    from r2save import theme
    from tkinter import font as tkfont
    latin, families = theme.FONT, set(tkfont.families(app))
    for lang, choices in theme.CJK_FONTS.items():
        app.switch_lang(lang)
        if any(name in families for name, _ in choices):
            assert theme.FONT[0] in [name for name, _ in choices], (lang, theme.FONT)
    app.switch_lang("ru")
    assert theme.FONT == latin
    app.update_idletasks()

    def settle(ms=350):
        """Let events and delayed redraws (tab change, debounced search) run."""
        app.after(ms, app.quit)
        app.mainloop()

    settle()
    app.load(p, quiet=True)
    assert app.main_doc.path == p

    # Jumping to an item keeps it selected after the tab's own events and the delayed search ran
    from r2save.ui.common import TAB_INV
    app.nb.select(0)
    settle()
    app.inv_q.set("something")
    settle()
    app._edit(app.pd, "again", lambda: app.char.set_currency(
        "/Game/World_Base/Items/Materials/Scraps/Material_Scraps.Material_Scraps_C", 501))
    app.open_tab(TAB_INV)
    app.show_in_inventory(mut_e["ProfileId"])
    settle()
    sel = app.inv_t.selected()
    assert sel is not None and app._inv_items[sel].path == mut_e["ProfileId"], "the jump lost its selection"

    # More edits than the history holds, in the window: undo all of them without an error
    for n in range(MAX_HISTORY + 3):
        app._edit(app.pd, "step %d" % n, lambda n=n: app.char.set_currency(
            "/Game/World_Base/Items/Materials/Scraps/Material_Scraps.Material_Scraps_C", 1000 + n))
    assert len(app.log) == len(app.pd.history) == MAX_HISTORY
    while app.log:
        app.undo_last()
    assert not app.dirty and app.pd.snapshot() == Doc(p).snapshot()

    # Ctrl+Z works after picking from a list, but not while typing
    app.focus_get = lambda: app.inv_cat
    assert not app._typing()
    app.focus_get = lambda: app.inv_q_entry
    assert app._typing()
    del app.focus_get

    # The toolbar fits the smallest window in both languages, with room for the character's name
    for lang in ("en", "ru"):
        app.switch_lang(lang)
        app.update_idletasks()
        need = sum(w.winfo_reqwidth() for w in app._top_bar.winfo_children() if w is not app.char_cb)
        room = need + 220 * app.winfo_fpixels("1i") / 96.0
        assert room <= max(app.minsize()[0], 1080 * app.winfo_fpixels("1i") / 96.0), (lang, need, app.minsize())

    # A zone opened from World analysis / Collection stays in the Teleport list after the next redraw
    class FakeWorld:
        slot, active, respawn, last_checkpoint = 0, True, (1, "a"), (1, "a")

        def zones(self):
            return [zone]

        def blood_moon(self):
            return None

    class FakeLink:
        name_id, type, safe, disabled, can_respawn = "b", "Checkpoint", True, False, True
        discovered = undiscovered_stone = False

    class FakeZone:
        id, label, level, visited = 7, "Nowhere", 1, False

        def links(self):
            return [FakeLink()]
    zone, world = FakeZone(), FakeWorld()
    app.ws = type("FakeSave", (), {"active_world": lambda self: world, "worlds": lambda self: [world]})()
    app._current_tp_world = lambda: world
    app._tp_worlds = lambda: [world]
    app._describe = lambda *a: "?"
    app._quest_names = lambda w: {}
    app._point_label = lambda *a: "point"
    app._world_name = lambda w: "world"
    app._tp_focus_zone = 7
    app.fill_teleport()
    assert len(app._tp_rows) == 1 and app.tp_t.selected() is not None
    app.fill_teleport()
    assert len(app._tp_rows) == 1, "the zone vanished after a second redraw"

    # Zooming the map keeps the picked point
    tm = app.tp_map
    tm._last_args = (None, [], None, None)
    tm.set_selected(3)
    tm._set_zoom(0.7)
    assert tm.selected == 3

    import tkinter as tk
    assert _sort_key("9 (+1)") == _sort_key("10") > _sort_key("0 (+8)")
    # Traits: every trait has its own icon, a dot sets the level, the free points are the limit
    from r2save import icons
    from r2save.itemdb import db
    from r2save.ui.trait_board import Card, TraitBoard
    trait_icons = [icons.kind_of(e) for e in db().entries if e.get("Type") == "trait"]
    assert "trait" not in trait_icons and len(set(trait_icons)) == len(trait_icons), "a trait without its own icon"
    assert icons.trait_icon("/Game/X/Trait_New.Trait_New_C") == "trait" and icons.trait_icon(None) == "trait"
    # The primary archetype gives five points to the base traits: own points stop at 10 minus those
    from r2save.profile import CORE_GIFTS, CORE_TRAITS, Character
    assert len(CORE_GIFTS) == 14 and all(sum(g) == 5 and len(g) == 4 for g in CORE_GIFTS.values())
    assert set("arch_" + n for n in CORE_GIFTS) == {k for k in icons.ICONS if k.startswith("arch_")}

    class FakeTrait:
        def __init__(self, leaf, kind):
            self.path, self.kind = "/Game/T/%s.%s_C" % (leaf, leaf), kind

    class FakeChar:
        archetype, secondary = "Gunslinger", "Challenger"
        trait_gift, trait_cap = Character.trait_gift, Character.trait_cap

        def archetypes(self):
            return [type("A", (), {"name": n, "level": v})() for n, v in (("Gunslinger", 10), ("Challenger", 8),
                                                                          ("Hunter", 10))]
    fc = FakeChar()
    assert [fc.trait_cap(FakeTrait(n, "core")) for n in CORE_TRAITS] == [8, 9, 10, 8]     # as the game left them
    by_leaf = {e["Id"]: e["ProfileId"] for e in db().entries if e.get("Type") == "trait"}
    for leaf, gift, cap in (("Trait_StrongBack", (8, "Challenger"), 0), ("Trait_Longshot", (0, ""), 10)):
        tr = FakeTrait(leaf, "archetype_trait")
        tr.path = by_leaf[leaf]
        assert (fc.trait_gift(tr), fc.trait_cap(tr)) == (gift, cap), leaf
    fc.archetype = "Medic"
    assert [fc.trait_cap(FakeTrait(n, "core")) for n in CORE_TRAITS] == [8, 10, 9, 8]

    asked = []
    tb = tk.Toplevel(app)
    tb.geometry("1000x600")
    board = TraitBoard(tb, lambda c, want: asked.append((c.key, want)), lambda c: asked.append((c.key, "unlock")),
                       lambda c: None, lambda c: [])
    board.pack(fill="both", expand=True)
    tb.update()
    cs = [Card("a", "A", "trait_vigor", 3, "edit", None), Card("b", "B", "trait_spirit", 10, "fixed", None),
          Card("c", "C", "trait_leech", 0, "missing", None)]
    board.show([("one", cs[:1]), ("two", cs[1:])], 2)
    settle(100)

    def dot(card, n):
        _mi, dots, _pl, y0, y1 = board._controls(card)
        return dots + (n - 0.5) * 16 * board.k, (y0 + y1) / 2 - board.c.canvasy(0)
    assert board.at(*dot(cs[0], 7)) == (0, 7) and board.at(*dot(cs[1], 7)) == (1, None)
    assert board.at(*dot(cs[2], 1)) == (2, "unlock") and board.at(5000, 5) == (None, None)
    assert board.limit(cs[0]) == 5
    for part in (7, 3, "+", "-"):           # the last lit dot takes one level back
        board._use(0, part)
    board._use(2, "unlock")
    assert asked == [("a", 7), ("a", 2), ("a", 4), ("a", 2), ("c", "unlock")], asked
    asked[:] = []
    cs[0].level, cs[0].gift, cs[0].cap = 5, 2, 8
    board.free = None
    assert board.limit(cs[0]) == 8
    for part in (10, 7, 2, 1):              # dots count the free points too: dot 10 asks for 8 own ones
        board._use(0, part)
    assert asked == [("a", 8), ("a", 4), ("a", 0), ("a", 0)], asked
    tb.destroy()

    # Loadout: only a slot and its text react to the mouse, not the empty room beside the text
    from r2save.ui.tab_loadout import CARDS, LEFT, RIGHT, Cell, LoadoutView
    lw = tk.Toplevel(app)
    lw.geometry("1500x800")
    view = LoadoutView(lw, lambda cell: None, lambda cell: None)
    view.pack(fill="both", expand=True)
    cells = [Cell(s, None, None, "skill", "Hat", "Head", True, "round" if s > 20 else "card" if s in CARDS else "box")
             for s in (17, 18) + LEFT + RIGHT + CARDS + (21, 22)]
    lw.update()
    view.show(cells, {"power": 1, "points": "0 / 0", "traits": [], "arch": [None, None], "figure": [""]})
    settle()
    for n, cell in enumerate(cells):
        if cell.kind != "box":
            continue
        bx, rm, y = cell.box, cell.text, (cell.box[1] + cell.box[3]) / 2
        on_left = rm[2] <= bx[0]
        assert view.at((bx[0] + bx[2]) / 2 + (-9 if on_left else 9), y) == n, cell.slot
        assert view.at(rm[2] - 5 if on_left else rm[0] + 5, y) == n, "the name of slot %d does not react" % cell.slot
        assert view.at(rm[0] + 5 if on_left else rm[2] - 5, y) is None, "empty room of slot %d reacts" % cell.slot
    view._show_tip(0)
    assert view._tip_win is not None
    view._click(type("E", (), {"x": 1, "y": 1}))
    assert view._tip_win is None, "the tooltip stays after a click"
    lw.destroy()

    # Animations are paced by the screen, not by after() alone (jerky above 60 Hz)
    if sys.platform == "win32":
        from r2save.ui import anim
        assert anim._clock.flush is not None
    # Cleanly cancel timers & destroy
    for job in app.tk.splitlist(app.tk.call("after", "info")):
        app.tk.call("after", "cancel", job)
    app.destroy()

    print("features OK")
finally:
    shutil.rmtree(TMP, ignore_errors=True)
