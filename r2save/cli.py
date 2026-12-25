"""Command line interface.  python -m r2save <command> ...   (python -m r2save -h)"""
import argparse
import os
import sys

from .core import SaveFile, SaveFormatError, decompress
from .nav import walk, fmt_value
from .profile import Profile, CURRENCIES, ARCHETYPE_MAX_XP
from .storage import default_save_dirs, safe_write, backup
from .world import WorldSave


def _profile_path(args):
    if args.file:
        return args.file
    for d in default_save_dirs():
        p = os.path.join(d, "profile.sav")
        if os.path.exists(p):
            return p
    sys.exit("profile.sav not found, pass --file")


def _match(items, query, key=lambda x: x.name, path=lambda x: x.path):
    q = query.lower()
    exact = [i for i in items if path(i) == query or key(i).lower() == q]
    if exact:
        return exact[0]
    found = [i for i in items if q in key(i).lower() or q in (path(i) or "").lower()]
    if not found:
        sys.exit("nothing matches %r" % query)
    if len(found) > 1:
        print("ambiguous %r, candidates:" % query)
        for i in found[:30]:
            print("  %s   %s" % (key(i), path(i)))
        sys.exit(1)
    return found[0]


def _char(prof, args):
    chars = prof.characters()
    if args.slot is None:
        c = prof.active_character()
        if c is None:
            sys.exit("no characters found in this profile")
        return c
    for c in chars:
        if c.slot == args.slot:
            return c
    sys.exit("no character in slot %d" % args.slot)


def _save(prof, path, args):
    bak = safe_write(prof.sf, path, make_backup=True, check_game=not args.force)
    print("saved %s (backup: %s)" % (path, bak))


def cmd_info(args):
    path = _profile_path(args)
    prof = Profile.load(path)
    print("file:", path)
    for c in prof.characters():
        mark = "*" if c.slot == prof.active_slot else " "
        print("%s slot %d: %s / %s  power %s  item level %s  trait rank %s  XP %s  trait points %s" % (
            mark, c.slot, c.archetype, c.secondary, c.power_level, c.item_level, c.trait_rank,
            c.experience, c.trait_points))
        for a in c.archetypes():
            print("     %-12s level %2d  xp %6d%s" % (a.name, a.level, a.xp, "  (equipped %d)" % a.slot if a.slot >= 0 else ""))


def cmd_items(args):
    prof = Profile.load(_profile_path(args))
    ch = _char(prof, args)
    for it in sorted(ch.items(), key=lambda i: (i.category, i.name)):
        if args.filter and args.filter.lower() not in (it.name + " " + it.path + " " + it.category).lower():
            continue
        q = it.quantity
        lv = it.level
        print("%5d  %-16s %-34s %8s %6s  %s" % (it.id, it.category, it.name[:34],
                                              "" if q is None else "x%d" % q,
                                              "" if lv is None else "+%d" % lv,
                                              it.path if args.paths else ""))


def cmd_currency(args):
    path = _profile_path(args)
    prof = Profile.load(path)
    ch = _char(prof, args)
    if args.name is None:
        for n, p in CURRENCIES:
            it = ch.find_item(p)
            print("%-28s %s" % (n, it.quantity if it else "-"))
        return
    name, ipath = _match(CURRENCIES, args.name, key=lambda x: x[0], path=lambda x: x[1])
    it = ch.find_item(ipath)
    old = it.quantity if it else None
    ch.set_currency(ipath, args.amount)
    print("%s: %s -> %d" % (name, old, args.amount))
    _save(prof, path, args)


def cmd_set_qty(args):
    path = _profile_path(args)
    prof = Profile.load(path)
    ch = _char(prof, args)
    it = _match(ch.items(), args.item)
    old = it.quantity
    it.set_quantity(args.amount)
    print("%s: %s -> %d" % (it.name, old, args.amount))
    _save(prof, path, args)


def cmd_set_level(args):
    path = _profile_path(args)
    prof = Profile.load(path)
    ch = _char(prof, args)
    it = _match([i for i in ch.items() if i.levelable], args.item)
    old = it.level
    try:
        it.set_level(args.level)
    except ValueError as e:
        sys.exit(str(e))
    print("%s: +%s -> +%d%s" % (it.name, old, args.level, "  (max +%d)" % it.max_level if it.max_level else ""))
    _save(prof, path, args)


