"""Bard's Tale I + II (DOS) BIGPIC — format worked out 2026-12-07 (no public doc found; bt.readthedocs only names it).
VERIFIED on BT1 (all 63 decode: monsters, NPCs, buildings): Huffman chunk -> RLE stream:
  byte c & 0x80 -> copy (c & 0x7f) literal bytes; else repeat next byte c times.
  Base image = first 56*88 bytes of RLE output: 112x88, 4bpp EGA, high nibble = left pixel.
  Then 1 zero byte and the animation tracks (12-08: all 63 parse, see bt1()).
BT2 (12-08): same offset table + Huffman, but raw image with vertical XOR and a scripted LE
  track format (see bt2()); 61/64 entries decode, 3 are 1-byte dummies.
AMIGA BT2 (12-08, bards_data/pics): same container but offsets u32 BE; Huffman chunk identical (size BE,
  bits LE). Chunk = 16-colour palette (16 x u16 BE 0RGB 4-bit) + 4928-byte image (packed 4bpp, row XOR 56,
  same as DOS BT2, but the 8 px of each 4-byte group stored MIRRORED) + DOS scripts with Amiga bitplane
  frames. SOLVED 12-08, see bt2_amiga().
IIGS BT2 (12-08): pictures live in one /DATA archive (532 KB, LE table); not the DOS/Amiga chunk header.
Both: frames XOR 4-byte (8 px) groups; delay comes BEFORE its frame (BT1 pic 1: open 12, shut 2).
Original notes:  u32 LE offset table (first offset = table size), each entry a Huffman chunk:
u32 BE unpacked size, u32 LE bit count, tree + data MSB-first (tree layout tried like Wasteland's)."""
import struct
class Bits:
    def __init__(s, d, p): s.d, s.p = d, p * 8
    def bit(s):
        v = (s.d[s.p >> 3] >> (7 - (s.p & 7))) & 1; s.p += 1; return v
    def byte(s):
        v = 0
        for _ in range(8): v = v << 1 | s.bit()
        return v
def node(r, skip):
    if r.bit(): return r.byte()
    l = node(r, skip)
    if skip: r.bit()
    return (l, node(r, skip))
def chunk(d, p, skip=True):
    size, = struct.unpack_from('>I', d, p); bits, = struct.unpack_from('<I', d, p + 4)
    r = Bits(d, p + 8); start = r.p; tree = node(r, skip); out = bytearray()
    while len(out) < size:
        n = tree
        while isinstance(n, tuple): n = n[r.bit()]
        out.append(n)
    return bytes(out), r.p - start, bits
def entries(d):
    n = struct.unpack_from('<I', d, 0)[0] // 4
    offs = list(struct.unpack_from('<%dI' % n, d, 0))
    return [o for o in offs if 0 < o < len(d)]

W, H = 56, 88          # bytes per row (112 px, 4bpp, high nibble first), rows
TICK_MS = 55           # delay unit: guessed PC timer tick (18.2 Hz); blinks come out ~110 ms

def bt1(u):
    """BT1 DOS chunk -> (base image bytes, tracks). Image = RLE (see top). Then 1 byte (0), then
    tracks: u16 BE length (0 = end), body = frames [u16 BE delay, (row, byte col, 4 bytes)*, FFFF], FFFF.
    Patch row/col are SCREEN coords: picture sits at row 16, byte col 8 (16 px).
    Files end with 0-4 bytes of zero padding. Frames XOR onto the image."""
    out = bytearray(); i = 0
    while len(out) < W * H:
        c = u[i]; i += 1
        if c & 0x80: n = c & 0x7f; out += u[i:i + n]; i += n
        else: out += bytes([u[i]]) * c; i += 1
    i += 1; tracks = []
    while i + 2 <= len(u):
        ln = u[i] << 8 | u[i + 1]; i += 2
        if ln == 0: break
        t = u[i:i + ln]; i += ln; j = 0; fr = []
        while j + 2 <= len(t):
            dl = t[j] << 8 | t[j + 1]; j += 2
            if dl == 0xffff: break
            ps = []
            while j + 2 <= len(t) and not (t[j] == 0xff and t[j + 1] == 0xff):
                ps.append((t[j] - 16, t[j + 1] - 8, t[j + 2:j + 6])); j += 6   # screen -> picture
            j += 2; fr.append((dl, ps))
        tracks.append((fr, 0))
    return bytearray(out[:W * H]), tracks

