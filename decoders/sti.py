"""Sir-Tech STCI (.STI) images, 16-bit RGB565 uncompressed variant (Wizardry 8 portraits).
Header 64 bytes: 'STCI', u32 orig size, u32 stored size, u32 transparent, u32 flags (4 = RGB),
u16 height, u16 width, masks R/G/B/A u32 x4, depth bytes..."""
import struct
from PIL import Image
def load(path):
    d = open(path, 'rb').read()
    assert d[:4] == b'STCI'
    flags = struct.unpack_from('<I', d, 16)[0]
    h, w = struct.unpack_from('<HH', d, 20)
    if not flags & 4: raise ValueError('not 16-bit RGB STI (flags %x)' % flags)
    px = struct.unpack_from('<%dH' % (w * h), d, 64)
    im = Image.new('RGB', (w, h))
    im.putdata([(((p >> 11) & 31) * 255 // 31, ((p >> 5) & 63) * 255 // 63, (p & 31) * 255 // 31) for p in px])
    return im

def load_indexed(path):
    """8-bit STCI (flags 0x28 INDEXED|ETRLE): palette + N sub-images -> list of (x, y, RGBA image)."""
    d = open(path, 'rb').read()
    ncol, nsub = struct.unpack_from('<IH', d, 24)
    p = 64
    pal = d[p:p + ncol * 3]; p += ncol * 3
    subs = []
    for i in range(nsub):
        off, size, x, y, h, w = struct.unpack_from('<IIhhHH', d, p); p += 16
        subs.append((off, size, x, y, h, w))
    base = p
    out = []
    for off, size, x, y, h, w in subs:
        src = d[base + off: base + off + size]
        im = Image.new('RGBA', (w, h)); px = im.load()
        i = 0
        for row in range(h):
            col = 0
            while i < len(src):
                b = src[i]; i += 1
                if b == 0: break
                if b & 0x80: col += b & 0x7f
                else:
                    for k in range(b):
                        c = src[i + k]
                        if col < w: px[col, row] = (pal[c*3], pal[c*3+1], pal[c*3+2], 255)
                        col += 1
                    i += b
        out.append((x, y, im))
    return out
