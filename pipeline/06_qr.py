"""Encode a URL as a QR code (byte mode, ECC level M, versions 1-10, auto mask) with no dependencies.

Writes data/qr.svg (single <path>, viewBox in modules, no XML declaration, inline-able)
and data/qr.png (grayscale, 10 px per module). Both include a 4-module quiet zone.

Usage: python3 -I pipeline/06_qr.py [url] [name]   (name: output basename, default "qr" -> data/qr.svg, data/qr.png)
       (default url: https://laststop.shawngreco.dev)
"""
import os, struct, sys, zlib

URL = sys.argv[1] if len(sys.argv) > 1 else "https://laststop.shawngreco.dev"
NAME = sys.argv[2] if len(sys.argv) > 2 else "qr"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ECC level M, per version: (ec codewords/block, [(blocks, data codewords/block), ...])
M_TABLE = {1: (10, [(1, 16)]), 2: (16, [(1, 28)]), 3: (26, [(1, 44)]), 4: (18, [(2, 32)]),
           5: (24, [(2, 43)]), 6: (16, [(4, 27)]), 7: (18, [(4, 31)]), 8: (22, [(2, 38), (2, 39)]),
           9: (22, [(3, 36), (2, 37)]), 10: (26, [(4, 43), (1, 44)])}
ALIGN = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34], 7: [6, 22, 38],
         8: [6, 24, 42], 9: [6, 26, 46], 10: [6, 28, 50]}

# GF(256), primitive polynomial 0x11D
EXP, LOG = [0] * 512, [0] * 256
v = 1
for i in range(255):
    EXP[i], LOG[v] = v, i
    v <<= 1
    if v & 256:
        v ^= 0x11D
for i in range(255, 512):
    EXP[i] = EXP[i - 255]


def rs_remainder(data, n):
    gen = [1]
    for i in range(n):  # multiply by (x - a^i)
        nxt = gen + [0]
        for j, c in enumerate(gen):
            nxt[j + 1] ^= EXP[LOG[c] + i] if c else 0
        gen = nxt
    rem = [0] * n
    for b in data:
        f = b ^ rem[0]
        rem = rem[1:] + [0]
        if f:
            for j in range(n):
                rem[j] ^= EXP[LOG[gen[j + 1]] + LOG[f]] if gen[j + 1] else 0
    return rem


def codewords(payload):
    for ver in range(1, 11):
        ec, groups = M_TABLE[ver]
        cap = sum(n * d for n, d in groups)
        cc = 8 if ver < 10 else 16
        if 4 + cc + 8 * len(payload) <= cap * 8:
            break
    else:
        sys.exit("URL too long for versions 1-10 at ECC M (max 213 bytes)")
    bits = "0100" + format(len(payload), "0%db" % cc) + "".join(format(b, "08b") for b in payload)
    bits += "0" * min(4, cap * 8 - len(bits))
    bits += "0" * (-len(bits) % 8)
    data = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    data += [[0xEC, 0x11][i % 2] for i in range(cap - len(data))]
    blocks, pos = [], 0
    for n, d in groups:
        for _ in range(n):
            blocks.append(data[pos:pos + d])
            pos += d
    eccs = [rs_remainder(b, ec) for b in blocks]
    out = []
    for i in range(max(len(b) for b in blocks)):
        out += [b[i] for b in blocks if i < len(b)]
    for i in range(ec):
        out += [e[i] for e in eccs]
    return ver, out


def bch(val, poly, degree):  # append BCH remainder of val with generator poly
    rem = val
    for _ in range(degree):
        rem = (rem << 1) ^ ((rem >> (degree - 1)) * poly)
    return rem & ((1 << degree) - 1)


