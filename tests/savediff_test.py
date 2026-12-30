"""Comparison of two saves and levels of a build, on a real profile that is never written:
    python tests/savediff_test.py <profile.sav>"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from r2save import build, loadout, savediff  # noqa: E402
from r2save.core import SaveFile  # noqa: E402
from r2save.profile import Profile  # noqa: E402


def main(path):
    now, then = SaveFile.load(path), SaveFile.load(path)
    assert savediff.compare(now, then) == []
    ch = Profile(then).active_character()
    gone = next(i for i in ch.items() if i.path and not ch.delete_blockers(i) and "Ring" in i.path)
    key = gone.path.lower()
    n = sum((i.path or "").lower() == key for i in ch.items())
    ch.remove_item(gone)
    up = next(i for i in ch.items() if i.levelable and (i.level or 0) > 0 and i.max_level)
    up.set_level(up.level - 1)
    rows = savediff.compare(now, then)
    hit = [r for r in rows if r.key and str(r.key).lower() == key]
    assert len(hit) == 1 and hit[0].kind == (savediff.LOST if n == 1 else savediff.CHANGED), rows
    back = [r for r in savediff.compare(then, now) if r.key and str(r.key).lower() == key]
    assert back[0].kind == (savediff.BACK if n == 1 else savediff.CHANGED)
    assert sum(savediff.counts(rows)) == len(rows)

    # levels of a build: only up, never above the maximum
    ch = Profile(SaveFile.load(path)).active_character()
    lo = loadout.Loadout(ch)
    for it in lo.worn.values():
        if it.levelable and it.max_level and (it.level or 0) < 3:
            it.set_level(3)
    b = build.capture(ch)
    assert loadout.raise_levels(b, ch) == 0
    before = {i.id: i.level for i in ch.items()}
    lowered = []
    for slot in b.items:
        it = lo.worn.get(slot)
        if it is not None and it.levelable and (it.level or 0) > 1 and it.max_level:
            it.set_level(it.level - 1)
            lowered.append(it.id)
    want = loadout.raise_levels(b, ch, apply=False)
    assert want == len(lowered) > 0 and loadout.raise_levels(b, ch) == want
    assert {i.id: i.level for i in ch.items()} == before and not loadout.problems(ch)
    for p in b.items.values():
        p.level = 255
    loadout.raise_levels(b, ch)
    assert all(i.max_level is None or (i.level or 0) <= i.max_level for i in ch.items() if i.levelable
               and i.id in lowered) and not loadout.problems(ch)
    print("savediff OK (%d items lowered and raised)" % len(lowered))


if __name__ == "__main__":
    main(sys.argv[1])
