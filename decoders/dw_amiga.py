"""Dragon Wars (Amiga) monster pictures + animation. Worked out 2026-12-08 from Harddisk/DragonWars/data1-6.
Container = DOS one (dw_monsters.table: 0x300-byte LE size table per file, 0xFFFF = in another file) spread
over data1..data6; Huffman = DOS one but the chunk's u16 unpacked size is BIG-endian.
Monster N: chunk 0x8a+2N = 32-byte palette (16 x u16 BE 0RGB) + u16 BE width px, rows, bytes/row, rows
  + byte 40 (0x84?) + byte 41 (bits 5-7 = x & 7) + x (only x & ~7 counts), y in the 140x136 combat window
  + 4 whole bitplanes (bit 7 = left px). Fine x found 12-08 by minimising patch speckle.
  Transparent = the corner colour (index 8 for all but one).
Chunk 0x8b+2N = tracks. Track: u16 offset of the next track (relative to this track; past end = last),
  script of (u16 frame offset, u16 delay) relative to the track, ended by FFFF FFFF; frames = patches until
  FFFF. Patch = u16 h: bit 15 -> u16 group count follows, else 1; h & 0x7fff = byte offset in a 160-px
  (20 bytes/row) window; then 4 bytes per group, one per plane, XORed in.
Playback (as DOS): every update each track counts down; at 0 it XORs the next frame in and waits its delay."""
import os, struct
import dw_monsters as m

WW, WH, STRIDE = 140, 136, 20

class Chunks:
    def __init__(self, d):
        self.t = [m.table(os.path.join(d, f'data{i}')) for i in range(1, 7)]
    def get(self, i):
        for t in self.t:
            if i < len(t) and t[i]:
                r = t[i]; return m.huffman(r[1::-1] + r[2:])

def monster(ch, n, updates=200):
    """-> (palette [(r,g,b)]*16, key index, [frames as WW*WH index bytes]) or None"""
    pri = ch.get(0x8a + 2 * n)
    if not pri or len(pri) < 44: return None
    pal = [(((v >> 8) & 15) * 17, ((v >> 4) & 15) * 17, (v & 15) * 17) for v in struct.unpack_from('>16H', pri, 0)]
    w, h, bpr, _ = struct.unpack_from('>4H', pri, 32); x0, y0 = (pri[42] & ~7) | (pri[41] >> 5), pri[43]
    if len(pri) != 44 + bpr * h * 4: return None
    plane = lambda p, x, y: (pri[44 + p * bpr * h + y * bpr + x // 8] >> (7 - x % 8)) & 1
    key = sum(plane(p, 0, 0) << p for p in range(4))
    cw = STRIDE * 8; img = bytearray([key]) * (cw * WH)
    for y in range(h):
        for x in range(w):
            if y0 + y < WH and x0 + x < cw: img[(y0 + y) * cw + x0 + x] = sum(plane(p, x, y) << p for p in range(4))
    crop = lambda: bytes(v for y in range(WH) for v in img[y * cw:y * cw + WW])
    frames = [crop()]
    sec = ch.get(0x8b + 2 * n)
    if not sec or len(sec) < 8: return pal, key, frames
    word = lambda a: sec[a] << 8 | sec[a + 1]
    tracks, base = [], 0
    while base + 6 <= len(sec):
        nxt = word(base); sc = []; j = base + 2
        while j + 4 <= len(sec) and word(j) != 0xffff:
            sc.append((base + word(j), word(j + 2))); j += 4
        if sc: tracks.append(sc)
        if nxt == 0 or base + nxt >= len(sec) or len(tracks) >= 8: break
        base += nxt
    def patch(q):
        while q + 2 <= len(sec) and word(q) != 0xffff:
            hh = word(q); q += 2
            if hh & 0x8000: cnt = word(q); q += 2
            else: cnt = 1
            off = hh & 0x7fff
            for g in range(cnt):
                pl = sec[q:q + 4]; q += 4
                y, bx = divmod(off + g, STRIDE)
                if y >= WH: continue
                for b in range(8):
                    v = sum(((pl[k] >> (7 - b)) & 1) << k for k in range(4))
                    if v: img[y * cw + bx * 8 + b] ^= v
    st = [[0, 0] for _ in tracks]          # [script index, wait]
    try:
        for _ in range(updates):
            for t, s in zip(tracks, st):
                if s[1] > 0: s[1] -= 1; continue
                off, dl = t[s[0]]; patch(off); s[1] = max(0, dl - 1); s[0] = (s[0] + 1) % len(t)
            frames.append(crop())
    except IndexError:
        pass
    return pal, key, frames

def to_rgba(buf, pal, key):
    from PIL import Image
    im = Image.frombytes('P', (WW, WH), buf); im.putpalette([c for t in pal for c in t])
    a = im.convert('RGBA'); mask = Image.frombytes('L', (WW, WH), bytes(0 if v == key else 255 for v in buf))
    a.putalpha(mask); return a
