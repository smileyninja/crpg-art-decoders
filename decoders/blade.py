"""Realms of Arkania 1 (Blade of Destiny) BLADE.DAT: u32 offset table (entries = first offset/4);
names come from the list in BLADEM.EXE (starts 'PLAYM_UK', ends before '*.*'; names.txt).
usage: blade.py ROA1_DIR OUTDIR"""
import os, struct, sys
src, out = sys.argv[1], sys.argv[2]
names = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'names.txt')).read().split()
b = open(os.path.join(src, 'BLADE.DAT'), 'rb').read()
n = struct.unpack_from('<I', b, 0)[0] // 4
offs = list(struct.unpack_from('<%dI' % n, b, 0))
os.makedirs(out, exist_ok=True)
for i in range(min(n - 1, len(names))):
    a, z = offs[i], offs[i + 1]
    if z < a: z = len(b)
    open(os.path.join(out, f'{i:03d}_{names[i]}'), 'wb').write(b[a:z])