def build(ver, cw):
    size = 17 + 4 * ver
    mod = [[False] * size for _ in range(size)]
    fn = [[False] * size for _ in range(size)]

    def put(x, y, dark):
        mod[y][x] = dark
        fn[y][x] = True

    for i in range(size):  # timing
        put(6, i, i % 2 == 0)
        put(i, 6, i % 2 == 0)
    for cx, cy in ((3, 3), (size - 4, 3), (3, size - 4)):  # finders + separators
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                x, y = cx + dx, cy + dy
                if 0 <= x < size and 0 <= y < size:
                    d = max(abs(dx), abs(dy))
                    put(x, y, d not in (2, 4))
    pos = ALIGN[ver]
    for i, ax in enumerate(pos):
        for j, ay in enumerate(pos):
            if (i, j) in ((0, 0), (0, len(pos) - 1), (len(pos) - 1, 0)):
                continue
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    put(ax + dx, ay + dy, max(abs(dx), abs(dy)) != 1)

    def format_bits(mask):
        bits = ((0b00 << 3 | mask) << 10 | bch(0b00 << 3 | mask, 0x537, 10)) ^ 0x5412  # M = 00
        for i in range(6):
            put(8, i, bits >> i & 1)
        put(8, 7, bits >> 6 & 1)
        put(8, 8, bits >> 7 & 1)
        put(7, 8, bits >> 8 & 1)
        for i in range(9, 15):
            put(14 - i, 8, bits >> i & 1)
        for i in range(8):
            put(size - 1 - i, 8, bits >> i & 1)
        for i in range(8, 15):
            put(8, size - 15 + i, bits >> i & 1)
        put(8, size - 8, True)

    format_bits(0)  # reserve areas
    if ver >= 7:
        vb = ver << 12 | bch(ver, 0x1F25, 12)
        for i in range(18):
            put(size - 11 + i % 3, i // 3, vb >> i & 1)
            put(i // 3, size - 11 + i % 3, vb >> i & 1)
    i = 0
    for right in range(size - 1, 0, -2):
        right = 5 if right == 6 else right
        for vert in range(size):
            for j in (0, 1):
                x = right - j
                y = size - 1 - vert if (right + 1) & 2 == 0 else vert
                if not fn[y][x]:
                    mod[y][x] = i < len(cw) * 8 and bool(cw[i >> 3] >> (7 - i & 7) & 1)
                    i += 1
    return size, mod, fn, format_bits


MASKS = [lambda x, y: (x + y) % 2 == 0, lambda x, y: y % 2 == 0, lambda x, y: x % 3 == 0,
         lambda x, y: (x + y) % 3 == 0, lambda x, y: (x // 3 + y // 3) % 2 == 0,
         lambda x, y: x * y % 2 + x * y % 3 == 0, lambda x, y: (x * y % 2 + x * y % 3) % 2 == 0,
         lambda x, y: ((x + y) % 2 + x * y % 3) % 2 == 0]
P1, P2 = [1, 0, 1, 1, 1, 0, 1, 0, 0, 0, 0], [0, 0, 0, 0, 1, 0, 1, 1, 1, 0, 1]


def penalty(g):
    n, p = len(g), 0
    for lines in (g, [list(c) for c in zip(*g)]):
        for row in lines:
            run = 1
            for a, b in zip(row, row[1:]):
                run = run + 1 if a == b else 1
                if run == 5:
                    p += 3
                elif run > 5:
                    p += 1
            r = [int(c) for c in row]
            p += 40 * sum(r[i:i + 11] in (P1, P2) for i in range(n - 10))
    for y in range(n - 1):
        for x in range(n - 1):
            if g[y][x] == g[y][x + 1] == g[y + 1][x] == g[y + 1][x + 1]:
                p += 3
    dark = sum(map(sum, g))
    return p + 10 * ((abs(dark * 20 - n * n * 10) + n * n - 1) // (n * n) - 1)


ver, cw = codewords(URL.encode("utf-8"))
size, mod, fn, set_format = build(ver, cw)
best = None
for m, f in enumerate(MASKS):
    g = [[mod[y][x] ^ (not fn[y][x] and f(x, y)) for x in range(size)] for y in range(size)]
    pen = penalty(g)
    if best is None or pen < best[0]:
        best = (pen, m, g)
_, mask, grid = best
mod[:] = grid
set_format(mask)  # draws into `mod` (the closure's own array is the same object)
grid = mod

Q = 4
n = size + 2 * Q
path = ""
for y, row in enumerate(grid):
    x = 0
    while x < size:
        if row[x]:
            s = x
            while x < size and row[x]:
                x += 1
            path += "M%d %dh%dv1h-%dz" % (s + Q, y + Q, x - s, x - s)
        else:
            x += 1
svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" shape-rendering="crispEdges">'
       '<rect width="%d" height="%d" fill="#fff"/><path fill="#000" d="%s"/></svg>\n' % (n, n, n, n, path))
open(os.path.join(ROOT, "data", NAME + ".svg"), "w").write(svg)

S = 10
rows = b""
for y in range(n):
    line = bytes(0 if 0 <= x - Q < size and 0 <= y - Q < size and grid[y - Q][x - Q] else 255
                 for x in range(n) for _ in range(S))
    rows += (b"\x00" + line) * S


def chunk(t, d):
    return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))


png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", n * S, n * S, 8, 0, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))
open(os.path.join(ROOT, "data", NAME + ".png"), "wb").write(png)
print("%s: version %d (%dx%d), mask %d, %d bytes svg, %d bytes png" % (URL, ver, size, size, mask, len(svg), len(png)))
