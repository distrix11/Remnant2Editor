"""Pictures the logo is made of and smooth scrolling: python tests/logo_test.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from r2save import shapes, theme  # noqa: E402

pic = shapes.read_png(os.path.join(theme.ASSETS, "emblem_64.png"))
assert pic[:2] == (64, 64) and pic[2][32][32][3] == 255 and pic[2][0][0][3] == 0
import base64  # noqa: E402
import tempfile  # noqa: E402

for w in (2, 20, 54):
    with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as f:
        f.write(base64.b64decode(shapes.scaled(pic, w, 54)))
    ww, hh, rows = shapes.read_png(f.name)
    os.remove(f.name)
    assert (ww, hh) == (54, 54) and rows[27][27][3] > (200 if w > 2 else 60)     # solid in the middle
    wide = [x for x in range(54) if any(r[x][3] for r in rows)]
    assert wide and min(wide) >= (54 - w) // 2 and max(wide) < (54 - w) // 2 + w
print("logo OK")
