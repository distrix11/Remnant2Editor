"""Save format core without real saves: a synthetic save built in code goes through the parser, the writer,
compression, safe_write, backups and Doc. Runs in CI (real .sav files never go into the repository).

usage: python tests/core_test.py
"""
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from r2save import settings  # noqa: E402
from r2save.core import (SaveFile, SaveData, UObject, Component, Variables, Variable, Property, PropertyBag,  # noqa: E402
                         FName, SaveFormatError, KNOWN_FILE_VERSIONS, PROFILE_CLASS, decompress, peek_header)
from r2save.storage import safe_write, list_backups, BACKUP_DIR  # noqa: E402
from r2save.doc import Doc, StaleFileError, UnknownFormatError  # noqa: E402

TMP = tempfile.mkdtemp(prefix="r2save-core-test-")
settings.PATH = os.path.join(TMP, "settings.json")      # never touch the user's settings


def prop(name, typ, value):
    return Property(FName(name), FName(typ), value, pg=b"\0")


def var(name, typ, value):
    v = Variable()
    v.name, v.type, v.value = FName(name), typ, value
    return v


def synthetic(version=KNOWN_FILE_VERSIONS[0]):
    """A small profile-like save: one object with common property types, one actor with a Variables component."""
    root = UObject()
    root.props = PropertyBag([
        prop("Level", "IntProperty", 7),
        prop("Scrap", "Int64Property", 123456789012),
        prop("Speed", "FloatProperty", 1.5),
        prop("bUnlocked", "BoolProperty", 1),
        prop("Label", "StrProperty", "Leech"),
        prop("LabelRu", "StrProperty", "Пиявка"),          # non-ASCII -> UTF-16 string
        prop("Kind", "NameProperty", FName("Trait")),
    ], FName("None"))
    actor = UObject()
    actor.path = "/Game/Test/Actor"
    actor.object_index = 1
    actor.is_actor = 1
    c = Component("Variables")
    c.variables = Variables()
    c.variables.name, c.variables.unknown = FName("Variables"), 0
    c.variables.items = [var("Quest_Done", "BoolProperty", 1), var("Count", "IntProperty", 3),
                         var("Ratio", "FloatProperty", 0.25), var("Stage", "NameProperty", FName("Stage_2"))]
    actor.components = [c]
    sd = SaveData()
    sd.pv = b"\x01\x02\x03\x04\x05\x06\x07\x08"
    sd.class_path = (PROFILE_CLASS, "")
    sd.version = 1
    sd.names = ["None"]
    sd.objects = [root, actor]
    sd.extra = None
    sf = SaveFile()
    sf.crc = sf.decomp_size = 0
    sf.version, sf.build, sf.data, sf.trailing = version, 453438, sd, b""
    # what a real file looks like: serialized once, then parsed back
    return SaveFile.from_buffer(sf.to_buffer())


def write_file(sf, name):
    path = os.path.join(TMP, name)
    with open(path, "wb") as f:
        f.write(sf.to_bytes())
    return path


try:
    # --- byte-exact round trip
    sf = synthetic()
    buf = sf.to_buffer()
    again = SaveFile.from_buffer(buf)
    assert again.to_buffer() == buf, "round trip changed bytes"
    root = again.data.objects[0].props
    assert root["Level"].value == 7 and root["Scrap"].value == 123456789012
    assert root["LabelRu"].value == "Пиявка" and root["Kind"].value == "Trait"
    assert [v.value for v in again.data.objects[1].components[0].variables.items][:3] == [1, 3, 0.25]

    # --- compression (several 128 KiB chunks) and header checks
    big = synthetic()
    big.data.objects[0].props["Label"].value = "x" * 300000
    data = big.to_bytes()
    assert decompress(data) == big.to_buffer()
    bad = bytearray(sf.to_bytes())
    bad[-1] ^= 0xFF
    try:
        decompress(bytes(bad))
        raise SystemExit("corrupted file accepted")
    except SaveFormatError:
        pass

    # --- an edit changes only what it should and the sizes stay consistent
    e = synthetic()
    e.data.objects[0].props["Level"].value = 10
    e.data.objects[0].props["Label"].value = "Leech (max)"
    e2 = SaveFile.from_buffer(e.to_buffer())
    assert e2.data.objects[0].props["Level"].value == 10
    assert e2.data.objects[0].props["Label"].value == "Leech (max)"
    assert e2.data.objects[0].props["LabelRu"].value == "Пиявка"
    assert e2.to_buffer() == e.to_buffer()

    # --- load_checked: known version is exact, an untested format version is read-only
    p = write_file(synthetic(), "profile.sav")
    assert peek_header(p)[0] == KNOWN_FILE_VERSIONS[0]
    assert SaveFile.load_checked(p)[1] is True
    pu = write_file(synthetic(version=max(KNOWN_FILE_VERSIONS) + 1), "save_0.sav")
    sfu, exact = SaveFile.load_checked(pu)
    assert exact is False and not sfu.known_version

    # --- safe_write: backup, atomic replace, verified content; refuses an untested version
    sf = SaveFile.load(p)
    sf.data.objects[0].props["Level"].value = 9
    bak = safe_write(sf, p, check_game=False)
    assert bak and os.path.isfile(bak) and os.path.dirname(bak).endswith(BACKUP_DIR)
    assert SaveFile.load(bak).data.objects[0].props["Level"].value == 7
    assert SaveFile.load(p).data.objects[0].props["Level"].value == 9
    assert not os.path.exists(p + ".editor-tmp")
    assert [b["target"] for b in list_backups(TMP)] == ["profile.sav"]
    try:
        safe_write(sfu, pu, check_game=False)
        raise SystemExit("saved over a file with an untested format version")
    except RuntimeError:
        pass

    # --- Doc: undo, read-only, and refusing to overwrite what the game saved in the meantime
    d = Doc(p)
    assert not d.read_only and not d.dirty
    before = d.snapshot()
    d.sf.data.objects[0].props["Level"].value = 1
    d.push("level 1", before)
    assert d.undo() == "level 1" and d.sf.data.objects[0].props["Level"].value == 9
    d.sf.data.objects[0].props["Level"].value = 2
    d.push("level 2", before)
    game = SaveFile.load(p)                       # the game saves in the meantime
    game.data.objects[0].props["Label"].value = "saved by the game"
    with open(p, "wb") as f:
        f.write(game.to_bytes())
    os.utime(p, ns=(d.stamp[0] + 10**9, d.stamp[0] + 10**9))
    try:
        d.save(check_game=False)
        raise SystemExit("overwrote a file changed on disk")
    except StaleFileError:
        pass
    assert SaveFile.load(p).data.objects[0].props["Label"].value == "saved by the game"
    d.reload()
    d.sf.data.objects[0].props["Level"].value = 3
    d.save(check_game=False)
    assert SaveFile.load(p).data.objects[0].props["Level"].value == 3

    du = Doc(pu)
    assert du.read_only
    try:
        du.save(check_game=False)
        raise SystemExit("Doc saved an untested format version")
    except UnknownFormatError:
        pass
    print("core OK")
finally:
    shutil.rmtree(TMP, ignore_errors=True)
