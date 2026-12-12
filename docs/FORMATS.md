# File formats

Notation: `u16`/`u32` little-endian unless marked BE. "Verified" means every record in the game decodes
and consumes exactly its stored length; anything else is labelled.

## 1. Interplay: Bard's Tale I–III, Wasteland, Dragon Wars

### 1.1 The BT Huffman chunk (BT1, BT2: DOS, Amiga, Mac) — `bt_bigpic.chunk`
```
u32 BE  unpacked size
u32     bit count (LE on DOS/Amiga as read; not needed to decode)
tree    MSB-first bit stream: bit 1 -> leaf, next 8 bits = symbol
                              bit 0 -> internal node: left subtree, ONE SKIP BIT, right subtree
data    MSB-first codes until `size` bytes are out
```
The skip bit is the trap: a Wasteland-style tree without it decodes garbage. bt.readthedocs leaves this
section as a placeholder, so there was no public spec to follow.

### 1.2 BT1 DOS `BIGPIC` — `bt_bigpic.bt1` (verified 63/63)
- u32 LE offset table (first offset = table size); each entry is a chunk (1.1).
- Chunk → RLE: `c & 0x80` → copy `c & 0x7f` literal bytes; else repeat the next byte `c` times.
- First 56×88 bytes = 112×88 EGA, 4 bpp, high nibble = left pixel. Then one zero byte.
- Tracks: u16 BE length (0 = end); body = frames `[u16 BE delay, (row, byte col, 4 bytes)*, FFFF]`, FFFF.
  Patch rows/cols are **screen** coordinates; the picture sits at row 16, byte column 8.
- Frames XOR onto the current image. **The delay comes before its frame.**
- Delay unit: assumed PC timer tick, 55 ms (eye blinks come out about 110 ms, which looks right).

### 1.3 BT2 DOS `BIGPIC` — `bt_bigpic.bt2` (61/64; the 3 failures are 1-byte dummies)
- Same table and chunk. The image is raw (no RLE), 4928 bytes, each row XORed with the row above.
- Tracks LE: u16 length (0 = end); body = script of `(u16 delay, u16 frame offset in body)`, ended by
  `(FFFF, u16 script index to loop to)`.
- A frame is a list of patches ended by FFFF. Patch = `u16 h`: bit 15 set, bits 12–14 = groups − 1
  (1–8 × 8 px), bits 0–11 = `row << 4 | 4-byte group`; then 4×groups bytes XORed in.

### 1.4 BT1 / BT2 Amiga `bards_data/pics` — `bt_bigpic.bt1_amiga`, `bt2_amiga`
- Same container, but the offsets are u32 **BE**. The chunk is identical.
- Each chunk starts with a 32-byte palette: 16 × u16 BE `0RGB` (4 bits each, ×17).
- **BT2 Amiga:** 4928-byte packed 4 bpp image with row XOR 56, like DOS BT2, but the 8 pixels of every
  4-byte group are stored **mirrored**.
  - Scripts are the DOS BT2 scripts in BE.
  - Patch = u16 BE: bits 13–15 = groups − 1, bits 0–12 = offset into a 40-byte-per-row bitplane screen
    (picture at row 15, x 16 px), then 4 bytes per group, one per bitplane (bit 7 = left pixel).
- **BT1 Amiga:** the disk is IPF only, so run `ipf2adf.py`, then `xdftool read bards_data/pics`.
  - After the palette: BT1 RLE of 4928 bytes = 4 whole bitplanes of 88 rows × 14 bytes, then a zero
    byte, padded to even.
  - Tracks: u16 BE length; frames `[u16 BE delay, patches, FFFF]`, FFFF ends the track, which loops to 0.
- Playback is the same as DOS: all tracks run at once.