def bt2(u):
    """BT2 DOS chunk -> (base image bytes, tracks). Worked out 2026-12-08.
    Image = first 4928 bytes raw (no RLE), each row XORed with the row above (undo top-down).
    Tracks (LE): u16 length (0 = end); body = script of (u16 delay, u16 frame offset in body), ended by
    (FFFF, u16 script index to loop to); frames = patches until FFFF; patch = u16 h: bit15 set,
    bits 12-14 = groups-1 (1-8 x 8 px), bits 0-11 = row<<4 | 4-byte group; then 4*groups bytes XORed in."""
    b = bytearray(u[:W * H])
    for i in range(W, W * H): b[i] ^= b[i - W]
    i = W * H; tracks = []
    while i + 2 <= len(u):
        ln, = struct.unpack_from('<H', u, i)
        if ln == 0: break
        t = u[i + 2:i + 2 + ln]; i += 2 + ln; j = 0; sc = []; loop = None
        while j + 4 <= len(t):
            dl, p = struct.unpack_from('<HH', t, j); j += 4
            if dl == 0xffff: loop = p; break
            sc.append((dl, p))
        def frame(p):
            ps = []
            while p + 2 <= len(t) and not (t[p] == 0xff and t[p + 1] == 0xff):
                h = t[p + 1]; v = (h & 15) << 8 | t[p]; n = ((h >> 4) & 7) + 1
                ps.append((v >> 4, (v & 15) * 4, t[p + 2:p + 2 + 4 * n])); p += 2 + 4 * n
            return ps
        tracks.append(([(dl, frame(p)) for dl, p in sc], loop))
    return b, tracks

def bt2_amiga(u, order='group'):
    """Amiga BT2 chunk -> (palette [(r,g,b)]*16, base pixels (88 rows x 112 list of ints), tracks).
    12-08: chunk = 32-byte palette (16 x u16 BE 0RGB) + 4928-byte packed 4bpp image, row XOR 56, with the
    8 pixels of every 4-byte group stored MIRRORED (spotted by eye) + tracks. Scripts = DOS BT2 scripts
    in BE. Frames differ from DOS: patch = u16 BE h: bits 13-15 groups-1, bits 0-12 offset into a 40-byte
    -per-row bitplane screen (picture at row 15, x 16 px); then per group 4 bytes = one per bitplane
    (bit 7 = left pixel), XORed into the pixel's plane bit. FFFF ends a frame.
    -> tracks as play_px() wants: [(delay, [(y, x, [8-px index XOR masks])...])...]"""
    pal = [(((v >> 8) & 15) * 17, ((v >> 4) & 15) * 17, (v & 15) * 17) for v in struct.unpack_from('>16H', u, 0)]
    img = bytearray(u[32:32 + W * H])
    for i in range(W, W * H): img[i] ^= img[i - W]
    px = []
    for y in range(H):
        row = []
        for g in range(14):
            q = img[y * W + g * 4:y * W + g * 4 + 4]
            row += [v for x in reversed(q) for v in (x & 15, x >> 4)]
        px.append(row)
    t0 = u[32 + W * H:]; i = 0; tracks = []
    while i + 2 <= len(t0):
        ln, = struct.unpack_from('>H', t0, i)
        if ln == 0: break
        t = t0[i + 2:i + 2 + ln]; i += 2 + ln; j = 0; sc = []; loop = None
        while j + 4 <= len(t):
            dl, p = struct.unpack_from('>HH', t, j); j += 4
            if dl == 0xffff: loop = p; break
            sc.append((dl, p))
        def frame(p):
            ps = []
            while p + 2 <= len(t) and not (t[p] == 0xff and t[p + 1] == 0xff):
                h = t[p] << 8 | t[p + 1]; n = (h >> 13) + 1; off = h & 0x1fff
                y, bx = off // 40 - 15, off % 40 - 2; data = t[p + 2:p + 2 + 4 * n]; p += 2 + 4 * n
                for gi in range(n):
                    if order == 'group': pl = data[gi * 4:gi * 4 + 4]
                    else: pl = data[gi::n][:4]
                    masks = [sum(((pl[k] >> (7 - bit)) & 1) << k for k in range(4)) for bit in range(8)]
                    ps.append((y, (bx + gi) * 8, masks))
            return ps
        tracks.append(([(dl, frame(p)) for dl, p in sc], loop))
    return pal, px, tracks

