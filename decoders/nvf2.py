"""RoA2 NVF variant: u8 mode, u16 w, u16 h, u32 sizes[n] (n solved from file length), PP frames."""
import struct, sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import pp
def load(path):
    e = open(path, 'rb').read()
    mode, w, h = e[0], *struct.unpack_from('<HH', e, 1)
    for n in range(1, 2000):
        if 5 + 4 * n > len(e): break
        sizes = struct.unpack_from('<%dI' % n, e, 5)
        if 5 + 4 * n + sum(sizes) == len(e): break
    else: raise ValueError('count not found')
    p = 5 + 4 * n; frames = []
    for s in sizes:
        f = e[p:p + s]; p += s
        try: px = pp.depack(f[4:])
        except Exception: px = pp.depack(f)
        frames.append(px)
    return mode, w, h, frames
