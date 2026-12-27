# NES City Drive

A 3D city with traffic, running on an **NES** (6502 CPU at 1.79 MHz, MMC5 mapper). You walk around in third person, get into the car, drive through the blocks and get out again.

[![Gameplay video](docs/nes-city-drive.gif)](docs/nes-city-drive.mp4)

▶ **[Full video with sound (MP4, 28 s)](docs/nes-city-drive.mp4)**. The prebuilt ROM is [`nes-city-drive.nes`](nes-city-drive.nes).

- A city of 3×3 intersections, with 36 building lots
- 10 cars in traffic that take turns, reserve intersections and don't hit each other
- Full screen (256×240), with no status bar or border
- About 9 to 10 frames per second (from 6 to 12, depending on the place)

| NES button | Key in ares* | On foot | Driving |
|---|---|---|---|
| D-pad | Arrows | walk and turn | accelerate, brake, reverse and steer |
| A | X | get into the car, when close to it | accelerate |
| B | Z | with the D-pad, sidestep without turning the camera | brake, reverse |
| Start | Enter | get into the car, when close to it | get out of the car |

<sub>* With the settings in this repository (`make run`).</sub>

## The idea

The NES has no framebuffer to draw into pixel by pixel. The screen is a grid of 32×30 **tiles** (8×8-pixel blocks), and the CPU only says which tile goes in each position. Drawing 61,440 pixels per frame with a 6502 is out of the question.

So the game draws nothing. **A program on the PC draws the pieces of the city in advance, at many angles and distances, and stores them all in the ROM.** During the game, the CPU only works out which 960 ready-made tiles form the picture from that point of view.

That moves the problem somewhere else: there are hundreds of millions of combinations, and the ROM holds 65,536 tiles. The rest of this text is about making them fit, and picking them quickly.

## 1. One ray per tile column

The map is a grid of 32×32 cells of 3.5 m each. For each of the 32 tile columns, the CPU casts a ray until it hits a building. This is the raycasting used in Wolfenstein 3D, but with 32 rays instead of one per pixel.

![Rays on the map and the screen column each one decides](docs/img/01-raios.png)

Four small numbers come out of each ray:

| Number | Steps | What it changes in the picture |
|---|---|---|
| Wall height (distance) | 128, on a logarithmic scale | size |
| Slope (wall angle) | 24 (12 each way) | how much horizontal lines rise or fall |
| Horizontal compression | 32 | how much of the facade fits in 8 pixels |
| Position on the facade | 256 | which part of the window or wall is visible |

The logarithmic scale makes better use of the steps: far away, one extra pixel of height matters; up close, it doesn't.

## 2. The same facade at many angles and distances

Each picture below was built only from tiles that are in the ROM. The wall gets closer from left to right, and turns further sideways from top to bottom:

![The same facade at 6 distances and 4 angles](docs/img/02-fachadas.png)

Zooming in shows what changes in **one** tile. This is the 8×8 block covering the base of the same window, at 10 distances and 9 angles:

![The same tile at 10 distances and 9 angles](docs/img/03-um-tile.png)

These 90 situations use 72 different tiles: when two of them look alike, they share the same drawing. That saving is what makes the city fit in the cartridge.

## 3. Splitting vertical from horizontal

A direct table for the upper part of the buildings would need:

```
128 heights × 24 slopes × 15 rows × 2 building types  =     92,160 vertical cases
 32 compressions × 256 positions                      =      8,192 horizontal cases
 92,160 × 8,192                                       ≈  755 million tiles
```

The way out is to notice that a facade is made almost entirely of horizontal and vertical lines. The horizontal lines (sill, awning, roof) depend only on the vertical numbers. The vertical ones (window side, corner) depend only on the horizontal numbers. So each tile is the crossing of two codes:

![V code times U code gives the tile](docs/img/04-v-vezes-u.png)

- **V code:** for each pixel of the tile, which band of the building is there (wall, window, sill, awning...). The slope is already included.
- **U code:** for each pixel column, whether it is wall, frame, glass or corner.
- **Tile:** if V says "window band" and U says "glass", the pixel is glass.

