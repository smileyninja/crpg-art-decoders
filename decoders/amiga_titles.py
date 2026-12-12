"""Amiga title screens: Bard's Tale I/II/III and Dragon Wars (all 320x200, 32 colours). Worked out 2026-12-08.
- BT1  (disk root `title`, IPF -> ipf2adf -> xdftool): BT Huffman chunk -> BT1 RLE over the WHOLE output
       (0x80|n = n literals, else n x next byte) -> 40064 bytes = 32 x u16 BE 0RGB + 5 whole bitplanes.
- BT2  (Harddisk/BT2/title): BT Huffman chunk -> 40064 bytes, same layout, no RLE.
- BT3  (Harddisk/Thief/title, titlescreen): plain IFF ILBM (ilbm.load); `titlescreen` has no logo.
- DW   (Harddisk/DragonWars/title.pic): Dragon Wars Huffman with the u16 size BIG-endian
       -> 40076 bytes = 64-byte palette + 12-byte header (014000c8002800c805000000 = 320,200,40,200,5,0)
       + 5 whole bitplanes.
usage: amiga_titles.py {bt1|bt2|bt3|dw} FILE OUT.png"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bt_bigpic, ilbm

def _pal(b):
    return [(((v >> 8) & 15) * 17, ((v >> 4) & 15) * 17, (v & 15) * 17) for v in struct.unpack_from('>32H', b, 0)]

def _planes(b, np=5, w=320, h=200):
    """whole bitplanes -> row-interleaved, as ilbm.planar wants"""
    rb = w // 8; ps = rb * h
    return b''.join(b[p * ps + y * rb:p * ps + y * rb + rb] for y in range(h) for p in range(np))

def bt1_rle(u):
    out = bytearray(); i = 0
    while i < len(u):
        c = u[i]; i += 1
        if c & 0x80: n = c & 0x7f; out += u[i:i + n]; i += n
        elif i < len(u): out += bytes([u[i]]) * c; i += 1
    return bytes(out)

def decode(kind, data):
    if kind == 'bt3': return None
    if kind in ('bt1', 'bt2'):
        u = bt_bigpic.chunk(data, 0)[0]
        if kind == 'bt1': u = bt1_rle(u)
        return ilbm.planar(_planes(u[64:64 + 40000]), 320, 200, 5, _pal(u))
    if kind == 'dw':
        import dw_monsters
        u = dw_monsters.huffman(data[1::-1] + data[2:])
        return ilbm.planar(_planes(u[76:76 + 40000]), 320, 200, 5, _pal(u))

if __name__ == '__main__':
    kind, src, out = sys.argv[1:4]
    im = ilbm.load(src) if kind == 'bt3' else decode(kind, open(src, 'rb').read())
    im.save(out)
