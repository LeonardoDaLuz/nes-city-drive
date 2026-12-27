# NES City Drive

A 3D city with traffic, running on an **NES** (6502 CPU at 1.79 MHz, MMC5 mapper). You walk around in third person, get into the car, drive through the blocks and get out again.

[![Gameplay video](docs/nes-city-drive.gif)](docs/nes-city-drive.mp4)

▶ **[Full video with sound (MP4, 31 s)](docs/nes-city-drive.mp4)**. The prebuilt ROM is [`nes-city-drive.nes`](nes-city-drive.nes).

- A city of 3×3 intersections, with 36 building lots
- 10 cars in traffic that take turns, reserve intersections and don't hit each other
- Full screen (256×240), with no status bar or border
- About 8 to 10 frames per second (from 6 to 12, depending on the place)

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
| Wall height (distance) | 256 | size |
| Slope (wall angle) | 24 (12 each way) | how much horizontal lines rise or fall |
| Horizontal compression | 32 | how much of the facade fits in 8 pixels |
| Position on the facade | 256 | which part of the window or wall is visible |

The distance is turned into a height twice, with two different scales. Above the horizon the steps are logarithmic: far away, one extra pixel matters; up close, it doesn't. Below the horizon they are about 0.6 pixels each, wherever the base of the building is on screen, so that the base comes out as a straight line.

## 2. The same facade at many angles and distances

Each picture below was built only from tiles that are in the ROM. The wall gets closer from left to right, and turns further sideways from top to bottom:

![The same facade at 6 distances and 4 angles](docs/img/02-fachadas.png)

Zooming in shows what changes in **one** tile. This is the 8×8 block covering the base of the same window, at 10 distances and 9 angles:

![The same tile at 10 distances and 9 angles](docs/img/03-um-tile.png)

These 90 situations use 73 different tiles: when two of them look alike, they share the same drawing. That saving is what makes the city fit in the cartridge.

## 3. Splitting vertical from horizontal

A direct table for the upper part of the buildings would need:

```
256 heights × 24 slopes × 15 rows × 2 building types  =    184,320 vertical cases
 32 compressions × 256 positions                      =      8,192 horizontal cases
184,320 × 8,192                                       ≈  1.5 billion tiles
```

The way out is to notice that a facade is made almost entirely of horizontal and vertical lines. The horizontal lines (sill, awning, roof) depend only on the vertical numbers. The vertical ones (window side, corner) depend only on the horizontal numbers. So each tile is the crossing of two codes:

![V code times U code gives the tile](docs/img/04-v-vezes-u.png)

- **V code:** for each pixel of the tile, which band of the building is there (wall, window, sill, awning...). The slope is already included.
- **U code:** for each pixel column, whether it is wall, frame, glass or corner.
- **Tile:** if V says "window band" and U says "glass", the pixel is glass.

The ROM holds smaller tables that give V and U, plus a `[V][U] → tile number` table. V applies to a single tile, while U applies to the whole column, so U is computed only once per ray.

## 4. The tile dictionary

That still leaves too many combinations. The Python generator ([`tools/genrua.py`](tools/genrua.py), [`tools/treinar.py`](tools/treinar.py)) reduces them with **vector quantization** (k-means, the same idea as reducing the colors of a photo, but with 8×8 blocks instead of colors):

1. **Merge similar codes.** The 184,320 vertical cases become 96 codes for each of 8 slope groups. The 8,192 horizontal ones become 114, plus 14 that cut the building's corner against the sky with pixel precision.
2. **Merge similar tiles.** Every V×U pair gets the picture it should show, and the results are grouped.
3. **Go back and choose again.** With the tiles fixed, each vertical and horizontal case picks the code that gives the smallest error; then the tiles are grouped again for the new choices. This repeats 6 times.

The target is not a formula but an **exact picture**: a reference renderer on the PC ([`tools/exato.py`](tools/exato.py)) draws 2,400 camera positions with one ray per pixel and no rounding, and the training compares every tile with what should be there.

| Part of the screen | Combinations | Tiles in the ROM |
|---|---|---|
| Facade, above the horizon | 98,304 | 16,100 |
| Storefront, below the horizon | 65,536 | 9,580 |
| Ground | 66,578 | 4,500 |

Two choices make a difference in the result:

- **Weighting by use.** Half of the training positions are random; the other half are on a street, looking along it, which is where the player usually is. Common things get more tiles; rare ones settle for a lookalike.
- **Blurred comparison.** The distance between two tiles mixes a slightly blurred picture with the sharp one. A line that is off by 1 pixel counts as almost the same, which is how the eye sees it.

The two complete tile books:

