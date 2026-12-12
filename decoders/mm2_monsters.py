#!/usr/bin/env python3
"""Might and Magic II (DOS) monster pictures + animation patches from MONSTERS.16.

File: 75 x u32 LE offsets (0 = unused slot; 59 used, 58 decoded: slot 68 has another layout). Each entry:
    u16 LE unpacked size, u16 0, then LZW (LSB-first, 9..12-bit codes, 256 = clear,
    257 = end, first free code 258, width grows when the next code reaches 1 << bits).
Unpacked: u16 LE offset table (its first value = table size). Section 0 = a u16 list
(probably the animation script, not decoded). Section 1 = base picture, sections 2.. =
patches. Each picture: x, y, w, h-1 bytes, then run-length bytes: high nibble = run-1,
low nibble = EGA colour. Base = 84x87 at (0,0); colour 5 (magenta) = background.
Patches overlay the base independently (each one replaces a region of the base).

usage: mm2_monsters.py MONSTERS.16 OUT_DIR   -> mm2-NN.png (base) + mm2-NN.gif (animated)
"""
import os
import struct
import sys

from PIL import Image

EGA = [(0, 0, 0), (0, 0, 170), (0, 170, 0), (0, 170, 170), (170, 0, 0), (170, 0, 170), (170, 85, 0),
       (170, 170, 170), (85, 85, 85), (85, 85, 255), (85, 255, 85), (85, 255, 255), (255, 85, 85),
       (255, 85, 255), (255, 255, 85), (255, 255, 255)]
BACKGROUND = 5


def lzw(data, size):
    out = bytearray(); bits = 9; pos = 0; nxt = 258; prev = None
    dic = {i: bytes([i]) for i in range(256)}
    while len(out) < size:
        if (pos + bits + 7) >> 3 > len(data):
            break
        v = int.from_bytes(data[pos >> 3:(pos >> 3) + 3], 'little') >> (pos & 7) & ((1 << bits) - 1)
        pos += bits
        if v == 256:
            dic = {i: bytes([i]) for i in range(256)}; nxt = 258; bits = 9; prev = None; continue
        if v == 257:
            break
        s = dic[v] if v in dic else prev + prev[:1]  # KeyError here = not this format
        out += s
        if prev is not None:
            dic[nxt] = prev + s[:1]; nxt += 1
            if nxt >= (1 << bits) and bits < 12:
                bits += 1
        prev = s
    return bytes(out)


def picture(o, a):
    x, y, w, h = o[a:a + 4]; h += 1
    px = []; p = a + 4
    while len(px) < w * h:
        v = o[p]; px += [v & 15] * ((v >> 4) + 1); p += 1
    return x, y, w, h, px[:w * h]


def entries(data):
    """-> {slot: [base, patch, ...]} with each picture (x, y, w, h, pixels)."""
    offs = struct.unpack_from('<75I', data, 0)
    ends = sorted(set(o for o in offs if o) | {len(data)})
    res = {}
    for n, off in enumerate(offs):
        if not off:
            continue
        e = data[off:ends[ends.index(off) + 1]]
        o = lzw(e[4:], struct.unpack_from('<H', e, 0)[0])
        if o[0] < 4 or o[0] & 1:
            continue  # slot 68: different layout (table starts 03 00 14 00 ...), not decoded
        table = struct.unpack_from('<%dH' % (o[0] // 2), o, 0)
        res[n] = [picture(o, a) for a in table[1:]]
    return res


def to_image(pic, transparent=False):
    x, y, w, h, px = pic
    im = Image.new('RGBA', (w, h))
    im.putdata([(0, 0, 0, 0) if transparent and c == BACKGROUND else EGA[c] + (255,) for c in px])
    return im


def frames(pics):
    """Base, then the base with each patch applied: one frame per patch."""
    base = to_image(pics[0])
    out = [base]
    for p in pics[1:]:
        f = base.copy(); f.paste(to_image(p), (p[0], p[1])); out.append(f)
    return out


if __name__ == '__main__':
    src, out_dir = sys.argv[1], sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    for n, pics in entries(open(src, 'rb').read()).items():
        fr = frames(pics)
        fr[0].save(os.path.join(out_dir, 'mm2-%02d.png' % n))
        seq = fr + fr[-2:0:-1] if len(fr) > 2 else fr  # ping-pong until the script is decoded
        seq[0].save(os.path.join(out_dir, 'mm2-%02d.gif' % n), save_all=True, append_images=seq[1:],
                    duration=250, loop=0, disposal=1)
    print(len(os.listdir(out_dir)) // 2, 'monsters ->', out_dir)