The ROM holds smaller tables that give V and U, plus a `[V][U] → tile number` table. V applies to a single tile, while U applies to the whole column, so U is computed only once per ray.

## 4. The tile dictionary

That still leaves too many combinations. The Python generator ([`tools/genrua.py`](tools/genrua.py)) reduces them in two rounds of **vector quantization** (k-means, the same idea as reducing the colors of a photo, but with 8×8 blocks instead of colors):

1. **Merge similar codes.** The 92,160 vertical cases become 96 codes for each of 8 slope groups. The 8,192 horizontal ones become 114, plus 14 that cut the building's corner against the sky with pixel precision.
2. **Merge similar tiles.** Every V×U pair is drawn, and the results are grouped.

| Part of the screen | Code pairs | Tiles in the ROM |
|---|---|---|
| Facade, above the horizon | 98,304 | 16,100 |
| Storefront, below the horizon | 65,536 | 9,900 |
| Ground | 73,728 | 4,180 |

Two choices make a difference in the result:

- **Weighting by use.** The generator picks 2,600 random positions in the city and counts what appears on screen. Common things get more tiles; rare ones settle for a lookalike.
- **Blurred comparison.** The distance between two tiles is measured after a slight blur. A line that is off by 1 pixel counts as almost the same, which is how the eye sees it.

The two complete tile books:

