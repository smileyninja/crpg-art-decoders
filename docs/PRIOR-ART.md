# Prior art (checked 2026-12-07 / 12-08)

| source | covers | gap we filled |
|---|---|---|
| [bt.readthedocs.io](https://bt.readthedocs.io/en/latest/_sources/file_formats.txt) (btdevel, 2011) | BT file list; MS-DOS notes | Huffman and indexed-file sections are placeholders; no picture format |
| [kayahr wastelib](https://kayahr.github.io/wastelib/documents/Formats.ALLPICS_Format.html) / Wasteland Suite | Wasteland ALLPICS, Huffman, vertical XOR — complete | nothing; followed as written |
| DragonJars (Ben Cordes, CC BY-NC-SA 4.0) | Dragon Wars DOS engine incl. monster animation | Amiga variant (BE sizes, bitplanes, patch format) |
| mlieshoff/bards-tale-iii-reverse-engineering | BT3 C64 extraction to APNG | Amiga `all.pic` (LZHUF + XOR frames), from THIEF.EXE |
| ScummVM Xeen engine (GPL) + [Xeen Wiki](https://xeen.fandom.com/wiki/File:DARK.CC-022.ATT-MM4.PAL.Cel2.png) | CC archives, name hash, sprites, MonsterStruct, shop anim positions | MM3 LZHUF + MM3 sprite opcodes (mm3-xeen project) |
| [Vogons thread on Xeen formats](https://www.vogons.org/viewtopic.php?p=449173) | says the Xeen Wiki covers almost every M&M4/5 format, no tools | — |
| Cosmic Forge (CF) editor, [forum](https://www.tapatalk.com/groups/cosmicforge/mac-t88.html) | Wizardry 6/7: data, saves, portraits; exported the monster BMP frame sets we use | none: used its output as-is |
| JA2 Stracciatella | SLF library + STCI images | Wizardry 8 portrait layer order (eyes/mouth) |
| Doom wiki, SLADE, omgifol | WAD/patch formats | none needed |
| libxmp `ppdepack.c` | PowerPacker | — |
| Inside Macintosh | resource forks, PICT v1, MFS, PackBits | BT1 Mac picture container |
| [DOS Game Modding Wiki](https://moddingwiki.shikadi.net/) | many DOS sprite formats | none of these games' picture formats |
| hughc/pixel-art-server, esp32 GIF players | GIF playlists on LED panels | push-model rotator with themes |

No single reference covering the Interplay Amiga picture formats existed when this was written. That's
the main reason for this repository.
