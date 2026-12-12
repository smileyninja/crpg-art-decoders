"""Minimal IPF (SPS/CAPS) -> ADF converter for standard AmigaDOS tracks. Own code, no capsimg.
Reads IPF records (CAPS/INFO/IMGE/DATA), rebuilds each track's MFM from the data stream elements
(sync/raw = MFM as stored, data/gap = pre-MFM bytes, MFM-encoded here), then decodes standard Amiga
sectors (sync 4489 4489, odd/even longs). Non-standard / protected tracks are reported and left zero.
usage: ipf2adf.py IN.ipf OUT.adf"""
import sys, struct

def mfm_encode(data, prev=0):
    out = bytearray()
    for b in data:
        w = 0
        for i in range(7, -1, -1):
            d = (b >> i) & 1
            c = 1 if (prev == 0 and d == 0) else 0
            w = (w << 2) | (c << 1) | d; prev = d
        out += w.to_bytes(2, 'big')
    return out, prev

def read_ipf(path):
    d = open(path, 'rb').read(); p = 0; imge = {}; data = {}
    while p + 12 <= len(d):
        typ = d[p:p + 4]; ln, = struct.unpack_from('>I', d, p + 4)
        if typ == b'IMGE':
            f = struct.unpack_from('>17I', d, p + 12); imge[f[13]] = f
        elif typ == b'DATA':
            dl, bits, crc, key = struct.unpack_from('>4I', d, p + 12)
            data[key] = d[p + 28:p + 28 + dl]; p += dl
        p += ln
    return imge, data

def track_mfm(f, extra):
    track, side, dens, sig, tbytes, sbyte, sbit, dbits, gbits, tbits, nblk, enc, tflags, key = f[:14]
    mfm = bytearray(); prev = 0
    for b in range(nblk):
        bd = struct.unpack_from('>8I', extra, b * 32)
        # CAPS and SPS block descriptors both keep blockFlags at [5] and dataOffset at [7]
        bflags, dataoff = bd[5], bd[7]
        q = dataoff
        while q < len(extra):
            h = extra[q]; q += 1; t = h & 0x1f; sw = h >> 5
            if t == 0: break
            size = int.from_bytes(extra[q:q + sw], 'big'); q += sw
            nbytes = (size + 7) // 8 if bflags & 4 else size
            chunk = extra[q:q + nbytes]; q += nbytes
            if t in (1, 4): mfm += chunk; prev = chunk[-1] & 1 if chunk else prev
            elif t in (2, 3): e, prev = mfm_encode(chunk, prev); mfm += e
            elif t == 5: e, prev = mfm_encode(bytes(nbytes), prev); mfm += e
    return mfm

def decode_sectors(mfm):
    """standard AmigaDOS track -> {sector: 512 bytes}"""
    secs = {}; buf = bytes(mfm + mfm[:2000]); n = len(buf) * 8
    s = ''.join(format(b, '08b') for b in buf)
    def long_at(bitpos):  # 32 MFM bits -> int
        return int(s[bitpos:bitpos + 32], 2)
    def dec(bp, nlongs):  # odd block then even block
        out = bytearray()
        for i in range(nlongs):
            o = long_at(bp + i * 32) & 0x55555555; e = long_at(bp + (nlongs + i) * 32) & 0x55555555
            out += ((o << 1) | e).to_bytes(4, 'big')
        return out
    pos = s.find('01000100100010010100010010001001')
    while pos >= 0 and pos + 32 * 300 < n:
        bp = pos + 32
        info = dec(bp, 1); fmt, trk, sec, left = info
        if fmt == 0xff and sec < 11:
            data = dec(bp + 32 * 2 + 32 * 8 + 32 * 2 + 32 * 2, 128)
            secs.setdefault(sec, bytes(data))
        pos = s.find('01000100100010010100010010001001', pos + 32 * 10)
    return secs

if __name__ == '__main__':
    imge, data = read_ipf(sys.argv[1]); adf = bytearray(80 * 2 * 11 * 512); bad = []
    for key, f in sorted(imge.items(), key=lambda kv: (kv[1][0], kv[1][1])):
        track, side = f[0], f[1]
        if track >= 80 or key not in data: continue
        try: secs = decode_sectors(track_mfm(f, data[key]))
        except Exception as ex: secs = {}
        if len(secs) != 11: bad.append((track, side, len(secs)))
        for s, b in secs.items():
            o = ((track * 2 + side) * 11 + s) * 512; adf[o:o + 512] = b
    open(sys.argv[2], 'wb').write(adf)
    print('tracks with != 11 sectors:', bad[:20], '...' if len(bad) > 20 else '', len(bad))
