"""Replace a 1-bit picture's solid black background with a lighter ordered-dither pattern.
Background = areas whose local white share (box blur radius r) is under thr (sparse specks allowed),
kept only where connected to the picture border; the pattern only adds white, so specks/text survive. Art and white text untouched.
usage: lighten_bg.py in.png out.png [level 1-15 = white share in 16ths, default 8] [r default 3]"""
import sys
from PIL import Image, ImageFilter, ImageDraw
B4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]    # Bayer 4x4
def lighten(im, level=8, r=4, thr=0.08):
    g = im.convert('L').point(lambda v: 255 if v >= 128 else 0)
    w, h = g.size
    dens = g.filter(ImageFilter.BoxBlur(r))                             # local share of white, 0-255
    core = dens.point(lambda v: 255 if v < 255 * thr else 0)            # nearly-black areas (specks allowed)
    m = core.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(2 * r + 1))
    m = Image.composite(m, Image.new('L', (w, h)), core.filter(ImageFilter.MaxFilter(2 * r + 1)))
    for x in range(w):
        for y in (0, h - 1):
            if m.getpixel((x, y)) == 255: ImageDraw.floodfill(m, (x, y), 128)
    for y in range(h):
        for x in (0, w - 1):
            if m.getpixel((x, y)) == 255: ImageDraw.floodfill(m, (x, y), 128)
    out = g.copy(); op = out.load(); mp = m.load()
    for y in range(h):
        for x in range(w):
            if mp[x, y] == 128 and B4[y % 4][x % 4] < level: op[x, y] = 255   # only ever adds white
    return out.convert('1')
if __name__ == '__main__':
    lighten(Image.open(sys.argv[1]), int(sys.argv[3]) if len(sys.argv) > 3 else 8,
            int(sys.argv[4]) if len(sys.argv) > 4 else 3).save(sys.argv[2])
