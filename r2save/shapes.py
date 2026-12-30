"""Small anti-aliased images for the theme (rounded boxes, check marks, chevrons), drawn in pure Python.

ttk's own elements only have square corners. Instead of shipping a PNG for every colour and display scaling, the few
shapes the theme needs are rendered at startup as in-memory PNGs, so there is no extra dependency and no extra file."""
import base64
import math
import struct
import zlib


def _rgb(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def _png(w, h, px):
    """PNG (base64, as tk.PhotoImage takes it) of a list of (r, g, b, a) pixels."""
    return _png_rows(w, h, [b"".join(bytes(p) for p in px[y * w:(y + 1) * w]) for y in range(h)])


def _png_rows(w, h, rows):
    """The same from ready rows of RGBA bytes."""
    raw = b"".join(b"\0" + r for r in rows)

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    return base64.b64encode(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
                            + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def _cover(d):
    """Share of a pixel covered by a shape whose edge is `d` px away (negative = inside)."""
    return min(1.0, max(0.0, 0.5 - d))


def _seg(px, py, a, b):
    """Distance from a point to the segment a-b."""
    vx, vy = b[0] - a[0], b[1] - a[1]
    t = ((px - a[0]) * vx + (py - a[1]) * vy) / float(vx * vx + vy * vy)
    t = min(1.0, max(0.0, t))
    return math.hypot(px - a[0] - t * vx, py - a[1] - t * vy)


def _over(dst, color, a):
    """Paint `color` with opacity `a` over an (r, g, b, a) pixel (alpha 0..255)."""
    if a <= 0:
        return dst
    da = dst[3] / 255.0
    oa = a + da * (1 - a)
    return tuple(int(round((c * a + d * da * (1 - a)) / oa)) for c, d in zip(color, dst)) + (int(round(oa * 255)),)


def panel(w, h, radius, fill, border=None, line=1.0):
    """Rounded rectangle for a stretched ttk element. Only the corners are computed, the middle is repeated, so a
    large one costs no more than a small one. Large matters: ttk fills an element by tiling the middle of its
    image, and every tile is a slow blend of its own on Windows."""
    c = int(math.ceil(radius)) + 1                      # corner size
    n = 2 * c + 1                                       # corners and one middle row / column
    px = _box_pixels(n, n, radius, fill, border, line)
    rows = []
    for y in range(n):
        r = [bytes(p) for p in px[y * n:(y + 1) * n]]
        rows.append(b"".join(r[:c]) + r[c] * (w - 2 * c) + b"".join(r[c + 1:]))
    return _png_rows(w, h, rows[:c] + [rows[c]] * (h - 2 * c) + rows[c + 1:])


def box(w, h, radius, fill, border=None, line=1.0, stroke=None, stroke_color=None, stroke_width=1.6, dot=None,
        gap=0):
    """Rounded rectangle on a transparent background. `stroke`: polyline points drawn on top (check mark, chevron);
    `dot`: (radius, colour) of a filled circle in the middle (radio button). fill=None leaves only the strokes.
    `gap`: empty pixels added on the right (space between an indicator and its label)."""
    return _png(w + gap, h, _box_pixels(w, h, radius, fill, border, line, stroke, stroke_color, stroke_width, dot,
                                        gap))


def _box_pixels(w, h, radius, fill, border=None, line=1.0, stroke=None, stroke_color=None, stroke_width=1.6,
                dot=None, gap=0):
    fc = _rgb(fill) if fill else None
    bc = _rgb(border) if border else fc
    sc = _rgb(stroke_color) if stroke_color else None
    out = []
    for y in range(h):
        for x in range(w):
            px, py = x + 0.5, y + 0.5
            p = (0, 0, 0, 0)
            if fc is not None:
                qx = abs(px - w / 2.0) - (w / 2.0 - radius)
                qy = abs(py - h / 2.0) - (h / 2.0 - radius)
                d = math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - radius
                p = _over(p, bc, _cover(d))
                p = _over(p, fc, _cover(d + line)) if border else p
            if dot is not None:
                p = _over(p, _rgb(dot[1]), _cover(math.hypot(px - w / 2.0, py - h / 2.0) - dot[0]))
            if stroke:
                d = min(_seg(px, py, a, b) for a, b in zip(stroke, stroke[1:])) - stroke_width / 2.0
                p = _over(p, sc, _cover(d))
            out.append(p)
        out.extend([(0, 0, 0, 0)] * gap)
    return out


def strokes(size, lines, color, width):
    """Polylines drawn with a round pen on a transparent square."""
    c, half = _rgb(color), width / 2.0
    segs = [(a, b) for ln in lines for a, b in zip(ln, ln[1:]) if a != b]
    alpha = [0.0] * (size * size)
    for a, b in segs:                     # only the pixels around each segment
        x0, x1 = sorted((a[0], b[0]))
        y0, y1 = sorted((a[1], b[1]))
        for y in range(max(0, int(y0 - half - 1)), min(size, int(y1 + half + 2))):
            for x in range(max(0, int(x0 - half - 1)), min(size, int(x1 + half + 2))):
                v = _cover(_seg(x + 0.5, y + 0.5, a, b) - half)
                if v > alpha[y * size + x]:
                    alpha[y * size + x] = v
    return _png(size, size, [c + (int(round(255 * v)),) for v in alpha])


def flake(size, color):
    """A six-armed snow crystal."""
    m, r = size / 2.0, size / 2.0 - 0.5
    segs = []
    for i in range(6):
        a = math.radians(60 * i + 30)
        ex, ey = m + r * math.cos(a), m + r * math.sin(a)
        segs.append(((m, m), (ex, ey)))
        bx, by = m + r * 0.55 * math.cos(a), m + r * 0.55 * math.sin(a)
        for side in (-50, 50):
            b = a + math.radians(side)
            segs.append(((bx, by), (bx + r * 0.36 * math.cos(b), by + r * 0.36 * math.sin(b))))
    c, half = _rgb(color), max(0.45, size / 26.0)
    return _png(size, size, [c + (int(round(255 * _cover(min(_seg(x + 0.5, y + 0.5, p, q) for p, q in segs) - half))),)
                             for y in range(size) for x in range(size)])


def curve(points, n=6):
    """A closed smooth line through the points (Catmull-Rom)."""
    out, m = [], len(points)
    for i in range(m):
        p0, p1, p2, p3 = (points[(i + d) % m] for d in (-1, 0, 1, 2))
        for s in range(n):
            u = s / float(n)
            out.append(tuple(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u
                                    + (3 * b - a - 3 * c + d) * u ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    return out


def picture(w, h, layers):
    """Filled polygons painted over each other: [(points, "#rrggbb", opacity)], on a transparent background."""
    sub = 4
    buf = [[0.0, 0.0, 0.0, 0.0] for _ in range(w * h)]           # premultiplied r, g, b, alpha
    for points, color, opacity in layers:
        r, g, b = _rgb(color)
        edges = [(p, q) if p[1] < q[1] else (q, p) for p, q in zip(points, points[1:] + points[:1]) if p[1] != q[1]]
        top, bottom = min(p[1] for p in points), max(p[1] for p in points)
        for y in range(max(0, int(top)), min(h, int(bottom) + 1)):
            row = {}
            for k in range(sub):
                sy = y + (k + 0.5) / sub
                xs = sorted(p[0] + (q[0] - p[0]) * (sy - p[1]) / (q[1] - p[1]) for p, q in edges if p[1] <= sy < q[1])
                for a, z in zip(xs[::2], xs[1::2]):
                    a, z = max(0.0, a), min(float(w), z)
                    for x in range(int(a), min(w, int(z) + 1)):
                        c = min(z, x + 1) - max(a, x)
                        if c > 0:
                            row[x] = row.get(x, 0.0) + c / sub
            for x, c in row.items():
                a = min(1.0, c) * opacity
                p = buf[y * w + x]
                p[:] = (r * a + p[0] * (1 - a), g * a + p[1] * (1 - a), b * a + p[2] * (1 - a), a + p[3] * (1 - a))
    px = [tuple(int(round(v / p[3])) for v in p[:3]) + (int(round(255 * p[3])),) if p[3] > 0.002 else (0, 0, 0, 0)
          for p in buf]
    return _png(w, h, px)


def read_png(path):
    """(width, height, rows of (r, g, b, a)) of an 8-bit RGBA picture of this program."""
    with open(path, "rb") as f:
        data = f.read()
    at, w, h, body = 8, 0, 0, b""
    while at < len(data):
        n, tag = struct.unpack(">I4s", data[at:at + 8])
        part = data[at + 8:at + 8 + n]
        if tag == b"IHDR":
            w, h, bits, kind, _, _, lace = struct.unpack(">IIBBBBB", part)
            if (bits, kind, lace) != (8, 6, 0):
                raise ValueError("not an 8-bit RGBA picture")
        elif tag == b"IDAT":
            body += part
        at += 12 + n
    raw, step, prev, rows = zlib.decompress(body), w * 4, bytearray(w * 4), []
    for y in range(h):
        how = raw[y * (step + 1)]
        line = bytearray(raw[y * (step + 1) + 1:(y + 1) * (step + 1)])
        for x in range(step):
            a, b, c = line[x - 4] if x > 3 else 0, prev[x], prev[x - 4] if x > 3 else 0
            if how == 4:
                p = a + b - c
                near = min((abs(p - a), 0, a), (abs(p - b), 1, b), (abs(p - c), 2, c))[2]
            else:
                near = (0, a, b, (a + b) // 2)[how]
            line[x] = (line[x] + near) & 255
        rows.append([tuple(line[i:i + 4]) for i in range(0, step, 4)])
        prev = line
    return w, h, rows


def _shares(n, m):
    """For each of m pixels: [(source pixel, share)] of the n it covers."""
    out = []
    for i in range(m):
        a, b = i * n / float(m), (i + 1) * n / float(m)
        out.append([(j, (min(b, j + 1) - max(a, j)) / (b - a)) for j in range(int(a), min(n, int(math.ceil(b))))])
    return out


def scaled(picture_, w, h):
    """PNG of a picture of read_png() made smaller; `w` and `h` need not keep its proportions. The size of the
    result is h x h with the picture in its middle, so that one that turns stays in its place."""
    sw, sh, rows = picture_
    across, down = _shares(sw, w), _shares(sh, h)

    def add(pixels):
        a = sum(p[3] * k for p, k in pixels)
        return tuple(sum(p[c] * p[3] * k for p, k in pixels) / a if a else 0 for c in range(3)) + (a,)
    thin = [[add([(row[j], k) for j, k in part]) for part in across] for row in rows]
    left = (h - w) // 2
    px = []
    for part in down:
        line = [add([(thin[j][x], k) for j, k in part]) for x in range(w)]
        px += [(0, 0, 0, 0)] * left + [tuple(int(round(v)) for v in p) for p in line] + [(0, 0, 0, 0)] * (h - w - left)
    return _png(h, h, px)
