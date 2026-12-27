"""The commands made from gamepad presses, without a gamepad."""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from r2save.gamepad import Moves, PadKeys, Pads  # noqa: E402


def play(*parts):
    """parts: (seconds, L3, R3, x, y) one after another, 60 looks a second."""
    m, now, out = Moves(), 100.0, []
    for secs, l3, r3, x, y in ((.1, 0, 0, 0, 0),) + parts:
        for _ in range(max(1, round(secs * 60))):
            out += m.step(now, bool(l3), bool(r3), x, y)
            now += 1 / 60
    return out


assert play((2, 0, 0, 1, 1), (1, 0, 1, 0, 0)) == [], "nothing without L3: looking around and R3 belong to the game"
assert play((3, 1, 0, 0, 0)) == [], "L3 alone does nothing"
assert play((3, 1, 0, .3, .3)) == [], "a small tilt does nothing"
assert play((.4, 1, 1, 0, 0), (.1, 0, 0, 0, 0)) == [], "both let go too early"
assert play((3, 1, 1, .8, .8)) == ["toggle"], "held for long: once"
assert play((.6, 1, 1, 0, 0), (1, 1, 0, 0, 1)) == ["toggle"], "after it everything has to be let go"
assert play((.6, 1, 1, 0, 0), (.1, 0, 0, 0, 0), (.6, 1, 1, 0, 0)) == ["toggle"] * 2
assert play((.1, 1, 0, 0, 0), (.15, 1, 1, .7, 0), (.2, 1, 0, .7, 0)) == ["mark"], "a tap of R3, no move with it"
assert play((.2, 1, 0, 0, 1), (.1, 1, 0, 0, 0), (.2, 1, 0, 0, -1)) == ["down", "up"]
assert play((2, 1, 0, 1, .2)) == ["right"] and play((2, 1, 0, -1, .2)) == ["left"], "lists change once per tilt"
n = play((1, 1, 0, 0, 1))
assert set(n) == {"down"} and 5 <= len(n) <= 8, n
m = Moves()
assert sum((m.step(i / 60, True, True, 0, 0) for i in range(120)), []) == [], "held from the start: does not count"


class Fake:
    """One pad seen twice; L3 + R3 are pressed after a moment."""
    def __init__(self):
        self.at = time.monotonic()

    def read(self):
        down = time.monotonic() - self.at > .1
        return [(down, False, 0, 0), (down, down, 0, 0)]


if sys.platform == "win32":
    k = PadKeys(Fake)
    k.start()
    end, got = time.monotonic() + 5, []
    while not got and time.monotonic() < end:
        time.sleep(.05)
        got = k.take()
    assert got == ["toggle"], got
    k.stop()
    assert not k.running and k.take() == []
    for l3, r3, x, y in Pads().read():          # whatever is connected here, or nothing
        assert isinstance(l3, bool) and abs(x) <= 1.01 and abs(y) <= 1.01
print("gamepad OK")
