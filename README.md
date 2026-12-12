# crpg-art-decoders

Get the animated monsters, portraits and title screens out of classic CRPGs as GIFs and PNGs.
Python 3 + Pillow. **No game data included:** bring your own copy of each game.

<p>
<img src="docs/img/bards-tale-1-amiga.gif" height="112" alt="Bard's Tale I (Amiga)">
<img src="docs/img/bards-tale-3-amiga.gif" height="112" alt="Bard's Tale III (Amiga)">
<img src="docs/img/dragon-wars-amiga.gif" height="112" alt="Dragon Wars (Amiga)">
<img src="docs/img/wasteland.gif" height="112" alt="Wasteland">
<img src="docs/img/might-and-magic-xeen.gif" height="112" alt="Might and Magic: World of Xeen">
<img src="docs/img/wizardry-8.gif" height="112" alt="Wizardry 8">
<img src="docs/img/doom-2.gif" height="112" alt="Doom 2">
</p>

## For humans

**Games:** Bard's Tale I–III, Dragon Wars, Wasteland, Might and Magic I–V, Wizardry I/II/8,
Realms of Arkania 1–3, Dungeons of Dredmor, Doom 2 (DOS, Amiga and Mac versions, see the
[full table](#quick-map-game--file--decoder)).

**Made for small screens:** a 64×64 LED matrix, a 2.8" ESP32 display and a TRMNL e-ink panel.

<img src="docs/img/trmnl-poster.png" width="400" alt="Bard's Tale III title as a 4-grey e-ink poster">

**Use it:** each file in `decoders/` is a stand-alone module. For example, the Doom 2 face:

```python
import sys; sys.path.insert(0, "decoders")
from wad import Wad
from stable_gif import save_stable

wad = Wad("DOOM2.WAD"); pal = wad.palette()
frames = [wad.patch(n, pal)[0] for n in ("STFST00", "STFST01", "STFST02")]
save_stable(frames, "doomguy.gif", 400)
```

**Licence:** MIT, except `decoders/dw_monsters.py` (CC BY-NC-SA 4.0, from DragonJars) and
`decoders/xeensprite.py` (GPL-3.0-or-later, from ScummVM). Game art belongs to its publishers.

---

## For AI agents

Read this section before decoding any of these games: the formats are already worked out, so don't re-derive them.

| path | contents |
|---|---|
| [docs/FORMATS.md](docs/FORMATS.md) | every file format, byte by byte, with what was verified and what is still a guess |
| [docs/OUTPUTS.md](docs/OUTPUTS.md) | decoded frames → 64×64 / 320×240 GIFs and 800×480 4-grey e-ink; the posters |
| [docs/PRIOR-ART.md](docs/PRIOR-ART.md) | outside docs and projects, and what they did / did not cover |
| `decoders/` | stand-alone Python 3 + Pillow decoders, one per format (no game-specific paths) |

Target displays: Trinity (ESP32 HUB75 LED, 64×64 GIF, ≤ ~200 KB, one subject per GIF), CYD (ESP32 2.8"
TFT 320×240, GIFs up to ~280 px), TRMNL (e-ink 800×480, 4 greys). Every format was read from
legitimately owned copies (Steam, GOG, original disk images); never commit game files or extracted art
other than the README examples in `docs/img/`.

### Quick map: game → file → decoder

| game (platform) | source file(s) | decoder | status |
|---|---|---|---|
| Bard's Tale I (DOS) | `BIGPIC` | `bt_bigpic.chunk` + `bt1` | 63/63 pictures + animation |
| Bard's Tale II (DOS) | `BIGPIC` | `bt_bigpic.bt2` | 61/64 (3 are 1-byte dummies) |
| Bard's Tale I (Amiga) | `bards_data/pics` on the IPF disk | `ipf2adf` → `bt_bigpic.bt1_amiga` | all, animated |
| Bard's Tale II (Amiga) | `bards_data/pics` | `bt_bigpic.bt2_amiga` | all, animated |
| Bard's Tale III (Amiga) | `data/all.pic` | `mm3lzhuf` + XOR frames (FORMATS §1.5) | 85, 4-frame loops |
| Bard's Tale III (C64) | via mlieshoff/bards-tale-iii-reverse-engineering | their `make extract` | APNGs |
| BT1/BT2/BT3 (Amiga) title | `title` / `BT2/title` / `Thief/title*` | §1.6 | all 4 decoded |
| Dragon Wars (DOS) | `DATA1`/`DATA2` | `dw_monsters` (dragonjars port) | animated |
| Dragon Wars (Amiga) | `data1`–`data6`, `title.pic` | `dw_amiga` | animated + title |
| Wasteland (DOS EGA) | `ALLPICS1`/`ALLPICS2` | `wl_allpics` (kayahr docs) | animated |
| Might and Magic IV/V (DOS) | `XEEN.CC`, `DARK.CC`, `INTRO.CC` | `cclist` + `xeensprite` | 128 monsters, shops, titles |
| Might and Magic II (DOS) | `MONSTERS.16` | `mm2_monsters` (LZW + nibble RLE) | 58 pictures + animation patches |
| Might and Magic III (DOS) | `MM3.CC` | `cclist` + `mm3lzhuf` + `mm3sprite` | title + 6 bosses; regular monsters not located |
| Might and Magic I (Mac) | resource fork, `PICT` | `rsrc` + `pict1` | 159 pictures + title |
| Bard's Tale I (Mac) | resource fork + `Data/Start` | `rsrc` + `bt_bigpic.chunk` + PackBits | 63 pictures + title |
| Wizardry I/II (Mac) | MacPaint title files on MFS disks | `mfs` + `macpaint` | titles |
| Wizardry 6 / 7 | exported with the Cosmic Forge editor (BMP frames) | — (CF) | animated, not decoded by us |
| Wizardry 8 | `DATA.SLF` → `PORTRAITS/*.STI` | `slf` + `sti` | 80 animated faces (blink/talk layers) |
| Realms of Arkania 1 | `BLADE.DAT`, `DSAGEN.DAT`→`HEADS.DAT` | `blade`, `dsagen`, `pp` | 62 heads (stills) |
| Realms of Arkania 2/3 | `STAR.DAT`, `RIVA.ALF` | `stardat`, `nvf2` | stills only — no animated faces exist |
| Dungeons of Dredmor | loose `.spr` + `monDB.xml` | `spr` | 698/698 sprites |
| Doom 2 | `DOOM2.WAD` `STF*` lumps | `wad` | status-bar face animations |
| Amiga disks generally | `.ipf` | `ipf2adf` (+ amitools `xdftool`) | standard AmigaDOS tracks |
| DOS EXEPACK | `.EXE` | `unexepack` | for disassembly (BT3) |

Some decoders (`blade`, `dsagen`, `stardat`, `unexepack`) are command-line scripts that read `sys.argv` when imported.

Helpers: `ilbm.py` (IFF ILBM + raw planar), `stable_gif.py` (one shared palette so static pixels don't
flicker), `to_trmnl.py` (800×480 4-grey, Floyd–Steinberg or Bayer), `lighten_bg.py` (dithered lighter
background for mostly-black e-ink screens).

### Conventions that save time

- **Look for an existing decoder first, then decode with an 8-sample probe, then build.** Most of these
  were solved by finding a near relative (BT Huffman ≈ Wasteland Huffman; Amiga BT ≈ DOS BT with bitplanes;
  Xeen ≈ MM3 with different RLE opcodes) rather than from scratch.
- **Endianness flips between ports.** Same container, BE on Amiga/Mac, LE on DOS — and sometimes only one
  field flips (BT Huffman: size BE, bit count LE; Dragon Wars Amiga: u16 size BE).
- **Animations are XOR patches** in every Interplay title (BT1–3, Wasteland, Dragon Wars): a base image,
  then tracks of (delay, patch) that XOR onto the current picture. Tracks run in parallel; the GIF is one
  full loop (lcm of track lengths) or capped at 60 s.
- **Verify by consumption**: a decoder is right when every record consumes exactly its stored length.
- Run anything reading game data with `python3 -I` and keep extracted data out of the code folder.

### Licences / credits

Own code unless noted. Ported pieces keep their upstream terms:
- `dw_monsters.py`: port of DragonJars (Ben Cordes), **CC BY-NC-SA 4.0**.
- `pp.py`: PowerPacker depacker after libxmp `ppdepack.c`.
- `mm3lzhuf.py`: LZHUF by Haruyasu Yoshizaki / Haruhiko Okumura.
- Xeen/MM3 container and sprite formats: ScummVM's Xeen engine (GPL) and the Xeen Wiki.
- Wasteland formats: kayahr's wastelib documentation.
Repository licence: MIT ([LICENSE](LICENSE)), except `dw_monsters.py` (CC BY-NC-SA 4.0) and `xeensprite.py`
(GPL-3.0-or-later), whose headers say so. Game names and art in `docs/img/` belong to their publishers.
