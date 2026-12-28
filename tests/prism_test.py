"""Prisms: the rules of the game, and changing one keeps the save readable. Needs no save file; with a COPY of a real
profile.sav (prism_test.py profile.sav) its prisms are changed, written and read back as well."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from r2save import prism  # noqa: E402
from r2save.core import SaveFile  # noqa: E402

rows = prism.table()["rows"]
assert [sum(r["kind"] == k for r in rows) for k in ("single", "fusion", "legendary")] == [45, 23, 42]
for r in rows:
    assert prism.english_name(r["id"]) != "" and (r["kind"] != "fusion" or all(
        prism.kind_of(p) == "single" for p in r["parts"]) and len(set(r["parts"])) == 2), r
for lang, names in prism.table()["names"].items():
    assert set(names) == {r["id"] for r in rows} and all(names.values()), lang
    assert all(prism.table()["notes"][lang].values()), lang


def reason(bonuses, known=()):
    try:
        prism.check(bonuses, known)
    except prism.PrismError as e:
        return e.reason
    return None


FIVE = [("CastSpeed", 10), ("StaminaFlat", 10), ("HealthPercent", 10), ("FireRateReloadSpeed", 10), ("ModDamage", 10)]
assert reason([]) is None and reason(FIVE) is None and reason(FIVE + [("Outlaw", 1)]) is None
assert reason(FIVE + [("ArmorFlat", 1)]) == "many" and reason(FIVE + [("Outlaw", 1), ("Spectrum", 1)]) == "many"
assert reason([("CastSpeed", 11)]) == reason([("CastSpeed", 0)]) == reason(FIVE + [("Outlaw", 2)]) == "level"
assert reason([("CastSpeed", 1), ("CastSpeed", 2)]) == "twice"
assert reason([("ReloadSpeed", 5), ("FireRateReloadSpeed", 1)]) == "parts"
assert reason(FIVE[:4] + [("Outlaw", 1)]) == reason(FIVE[:4] + [("ModDamage", 9), ("Outlaw", 1)]) == "legendary"
assert reason([("Future", 3)]) == "unknown" and reason([("Future", 3)], ["Future"]) is None
assert prism.shown_level(FIVE + [("Outlaw", 1)]) == 51 and prism.raw_level(FIVE + [("Outlaw", 1)]) == 61
assert [prism.xp_needed(n) for n in (0, 27, 49, 50, 51)] == [5000, 13100, 19700, 50000, None]

if len(sys.argv) > 1:
    from r2save.profile import Profile

    def prisms(sf):
        return [prism.Prism(i) for c in Profile(sf).characters() for i in c.items() if prism.is_prism(i)]

    def rest(p):
        return [(x.key, repr(x.value)) for x in p.item.instance.props
                if x.key not in ("CurrentSegments", "Level", "PendingExperience")]
    sf = SaveFile.load(sys.argv[1])
    start = sf.to_buffer()
    n = len(prisms(sf))
    assert n, "no prisms in this save"
    for k in range(n):
        for new in (FIVE + [("Outlaw", 1)], [("ArmorFlat", 3)], []):
            p = prisms(sf)[k]
            others = [(q.bonuses, q.xp) for q in prisms(sf)]
            before, had, xp = rest(p), p.bonuses, p.xp
            p.set_bonuses(new)
            p.set_xp(12345)
            buf = sf.to_buffer()
            sf = SaveFile.from_buffer(buf)
            assert sf.to_buffer() == buf
            q = prisms(sf)[k]
            assert (q.bonuses, q.xp, rest(q), q.item.level) == (new, 12345, before, prism.raw_level(new))
            others[k] = (new, 12345)
            assert [(q.bonuses, q.xp) for q in prisms(sf)] == others
    sf = SaveFile.from_buffer(start)                       # an unchanged prism, and one put back, is written as it was
    for p in prisms(sf):
        had, xp = p.bonuses, p.xp
        p.set_bonuses(had)
        p.set_xp(xp)
        assert sf.to_buffer() == start
        if had:
            p.set_bonuses([(i, 1 if prism.kind_of(i) != "fusion" else 2) for i, _l in had])
            assert sf.to_buffer() != start
            p.set_bonuses(had)
            assert sf.to_buffer() == start, had
    print("%d prisms of the save changed and read back" % n)
print("prism OK")
