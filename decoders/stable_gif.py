from PIL import Image
def save_stable(frames, path, duration, colors=256):
    """One shared palette for all frames, no dithering -> static areas stay identical."""
    W, H = frames[0].size
    strip = Image.new('RGB', (W, H * len(frames)))
    for i, f in enumerate(frames): strip.paste(f.convert('RGB'), (0, i * H))
    pal = strip.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    q = [f.convert('RGB').quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    q[0].save(path, save_all=True, append_images=q[1:], duration=duration, loop=0, optimize=False, disposal=1)
