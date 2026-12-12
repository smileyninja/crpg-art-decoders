"""MacPaint (PNTG): 512-byte header, then 720 rows x 72 bytes PackBits (576x720, 1 = black)."""
from PIL import Image
def decode(d, header=512):
    out = bytearray(); p = header
    while p < len(d) and len(out) < 72 * 720:
        c = d[p]; p += 1
        if c < 128: out += d[p:p + c + 1]; p += c + 1
        elif c > 128: out += bytes([d[p]]) * (257 - c); p += 1
    out = bytes(out[:72 * 720]).ljust(72 * 720, b'\0')
    return Image.frombytes('1', (576, 720), out).point(lambda v: 255 - v).convert('1')
