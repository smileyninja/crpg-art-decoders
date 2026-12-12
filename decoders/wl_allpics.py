"""Wasteland (DOS EGA) ALLPICS1/2 decoder -> animated encounter portraits.
Format: kayahr wastelib docs (Formats.ALLPICS_Format / Huffman_Encoding / Vertical_XOR).
Each record: msq base block (96x84, 4bpp, vertical XOR stride 48) + msq animation block
(scripts of (delay, update) pairs ending 0xFF; updates = XOR patches ending 0xFFFF).
Animation model (assumed): scripts run in parallel and loop; each step waits (delay+1) ticks
of ~55 ms then XORs its update onto the current image (cumulative)."""
import struct

EGA = [(0,0,0),(0,0,170),(0,170,0),(0,170,170),(170,0,0),(170,0,170),(170,85,0),(170,170,170),
       (85,85,85),(85,85,255),(85,255,85),(85,255,255),(255,85,85),(255,85,255),(255,255,85),(255,255,255)]

class Bits:
    def __init__(s, d, p): s.d, s.p, s.b = d, p, 0
    def bit(s):
        v = (s.d[s.p] >> (7 - s.b)) & 1; s.b += 1
        if s.b == 8: s.b = 0; s.p += 1
        return v
    def byte(s):
        v = 0
        for _ in range(8): v = v << 1 | s.bit()
        return v
    def align(s):
        if s.b: s.b = 0; s.p += 1

def node(r):
    if r.bit(): return r.byte()
    l = node(r); r.bit(); return (l, node(r))

def msq(d, p):
    size, = struct.unpack_from('<I', d, p); assert d[p+4:p+7] == b'msq', hex(p)
    r = Bits(d, p + 8); tree = node(r); out = bytearray()
    while len(out) < size:
        n = tree
        while isinstance(n, tuple): n = n[r.bit()]
        out.append(n)
    r.align(); return bytes(out), r.p

def records(d):
    p = 0
    while p + 8 <= len(d) and d[p+4:p+7] == b'msq':
        base, p = msq(d, p); anim, p = msq(d, p)
        img = bytearray(base)
        for i in range(48, len(img)): img[i] ^= img[i - 48]
        ss, = struct.unpack_from('<H', anim, 0); sc = anim[2:2+ss]
        us, = struct.unpack_from('<H', anim, 2+ss); up = anim[4+ss:4+ss+us]
        scripts, cur = [], []
        i = 0
        while i < len(sc):
            if sc[i] == 0xFF: scripts.append(cur); cur = []; i += 1
            else: cur.append((sc[i], sc[i+1])); i += 2
        updates, cur, i = [], [], 0
        while i + 1 < len(up):
            v, = struct.unpack_from('<H', up, i); i += 2
            if v == 0xFFFF: updates.append(cur); cur = []; continue
            n = (v >> 12) + 1; cur.append((v & 0xFFF, up[i:i+n])); i += n
        yield bytes(img), [s for s in scripts if s], updates

def frames(img, scripts, updates, ticks=400):
    """-> list of (packed image bytes, duration in ticks), cumulative XOR model."""
    img = bytearray(img); state = [[0, s[0][0] + 1] for s in scripts]   # [step idx, ticks left]
    out, last = [], 0
    for t in range(ticks):
        changed = False
        for k, s in enumerate(scripts):
            st = state[k]; st[1] -= 1
            if st[1] <= 0:
                u = s[st[0]][1]
                if u < len(updates):
                    for off, data in updates[u]:
                        for j, b in enumerate(data):
                            if off + j < len(img): img[off + j] ^= b
                    changed = True
                st[0] = (st[0] + 1) % len(s); st[1] = s[st[0]][0] + 1
        if changed or t == 0:
            if out: out[-1][1] = t - last
            out.append([bytes(img), 1]); last = t
    out[-1][1] = ticks - last
    return out

def to_rgb(img):
    from PIL import Image
    im = Image.new('RGB', (96, 84)); px = im.load()
    for y in range(84):
        for x in range(48):
            b = img[y*48 + x]; px[2*x, y] = EGA[b >> 4]; px[2*x+1, y] = EGA[b & 15]
    return im
