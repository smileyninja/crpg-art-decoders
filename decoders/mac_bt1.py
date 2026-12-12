"""Bard's Tale I (Macintosh, 1988) pictures and title. Worked out 2026-12-08.
Archive: `bards_tale-macintosh.sit` (unar -k visible). Data/images = u32 BE offset table (63 entries),
each a BT Huffman chunk (same tree as DOS: leaf = bit 1 + 8-bit symbol; node = left, 1 skip bit, right)
-> u16 BE (unused here) + Mac PackBits -> 224x176 1-bit picture (1 = black). The picture's frame starts
at the first all-black column in x 208..221 (default 216): crop there. The bytes after the picture are
animation data (NOT decoded).
Data/Start = one chunk -> PackBits -> 512x342 full Mac screen (the title).
usage: mac_bt1.py IMAGES_FILE START_FILE OUTDIR"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bt_bigpic
from PIL import Image

def unpackbits(s, p, n):
    out = bytearray()
    while p < len(s) and len(out) < n:
        c = s[p]; p += 1
        if c < 128: out += s[p:p + c + 1]; p += c + 1
        elif c > 128: out += bytes([s[p]]) * (257 - c); p += 1
    return bytes(out)

def bitmap(raw, w, h):
    return Image.frombytes('1', (w, h), raw[:w // 8 * h].ljust(w // 8 * h, b'\0')).point(lambda v: 255 - v).convert('1')

def pictures(d):
    n = struct.unpack_from('>I', d, 0)[0] // 4
    for o in struct.unpack_from('>%dI' % n, d, 0):
        if not 0 < o < len(d): continue
        u = bt_bigpic.chunk(d, o)[0]
        im = bitmap(unpackbits(u, 2, 28 * 176), 224, 176); px = im.load()
        edge = next((x for x in range(208, 222) if all(px[x, y] == 0 for y in range(176))), 216)
        yield im.crop((0, 0, edge, 176))

def title(d):
    return bitmap(unpackbits(bt_bigpic.chunk(d, 0)[0], 0, 64 * 342), 512, 342)

if __name__ == '__main__':
    imgs, start, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
    for i, im in enumerate(pictures(open(imgs, 'rb').read())): im.save(f'{out}/bt1mac-{i:02d}.png')
    title(open(start, 'rb').read()).save(f'{out}/title-512x342.png')
