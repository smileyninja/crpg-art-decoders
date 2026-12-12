"""Unpack a Microsoft EXEPACK'd DOS .EXE load image (for disassembly).
usage: unexepack.py IN.EXE OUT.img  -> raw unpacked load image + OUT.img.relocs (seg:off list)."""
import sys, struct
d = open(sys.argv[1], 'rb').read()
h = struct.unpack_from('<14H', d, 0); img = d[h[4] * 16:]
cs, ip = h[11], h[10]; st = cs * 16
rip, rcs, mstart, xsize, rsp, rss, dlen = struct.unpack_from('<7H', img, st)
skip = 1
if img[st + 14:st + 16] == b'RB': pass
elif img[st + 16:st + 18] == b'RB': skip = struct.unpack_from('<H', img, st + 14)[0]
packed = bytearray(img[:st]); out = bytearray(dlen * 16)
i = len(packed) - 1
while packed[i] == 0xff: i -= 1
dst = len(out)
while True:
    cmd = packed[i]; i -= 1
    ln = packed[i - 1] | packed[i] << 8; i -= 2
    if cmd & 0xfe == 0xb0:
        v = packed[i]; i -= 1; dst -= ln; out[dst:dst + ln] = bytes([v]) * ln
    elif cmd & 0xfe == 0xb2:
        dst -= ln; out[dst:dst + ln] = packed[i - ln + 1:i + 1]; i -= ln
    else: raise SystemExit('bad cmd %x at %x' % (cmd, i))
    if cmd & 1: break
out[:i + 1] = packed[:i + 1]
# relocation table: 16 x (count, offsets...) after the stub's message
p = img.index(b'Packed file is corrupt', st) + len(b'Packed file is corrupt')
rel = []
for seg in range(16):
    n, = struct.unpack_from('<H', img, p); p += 2
    for _ in range(n):
        o, = struct.unpack_from('<H', img, p); p += 2; rel.append((seg * 0x1000, o))
open(sys.argv[2], 'wb').write(out)
open(sys.argv[2] + '.relocs', 'w').write('\n'.join('%04x:%04x' % r for r in rel))
print('unpacked', len(out), 'bytes; entry %04x:%04x ss:sp %04x:%04x; %d relocs' % (rcs, rip, rss, rsp, len(rel)))