def bt1_amiga(u, origin=(15, 2)):
    """Amiga BT1 chunk -> (palette, base pixels, tracks) like bt2_amiga. Worked out 2026-12-08.
    Disk is IPF only (tools/re/ipf2adf.py -> ADF; xdftool read bards_data/pics). pics = u32 BE table + BT Huffman.
    Chunk = 32-byte palette (16 x u16 BE 0RGB) + DOS-BT1 RLE (0x80|n = n literals, else n x next byte) of
    4928 bytes = 4 whole bitplanes of 88 rows x 14 bytes (bit 7 = left px) + 1 zero byte, pad to even,
    then tracks: u16 BE length (0 = end); body = frames [u16 BE delay, patches, FFFF], FFFF ends track
    (loops to 0). Patch = u16 BE screen offset (40 bytes/row; bits 13-15 group count - 1 as in BT2)
    + 4 bytes per group, one per plane. origin = picture's (row, byte col) on screen."""
    pal = [(((v >> 8) & 15) * 17, ((v >> 4) & 15) * 17, (v & 15) * 17) for v in struct.unpack_from('>16H', u, 0)]
    out = bytearray(); i = 32
    while len(out) < W * H:
        c = u[i]; i += 1
        if c & 0x80: n = c & 0x7f; out += u[i:i + n]; i += n
        else: out += bytes([u[i]]) * c; i += 1
    px = [[sum(((out[p * 1232 + y * 14 + x // 8] >> (7 - x % 8)) & 1) << p for p in range(4)) for x in range(112)] for y in range(H)]
    i += 1; i += i & 1; tracks = []
    while i + 2 <= len(u):
        ln = u[i] << 8 | u[i + 1]; i += 2
        if ln == 0: break
        t = u[i:i + ln]; i += ln; j = 0; fr = []
        while j + 2 <= len(t):
            dl = t[j] << 8 | t[j + 1]; j += 2
            if dl == 0xffff: break
            ps = []
            while j + 2 <= len(t) and not (t[j] == 0xff and t[j + 1] == 0xff):
                h = t[j] << 8 | t[j + 1]; n = (h >> 13) + 1; off = h & 0x1fff; j += 2
                y, bx = off // 40 - origin[0], off % 40 - origin[1]
                for gi in range(n):
                    pl = t[j:j + 4]; j += 4
                    ps.append((y, (bx + gi) * 8, [sum(((pl[k] >> (7 - b)) & 1) << k for k in range(4)) for b in range(8)]))
            j += 2; fr.append((dl, ps))
        tracks.append((fr, 0))
    return pal, px, tracks

def play_px(base, tracks, max_ticks):
    """play() for pixel-array images (Amiga). -> [(pixels as bytes 88*112, ticks)]"""
    from math import lcm
    b = [r[:] for r in base]; st = [[0, fr[0][0] if fr else None] for fr, _ in tracks]
    flat = lambda: bytes(v for r in b for v in r)
    out = [[flat(), 0]]; period = 1
    for fr, lp in tracks:
        if fr and lp is not None: period = lcm(period, sum(d for d, _ in fr[lp:]) or 1)
    end = period if period <= max_ticks and all(lp == 0 for fr, lp in tracks if fr) else max_ticks
    for t in range(end):
        for k, (fr, lp) in enumerate(tracks):
            s = st[k]
            if s[1] is None: continue
            s[1] -= 1; guard = 0
            while s[1] is not None and s[1] <= 0 and guard <= len(fr):
                guard += 1
                for y, x, masks in fr[s[0]][1]:
                    if 0 <= y < H:
                        for q, m in enumerate(masks):
                            if 0 <= x + q < 112: b[y][x + q] ^= m
                s[0] += 1
                if s[0] >= len(fr):
                    if lp is None: s[1] = None; break
                    s[0] = lp
                s[1] += fr[s[0]][0]
        f = flat()
        if f == out[-1][0]: out[-1][1] += 1
        else: out.append([f, 1])
    return out

def play(base, tracks, max_ticks):
    """All tracks run at once: wait delay, then XOR the frame in; at the end jump to the loop index
    (None = stop). -> [(image bytes, ticks)], cut at the first common loop point or max_ticks."""
    b = bytearray(base); st = [[0, fr[0][0] if fr else None] for fr, _ in tracks]   # [index, ticks left]
    out = [[bytes(b), 0]]; period = 1
    from math import lcm
    for fr, lp in tracks:
        if fr and lp is not None: period = lcm(period, sum(d for d, _ in fr[lp:]) or 1)
    end = period if period <= max_ticks and all(lp == 0 for _, lp in tracks if _) else max_ticks
    for t in range(end):
        for k, (fr, lp) in enumerate(tracks):
            s = st[k]
            if s[1] is None: continue
            s[1] -= 1; guard = 0
            while s[1] is not None and s[1] <= 0 and guard <= len(fr):   # delay 0 = same tick
                guard += 1
                for row, col, data in fr[s[0]][1]:
                    for q, v in enumerate(data):
                        o = row * W + col + q
                        if 0 <= row < H and 0 <= o < W * H: b[o] ^= v   # BT1 has a few row -1 (frame)
                s[0] += 1
                if s[0] >= len(fr):
                    if lp is None: s[1] = None; break
                    s[0] = lp
                s[1] += fr[s[0]][0]
        if bytes(b) == out[-1][0]: out[-1][1] += 1
        else: out.append([bytes(b), 1])
    return out