### 1.5 BT3 Amiga `data/all.pic` — worked out from DOS `THIEF.EXE`
- `THIEF.EXE` is EXEPACK'd: `unexepack.py`, then disassemble with capstone.
- u32 BE offset table (85 pictures and an empty end entry). Each entry = u32 BE unpacked size (0x4D00)
  followed by an **Okumura LZHUF** bitstream (N = 4096, F = 60, ring buffer pre-filled with spaces).
  This is the same LZHUF as MM3.CC, so `mm3lzhuf.py` decodes it.
- 19712 bytes = 4 blocks of 4928 (112×88 packed 4 bpp, high nibble left, no row XOR).
  - Block k (k ≥ 1) is XORed with block k − 1 (THIEF.EXE 0x7367), which gives 4 full frames.
  - The engine (0x79c4) shows frame `(n+1) & 3` every 4 timer ticks: a 0-1-2-3 loop at about 220 ms.
- Palettes are in the `bard3` executable: 0x25978 = 9 × 16 words `0RGB`; 0x25a99 = palette index for
  each picture (85 bytes).
- DOS `HI.PIC`/`LOW.PIC` use the same chunks (LE table) with EGA colours.
- BT3 C64 portraits came from mlieshoff/bards-tale-iii-reverse-engineering (`make extract` → APNGs).
  The C64 monster order does **not** match the Amiga order.

### 1.6 Amiga title screens — `amiga_titles.py` (all 4 verified against renders)

All four are 320×200 with 32 colours. "Whole bitplanes" means plane 0 for every row, then plane 1, and so
on, which has to be re-interleaved for an ILBM-style renderer.

| game | file | layout |
|---|---|---|
| BT1 | disk root `title` | chunk → BT1 RLE over the **whole** output → 40064 = 32×u16 BE palette + 5 whole bitplanes |
| BT2 | `Harddisk/BT2/title` | chunk → 40064, same layout, no RLE |
| BT3 | `Harddisk/Thief/title`, `titlescreen` | standard IFF ILBM (`ilbm.load`); `titlescreen` has no logo |
| Dragon Wars | `Harddisk/DragonWars/title.pic` | DW Huffman with BE size → 64-byte palette + 12-byte header `014000c8002800c805000000` + 5 whole bitplanes |

How to find the layout fast: the unpacked size tells you (40000 = 5 planes of 8000; +64 = palette).

### 1.7 Wasteland DOS `ALLPICS1/2` — `wl_allpics` (kayahr's wastelib docs)
- Records run to EOF, with no header or count.
- Each record = an msq base block (96×84, 4 bpp, vertical XOR with stride 48) + an msq animation block.
  The animation block holds scripts of `(delay, update)` pairs ending 0xFF; updates are XOR patches
  ending 0xFFFF.
- Scripts run in parallel and loop; each step waits `delay + 1` ticks of about 55 ms (assumed).

### 1.8 Dragon Wars
**DOS `DATA1/DATA2`** — `dw_monsters` (port of DragonJars by Ben Cordes, CC BY-NC-SA 4.0):
- Chunk table: a 0x300-byte LE size table at the start of each file (0xFFFF = stored in the other file).
- Huffman: as in DragonJars.
- Monster N:
  - Chunk 0x8a+2N = image: x0, y0, x1, y1 bytes, then rolling-XOR 4 bpp.
  - Chunk 0x8b+2N = 4 tracks of XOR diffs, about 120 ms per update.
- Colour 6 is transparent.

**Amiga `data1`–`data6`** — `dw_amiga`:
- Same container spread over 6 files; the chunk's u16 unpacked size is **BE**.
- Monster N chunk 0x8a+2N:
  ```
  32-byte palette (16 x u16 BE 0RGB)
  u16 BE width px, rows, bytes/row, rows
  byte 40 (0x84?), byte 41 (bits 5-7 = x & 7), x (only x & ~7 counts), y   in the 140x136 combat window
  4 whole bitplanes (bit 7 = left px)
  ```
  The fine x position was found by minimising speckle after the patches are applied. Transparent = the
  corner colour (index 8 for all but one monster).
