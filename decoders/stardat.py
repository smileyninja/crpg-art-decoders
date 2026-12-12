"""RoA2/RoA3 DAT archive (STAR.DAT): u32 count, count x 20-byte entries (name[14], u32 offset
relative to the end of the directory, u16 type), then data. usage: stardat.py FILE.DAT OUTDIR [names...]"""
import os, struct, sys
d = open(sys.argv[1], 'rb').read(); out = sys.argv[2]; want = set(a.upper() for a in sys.argv[3:])
n = struct.unpack_from('<I', d, 0)[0]; base = 4 + 20 * n
ents = []
for i in range(n):
    e = d[4 + 20 * i: 24 + 20 * i]
    ents.append((e[:14].split(b'\0')[0].decode('latin-1'), struct.unpack_from('<I', e, 14)[0], struct.unpack_from('<H', e, 18)[0]))
os.makedirs(out, exist_ok=True)
for i, (nm, o, t) in enumerate(ents):
    nxt = sorted(x[1] for x in ents if x[1] > o)
    z = base + (nxt[0] if nxt else len(d) - base)
    if want and nm.upper() not in want: continue
    open(os.path.join(out, nm), 'wb').write(d[base + o:z]); print(nm, t, z - base - o)