def cmd_archetype(args):
    path = _profile_path(args)
    prof = Profile.load(path)
    ch = _char(prof, args)
    a = _match(ch.archetypes(), args.name)
    xp = ARCHETYPE_MAX_XP if args.xp == "max" else int(args.xp)
    old = a.xp
    a.set_xp(xp)
    print("%s: xp %d -> %d (level is recalculated by the game after the next kill)" % (a.name, old, xp))
    _save(prof, path, args)


def cmd_add_item(args):
    from .itemdb import db, ADD_RULES
    path = _profile_path(args)
    prof = Profile.load(path)
    ch = _char(prof, args)
    e = db().by_path.get((args.path or "").lower())
    if args.equipment:
        t, qty = "EquipmentInstanceData", None
    elif e is not None and e.get("Type") in ADD_RULES:
        t, has_q = ADD_RULES[e["Type"]]
        qty = args.quantity if has_q else None
    else:
        t, qty = "ItemInstanceData", args.quantity
    it = ch.add_item(args.path, qty, t)
    print("added", it)
    _save(prof, path, args)


def _missing_traits(ch):
    from .itemdb import db
    from .profile import trait_kind
    have = {(t.path or "").lower() for t in ch.traits()}
    return [e for e in db().traits()
            if e["ProfileId"].lower() not in have and trait_kind(e["ProfileId"]) in ("trait", "archetype_trait")]


def cmd_traits(args):
    path = _profile_path(args)
    ch = _char(Profile.load(path), args)
    spent, avail = ch.trait_budget()
    print("trait points: %s spent of %s" % (spent, avail if avail is not None else "?"))
    for t in ch.traits():
        if t.kind not in ("archetype", "perk"):
            print("  %-22s %-16s level %d" % (t.name, t.kind, t.level))
    from .itemdb import db
    missing = _missing_traits(ch)
    print("not unlocked (%d, add with add-trait <name>):" % len(missing))
    for e in missing:
        print("  %-22s %s" % (db().item_name(e), (e.get("Note") or "")[:90]))


def cmd_add_trait(args):
    from .itemdb import db
    from .profile import archetype_trait_of
    path = _profile_path(args)
    prof = Profile.load(path)
    ch = _char(prof, args)
    q = args.name.lower()
    owned = [t for t in ch.traits() if q in t.name.lower() and not any(q in db().item_name(m).lower()
                                                                       for m in _missing_traits(ch))]
    if owned:
        sys.exit("%s is already unlocked (change its level in the GUI)" % owned[0].name)
    e = _match(_missing_traits(ch), args.name, key=lambda x: db().item_name(x), path=lambda x: x["ProfileId"])
    arch = archetype_trait_of(e["ProfileId"])
    if arch is not None:
        a = next((x for x in ch.archetypes() if x.name.lower() == arch.lower()), None)
        if a is None or (a.level or 0) < 10:
            print("warning: the game unlocks %s at %s level 10; this character's is lower, the game may remove it"
                  % (db().item_name(e), arch))
    t = ch.add_trait(e["ProfileId"], args.level)
    print("unlocked trait %s at level %d" % (t.name, t.level))
    _save(prof, path, args)


def cmd_dump(args):
    sf = SaveFile.load(args.sav)
    for p, prop, _, _ in walk(sf):
        if args.filter and args.filter not in p:
            continue
        print("%s [%s] %s" % (p, prop.type.name, fmt_value(prop.value)))


def cmd_verify(args):
    ok = True
    for f in args.sav:
        try:
            with open(f, "rb") as fh:
                buf = decompress(fh.read())
            sf = SaveFile.from_buffer(buf)
            same = sf.to_buffer() == buf
            ok &= same and sf.known_version
            note = "" if sf.known_version else "  (untested file format version %s)" % sf.version
            print("%s  %s%s" % ("OK  " if same else "FAIL", f, note))
        except (OSError, SaveFormatError) as e:
            ok = False
            print("FAIL  %s  (%s)" % (f, e))
    sys.exit(0 if ok else 1)


