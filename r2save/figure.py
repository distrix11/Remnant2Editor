"""The character in the middle of the Loadout tab: one plain figure per archetype, drawn for this editor (no game
art). With two archetypes the left half is the first one and the right half the second one.

Shapes are given on a 200 x 400 grid as (points, colour name, smooth). Things carried by one hand are on the left
side; the right half of a pair is the mirrored figure, so they show there too."""
import math
import tkinter as tk

from . import icons, shapes, theme


def _half(*pts):
    """A closed outline from its right half, listed top to bottom."""
    return list(pts) + [(200 - x, y) for x, y in reversed(pts)]


def _flip(pts):
    return [(200 - x, y) for x, y in pts]


def _circle(cx, cy, r, n=20):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _line(x0, y0, x1, y1, w):
    """A straight bar of width w."""
    d = math.hypot(x1 - x0, y1 - y0)
    nx, ny = -(y1 - y0) / d * w / 2.0, (x1 - x0) / d * w / 2.0
    return [(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)]


def _box(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _s(color, *shapes_):
    """Smooth shapes of one colour."""
    return [(pts, color, True) for pts in shapes_]


def _p(color, *shapes_):
    """Shapes with straight edges."""
    return [(pts, color, False) for pts in shapes_]


def _both(color, pts, smooth=True):
    return [(pts, color, smooth), (_flip(pts), color, smooth)]


# --- shared parts -------------------------------------------------------------------------------------------------

_LEG = [(102, 200), (128, 200), (129, 290), (124, 330), (123, 366), (106, 366), (105, 330), (101, 290)]
_BOOT = [(104, 322), (126, 320), (126, 352), (129, 366), (139, 376), (138, 383), (104, 383), (103, 352)]
_ARM = [(124, 90), (141, 96), (150, 116), (154, 150), (158, 184), (160, 208), (148, 212), (142, 190), (135, 158),
        (126, 128)]
_GLOVE = [(145, 192), (161, 190), (164, 210), (160, 228), (151, 231), (145, 214)]
_HEAD = _half((100, 30), (112, 34), (118, 48), (117, 66), (110, 80), (100, 86))
_TORSO = _half((100, 82), (118, 86), (134, 94), (134, 120), (127, 150), (127, 172), (130, 212), (100, 216))
_COAT = _half((100, 82), (120, 85), (135, 95), (132, 130), (126, 160), (130, 200), (140, 250), (149, 308), (134, 314),
              (120, 302), (108, 240), (100, 226))
_ROBE = _half((100, 82), (120, 85), (135, 95), (132, 130), (124, 162), (132, 220), (142, 300), (150, 372), (126, 380),
              (100, 382))
_HOOD = _half((100, 20), (114, 25), (124, 41), (126, 62), (132, 82), (122, 94), (100, 99))
_FACE = _half((100, 38), (110, 43), (113, 58), (108, 74), (100, 81))
_SHOULDER = [(118, 86), (136, 84), (153, 96), (156, 118), (140, 116), (124, 106)]
_BELT = _box(72, 164, 128, 175)


def _body(sleeve="cloth", legs="dark", boots="leather", gloves="leather"):
    return (_both(legs, _LEG) + _both(boots, _BOOT) + _both(sleeve, _ARM) + _both(gloves, _GLOVE))


def _belt(buckle="acc"):
    return _p("leather", _BELT) + _p(buckle, _box(93, 162, 107, 177))


def _eyes(color="acc", y=58, dx=6, r=2.4):
    return _s(color, _circle(100 - dx, y, r, 10), _circle(100 + dx, y, r, 10))


def _cross(x, y, r, color="acc"):
    a = r / 3.0
    return _p(color, _box(x - a, y - r, x + a, y + r), _box(x - r, y - a, x + r, y + a))


# --- the archetypes -----------------------------------------------------------------------------------------------

def _wanderer():
    return (_p("metal", _line(152, 46, 56, 226, 8)) + _body() + _s("cloth", _COAT) + _belt()
            + _s("light", _HOOD) + _s("void", _FACE))


def _hunter():
    """Hood, cape and a long rifle on the back."""
    cape = _half((100, 86), (126, 88), (146, 104), (156, 170), (160, 250), (150, 276), (128, 262), (100, 270))
    rifle = (_p("metal", _line(58, 12, 74, 150, 6), _line(62, 60, 70, 60, 12)) + _s("metal", _box(50, 44, 58, 76))
             + _p("leather", _line(68, 104, 82, 214, 12)))
    return (rifle + _s("dark", cape) + _body() + _s("cloth", _TORSO) + _both("dark", _SHOULDER) + _belt("bone")
            + _p("leather", _line(74, 92, 126, 160, 8)) + _s("acc", _half((100, 82), (124, 84), (128, 98), (100, 108)))
            + _s("light", _HOOD) + _s("void", _FACE) + _eyes("bone"))


def _medic():
    """Long white coat, a cap and a bag, both with a cross."""
    return (_body("bone", "dark") + _s("bone", _COAT) + _p("dark", _half((100, 84), (112, 86), (106, 150), (100, 156)))
            + _belt() + _p("leather", _line(126, 92, 66, 176, 6)) + _s("leather", _box(46, 172, 84, 210))
            + _cross(65, 191, 11)
            + _s("skin", _HEAD) + _s("bone", _half((100, 58), (116, 58), (112, 78), (100, 86)))
            + _s("light", _half((100, 22), (118, 26), (122, 42), (100, 46))) + _cross(100, 34, 8) + _eyes("void", 52))


def _handler():
    """Fur collar, a cap and the dog at the side."""
    dog = (_s("light", [(20, 304), (36, 300), (54, 316), (62, 350), (62, 382), (22, 382), (16, 344)],
              [(12, 380), (4, 362), (6, 340), (14, 344), (18, 366)])
           + _s("light", [(30, 268), (52, 264), (64, 280), (78, 290), (76, 300), (56, 304), (44, 318), (28, 308),
                          (24, 286)])
           + _p("light", [(28, 280), (28, 250), (42, 268)], [(42, 270), (50, 248), (56, 272)])
           + _s("void", _circle(56, 281, 2.6, 10), _circle(76, 293, 3, 10)) + _p("acc", _line(28, 306, 52, 316, 6)))
    collar = _half((100, 78), (122, 78), (142, 90), (138, 108), (118, 108), (100, 116))
    return (_body() + _s("cloth", _TORSO) + _belt("bone") + _p("dark", _line(100, 112, 100, 162, 3))
            + _s("bone", collar) + _s("skin", _HEAD) + _s("dark", _half((100, 60), (117, 58), (113, 78), (100, 88)))
            + _s("acc", _half((100, 22), (116, 27), (122, 46), (100, 50))) + _eyes("void", 55) + dog)


def _challenger():
    """Heavy armour, a helmet with a visor and a great sword."""
    sword = (_p("metal", [(30, 30), (38, 14), (46, 30), (46, 190), (30, 190)]) + _p("light", _line(38, 26, 38, 186, 3))
             + _p("leather", _line(18, 193, 58, 193, 8), _line(38, 196, 38, 236, 7)) + _s("acc", _circle(38, 240, 6)))
    big = [(116, 82), (142, 76), (166, 92), (168, 124), (146, 122), (124, 108)]
    return (_body("dark", "dark", "metal", "metal") + _s("cloth", _TORSO)
            + _s("metal", _half((100, 90), (124, 94), (126, 126), (112, 150), (100, 154)))
            + _p("acc", _half((100, 104), (112, 98), (112, 106), (100, 113)), _half((100, 122), (112, 116), (112, 124),
                                                                                (100, 131)))
            + _belt() + _p("cloth", _half((100, 175), (116, 175), (112, 244), (100, 254))) + _both("metal", big)
            + _both("metal", [(108, 268), (126, 268), (128, 296), (117, 306), (106, 296)])
            + _s("metal", _half((100, 18), (117, 22), (127, 42), (126, 58), (120, 82), (100, 92)))
            + _p("void", _half((100, 50), (118, 47), (117, 60), (104, 62), (104, 82), (100, 82)))
            + _p("acc", _box(96, 10, 104, 44)) + sword)


def _engineer():
    """Goggles, an apron with tools and a turret by the feet."""
    turret = (_p("metal", _line(40, 336, 18, 382, 6), _line(40, 336, 62, 382, 6), _line(40, 336, 40, 384, 6))
              + _s("metal", _box(22, 304, 58, 340)) + _p("metal", _line(30, 312, 2, 306, 8), _line(30, 326, 2, 322, 8))
              + _s("acc", _circle(43, 322, 6)))
    wrench = _p("metal", _line(44, 170, 44, 250, 8), [(34, 150), (39, 150), (39, 162), (49, 162), (49, 150), (54, 150),
                                                     (56, 168), (48, 178), (40, 178), (32, 168)])
    return (wrench + _body("cloth", "dark") + _s("cloth", _TORSO)
            + _s("leather", _half((100, 108), (116, 108), (120, 160), (130, 250), (100, 256)))
            + _both("leather", _line(112, 110, 118, 86, 7), False) + _p("dark", _BELT)
            + _p("metal", _box(76, 172, 88, 196), _box(112, 172, 124, 190)) + _p("acc", _box(93, 162, 107, 177))
            + _s("skin", _HEAD) + _s("dark", _half((100, 62), (117, 60), (112, 80), (100, 88)))
            + _s("leather", _half((100, 22), (116, 26), (122, 46), (100, 48))) + _p("dark", _box(80, 47, 120, 56))
            + _s("metal", _circle(90, 52, 9), _circle(110, 52, 9))
            + _s("acc", _circle(90, 52, 5.5), _circle(110, 52, 5.5))
            + turret)


def _invader():
    """A sharp hood with a mask, torn cloak and two daggers."""
    cloak = _half((100, 82), (128, 84), (148, 108), (150, 180), (166, 300), (148, 278), (140, 322), (126, 282),
                  (114, 316), (100, 272))

    def dagger(x):
        return _p("acc", [(x - 5, 228), (x + 5, 228), (x + 4, 276), (x, 292), (x - 4, 276)]) + _p(
            "metal", _line(x - 10, 227, x + 10, 227, 5), _line(x, 204, x, 226, 6))
    hood = _half((100, 8), (110, 24), (125, 44), (128, 66), (136, 90), (118, 100), (100, 108))
    return (_p("dark", cloak) + _body("dark", "dark", "dark", "dark") + _s("cloth", _TORSO)
            + _p("dark", _line(74, 96, 126, 164, 6), _line(126, 96, 74, 164, 6)) + _belt() + dagger(46) + dagger(154)
            + _p("cloth", hood) + _s("void", _FACE)
            + _both("acc", [(104, 56), (113, 52), (111, 60), (105, 62)], False))


def _gunslinger():
    """A wide hat, a kerchief, a poncho and revolvers."""
    def gun(m):
        parts = [_line(30, 224, 50, 222, 7), _line(48, 222, 52, 236, 8), _box(38, 218, 48, 229)]
        return _p("metal", *([_flip(x) for x in parts] if m else parts))
    poncho = _half((100, 84), (124, 86), (146, 100), (158, 150), (146, 168), (122, 180), (100, 196))
    trim = _half((100, 184), (122, 168), (148, 154), (156, 142), (158, 150), (146, 168), (122, 180), (100, 196))
    return (_body("dark", "dark") + _s("dark", _TORSO) + _p("leather", _line(68, 190, 132, 206, 9),
                                                          _line(132, 190, 68, 206, 9))
            + _s("leather", _box(64, 200, 78, 236), _box(122, 200, 136, 236)) + _s("cloth", poncho) + _p("acc", trim)
            + _both("cloth", [(132, 100), (150, 108), (160, 170), (146, 172)]) + _both("leather", _GLOVE)
            + gun(0) + gun(1)
            + _s("skin", _HEAD) + _s("acc", _half((100, 58), (118, 56), (120, 82), (112, 98), (100, 108)))
            + _s("void", _half((100, 44), (116, 46), (116, 55), (100, 57)))
            + _s("leather", _half((100, 34), (130, 36), (158, 28), (154, 42), (124, 52), (100, 52)),
                 _half((100, 8), (116, 6), (121, 24), (122, 42), (100, 44)))
            + _p("acc", _half((100, 34), (122, 33), (123, 41), (100, 42))))


def _explorer():
    """A pith helmet, a big backpack with a bedroll and a lantern."""
    lantern = (_p("metal", _line(44, 226, 44, 244, 3), _box(33, 242, 55, 248), _box(33, 276, 55, 282))
               + _s("acc", _box(36, 248, 52, 276)) + _s("bone", _circle(44, 263, 5)))
    return (_s("leather", _box(60, 74, 140, 176)) + _s("acc", _box(54, 60, 146, 80))
            + _p("dark", _box(72, 60, 78, 80), _box(122, 60, 128, 80)) + _body("cloth", "leather")
            + _s("cloth", _TORSO)
            + _both("leather", _line(114, 86, 118, 162, 8), False) + _belt("bone")
            + _s("dark", _box(78, 118, 92, 136), _box(108, 118, 122, 136))
            + _s("acc", _half((100, 78), (120, 80), (124, 94), (108, 104), (100, 124)))
            + _s("skin", _HEAD) + _s("dark", _half((100, 66), (115, 64), (110, 80), (100, 87))) + _eyes("void", 56)
            + _s("bone", _half((100, 14), (118, 20), (124, 42), (100, 46)),
                 _half((100, 40), (126, 40), (138, 48), (120, 51), (100, 52)))
            + _p("leather", _half((100, 34), (123, 34), (124, 40), (100, 40))) + lantern)


def _alchemist():
    """The mask of a plague doctor, a tall hat and flasks."""
    def flask(x, y, k, color="acc"):
        drink = [(x + 9 * k * math.cos(math.radians(a)), y + (4 + 9 * math.sin(math.radians(a))) * k)
                 for a in range(-5, 190, 13)]
        return (_p("bone", _box(x - 3 * k, y - 16 * k, x + 3 * k, y - 4 * k)) + _s("bone", _circle(x, y
            + 4 * k, 11 * k))
                + _s(color, drink))
    beak = _half((100, 52), (107, 56), (106, 78), (100, 112))
    return (_body("cloth", "dark") + _s("cloth", _COAT)
        + _p("dark", _half((100, 90), (110, 90), (104, 158), (100, 160)))
            + _p("leather", _line(74, 96, 128, 166, 8)) + _belt() + flask(80, 192, 0.8) + flask(120, 192, 0.8)
            + _s("dark", _half((100, 78), (124, 80), (138, 94), (118, 104), (100, 104))) + _s("dark", _HEAD)
            + _s("bone", beak) + _s("acc", _circle(90, 56, 5.5), _circle(110, 56, 5.5))
            + _s("dark", _half((100, 36), (128, 36), (140, 42), (124, 48), (100, 48)))
            + _p("dark", _half((100, 2), (117, 2), (119, 40), (100, 42)))
            + _p("acc", _half((100, 30), (119, 30), (119, 37),
                                                                                           (100, 37)))
            + _p("skin", _line(44, 226, 44, 232, 6)) + flask(44, 226, 1.25))


def _summoner():
    """A horned skull, a ragged robe and a sickle."""
    horn = [(110, 34), (122, 30), (138, 16), (140, -2), (150, 14), (146, 34), (130, 48), (114, 50)]
    sickle = (_p("leather", _line(44, 160, 44, 268, 6))
              + _s("metal", [(42, 166), (24, 158), (12, 138), (16, 112), (34, 98), (24, 118), (26, 138), (42, 152)]))
    robe = _half((100, 82), (122, 85), (138, 98), (132, 134), (124, 164), (134, 240), (150, 330), (140, 324), (136,
        366),
                 (124, 336), (114, 376), (100, 340))
    skull = _half((100, 28), (114, 32), (121, 46), (118, 62), (111, 68), (109, 82), (100, 84))
    return (sickle + _both("dark", _LEG) + _both("dark", _BOOT) + _both("dark", _ARM) + _both("leather", _GLOVE)
            + _p("cloth", robe) + _p("dark", _half((100, 90), (110, 92), (108, 330), (100, 336)))
            + _belt("bone") + _s("bone", _circle(82, 182, 6), _circle(118, 182, 6))
            + _s("dark", _half((100, 74), (128, 78), (146, 96), (124, 110), (100, 122))) + _both("bone", horn)
            + _s("bone", skull) + _s("void", _circle(91, 54, 5.5), _circle(109, 54, 5.5)) + _eyes("acc", 54, 9, 2.4)
            + _p("void", [(100, 60), (103, 67), (97, 67)], _box(93, 74, 94.5, 82), _box(99.3, 74, 100.7, 83),
                 _box(105.5, 74, 107, 82)))


def _archon():
    """A robe of the Labyrinth, no face but one eye, a halo and floating cubes."""
    def cube(x, y, r):
        return _p("light", [(x, y - r), (x + r, y - r / 2.0), (x, y), (x - r, y - r / 2.0)]) + _p(
            "acc", [(x - r, y - r / 2.0), (x, y), (x, y + r), (x - r, y + r / 2.0)]) + _p(
            "dark", [(x + r, y - r / 2.0), (x, y), (x, y + r), (x + r, y + r / 2.0)])
    halo = [(100, 0), (150, 52), (100, 104), (50, 52)]
    inner = [(100, 9), (141, 52), (100, 95), (59, 52)]
    return (_p("acc", halo) + _p("back", inner) + _both("dark", _ARM) + _both("bone", _GLOVE) + _s("cloth", _ROBE)
            + _p("light", _half((100, 104), (108, 116), (104, 380), (100, 381)))
            + _both("dark", _SHOULDER) + _p("acc", [(100, 112), (112, 128), (100, 144), (88, 128)]) + _belt("bone")
            + _s("light", _HOOD) + _s("void", _FACE) + _p("acc", [(100, 48), (108, 60), (100, 72), (92, 60)])
            + _p("void", [(100, 55), (103, 60), (100, 65), (97, 60)]) + cube(40, 170, 17) + cube(26, 118, 9)
            + cube(158, 170, 9))


def _ritualist():
    """A tall pointed hood, a veil and a staff with a burning bowl."""
    staff = (_p("leather", _line(42, 96, 42, 382, 6)) + _s("metal", [(26, 84), (58, 84), (52, 100), (32, 100)])
             + _s("acc", [(42, 34), (50, 52), (57, 68), (50, 84), (34, 84), (27, 68), (35, 60)])
             + _s("bone", [(42, 58), (48, 70), (46, 82), (38, 82), (36, 70)]))
    hood = _half((100, -2), (107, 14), (120, 40), (126, 64), (134, 88), (118, 98), (100, 102))
    return (staff + _both("dark", _BOOT) + _both("dark", _ARM) + _both("leather", _GLOVE) + _s("cloth", _ROBE)
            + _p("dark", _half((100, 170), (114, 172), (120, 378), (100, 382))) + _belt("bone")
            + _p("acc", _line(92, 176, 88, 256, 5), _line(108, 176, 112, 256, 5))
            + _s("dark", _half((100, 84), (128, 86), (148, 106), (130, 130), (100, 146)))
            + _s("bone", *[_circle(100 + 26 * math.sin(math.radians(a)), 100 + 24 * math.cos(math.radians(a)), 3.4, 10)
                           for a in (-60, -36, -12, 12, 36, 60)])
            + _p("light", hood) + _s("void", _FACE) + _eyes("acc", 56)
            + _p("acc", _half((100, 66), (111, 64), (108, 84), (100, 94))))


def _invoker():
    """A desert headdress, a sash and a staff with a sun."""
    sun = _p("acc", *[_line(42 + 17 * math.cos(math.radians(a)), 62 + 17 * math.sin(math.radians(a)),
                            42 + 28 * math.cos(math.radians(a)), 62 + 28 * math.sin(math.radians(a)), 5)
                      for a in range(0, 360, 45)]) + _s("acc", _circle(42, 62, 14)) + _s("bone", _circle(42, 62, 7))
    wrap = _half((100, 20), (118, 26), (125, 44), (125, 70), (134, 104), (118, 110), (112, 86), (100, 90))
    return (_p("leather", _line(42, 74, 42, 382, 6)) + sun + _body("bone", "dark") + _s("cloth", _ROBE)
            + _p("bone", _half((100, 176), (110, 178), (116, 380), (100, 382)))
            + _p("acc", [(68, 96), (86, 88), (130, 160), (126, 174), (112, 174)]) + _belt("bone")
            + _s("acc", _half((100, 84), (120, 86), (134, 96), (118, 106), (100, 112))) + _s("bone", wrap)
            + _s("skin", _FACE) + _s("bone", _half((100, 64), (113, 62), (110, 82), (100, 92)))
            + _p("acc", _half((100, 34), (122, 38), (124, 45), (100, 42))) + _s("light", _circle(100, 38, 5))
            + _eyes("void", 55))


def _warden():
    """Plated armour of the Drzyr with a closed helmet, and a drone in the air."""
    x, y = 30, 48
    drone = (_p("metal", _line(x - 20, y - 11, x + 20, y - 11, 3))
             + _s("light", *[[(cx - 9, y - 17), (cx + 9, y - 17), (cx + 9, y - 12), (cx - 9, y - 12)]
                             for cx in (x - 18, x + 18)])
             + _s("metal", [(x, y - 16), (x + 13, y - 8), (x + 14, y + 6), (x, y + 17), (x - 14, y
             + 6), (x - 13, y - 8)])
             + _s("acc", _circle(x, y + 1, 6.5)) + _s("bone", _circle(x, y + 1, 2.8, 12)))
    plate = _half((100, 88), (120, 88), (130, 100), (126, 134), (100, 150))
    return (_body("dark", "dark", "metal", "metal") + _s("cloth", _TORSO) + _p("metal", plate)
            + _p("acc", [(100, 104), (110, 110), (110, 122), (100, 130), (90, 122), (90, 110)])
            + _p("light", [(100, 110), (105, 113), (105, 119), (100, 123), (95, 119), (95, 113)])
            + _p("metal", _half((100, 152), (118, 150), (120, 160), (100, 164))) + _belt()
            + _both("metal", [(108, 176), (130, 176), (136, 226), (122, 238), (108, 222)], False)
            + _both("metal", [(108, 270), (126, 270), (126, 312), (116, 320), (107, 312)], False)
            + _both("cloth", [(118, 84), (140, 80), (160, 94), (160, 122), (142, 116), (124, 106)], False)
            + _both("acc", _line(126, 90, 156, 104, 4), False)
            + _p("metal", _half((100, 18), (114, 20), (124, 34), (124, 64), (114, 84), (100, 90)))
            + _p("void", _half((100, 46), (118, 44), (118, 56), (100, 60)))
            + _p("acc", _half((100, 49), (114, 47.5), (114, 52), (100, 55)))
            + _both("light", _box(123, 38, 130, 62), False)
            + drone)


FIGURES = {
    "hunter": _hunter, "medic": _medic, "handler": _handler, "challenger": _challenger, "engineer": _engineer,
    "invader": _invader, "gunslinger": _gunslinger, "explorer": _explorer, "alchemist": _alchemist,
    "summoner": _summoner, "archon": _archon, "ritualist": _ritualist, "invoker": _invoker, "warden": _warden,
}


# --- painting -----------------------------------------------------------------------------------------------------

def _palette(name):
    accent = icons.ARCHETYPES[name][0] if name in icons.ARCHETYPES else theme.RED_HI
    mix, grey = theme.mix, theme.mix(theme.RAISED, theme.PANEL2, 0.3)
    dark = theme.PANEL2
    if theme.LIGHT:                                 # cloth as pale as the window would hardly be seen
        grey, dark = "#8c8178", "#574d46"
    cloth = mix(grey, accent, 0.3)
    return {"cloth": cloth, "dark": mix(dark, accent, 0.1), "light": mix(cloth, "#e6ddd1", 0.25),
            "acc": mix(accent, theme.BG, 0.18), "metal": mix(grey, "#b9c4cf", 0.42), "leather": mix(grey,
                "#a06c42", 0.5),
            "bone": mix("#cfc3ae", theme.BG, 0.25), "skin": mix("#a98468", theme.BG, 0.3),
            "void": "#2b2522" if theme.LIGHT else theme.BG,
            "back": mix(theme.BG, theme.PANEL2, 0.6)}


def _cut(pts):
    """The part of a polygon left of the middle line."""
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        if x0 <= 100:
            out.append((x0, y0))
        if (x0 < 100) != (x1 < 100) and x0 != x1:
            out.append((100, y0 + (y1 - y0) * (100 - x0) / float(x1 - x0)))
    return out


def layers(first, second=None):
    """Everything to paint for one archetype, or for the halves of two ('hunter', 'medic'), bottom to top."""
    out = []
    for name, right in ((first, False),) + (((second, True),) if second else ()):
        colors = _palette(name)
        for pts, color, smooth in FIGURES.get(name, _wanderer)():
            pts = shapes.curve(pts, 5) if smooth else list(pts)
            if second:
                pts = _cut(pts)
                if len(pts) < 3:
                    continue
                if right:
                    pts = _flip(pts)
            out.append((pts, colors[color], 1))
    return out


def photo(widget, height, first, second=None):
    """PhotoImage of the figure, about `height` pixels high (rendered once per size and colours)."""
    root = widget._root()
    h = max(120, int(height) // 24 * 24)
    cache = root.__dict__.setdefault("_figures", {})
    key = (h, theme.BG, first, second)
    if key not in cache:
        if len(cache) > 12:
            cache.clear()
        s = h / 400.0
        cache[key] = tk.PhotoImage(master=root, data=shapes.picture(h // 2, h, [
            ([(x * s, (y + 4) * s) for x, y in pts], color, a) for pts, color, a in layers(first, second)]))
    return cache[key]
