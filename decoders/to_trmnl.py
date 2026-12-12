"""Colour/grey picture -> 800x480 TRMNL screen in its 4 greys (0, 85, 170, 255).
Scales with Lanczos to fit 800x480 (aspect kept), pads with `pad` grey, optional contrast, then
dithers: 'fs' = Floyd-Steinberg error diffusion, 'bayer' = ordered 4x4. Exact 800x480 means trmnl-cards
won't rescale (and blur) it. usage: to_trmnl.py in out [fs|bayer] [contrast 1.0] [pad 255]"""
import sys
from PIL import Image, ImageEnhance
LEVELS = (0, 85, 170, 255)
B4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
def convert(im, mode='fs', contrast=1.0, pad=255):
    g = im.convert('RGB').convert('L')
    s = min(800 / g.width, 480 / g.height)
    g = g.resize((round(g.width * s), round(g.height * s)), Image.LANCZOS)
    if contrast != 1.0: g = ImageEnhance.Contrast(g).enhance(contrast)
    c = Image.new('L', (800, 480), pad); c.paste(g, ((800 - g.width) // 2, (480 - g.height) // 2))
    if mode == 'fs':
        pal = Image.new('P', (1, 1)); pal.putpalette(sum(([v, v, v] for v in LEVELS), []) + [0] * (768 - 12))
        return c.convert('RGB').quantize(palette=pal, dither=Image.Dither.FLOYDSTEINBERG).convert('L')
    px = c.load()
    for y in range(480):
        for x in range(800):
            v = px[x, y] / 85 + (B4[y % 4][x % 4] + 0.5) / 16 - 0.5
            px[x, y] = LEVELS[max(0, min(3, round(v)))]
    return c
if __name__ == '__main__':
    a = sys.argv
    convert(Image.open(a[1]), a[3] if len(a) > 3 else 'fs', float(a[4]) if len(a) > 4 else 1.0,
            int(a[5]) if len(a) > 5 else 255).save(a[2])