- Chunk 0x8b+2N = tracks:
  - Each track starts with a u16 offset to the next track (relative to this one; past the end means it's
    the last track).
  - Then a script of `(u16 frame offset, u16 delay)` relative to the track, ended by FFFF FFFF.
  - A frame is a list of patches ended by FFFF. Patch = `u16 h` (bit 15 set → a u16 group count follows,
    otherwise 1; `h & 0x7fff` = byte offset in a 160-px, 20-bytes-per-row window), then 4 bytes per group,
    one per plane, XORed in.

## 2. New World Computing: Might and Magic

### 2.1 CC archives (MM3, Xeen) — `cclist`, `xeen.CC`
- u16 count, then count × 8-byte index entries de-obfuscated with a rolling add:
  ```
  seed = 0xAC; b = rol8(b, 2) + seed; seed += 0x67
  ```
  Each entry: u16 name id, u24 offset, u16 size, u8 pad.
- Xeen bodies are XOR 0x35. MM3.CC bodies are not XORed, but each is LZHUF-compressed (`mm3lzhuf`;
  u16 BE uncompressed size; 556/556 decode).
- The name id is a hash (ScummVM `convertNameToId`): `t = c0; for c: t = ror16(t, 7) + c`, names
  upper-cased. To find a file, hash candidate names and test membership. That's how `NNN.MON`,
  `intro.raw` etc. were found.

### 2.2 Sprites — `xeensprite` (Xeen), `mm3sprite` (MM3)
- u16 frame count, then for each frame `u16 cell offset, u16 overlay cell offset (0 = none)`.
- Cell: `u16 xOffset, u16 width, u16 yOffset, u16 height`, then the scan lines.
- **Xeen scan lines:** per the ScummVM sprite code (the Xeen Wiki also documents it).
- **MM3 scan lines differ:**
  - `u16 length, u16 x`, then opcodes: `00–7f` = op + 1 literals; `80–bf` = skip `(op & 0x3f) + 1`;
    `c0–ff` = repeat the next byte `(op & 0x3f) + 3`.
  - `length == 0` is a blank line.

### 2.3 Xeen monsters (verified: 128 unique, both worlds)
- `NNN.MON` = 8 idle frames and `NNN.ATT` = 4 attack frames, drawn on a 320×200 canvas (cells are 250
  wide; the monster sits inside).
- Clouds sprites are in XEEN.CC and Darkside sprites in DARK.CC.
- Names are in `XEEN.MON` / `DARK.MON`. **Both are stored in DARK.CC.** They're 60-byte records: name[16]
  at 0, image number (= NNN) at +47, and the attack sound name in the last 10 bytes.
- Palette: `MM4.PAL` (6-bit VGA) in XEEN.CC.

### 2.4 Xeen / MM3 title screens
| title | where | how |
|---|---|---|
| Clouds of Xeen | XEEN.CC `intro.raw` + `intro.pal` | 64000 raw bytes, 320×200 |
| World of Xeen | DARK.CC `world.raw` + `dark.pal` | raw |
| Darkside of Xeen | INTRO.CC `title2.int` | 2 sprite frames of 160×200 = left and right halves, `dark.pal` |
| (animated Darkside logo) | INTRO.CC `title.int` | 10 frames, on black |
| throne-room scene | INTRO.CC `scene1.raw` + `dark.pal` | raw |
| MM3 Isles of Terra | MM3.CC decoded `logy5.raw` + MM3 palette | raw |

The MM3 palette is the 768 bytes at 0x39c of the decoded entry `8f99`. MM3 intro sprites are
`itit0–8.vga` (NWC logo, "presents", the Jon Van Caneghem logo, planet), `itxt.vga` (Corak) and
`lytp*/lyts*` (spaceship).

