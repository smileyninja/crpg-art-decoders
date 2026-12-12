"""Dungeons of Dredmor .spr: 'SPR', u16 frames, u16 w, u16 h; per frame: u16 delay ms,
768-byte RGB palette, w*h 8-bit pixels. Palette index 0 = transparent (to check)."""
import struct
from PIL import Image
def load(path):
    d = open(path, 'rb').read(); assert d[:3] == b'SPR'
    n, w, h = struct.unpack_from('<HHH', d, 3); p = 9; out = []
    for _ in range(n):
        ms = struct.unpack_from('<H', d, p)[0]; pal = d[p+2:p+770]; px = d[p+770:p+770+w*h]; p += 770 + w*h
        im = Image.frombytes('P', (w, h), px); im.putpalette(pal); im.info['transparency'] = 0; out.append((im, ms))
    assert p == len(d), (p, len(d))
    return out
