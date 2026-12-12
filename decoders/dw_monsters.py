"""Licence: CC BY-NC-SA 4.0 (this file only), as a port of DragonJars by Ben Cordes
(FraterRisus), https://github.com/FraterRisus/dragonjars. Not covered by the repository's MIT licence.

Dragon Wars (DOS) monster pictures + animation, ported from dragonjars (FraterRisus):
ChunkTable (DATA1/DATA2 0x300-byte size table), HuffmanDecoder, MonsterAnimationTask.
Monster N = chunk 0x8a+2N (image: x0,y0,x1,y1 bytes then rolling-XOR 4bpp) and 0x8b+2N
(4 animation tracks of XOR diffs, ~120 ms per update). Colour 6 = transparent."""
import struct

EGA = [(0,0,0),(0,0,170),(0,170,0),(0,170,170),(170,0,0),(170,0,170),(170,85,0),(170,170,170),
       (85,85,85),(85,85,255),(85,255,85),(85,255,255),(255,85,85),(255,85,255),(255,255,85),(255,255,255)]
W, H, KEY = 0x46 * 2, 0x88, 6

def table(path):
    d = open(path, 'rb').read(); out, p = [], 0x300
    for i in range(0, 0x300, 2):
        size, = struct.unpack_from('<H', d, i)
        if size == 0 or size & 0x8000: out.append(None)
        else: out.append(d[p:p + size]); p += size
    return out

def huffman(c):
    size, = struct.unpack_from('<H', c, 0); pos = [2, 0]
    def bit():
        v = (c[pos[0]] >> (7 - pos[1])) & 1; pos[1] += 1
        if pos[1] == 8: pos[1] = 0; pos[0] += 1
        return v
    traces = []
    def trace(i):
        while len(traces) <= i:
            z = 0
            while not bit(): z += 1
            v = 0
            for _ in range(8): v = v << 1 | bit()
            traces.append((z, v))
        return traces[i]
    ti = [0]
    def build(run):
        r, v = trace(ti[0])
        if run == r: ti[0] += 1; return v
        left = build(run + 1); return (left, build(0))
    root = build(0); out = bytearray()
    while len(out) < size:
        n = root
        while isinstance(n, tuple): n = n[bit()]
        out.append(n)
    return bytes(out)

class Chunks:
    def __init__(self, d1, d2):
        self.t1, self.t2 = table(d1), table(d2)
    def get(self, i):
        raw = self.t1[i] if i < len(self.t1) and self.t1[i] else (self.t2[i] if i < len(self.t2) else None)
        return huffman(raw) if raw else None

def monster(ch, n, updates=200):
    """-> list of index canvases (W*H bytearrays, KEY = transparent), one per animation update."""
    pri, sec = ch.get(0x8a + 2 * n), ch.get(0x8b + 2 * n)
    if not pri or len(pri) < 5: return None
    x0, y0, x1, y1 = pri[:4]; img = bytearray([KEY]) * (W * H); p, bx = 4, 0
    for y in range(y0, y1):
        for x in range(x0, x1):
            if p >= len(pri): break
            bx ^= pri[p]; p += 1
            for k, v in ((0, bx >> 4), (1, bx & 15)):
                if v != KEY and 2 * x + k < W and y < H: img[y * W + 2 * x + k] = v
    frames = [bytes(img)]
    if not sec or len(sec) < 8: return frames
    word = lambda a: sec[a] | sec[a + 1] << 8
    tracks = [[0, word(2 * i)] if word(2 * i) else None for i in range(4)]
    def diff(q):
        if sec[q] == 0xff: return
        y = 0
        while y < 0x88:
            x = 0
            while x < 0x46:
                b = sec[q]; q += 1
                while b == 0:
                    x = sec[q]; q += 1
                    if x == 0xff: return
                    y = sec[q]; q += 1; b = sec[q]; q += 1
                for k, v in ((0, b >> 4), (1, b & 15)):
                    if 2 * x + k < W and y < H: img[y * W + 2 * x + k] ^= v
                x += 1
            y += 1
    try:
        for _ in range(updates):
            for i in range(3, -1, -1):
                t = tracks[i]
                if t is None: continue
                if t[0] > 0: t[0] -= 1; continue
                diff(word(t[1] + 1))
                if sec[t[1] + 3] == 0xff: tracks[i] = [0, word(2 * i)]
                else: tracks[i] = [sec[t[1]], t[1] + 3]
            frames.append(bytes(img))
    except IndexError:
        pass
    return frames

def to_rgba(buf):
    from PIL import Image
    im = Image.new('RGBA', (W, H)); px = im.load()
    for y in range(H):
        for x in range(W):
            v = buf[y * W + x]
            px[x, y] = (0, 0, 0, 0) if v == KEY else EGA[v & 15] + (255,)
    return im