### 2.5 MM3 monsters — **incomplete**
Only 6 entries decode as 12-frame sprites at least 150 px wide (bosses and a dragon: `2759 29e2 73b4 da4a
f547 f957`). The regular monster sprites have not been matched to names. Next step: scan unnamed `.bin`
entries for 8-frame sprites of any width, or hash `NNN.MON`-style names with MM3's naming scheme.

### 2.6 Xeen shops — built with the author's shop scripts (not included)
`*.twn` sprites (tavern, trainer, guild, bank, blacksmith, temple; Clouds and Darkside). The talk and idle
overlays are composited at the ScummVM `locations.cpp` `drawAnim` positions (view origin 8,8).

### 2.7 Might and Magic I (Mac) — `rsrc` + `pict1`
- The resource fork of "Inner Sanctum" holds 159 PICT v1 resources:
  - 201–266 = monsters
  - 7275 = title (493×300)
  - 2000x = items
  - 7xx = wall and terrain tiles
- `pict1.render` walks PICT v1 opcodes and draws the bitmap ones (0x90/0x91 BitsRect/Rgn,
  0x98/0x99 PackBitsRect/Rgn) onto a 1-bit canvas.
- Extract with `unar -k visible` (which gives AppleDouble `.rsrc` files); `rsrc.fork()` unwraps them
  (magic 00051607, entry id 2).

### 2.8 Might and Magic II (DOS) `MONSTERS.16` — `mm2_monsters` (58/59 verified 2026-12-11)
- 75 × u32 LE offsets; 0 = unused slot (59 used). Entry = u16 LE unpacked size, u16 0, then **LZW**
  (LSB-first, 9–12-bit codes, 256 clear, 257 end, first free code 258, no early width change).
  Verified by consumption: every entry unpacks to exactly its stored size.
- Unpacked: u16 LE offset table (first value = table size in bytes). Section 0 = u16 list, probably the
  animation script (**not decoded**: the GIFs ping-pong through the patches instead). Section 1 = base
  picture, sections 2.. = 1–4 animation patches (eyes, legs, weapon arm).
- Picture = x, y, w, **h−1** bytes, then run-length bytes: high nibble = run−1, low nibble = EGA colour.
  Base = 84×87 at (0,0). Colour 5 (magenta) = background/transparent. Each patch replaces a region of
  the base on its own (not cumulative).
- Includes NPCs, shopkeepers and treasure chests as well as monsters. Slot 68 has another layout
  (table starts `03 00 14 00 …`), not decoded. Found from scratch: the MM1 `ScreenDecoder` (ScummVM) is
  2-bpp RLE with marker 0x7B, a different scheme. The other `*.16` files (walls, towns, `MASTER`,
  `ENDGAME`) are not tried yet; Mac/Amiga/C64 MM2 not tried (see PRIOR-ART).

## 3. Mac 1-bit: Bard's Tale I Mac, Wizardry I/II Mac
- **BT1 Mac** (`mac_bt1.py`):
  - `Data/images` (and the `bigpic` neighbours) = u32 BE offset table of 63 BT chunks → skip u16 →
    Mac PackBits → 224×176, 1 = black.
  - Crop at the frame edge (the first all-black column in x 208–221).
  - The animation bytes after each picture are **not decoded**.
  - `Data/Start` = the 512×342 title.
- **Wizardry I/II Mac**: 400K MFS disk images (`mfs.py`, handles DiskCopy 4.2 headers). The titles are
  MacPaint files (`macpaint.py`: 512-byte header, 720 rows × 72 bytes PackBits = 576×720).
- Mac PackBits: `c < 128` → c + 1 literals; `c > 128` → repeat the next byte 257 − c times; 128 = no-op.

## 4. Sir-Tech: Wizardry 8 — `slf`, `sti`
- `SLF` = the Jagged Alliance 2 library format.
  - 532-byte header: name[256], path[256], u32 count, …
  - Directory at the **end** of the file: count × 280-byte entries = name[256], u32 offset, u32 length,
    u8 state (0 = live), FILETIME.