def cmd_backup(args):
    print(backup(args.world if args.world else _profile_path(args)))


def cmd_restore(args):
    from .storage import restore
    target, safety = restore(args.backup, check_game=not args.force)
    print("current file backed up to", safety)
    print("restored", args.backup, "->", target)


def cmd_backups(args):
    from .storage import list_backups, save_dir_of
    for b in list_backups(save_dir_of(_profile_path(args))):
        import datetime
        print("%-12s %-7s %s  %s" % (b["target"], b["source"],
              datetime.datetime.fromtimestamp(b["mtime"]).strftime("%Y-%m-%d %H:%M:%S"), b["path"]))


def _world_path(args):
    if args.world:
        return args.world
    prof = _profile_path(args)
    slot = args.slot
    if slot is None:
        slot = Profile.load(prof).active_slot
    p = os.path.join(os.path.dirname(prof), "save_%d.sav" % slot)
    if not os.path.exists(p):
        sys.exit("%s not found, pass --world" % p)
    return p


def cmd_worlds(args):
    path = _world_path(args)
    ws = WorldSave.load(path)
    print("file:", path)
    for w in ws.worlds():
        print("%s slot %d  %s  loads: %s  | after death: %s" % ("*" if w.active else " ", w.slot, w.name,
              w.describe(*w.respawn), w.describe(*w.last_checkpoint)))
        if not (args.all or w.active):
            continue
        for z in w.zones():
            if not z.visited and not args.unvisited:
                continue
            for l in z.links():
                if not l.can_respawn or l.disabled or (not l.safe and not args.links):
                    continue
                if not l.discovered and not args.unvisited:
                    continue
                print("     %4d  %-26s %-11s %-32s %-26s %s" % (z.id, z.label[:26], l.type, l.name_id,
                                                              (l.stone_name or "")[:26],
                                                              "" if l.discovered else "(not discovered)"))


def cmd_teleport(args):
    path = _world_path(args)
    ws = WorldSave.load(path)
    worlds = ws.worlds()
    w = ws.active_world() if args.world_slot is None else next((x for x in worlds if x.slot == args.world_slot), None)
    if w is None:
        sys.exit("world not found")
    z, l = w.find(args.zone, args.point)
    if l is None:
        sys.exit("point %s not found in zone %s (see: python -m r2save worlds)" % (args.point, args.zone))
    if l.undiscovered_stone:
        print("warning: %s is a world stone you have not discovered yet. In testing one such stone gave a black\n"
              "screen on load (zone already visited) and another worked (zone not visited yet). If the game hangs,\n"
              "kill it and restore the backup printed below." % w.describe(z.id, l.name_id))
    old = w.describe(*w.respawn)
    w.teleport(l)
    print("%s: %s -> %s" % (w.name, old, w.describe(*w.respawn)))
    bak = safe_write(ws.sf, path, make_backup=True, check_game=not args.force)
    print("saved %s (backup: %s)" % (path, bak))


def cmd_open_stone(args):
    path = _world_path(args)
    ws = WorldSave.load(path)
    worlds = ws.worlds()
    w = ws.active_world() if args.world_slot is None else next((x for x in worlds if x.slot == args.world_slot), None)
    if w is None:
        sys.exit("world not found")
    if args.all:
        changed = w.discover_all_stones()
    else:
        if args.zone is None or args.point is None:
            sys.exit("give <zone> <point> or --all (see: python -m r2save worlds --unvisited)")
        z, l = w.find(args.zone, args.point)
        if l is None:
            sys.exit("point %s not found in zone %s" % (args.point, args.zone))
        changed = [l] if l.discover() else []
    if not changed:
        print("nothing to open")
        return
    for l in changed:
        print("opened: %s" % w.describe(l.zone.id, l.name_id))
    bak = safe_write(ws.sf, path, make_backup=True, check_game=not args.force)
    print("saved %s (backup: %s)" % (path, bak))


