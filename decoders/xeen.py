"""Might and Magic IV/V (World of Xeen, DOS/GOG) archives, monsters and title screens. 2026-12-08.
CC archive: u16 count, then count x 8-byte index entries obfuscated with a rolling add (cclist.idx):
  u16 name id, u24 offset, u16 size, u8 pad. Bodies XOR 0x35 (MM3.CC bodies are NOT XORed but are LZHUF).
Name id (ScummVM BaseCCArchive::convertNameToId): t = first char; for each next char:
  t = rotate-right-16(t, 7) + char.  Names are case-insensitive (upper-cased first).
Palette MM4.PAL (XEEN.CC): 768 bytes 6-bit VGA.
Monsters: NNN.MON = 8 idle frames, NNN.ATT = 4 attack frames, Xeen sprite format (xeensprite) on a 320x200
  canvas. Clouds sprites in XEEN.CC, Darkside in DARK.CC. Names: XEEN.MON / DARK.MON - both stored in
  DARK.CC - 60-byte records, name[16] at 0, imageNumber (= NNN) at +47, attack sound name in the last 10.
Titles (320x200 raw 8-bit + palette): XEEN.CC intro.raw + intro.pal = Clouds of Xeen title;
  DARK.CC world.raw + dark.pal = World of Xeen title; INTRO.CC scene1.raw + dark.pal = throne scene;
  Darkside title = INTRO.CC title2.int, 2 sprite frames of 160x200 = left and right halves (dark.pal);
  INTRO.CC title.int = 10-frame animated Darkside logo on black.
Shops: *.twn sprites in XEEN.CC/DARK.CC, overlays drawn at ScummVM locations.cpp drawAnim positions.
usage: xeen.py GAMEDIR OUTDIR   (GOG: the CD image GAME*.GOG -> raw2iso -> GAME/)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cclist, xeensprite
from PIL import Image

def cid(name):
    m = name.upper().encode(); t = m[0]
    for c in m[1:]:
        t = ((t & 0x7f) << 9 | (t & 0xff80) >> 7) & 0xffff; t = (t + c) & 0xffff
    return t

class CC:
    def __init__(self, path, xor=0x35):
        self.d, e = cclist.idx(path); self.e = {x[0]: (x[1], x[2]) for x in e}; self.x = xor
    def get(self, name):
        if cid(name) not in self.e: return None
        o, s = self.e[cid(name)]; return bytes(b ^ self.x for b in self.d[o:o + s])

def names(raw):
    out = {}
    for i in range(len(raw) // 60):
        r = raw[i * 60:i * 60 + 60]; n = r[:16].split(b'\0')[0].decode('latin1').strip()
        if n and r[47] not in out: out[r[47]] = n
    return out

def cells(frames, pal, size=(320, 200)):
    """Xeen sprite frames -> one RGBA image (all given frames drawn on top of each other)."""
    im = Image.new('RGBA', size); px = im.load()
    for w, h, cv in frames:
        for (x, y), v in cv.items():
            if 0 <= x < size[0] and 0 <= y < size[1]: px[x, y] = tuple(pal[v * 3 + j] * 255 // 63 for j in range(3)) + (255,)
    return im

def raw(data, pal):
    im = Image.frombytes('P', (320, 200), data[:64000]); im.putpalette([v * 255 // 63 for v in pal[:768]]); return im.convert('RGB')

def monster(cc, n, pal):
    """-> [('MON'|'ATT', RGBA 320x200)] (8 idle + 4 attack) or None."""
    out = []
    for ext, k in (('MON', 8), ('ATT', 4)):
        d = cc.get(f'{n:03d}.{ext}')
        if not d: return None
        out += [(ext, cells([f], pal)) for f in xeensprite.decode_file(d)[:k]]
    return out

if __name__ == '__main__':
    game, out = sys.argv[1:3]; os.makedirs(f'{out}/monsters', exist_ok=True)
    xeen, dark, intro = CC(f'{game}/XEEN.CC'), CC(f'{game}/DARK.CC'), CC(f'{game}/INTRO.CC')
    pal = xeen.get('MM4.PAL')
    raw(xeen.get('intro.raw'), xeen.get('intro.pal')).save(f'{out}/clouds-title.png')
    raw(dark.get('world.raw'), dark.get('dark.pal')).save(f'{out}/world-title.png')
    h = xeensprite.decode_file(intro.get('title2.int')); dp = intro.get('dark.pal'); t = Image.new('RGB', (320, 200))
    t.paste(cells(h[:1], dp), (0, 0)); t.paste(cells(h[1:2], dp), (160, 0)); t.save(f'{out}/darkside-title.png')
    for world, cc, tab in (('clouds', xeen, 'XEEN.MON'), ('dark', dark, 'DARK.MON')):
        for n, name in names(dark.get(tab)).items():
            fr = monster(cc, n, pal)
            if fr: fr[0][1].crop(fr[0][1].getbbox()).save(f"{out}/monsters/{world}-{n:03d}-{name.lower().replace(' ', '-')}.png")
