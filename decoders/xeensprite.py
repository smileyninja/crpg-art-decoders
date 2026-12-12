#!/usr/bin/env python3
"""Licence: GPL-3.0-or-later (this file only), as a port of ScummVM code (https://www.scummvm.org).
Not covered by the repository's MIT licence.

Xeen sprite decoder (port of ScummVM engines/mm/shared/xeen/sprites.cpp drawSprite, unscaled,
unflipped). Used to test whether MM3 sprites use the Xeen sprite format.

decode_file(bytes) -> list of frames; each frame = (w, h, pixels[h][w] with -1 = transparent)
Raises ValueError on any structural mismatch (ScummVM asserts byteCount == lineLength).
"""
import struct, zlib, sys

PATTERN_STEPS = [0, 1, 1, 1, 2, 2, 3, 3, 0, -1, -1, -1, -2, -2, -3, -3]


def decode_cell(data, offset, canvas, mm3=False):
    xo, width, yo, height = struct.unpack_from('<4H', data, offset)
    p = offset + 8
    y = yo
    ycount = height
    while ycount > 0:
        line_len = data[p]; p += 1
        if line_len == 0:
            nlines = data[p]; p += 1
            y += nlines + 1
            ycount -= nlines + 1
            continue
        start = p
        x = data[p]; p += 1
        line = {}
        bc = 1
        while bc < line_len:
            op = data[p]; p += 1; bc += 1
            ln = op & 0x1f
            cmd = (op & 0xe0) >> 5
            if cmd in (0, 1):
                for _ in range(op + 1):
                    line[x] = data[p]; p += 1; bc += 1; x += 1
            elif cmd == 2:
                v = data[p]; p += 1; bc += 1
                for _ in range(ln + 3):
                    line[x] = v; x += 1
            elif cmd == 3:
                back = struct.unpack_from('<H', data, p)[0]; p += 2; bc += 2
                src = p - back
                if src < 0:
                    raise ValueError('stream copy before start')
                for i in range(ln + 4):
                    line[x] = data[src + i]; x += 1
            elif cmd == 4:
                a, b = data[p], data[p + 1]; p += 2; bc += 2
                for _ in range(ln + 2):
                    line[x] = a; x += 1
                    line[x] = b; x += 1
            elif cmd == 5:
                x += ln + 1
            else:
                ln = op & 7
                c = (op >> 2) & 0x0e
                v = data[p]; p += 1; bc += 1
                for i in range(ln + 3):
                    line[x] = v & 0xff; x += 1
                    v += PATTERN_STEPS[c + (i % 2)]
        if bc != line_len + (1 if mm3 else 0):
            raise ValueError('line length mismatch at %d (%d != %d)' % (start, bc, line_len))
        for xx, v in line.items():
            canvas[(xx, y)] = v
        y += 1
        ycount -= 1
    return xo + width, yo + height


def decode_file(data, mm3=False):
    count = struct.unpack_from('<H', data, 0)[0]
    if count == 0 or 2 + count * 4 > len(data):
        raise ValueError('bad frame count')
    frames = []
    for i in range(count):
        o1, o2 = struct.unpack_from('<2H', data, 2 + i * 4)
        if o1 >= len(data) or o2 >= len(data):
            raise ValueError('frame offset out of range')
        canvas = {}
        w, h = decode_cell(data, o1, canvas, mm3)
        if o2:
            w2, h2 = decode_cell(data, o2, canvas, mm3)
            w, h = max(w, w2), max(h, h2)
        frames.append((w, h, canvas))
    return frames


def write_png(path, frames, palette=None, scale=2):
    """Lay frames side by side; palette = 768 bytes of 6-bit VGA RGB (or None for greyscale)."""
    W = sum(f[0] for f in frames) + 2 * (len(frames) - 1)
    H = max(f[1] for f in frames)
    img = [[(40, 0, 40)] * W for _ in range(H)]
    ox = 0
    for w, h, canvas in frames:
        for (x, y), v in canvas.items():
            if 0 <= x < w and 0 <= y < H:
                if palette:
                    r, g, b = (palette[v * 3 + k] * 255 // 63 for k in range(3))
                else:
                    r = g = b = v
                img[y][ox + x] = (r, g, b)
        ox += w + 2
    raw = b''.join(b'\0' + bytes(c for px in row for px2 in [px] * scale for c in px2)
                   for row in img for _ in range(scale))
    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', W * scale, H * scale, 8, 2, 0, 0, 0)) \
        + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')
    open(path, 'wb').write(png)
