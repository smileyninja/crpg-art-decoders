"""Minimal PICT v1 walker/renderer (Inside Macintosh: Imaging With QuickDraw, Appendix A).
Renders bitmap opcodes (0x90/0x91/0x98/0x99) onto a 1-bit canvas; reports anything else."""
import struct
from PIL import Image
FIXED = {0x00:0,0x02:8,0x03:2,0x04:1,0x05:2,0x06:4,0x07:4,0x08:2,0x09:8,0x0A:8,0x0B:4,0x0C:4,0x0D:2,
         0x0E:4,0x0F:4,0x10:8,0x11:1,0x20:8,0x21:4,0x22:6,0x23:2,0xA0:2}
for b, n in ((0x30,8),(0x40,8),(0x50,8),(0x60,12),(0x38,0),(0x48,0),(0x58,0),(0x68,4)):
    for k in range(5): FIXED[b+k] = n
def unpackbits(d, p, n):
    out = bytearray()
    while len(out) < n:
        c = d[p]; p += 1
        if c < 128: out += d[p:p+c+1]; p += c+1
        elif c > 128: out += bytes([d[p]]) * (257-c); p += 1
    return bytes(out[:n]), p
def render(d):
    top, left, bot, right = struct.unpack_from('>hhhh', d, 2)
    W, H = right-left, bot-top
    canvas = Image.new('1', (W, H), 1); ops = []; p = 10
    while p < len(d):
        op = d[p]; p += 1; ops.append(op)
        if op == 0xFF: break
        if op in FIXED: p += FIXED[op]
        elif op == 0x01 or (0x70 <= op <= 0x74) or (0x80 <= op <= 0x84): p += struct.unpack_from('>H', d, p)[0]
        elif op == 0x28: p += 4; p += 1 + d[p]
        elif op in (0x29, 0x2A): p += 1; p += 1 + d[p]
        elif op == 0x2B: p += 2; p += 1 + d[p]
        elif op == 0xA1: p += 2; p += 2 + struct.unpack_from('>H', d, p)[0]
        elif op in (0x90, 0x91, 0x98, 0x99):
            rb = struct.unpack_from('>H', d, p)[0] & 0x3FFF; bt, bl, bb, br = struct.unpack_from('>hhhh', d, p+2)
            st, sl, sb, sr = struct.unpack_from('>hhhh', d, p+10); dt, dl, db, dr = struct.unpack_from('>hhhh', d, p+18)
            p += 28
            if op in (0x91, 0x99): p += struct.unpack_from('>H', d, p)[0]
            rows = []
            for y in range(bb-bt):
                if op in (0x98, 0x99) and rb >= 8:
                    n = d[p] if rb <= 250 else struct.unpack_from('>H', d, p)[0]
                    q = p + (1 if rb <= 250 else 2); row, _ = unpackbits(d, q, rb); p = q + n
                else: row = d[p:p+rb]; p += rb
                rows.append(row)
            bm = Image.frombytes('1', (rb*8, bb-bt), b''.join(rows)).point(lambda v: 255-v)  # 1 = black in QD
            bm = bm.crop((sl-bl, st-bt, sr-bl, sb-bt)).resize((dr-dl, db-dt))
            canvas.paste(bm.convert('1'), (dl-left, dt-top))
        else:
            raise ValueError(f'unknown opcode {op:#x} at {p-1}')
    return canvas, ops