- `DATA.SLF` → `PORTRAITS/{LARGE, MEDIUM, SMALL}/*.STI`.
- STCI:
  - LARGE/SMALL = 16-bit RGB565 uncompressed (flags 4, 64-byte header, 144×180).
  - MEDIUM = 8-bit INDEXED|ETRLE (flags 0x28): palette, then N sub-images (16-byte headers: u32 offset,
    u32 size, i16 x, i16 y, u16 h, u16 w).
  - **The animated faces are the MEDIUM ones:** sub-image 0 = base, 1–5 = eye layers (blink), 6–9 = mouth
    layers (talk). They're already positioned and transparent, so composite them over the base.
- Monsters are vertex-animated 3D models (`MONSTERS.SLF` `.MON`), not 2D sprites. Not attempted.
- **Wizardry 6/7 monsters: exported with the Cosmic Forge (CF) editor**, the community Wizardry 6/7
  editor (forum: tapatalk.com/groups/cosmicforge). CF writes BMP animation frames; the author's build script
  keys out the 96,96,128 background, drops approach frames smaller than 45 % of the largest
  frame, and plays them at 300 ms. We did not decode `MON*.PIC` (Wiz7) or `DISK*.HDR` (Wiz6) ourselves.
  If CF exports again, reuse that rather than reverse-engineering.

## 5. Realms of Arkania (attic / Fanpro)
- **RoA1 `BLADE.DAT`:**
  - u32 offset table with 308 entries. Names are in BLADEM.EXE starting at "PLAYM_UK"; they line up to
    about entry 152, then drift about 3 entries.
  - Many entries are PowerPacker (`pp.py`): u32 length + PP data + a 4-byte trailer (24-bit BE length +
    skip bits).
- **RoA1 heads** (`DSAGEN.DAT` → `HEADS.DAT`):
  - Header u8 2, u16 62, u16 32, u16 32, u32 sizes; then PP frames → 62 × 32×32, colour slots 32–63.
  - Head palette = BLADEM.EXE @138147 / GEN.EXE @59214, 96 bytes. It was found by matching colours from a
    DOSBox capture.
- **RoA1 monsters:** `MONSTER` + `MONSTER.TAB`, 37 isometric combat figures. The palette is only partly
  solved (skeletons and mummies come out wrong).
- **RoA2 `STAR.DAT`** (`stardat.py`): extracted offsets come out 3 bytes late. **RoA3 `RIVA.ALF`:**
  directory near the end.
- Neither has animated faces: neighbouring head frames are different people.

## 6. Others
- **Dungeons of Dredmor `.spr`** (`spr.py`, 698/698): `'SPR'`, u16 frames, u16 w, u16 h, then for each
  frame: u16 delay ms + 768-byte RGB palette + w×h pixels. Index 0 is transparent (set
  `im.info['transparency'] = 0`).
  - Animations come from `monDB.xml` (idle/attack/hit/cast/die, facing down). Palette-tint variants share
    sprites. The hero/fhero animations are PNG + `.xml` frame lists.
- **Doom 2** (`wad.py`): standard WAD + patch format. The status-bar face is `STF*`:
  - `STFST{h}{0-2}` = eyes for health level h
  - `STFTL/TR` = head turned left/right
  - `STFOUCH`, `STFEVL` (evil grin), `STFKILL` (rampage), `STFGOD0`, `STFDEAD0`
  - Draw each face on `STBAR` x 144–176 at (143, 168) minus the patch offsets, as the game does.
- **Amiga disks:** `ipf2adf.py` rebuilds standard AmigaDOS MFM tracks from IPF (CAPS/INFO/IMGE/DATA
  records) with no capsimg. Protected tracks are reported and zero-filled. Then use amitools `xdftool`.
- **IFF ILBM** (`ilbm.py`): BMHD/CMAP/BODY, ByteRun1, interleaved rows of `((w+15)//16)*2` bytes per
  plane.
