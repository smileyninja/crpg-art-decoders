"""Amiga IFF ILBM reader (EA IFF 85): BMHD, CMAP, BODY (compression 0 or 1 = ByteRun1). Returns RGB image."""
import struct
from PIL import Image
def planar(body, w, h, nplanes, pal, masking=0):
    rb = ((w + 15) // 16) * 2; im = Image.new('P', (w, h)); px = im.load()
    stride = rb * (nplanes + (1 if masking == 1 else 0))
    for y in range(h):
        row = body[y * stride:(y + 1) * stride]
        for x in range(w):
            v = 0
            for p in range(nplanes):
                v |= ((row[p * rb + x // 8] >> (7 - x % 8)) & 1) << p
            px[x, y] = v
    im.putpalette(sum((list(c) for c in pal), []) + [0] * (768 - 3 * len(pal))); return im.convert('RGB')
def load(path):
    d = open(path, 'rb').read(); assert d[:4] == b'FORM' and d[8:12] == b'ILBM'
    p = 12; pal = []; body = None
    while p + 8 <= len(d):
        cid, ln = d[p:p + 4], struct.unpack_from('>I', d, p + 4)[0]; c = d[p + 8:p + 8 + ln]; p += 8 + ln + (ln & 1)
        if cid == b'BMHD': w, h, _, _, npl, mask, comp = struct.unpack_from('>HHhhBBB', c, 0)
        elif cid == b'CMAP': pal = [tuple(c[i:i + 3]) for i in range(0, len(c) - 2, 3)]
        elif cid == b'BODY': body = c
    if comp == 1:
        out = bytearray(); i = 0
        while i < len(body):
            n = body[i]; i += 1
            if n < 128: out += body[i:i + n + 1]; i += n + 1
            elif n > 128: out += bytes([body[i]]) * (257 - n); i += 1
        body = bytes(out)
    return planar(body, w, h, npl, pal, mask)