![The ROM's two books of scenery tiles](docs/img/05-dicionario.png)

And an enlarged sample:

![Some enlarged tiles](docs/img/06-dicionario-zoom.png)

### How much is lost

On the left is the same scene with one ray per pixel and no rounding, made on the PC. In the middle is what the NES shows:

![Exact picture, ROM picture and difference](docs/img/07-exato-x-rom.png)

Over 60 random positions, **8.9% of the pixels** differ on average (worst case: 11.9%). Most of it is edges that moved by a pixel or two. The visible cost is in distant windows and near the horizon.

A wrong pixel is not always an ugly one, so there is a second ruler: how far, in pixels, each line of the street is from the true straight line. The first version of the game drew the whole ground with code pairs, the way section 5 describes for the horizon. This is the difference, measured on 40 positions like the ones in the game:

| | First version | Now |
|---|---|---|
| Curb | 1.05 px | 0.65 px |
| Yellow center line | 0.52 px | 0.44 px |
| Base of the buildings | 0.70 px | 0.47 px |
| Wrong pixels on the facades | 23.1% | 14.0% |
| Wrong pixels on the whole screen | 14.6% | 9.2% |

![First version, current version and exact picture](docs/img/14-before-after.png)

Most of the error left in the curb is in the 4 tile rows next to the horizon.

## 5. The ground

Straight lines are where the eye catches every mistake, so the ground does not use the V × U split. In perspective, a straight curb is still a straight line on screen. The CPU works out that line and follows it across the tiles:

![The lines, what each tile is, and the result](docs/img/08-chao.png)

1. **Find the lines.** Each street has three: two curbs and the yellow center line. Only the nearest street of each direction can be seen below the first 4 tile rows, so there are at most 6 lines.
2. **Follow each line.** A line closer to horizontal goes column by column; a steeper one goes row by row. Each step is one 24-bit addition.
3. **Pick the tile.** The tile depends on the slope (31 steps for the curb, 15 for the center line), on where the line crosses the tile (steps of ¼ pixel for the curb, ½ for the center line) and, for the center line, on its width (12 steps).
4. **Fill the rest.** From bottom to top, each empty tile becomes road or sidewalk, depending on the last curb below it. Where two lines cross in the same tile, a corner tile goes there.

The position is never rounded along the way, so one tile continues exactly where the previous one ended.

The 4 rows next to the horizon show too many streets at once for that. There the ground is still a pair of codes: "where am I in x" and "where am I in y", with `[x][y] → tile number`, as on the facades.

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
- **Loops for the horizon rows in cartridge RAM.** They run from PRG-RAM, which leaves three ROM banks free for the tables they read.
- **The table byte is already an address.** Codes are stored with bit 7 set. The value read becomes the high byte of the next address (`$80`–`$FF`) directly, with no addition.
- **Logarithms instead of division.** Height and compression are stored on a logarithmic scale, so multiplying and dividing become adding and subtracting.
- **Copying behind the beam.** The 960 tile bytes go to a second, hidden screen over 4 vertical blanks. There is only one ExRAM, though, and changing it while the picture is being shown would display garbage. So an interrupt at line 159 copies each tile row just **after** the TV has drawn it. The copy takes about 2.65 scanlines per row and the TV takes 8, but the copy starts far enough behind that it never catches up.

Where the time goes, measured over 30 seconds standing on foot and 30 seconds accelerating in a straight line ([`tools/testes/perfil.c`](tools/testes/perfil.c)):

| Stage | On foot | Driving |
|---|---|---|
| Ground: lines | 20.2% | 25.6% |
| Ground: horizon rows | 4.5% | 10.0% |
| Rays | 16.2% | 12.6% |
| Sprites | 15.9% | 8.7% |
| Walls | 12.8% | 5.1% |
| Sending to the screen (NMI and IRQ) | 10.0% | 11.1% |
| Projection | 8.6% | 2.0% |
| Traffic, movement and physics | 6.0% | 7.4% |
| Waiting and everything else | 5.8% | 17.5% |
| **Frames per second** | **7.9** | **9.8** |

The numbers change with the place and with what is in view.

## Building

You need Python 3 with NumPy and Pillow, GCC, and `ca65`/`ld65` from [cc65](https://github.com/cc65/cc65).

```sh
make                              # generates the tiles (~3 min on 16 threads) and builds the ROM
make CC65=/path/to/cc65/bin/      # if ca65 is not in your PATH
make run                          # opens it in ares (flatpak)
make figuras                      # rebuilds figures 01 to 11 of this text
```

### Tests

The tests run the ROM in a windowless libretro core and compare the pixels on screen with what the Python generator expects. The cores are not in the repository: put `mesen_libretro.so` and `nestopia_libretro.so` in `tools/testes/nucleos/`.

```sh
PARTS="poses0 poses1 pe0 anda0 troca0" TRAF="pisca0 transito" tools/testes/roda.sh
```

In this version, 162 driving positions and 140 on-foot positions, with the camera still, came out without a single wrong pixel, and none of the 241 screens checked while driving was torn.

## Files

The code comments and file names are in Portuguese.

| File | What it does |
|---|---|
| [`src/rua.s`](src/rua.s) | the whole game, in 6502 assembly |
| [`tools/genrua.py`](tools/genrua.py) | the city, the scenery tiles and all the tables |
| [`tools/linhas.py`](tools/linhas.py) | the straight lines of the street, with the same integer math as the 6502 |
| [`tools/treinar.py`](tools/treinar.py), [`treino.py`](tools/treino.py), [`treino.c`](tools/treino.c) | training of the codes and tiles |
| [`tools/exato.py`](tools/exato.py) | the exact picture and the rulers that measure the error |
| [`tools/vqlib.py`](tools/vqlib.py), [`nearest.c`](tools/nearest.c) | nearest-tile search |
| [`tools/objetos.py`](tools/objetos.py) | cars and character as sprites |
| [`tools/carro.py`](tools/carro.py) | the car you drive, and the palettes |
| [`tools/fundo.py`](tools/fundo.py) | copies of the cars in background tiles |
| [`tools/figuras.py`](tools/figuras.py), [`figuras_rom.py`](tools/figuras_rom.py) | the figures in this text |
| [`tools/testrua.py`](tools/testrua.py), [`testtraf.py`](tools/testtraf.py), [`tools/testes/`](tools/testes) | tests, profiling and video recording |

## Limits

- It has only been tested in emulators (Mesen, Nestopia and ares), never on a real console.
- The emulator needs a complete MMC5: extended attributes, 32 KB of PRG-RAM and 1 MB of CHR.
- The first 3 tiles of the very first scanline always show as sky, because of an MMC5 limitation.
