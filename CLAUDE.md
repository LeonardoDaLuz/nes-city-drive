# NES City Drive

3D city with traffic for the NES (6502 + MMC5). `README.md` explains the technique with figures; this file is the short version, plus what to know before changing the code. Code comments and file names are in Portuguese.

## The technique: VQ tile raycaster

There is no single standard name for it. It is **raycasting over pre-rendered, vector-quantized tiles**: the PC draws every 8×8 piece of the city in advance, and the 6502 only picks tile numbers. **No pixel is ever drawn at run time.** A frame is 960 tile numbers plus 960 ExRAM bytes (6 high bits of the tile number + palette).

| Part | Known as | Where |
|---|---|---|
| Find the walls: 1 ray per tile column (32) | raycasting (grid DDA) | `rays` in `src/rua.s`, `columns()` in `tools/genrua.py` |
| Draw tiles in advance at many angles and distances | pre-rendering | `vlow`, `vup`, `umask`, `wcompose` in `genrua.py` |
| Split each wall tile into V × U | separable decomposition | same functions; `walls` in `rua.s` |
| Merge similar codes and tiles | vector quantization (weighted k-means) | `tools/vqlib.py`, `tools/nearest.c` |
| Replace arithmetic with tables, on a log scale | lookup tables | `main()` in `genrua.py` |

### Walls

1. Each ray gives: height `L` (log of the distance), slope `s` (24), horizontal compression `d` (32), texture position `u` (256).
2. `V = vl/vu[s][L>>1][row]`: which horizontal bands cross the tile, with the slope included. One per tile.
3. `U = ucode[d][u]`: wall, frame, glass or corner for each pixel column. One per screen column. The last 14 of the 128 U codes cut a building's corner against the sky.
4. `tile = pair[slope group][V][U]`.

A direct table would need about 755 million tiles for the upper half alone. V × U plus VQ brings that down to 16,100.

### Ground

Same idea with the two map axes. Streets are axis-aligned, so `tile = pair[row group][code(x)][code(y)]`. Each axis advances by a fixed step per tile. `sector()` decides which axis uses list 0 or list 1; the generator and the 6502 must agree on it.

### Vector quantization

- Samples are weighted by how often they appear in 2,600 random camera positions.
- Tiles are compared after a blur, so a line that is off by 1 pixel counts as almost equal.
- Two rounds: first the V, U and ground codes, then the tiles of all code pairs.

### Screen

- Two books of 16,384 tiles: `BOOK[0]` for the top half, `BOOK[1]` for the bottom. The IRQ at line 119 swaps them.
- The nametable is double-buffered and sent over 4 vblanks.
- There is only one ExRAM. The IRQ at line 159 copies it row by row, just behind the beam. This is timing-critical.

### Sprites

Cars and character are pre-rendered from simple 3D models (`tools/objetos.py`). To live with 8 sprites per scanline, the body of the driven car is background tiles (`tools/carro.py`), and other cars get a background copy behind them when sprites start alternating (`tools/fundo.py`, `under` in `rua.s`).

## Rules when changing things

- **The Python model and the 6502 must match exactly.** `columns()`, `floor_codes()` and `frame_tiles()` repeat the 6502 arithmetic, rounding included. Change both sides together; the tests compare pixels.
- **Space is nearly gone.** The lower tile book is full, the upper one has 28 usable tiles left, and `prg.bin` fills 123 of the 128 PRG banks. Only sprite pages have room (92 + 19 pages of 1 KB). More detail in one place means fewer tiles elsewhere.
- **Codes are stored with bit 7 set** because the byte is used directly as the high byte of an address (`$80`–`$FF`).
- **Camera height** (`EYE` in `tools/carro.py`) must stay below 2.7 m, the top of the storefront, and `DP` must fit in 16 signed bits (there is an assert).
- **Keep the ground simple.** A zebra crossing used up most of the ground codes and made the curb and center line come out at the wrong slope.
- **Measure before optimizing.** Use `tools/testes/perfil.c`. The ground is the most expensive stage (28 to 38% of the time).

## Commands

```sh
make CC65=/path/to/cc65/bin/   # the trailing slash matters; leave CC65 out if ca65 is in the PATH
make run                       # opens in ares (flatpak)
make figuras                   # README figures 01 to 11
python3 tools/figuras_rom.py tools/testes/nucleos/mesen_libretro.so nes-city-drive.nes   # figures 12 and 13
PARTS="poses0 poses1 pe0 anda0 troca0" TRAF="pisca0 transito" tools/testes/roda.sh       # tests

gcc -O2 -w tools/testes/perfil.c -o build/perfil
build/perfil nes-city-drive.nes build/rua/labels.txt 1800                # standing on foot
build/perfil nes-city-drive.nes build/rua/labels.txt 1800 mode=0 b:10    # accelerating
```

- Changing any generator listed in the Makefile redraws all tiles (about 30 s).
- The tests need `mesen_libretro.so` and `nestopia_libretro.so` in `tools/testes/nucleos/` (not in the repository). A good run has `0 com erro` (no wrong pixels), `0 quebradas` (no torn screens) and `rc 0`.
- For a change that should not affect the game, rebuild and compare the ROM byte by byte with the previous one.
