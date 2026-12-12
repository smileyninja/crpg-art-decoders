# From decoded frames to display art

## Trinity (64×64 HUB75 LED, ESP32 "trinity-1" firmware)
**Hardware:**
- Board: Makerfabs / Brian Lough **ESP32 Trinity**, a HUB75 driver board that plugs onto the panel's
  input header. It's meant for the `ESP32-HUB75-MatrixPanel-I2S-DMA` library; the firmware sets
  `HUB75_I2S_CFG(64, 64, 1)` with a configurable shift driver and E pin.
- Panel: a generic AliExpress **64×64 indoor RGB P3** module.
  - 3 mm pixel pitch, 192 × 192 mm
  - SMD2121 LEDs
  - about 1500 cd/m²
  - 5 V DC
- What that means for the art:
  - Each pixel is a 3 mm dot seen from across a room, so hard pixel edges read well. Integer upscales
    and native pixel art beat soft Lanczos shrinks of detailed paintings.
  - Black is LEDs off, and the panel is very bright. Near-black shading and subtle dark greys probably
    get lost: on HUB75 panels the low PWM steps are coarse, especially with brightness turned down.
    That's a likely reason dark sets (Game Boy, DCSS, dim Xeen sprites) looked muddy. A gamma lift (≈ 0.8)
    on dark art should help, as it did on the TRMNL. **This hasn't been tested on the panel.**
- **Size:** exactly 64×64. Fit the subject into about 60 px, centred, on black.
  - Crop to the **union bounding box of every frame** first, so the subject doesn't jump between frames.
  - Enlarging: integer scale with NEAREST. Shrinking big sprites (Xeen, about 150 px): LANCZOS.
  - EGA art can be snapped back to its 16-colour palette after LANCZOS.
- **Palette:** use one shared palette for all frames with no dithering (`stable_gif.save_stable`).
  Otherwise static pixels flicker on the LEDs.
- **Timing:**
  - Keep the game's own delays.
  - The clock plays GIFs at about 120 % speed, so the Interplay tick sets were written at 46 ms to show
    at 55 ms.
  - One full animation loop, or capped at 60 s. GIFs loop (`loop=0`, `disposal=1`).
- **Size cap:** about 200 KB per GIF. Shorten the loop until it fits.
- **Names:** `prefix-slug.gif` of at most 24 characters. The clock adds `r_` and file names are limited to
  30 characters. The prefix selects the theme: `bt1a-`, `bt2a-`, `bt3a-`, `dwa-`, `wl-`, `w6-`, `w7-`, `w8-`,
  `xs-` (Xeen shops), `xm-` (Xeen monsters), `dr-` (Dredmor), `doom-`, `px-`/`pp-` (Pixoo packs).
- **One subject per GIF.** Slideshows of several monsters read as monsters running together.
- **Not good at 64×64:** Game Boy title screens and DCSS 32×32 tiles (too little detail), and logos.
- Xeen monster recipe (in the author's build scripts, not included): idle frames 0–7 twice at 110 ms, then
  attack frames 0–3 at 150 ms.

### Rotation (Raspberry Pi Zero)
- A small rotator on a Pi Zero: `library/`, `themes.json`, `rotate.py`, `state.json` (not included).
- `themes.json` maps weekdays to lists of name prefixes. Each theme keeps its own shuffled queue; new files
  join the current pass.
- Each run swaps 12 `r_*` files on the clock through its HTTP API (`/api/files`,
  `DELETE /api/file?name=`, `/api/fetch`).
- Deploy: build on a machine with Pillow, `rsync library/` + `themes.json` to the Pi (it has no
  Pillow).
- "Mix tape" day: `mixtape.py` scores GIFs by motion (mean fraction of pixels changing between frames ×
  √frames). It keeps one per first frame and one per creature, and excludes noise loops.

## CYD (ESP32 2.8" 320×240 TFT, SD card)
- Same animations at native size or 2× (`gif-112/224` for BT, `gif-140/280` for DW, `gif-96/192` for
  Wasteland, `gif-200` for Xeen monsters). The firmware centres the GIFs.
- `sd/themes.txt` picks the art folders for each weekday (paired sets).

## TRMNL (Seeed e-ink, 800×480, 4 greys)
- **Make files exactly 800×480.** The delivery server (`trmnl-cards`) Lanczos-rescales anything else.
- **4 levels: 0, 85, 170, 255** (`to_trmnl.convert`):
  - `bayer` = ordered 4×4: `v = px/85 + (B4[y%4][x%4] + 0.5)/16 − 0.5`, rounded. It looks cleaner on
    e-ink and is preferred.
  - `fs` = Floyd–Steinberg to the 4-grey palette.
  - `contrast` ≈ 1.1–1.15 helps colour art.
- **Mostly-black screens** are heavy on e-ink. `lighten_bg.lighten` finds near-black regions connected to
  the border (box-blur density + flood fill from the edge) and adds an ordered-dither pattern of white
  pixels there. It only ever adds white.
- **1-bit Mac art:** integer scale only (no resampling), so the original dithering stays crisp.
- **Preference that worked best:** clean title screens and full-screen images over muddy dithered B&W. Amiga
  title screens converted to grey carry more detail than the Mac ones.

### Posters (`tools/poster.py` in the mac-crpg-art folder)
Both layouts use a light parchment radial gradient (250 → 180) with a double rule border and corner
diamonds, and frames with a double rule (black / light / black). The finished poster is converted to
4-grey Bayer.
- **BT layout:** a framed logo band (2×) on top; three framed portraits (2×, 224×176) in a row; credits
  either cropped from the title as black ink or set in Liberation Serif Bold with no anti-aliasing.
  Dark plaques get a gamma lift (BT3: 0.6) so red logos survive the conversion to grey.
- **Side layout (for full 320×200 titles):**
  - the title at 512×320 framed on the left
  - one big monster (212×160) top right, with the credits under it (font shrinks until the widest line
    fits 218 px)
  - four monsters along the bottom
  - VGA sprites get a 0.8 gamma lift