def cmd_quest_items(args):
    path = _world_path(args)
    ws = WorldSave.load(path)
    for w in ws.worlds():
        items = w.quest_items()
        print("%s slot %d  %s%s" % ("*" if w.active else " ", w.slot, w.name, "" if items else "  (none)"))
        for q in items:
            print("     %4d  %s" % (q.id, q.name))


def cmd_dup_quest_item(args):
    path = _world_path(args)
    ws = WorldSave.load(path)
    worlds = ws.worlds()
    w = ws.active_world() if args.world_slot is None else next((x for x in worlds if x.slot == args.world_slot), None)
    if w is None:
        sys.exit("world not found")
    q = next((x for x in w.quest_items() if x.id == args.id), None)
    if q is None:
        sys.exit("quest item %d not found (see: python -m r2save quest-items)" % args.id)
    try:
        new = w.duplicate_quest_item(q, args.copies)
    except ValueError as e:
        sys.exit(str(e))
    print("%s: +%d (now %d)" % (q.name, len(new), sum(1 for x in w.quest_items() if x.path == q.path)))
    bak = safe_write(ws.sf, path, make_backup=True, check_game=not args.force)
    print("saved %s (backup: %s)" % (path, bak))


def cmd_bloodmoon(args):
    path = _world_path(args)
    ws = WorldSave.load(path)
    worlds = ws.worlds()
    w = ws.active_world() if args.world_slot is None else next((x for x in worlds if x.slot == args.world_slot), None)
    bmo = w.blood_moon() if w is not None else None
    if bmo is None:
        sys.exit("no Blood Moon event in this world")
    print("%s: chance %s%%, last check %s UTC, last occurred %s UTC" % (w.name, bmo.chance, bmo.last_check, bmo.last_triggered))
    if not args.force_event:
        return
    bmo.force()
    print("prepared: chance %s%%, last check %s UTC" % (bmo.chance, bmo.last_check))
    bak = safe_write(ws.sf, path, make_backup=True, check_game=not args.force)
    print("saved %s (backup: %s)" % (path, bak))


