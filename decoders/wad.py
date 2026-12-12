"""Doom WAD reader: lumps, PLAYPAL, picture ('patch') format -> RGBA. Standard format (Doom wiki)."""
import struct
from PIL import Image
class Wad:
    def __init__(s, path):
        s.d = open(path, 'rb').read()
        n, off = struct.unpack_from('<II', s.d, 4)
        s.lumps = {}
        for i in range(n):
            o, sz, nm = struct.unpack_from('<II8s', s.d, off + 16 * i)
            s.lumps.setdefault(nm.split(b'\0')[0].decode(), (o, sz))
    def lump(s, name):
        o, sz = s.lumps[name]; return s.d[o:o + sz]
    def palette(s):
        p = s.lump('PLAYPAL')[:768]; return [tuple(p[i*3:i*3+3]) for i in range(256)]
    def patch(s, name, pal):
        d = s.lump(name); w, h, lo, to = struct.unpack_from('<HHhh', d, 0)
        cols = struct.unpack_from('<%dI' % w, d, 8)
        im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); px = im.load()
        for x, c in enumerate(cols):
            p = c
            while d[p] != 0xFF:
                top, ln = d[p], d[p + 1]
                for k in range(ln): px[x, top + k] = pal[d[p + 3 + k]] + (255,)
                p += ln + 4
        return im, lo, to
