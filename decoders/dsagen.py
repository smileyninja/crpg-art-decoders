"""RoA1 DSAGEN.DAT (character generator archive): directory of 16-byte entries
(name[12] NUL-padded, u32 offset) until the first data offset. usage: dsagen.py DSAGEN.DAT OUTDIR"""
import os, struct, sys
d = open(sys.argv[1], 'rb').read(); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
ents = []; p = 0
while True:
    name = d[p:p + 12].split(b'\0')[0].decode('latin-1'); off = struct.unpack_from('<I', d, p + 12)[0]
    if not name or (ents and p >= ents[0][1]): break
    ents.append((name, off)); p += 16
for i, (n, o) in enumerate(ents):
    z = ents[i + 1][1] if i + 1 < len(ents) else len(d)
    open(os.path.join(out, n), 'wb').write(d[o:z])
    print(n, o, z - o)
