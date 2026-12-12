"""Sir-Tech SLF archives (Wizardry 8, Jagged Alliance 2): list / extract.
Layout (JA2 Stracciatella LibraryDataBase): 532-byte header = name[256] path[256] u32 count, u32 used,
u16 sort, u16 version, u8 subdirs, pad; data; directory at the end, count x 280-byte entries =
name[256] u32 offset u32 length u8 state u8 pad FILETIME u16 pad.
usage: slf.py FILE.SLF [list|extract OUTDIR [glob]]"""
import fnmatch, os, struct, sys

def entries(path):
    with open(path, 'rb') as f:
        hdr = f.read(532)
        count = struct.unpack_from('<I', hdr, 512)[0]
        f.seek(-count * 280, 2)
        d = f.read(count * 280)
    for i in range(count):
        e = d[i * 280:(i + 1) * 280]
        name = e[:256].split(b'\0')[0].decode('latin-1').replace('\\', '/')
        off, ln, state = struct.unpack_from('<IIB', e, 256)
        if state == 0: yield name, off, ln

if __name__ == '__main__':
    src, cmd = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else 'list')
    if cmd == 'list':
        for n, o, l in entries(src): print(l, n)
    else:
        out, pat = sys.argv[3], (sys.argv[4] if len(sys.argv) > 4 else '*')
        with open(src, 'rb') as f:
            for n, o, l in entries(src):
                if not fnmatch.fnmatch(n.lower(), pat.lower()): continue
                p = os.path.join(out, n); os.makedirs(os.path.dirname(p), exist_ok=True)
                f.seek(o); open(p, 'wb').write(f.read(l))