def _friendly_errors(fn, args):
    """Turn format problems into a message a player can act on."""
    from .core import SaveFormatError, KNOWN_FILE_VERSIONS
    try:
        return fn(args)
    except SaveFormatError as e:
        if "corrupted" in str(e):
            sys.exit("error: the save file is damaged or still being written by the game (checksum mismatch).\n"
                     "Wait a moment and retry; if it persists, restore a backup.")
        sys.exit("error: could not read the save (%s).\nMost likely a game update changed the save format "
                 "(tested with format version %s). Nothing was changed.\nPlease report it: "
                 "https://github.com/distrix11/Remnant2Editor/issues" % (e, ", ".join(map(str, KNOWN_FILE_VERSIONS))))
    except RuntimeError as e:
        if "verification failed" in str(e) or "unknown save format" in str(e):
            sys.exit("error: not saved - %s\nYour file was not touched. Please report it: "
                     "https://github.com/distrix11/Remnant2Editor/issues" % e)
        sys.exit("error: %s" % e)
    except (ValueError, OSError) as e:
        sys.exit("error: %s" % e)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="r2save", description="Remnant 2 save editor (CLI)")
    from . import __version__
    ap.add_argument("--version", action="version", version="%(prog)s " + __version__)
    ap.add_argument("--file", help="path to profile.sav (default: auto-detect)")
    ap.add_argument("--slot", type=int, help="character slot (default: active character)")
    ap.add_argument("--force", action="store_true", help="do not check whether the game is running")
    ap.add_argument("--world", help="path to save_N.sav (default: next to profile.sav)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("info", help="characters and archetypes").set_defaults(fn=cmd_info)
    s = sub.add_parser("items", help="list inventory")
    s.add_argument("filter", nargs="?")
    s.add_argument("--paths", action="store_true")
    s.set_defaults(fn=cmd_items)
    s = sub.add_parser("currency", help="show or set a currency/material (adds it if missing)")
    s.add_argument("name", nargs="?")
    s.add_argument("amount", nargs="?", type=int)
    s.set_defaults(fn=cmd_currency)
    s = sub.add_parser("set-qty", help="set quantity of an inventory item")
    s.add_argument("item")
    s.add_argument("amount", type=int)
    s.set_defaults(fn=cmd_set_qty)
    s = sub.add_parser("set-level", help="set upgrade level of a weapon / mutator / relic fragment")
    s.add_argument("item")
    s.add_argument("level", type=int)
    s.set_defaults(fn=cmd_set_level)
    s = sub.add_parser("archetype", help="set archetype XP (number or 'max')")
    s.add_argument("name")
    s.add_argument("xp")
    s.set_defaults(fn=cmd_archetype)
    s = sub.add_parser("add-item", help="add a new item by blueprint path")
    s.add_argument("path")
    s.add_argument("--quantity", type=int, default=1)
    s.add_argument("--equipment", action="store_true", help="ring/amulet/armor (no quantity)")
    s.set_defaults(fn=cmd_add_item)
    sub.add_parser("traits", help="trait levels, trait points and the traits not unlocked yet").set_defaults(
        fn=cmd_traits)
    s = sub.add_parser("add-trait", help="unlock a trait the character does not have (e.g. leech)")
    s.add_argument("name")
    s.add_argument("--level", type=int, default=0, help="initial level 0..10 (default 0: unlocked, no points)")
    s.set_defaults(fn=cmd_add_trait)
    s = sub.add_parser("dump", help="print every property of any .sav")
    s.add_argument("sav")
    s.add_argument("filter", nargs="?")
    s.set_defaults(fn=cmd_dump)
    s = sub.add_parser("verify", help="byte-exact parse/write check")
    s.add_argument("sav", nargs="+")
    s.set_defaults(fn=cmd_verify)
    s = sub.add_parser("worlds", help="worlds, zones and spawn points (save_N.sav)")
    s.add_argument("--all", action="store_true", help="list points of every world, not only the active one")
    s.add_argument("--unvisited", action="store_true", help="include unexplored zones / undiscovered points")
    s.add_argument("--links", action="store_true", help="include zone transitions (risky)")
    s.set_defaults(fn=cmd_worlds)
    s = sub.add_parser("teleport", help="set where the game spawns you on the next load")
    s.add_argument("zone", type=int)
    s.add_argument("point")
    s.add_argument("--world-slot", type=int, help="world slot (default: active world)")
    s.set_defaults(fn=cmd_teleport)
    s = sub.add_parser("open-stone", help="open (activate) world stones so they show up in the travel menu")
    s.add_argument("zone", type=int, nargs="?")
    s.add_argument("point", nargs="?")
    s.add_argument("--all", action="store_true", help="every world stone of the world")
    s.add_argument("--world-slot", type=int, help="world slot (default: active world)")
    s.set_defaults(fn=cmd_open_stone)
    s = sub.add_parser("quest-items", help="quest items stored in the world save (keys, coins...)")
    s.set_defaults(fn=cmd_quest_items)
    s = sub.add_parser("dup-quest-item", help="duplicate a Crimson King Coin in the world's quest inventory")
    s.add_argument("id", type=int)
    s.add_argument("--copies", type=int, default=1)
    s.add_argument("--world-slot", type=int, help="world slot (default: active world)")
    s.set_defaults(fn=cmd_dup_quest_item)
    s = sub.add_parser("bloodmoon", help="show Blood Moon state; --now makes the game roll 100%% on the next zone load")
    s.add_argument("--now", dest="force_event", action="store_true")
    s.add_argument("--world-slot", type=int)
    s.set_defaults(fn=cmd_bloodmoon)
    sub.add_parser("backup", help="make a backup of profile.sav").set_defaults(fn=cmd_backup)
    sub.add_parser("backups", help="list editor and game backups").set_defaults(fn=cmd_backups)
    s = sub.add_parser("restore", help="restore profile.sav / save_N.sav from a backup file")
    s.add_argument("backup")
    s.set_defaults(fn=cmd_restore)

    args = ap.parse_args(argv)
    if args.cmd == "currency" and args.name is not None and args.amount is None:
        ap.error("currency: amount required")
    _friendly_errors(args.fn, args)


if __name__ == "__main__":
    main()