![The ROM's two books of scenery tiles](docs/img/05-dicionario.png)

And an enlarged sample:

![Some enlarged tiles](docs/img/06-dicionario-zoom.png)

### How much is lost

On the left is the same scene with one ray per pixel and no rounding, made on the PC. In the middle is what the NES shows:

![Exact picture, ROM picture and difference](docs/img/07-exato-x-rom.png)

Over 60 random positions, **13.6% of the pixels** differ on average (worst case: 18.1%). Most of it is edges that moved by a pixel or two. The visible cost is jagged lines on the ground and in distant windows.

## 5. The ground

On the ground, the same split works with the two directions of the map. Streets only run along two axes, so each tile is the crossing of "where am I in x" and "where am I in y":

![Code for one axis, code for the other, and the final tile](docs/img/08-chao.png)

Moving one tile sideways on the screen means adding a fixed step to the map coordinate. So the ground loop does only this, per tile and per axis: add, read the table, store the code. A second loop then joins the two codes and writes the tile. Rows skip the columns at the left and right edges that are covered by walls.

## 6. What the MMC5 does

The MMC5 is the most capable cartridge chip Nintendo made for the NES (it is the one in the American Castlevania III). Three of its features are essential here:

- **One tile out of 16,384 in each position.** A plain NES sees only 256 background tiles at a time. With the MMC5's ExRAM, each screen position gets 6 extra bits for the tile number.
- **One palette per tile.** The usual limit is one palette per block of 2×2 tiles.
- **An interrupt on any scanline.** Halfway down the screen, at line 119, the game swaps the tile book. That gives the top and bottom halves 16,384 tiles **each**.

![The mid-screen book swap and the palette of each tile](docs/img/09-livros-e-paletas.png)

The MMC5's 8×8-bit multiplier also helps with the ray math.

## 7. Cars and character

The cars and the character are sprites, also drawn in advance on the PC from simple 3D models ([`tools/objetos.py`](tools/objetos.py)). Only half of the angles are stored; the other half is mirrored.

![The car at 9 angles and 7 of its 12 distances](docs/img/10-carro.png)

![The character at 5 angles and 7 poses](docs/img/11-personagem.png)

The NES shows **at most 8 sprites per scanline**, or 64 pixels of width, and a single car up close already goes past that. Three tricks work around the limit:

**The car you drive is mostly background.** It always stays in the same place on screen, so its body is made of background tiles, and sprites only do the edges and the tail lights:

![Body in tiles, edges in sprites, and the assembled car](docs/img/13-carro-dirigido.png)

**The other cars get a copy in the background.** When a scanline goes over 8 sprites, the game alternates which ones appear, and they flicker. To hide that, it puts a copy of the car behind them, made of ready-made background tiles. When a sprite vanishes for a moment, the copy is still there:

![Flickering pixels, without and with the background copy](docs/img/12-sprites-sem-pisca.png)

**The camera is high (2.4 m).** Seen from above, cars at different distances fall on different scanlines and compete less for sprites.

## 8. Saving time on the 6502

- **Unrolled loops.** The ground and wall loops are written out in full. The code jumps into the middle of them through a jump table, at the right point for the tiles that row or column needs.
- **Ground loops in cartridge RAM.** They run from PRG-RAM, which leaves three ROM banks free for the tables they read.
- **The table byte is already an address.** Codes are stored with bit 7 set. The value read becomes the high byte of the next address (`$80`–`$FF`) directly, with no addition.
- **Logarithms instead of division.** Height and compression are stored on a logarithmic scale, so multiplying and dividing become adding and subtracting.
- **Copying behind the beam.** The 960 tile bytes go to a second, hidden screen over 4 vertical blanks. There is only one ExRAM, though, and changing it while the picture is being shown would display garbage. So an interrupt at line 159 copies each tile row just **after** the TV has drawn it. The copy takes about 2.65 scanlines per row and the TV takes 8, but the copy starts far enough behind that it never catches up.

Where the time goes, measured over 30 seconds standing on foot and 30 seconds accelerating in a straight line ([`tools/testes/perfil.c`](tools/testes/perfil.c)):

| Stage | On foot | Driving |
|---|---|---|
| Ground | 28.1% | 38.4% |
| Sprites | 15.8% | 8.7% |
| Rays | 14.0% | 9.1% |
| Walls | 13.2% | 5.2% |
| Sending to the screen (NMI and IRQ) | 10.0% | 11.2% |
| Projection | 7.4% | 1.8% |
| Traffic, movement and physics | 6.4% | 7.5% |
| Waiting and everything else | 5.1% | 18.2% |
| **Frames per second** | **8.3** | **9.9** |

The numbers change with the place and with what is in view.

## Building

You need Python 3 with NumPy and Pillow, GCC, and `ca65`/`ld65` from [cc65](https://github.com/cc65/cc65).

```sh
make                              # generates the tiles (~30 s on 16 threads) and builds the ROM
make CC65=/path/to/cc65/bin/      # if ca65 is not in your PATH
make run                          # opens it in ares (flatpak)
make figuras                      # rebuilds figures 01 to 11 of this text
```

### Tests

The tests run the ROM in a windowless libretro core and compare the pixels on screen with what the Python generator expects. The cores are not in the repository: put `mesen_libretro.so` and `nestopia_libretro.so` in `tools/testes/nucleos/`.

```sh
PARTS="poses0 poses1 pe0 anda0 troca0" TRAF="pisca0 transito" tools/testes/roda.sh
```

In this version, 162 driving positions and 140 on-foot positions, with the camera still, came out without a single wrong pixel, and none of the 263 screens checked while driving was torn.

## Files

The code comments and file names are in Portuguese.

| File | What it does |
|---|---|
| [`src/rua.s`](src/rua.s) | the whole game, in 6502 assembly |
| [`tools/genrua.py`](tools/genrua.py) | the city, the scenery tiles and all the tables |
| [`tools/vqlib.py`](tools/vqlib.py), [`nearest.c`](tools/nearest.c) | vector quantization |
| [`tools/objetos.py`](tools/objetos.py) | cars and character as sprites |
| [`tools/carro.py`](tools/carro.py) | the car you drive, and the palettes |
| [`tools/fundo.py`](tools/fundo.py) | copies of the cars in background tiles |
| [`tools/figuras.py`](tools/figuras.py), [`figuras_rom.py`](tools/figuras_rom.py) | the figures in this text |
| [`tools/testrua.py`](tools/testrua.py), [`testtraf.py`](tools/testtraf.py), [`tools/testes/`](tools/testes) | tests, profiling and video recording |

## Limits

- It has only been tested in emulators (Mesen, Nestopia and ares), never on a real console.
- The emulator needs a complete MMC5: extended attributes, 32 KB of PRG-RAM and 1 MB of CHR.
- The first 3 tiles of the very first scanline always show as sky, because of an MMC5 limitation.
