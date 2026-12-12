"""Macintosh File System (MFS, 400K disks) reader - Inside Macintosh II, File Manager / MFS layout.
load(img) -> {name: (type, creator, data_fork, resource_fork)}; DiskCopy 4.2 images (84-byte header) ok."""
import struct
def load(path):
    d = open(path, 'rb').read()
    if d[0x454:0x456] == b'\xd2\xd7': d = d[84:]            # DiskCopy 4.2 header
    assert d[1024:1026] == b'\xd2\xd7', 'not MFS'
    m = d[1024:]
    nfiles, dirst, dirlen, nblk, blksz, _, alst = struct.unpack_from('>HHHHIIH', m, 12)
    bmap = m[64:64 + (nblk * 12 + 7) // 8]
    def nxt(n):
        i = n - 2; bit = i * 12; b = bmap[bit // 8: bit // 8 + 2]; v = b[0] << 8 | b[1]
        return (v >> 4) if bit % 8 == 0 else v & 0xFFF
    def fork(start, ln):
        out = bytearray(); n = start
        while n > 1 and len(out) < ln:
            o = alst * 512 + (n - 2) * blksz; out += d[o:o + blksz]; n = nxt(n)
        return bytes(out[:ln])
    files = {}
    for b in range(dirlen):
        blk = d[(dirst + b) * 512:(dirst + b + 1) * 512]; p = 0
        while p < 510 and blk[p] & 0x80:
            typ, cre = blk[p + 2:p + 6].decode('mac_roman'), blk[p + 6:p + 10].decode('mac_roman')
            stb, lg = struct.unpack_from('>HI', blk, p + 22); rstb, rlg = struct.unpack_from('>HI', blk, p + 32)
            nl = blk[p + 50]; name = blk[p + 51:p + 51 + nl].decode('mac_roman')
            files[name] = (typ, cre, fork(stb, lg), fork(rstb, rlg))
            p += 51 + nl; p += p & 1
    return files
