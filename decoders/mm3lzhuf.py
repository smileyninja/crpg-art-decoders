#!/usr/bin/env python3
"""Decoder for compressed MM3.CC entries.

Found in out/MM3_unpacked.EXE (CC library, image ~0x12740-0x12a00): standard LZHUF
(Okumura/Yoshizaki 1988: N=4096, F=60, THRESHOLD=2, N_CHAR=314, T=627, MAX_FREQ=0x8000)
with a 4-byte entry header:
    byte 0,1 : ring-buffer fill byte (stored twice, written with rep stosw) - LZHUF uses ' '
    byte 2,3 : uncompressed size, BIG-endian (the code does xchg bh,bl)
then the LZHUF bitstream (MSB-first).
usage: mm3lzhuf.py <entry.bin> [out]
"""
import sys

N, F, THRESHOLD = 4096, 60, 2
N_CHAR = 256 - THRESHOLD + F
T = N_CHAR * 2 - 1
R = T - 1
MAX_FREQ = 0x8000

D_CODE, D_LEN = [], []
for upper, (length, count) in enumerate([(3, 1)] + [(4, 1)] * 3 + [(5, 1)] * 8 + [(6, 1)] * 12 + [(7, 1)] * 24 + [(8, 1)] * 16):
    for _ in range(256 >> length):
        D_CODE.append(upper)
        D_LEN.append(length)
assert len(D_CODE) == 256


def decode(data, fill=None, size=None, header=True):
    if header:
        fill = data[0]
        size = (data[2] << 8) | data[3]
        data = data[4:]
    freq = [0] * (T + 1)
    prnt = [0] * (T + N_CHAR)
    son = [0] * T
    for i in range(N_CHAR):
        freq[i] = 1
        son[i] = i + T
        prnt[i + T] = i
    i, j = 0, N_CHAR
    while j <= R:
        freq[j] = freq[i] + freq[i + 1]
        son[j] = i
        prnt[i] = prnt[i + 1] = j
        i += 2
        j += 1
    freq[T] = 0xffff
    prnt[R] = 0

    pos = 0
    bitbuf = 0
    bitlen = 0
    n = len(data)

    def getbit():
        nonlocal pos, bitbuf, bitlen
        if bitlen == 0:
            bitbuf = data[pos] if pos < n else 0
            pos += 1
            bitlen = 8
        bitlen -= 1
        return (bitbuf >> bitlen) & 1

    def getbyte():
        v = 0
        for _ in range(8):
            v = (v << 1) | getbit()
        return v

    def reconst():
        j = 0
        for i in range(T):
            if son[i] >= T:
                freq[j] = (freq[i] + 1) // 2
                son[j] = son[i]
                j += 1
        i, j = 0, N_CHAR
        while j < T:
            k = i + 1
            f = freq[i] + freq[k]
            freq[j] = f
            k = j - 1
            while f < freq[k]:
                k -= 1
            k += 1
            freq[k + 1:j + 1] = freq[k:j]
            freq[k] = f
            son[k + 1:j + 1] = son[k:j]
            son[k] = i
            i += 2
            j += 1
        for i in range(T):
            k = son[i]
            if k >= T:
                prnt[k] = i
            else:
                prnt[k] = prnt[k + 1] = i

    def update(c):
        if freq[R] == MAX_FREQ:
            reconst()
        c = prnt[c + T]
        while True:
            freq[c] += 1
            k = freq[c]
            l = c + 1
            if k > freq[l]:
                l += 1
                while k > freq[l]:
                    l += 1
                l -= 1
                freq[c] = freq[l]
                freq[l] = k
                i = son[c]
                prnt[i] = l
                if i < T:
                    prnt[i + 1] = l
                j = son[l]
                son[l] = i
                prnt[j] = c
                if j < T:
                    prnt[j + 1] = c
                son[c] = j
                c = l
            c = prnt[c]
            if c == 0:
                break

    def decode_char():
        c = son[R]
        while c < T:
            c = son[c + getbit()]
        c -= T
        update(c)
        return c

    def decode_pos():
        i = getbyte()
        c = D_CODE[i] << 6
        j = D_LEN[i] - 2
        while j:
            i = (i << 1) + getbit()
            j -= 1
        return c | (i & 0x3f)

    text = bytearray([fill]) * N
    r = N - F
    out = bytearray()
    while len(out) < size:
        c = decode_char()
        if c < 256:
            out.append(c)
            text[r] = c
            r = (r + 1) & (N - 1)
        else:
            i = (r - decode_pos() - 1) & (N - 1)
            for k in range(c - 255 + THRESHOLD):
                c2 = text[(i + k) & (N - 1)]
                out.append(c2)
                text[r] = c2
                r = (r + 1) & (N - 1)
        if pos > n + 2:
            raise ValueError('ran past end of input')
    return bytes(out[:size]), pos


if __name__ == '__main__':
    b = open(sys.argv[1], 'rb').read()
    out, used = decode(b)
    print('in', len(b), 'out', len(out), 'consumed', used + 4)
    if len(sys.argv) > 2:
        open(sys.argv[2], 'wb').write(out)
