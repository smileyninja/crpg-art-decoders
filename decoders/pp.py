"""PowerPacker (PP20) decrunch. data = efficiency[4] + packed + trailer[4] (3-byte BE unpacked
length + skip-bits byte), as in libxmp ppdepack.c (bytes read backwards, LSB first). Returns bytes."""
import struct
def depack(data):
    eff = data[:4]
    out_len = int.from_bytes(data[-4:-1], 'big'); skip = data[-1]
    src = data[4:-4]
    pos = len(src); buf = 0; left = 0
    def bits(n):
        nonlocal pos, buf, left
        r = 0
        for _ in range(n):
            if left == 0:
                pos -= 1; buf = src[pos]; left = 8
            r = (r << 1) | (buf & 1); buf >>= 1; left -= 1
        return r
    out = bytearray(out_len); o = out_len
    bits(skip)
    while o > 0:
        if not bits(1):
            todo = 1
            while True:
                x = bits(2); todo += x
                if x != 3: break
            for _ in range(todo):
                o -= 1; out[o] = bits(8)
            if o <= 0: break
        x = bits(2); offbits = eff[x]; todo = x + 2
        if x == 3:
            if bits(1) == 0: offbits = 7
            off = bits(offbits)
            while True:
                y = bits(3); todo += y
                if y != 7: break
        else:
            off = bits(offbits)
        for _ in range(todo):
            o -= 1; out[o] = out[o + off + 1]
    return bytes(out)
