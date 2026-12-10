# Sumbreak

LinkedIn tells guests: "Drag to combine matching neighbor cells. Repeat until
one cell remains." Every cell holds a numbered tile, or a x2, x4 or +2 tile.
Dragging a tile onto a neighbour with the same number merges them: the
neighbour now shows the sum, and the dragged tile's cell stays empty. A x2
tile merges with any number next to it and doubles it; a x4 tile multiplies
it by 4. Both are *factor tiles* below. A +2 tile merges with any number next
to it and adds 2 to it. All three are *special tiles*.

```
uv run python -m engines.sumbreak examples/sumbreak/sumbreak1.png -o solved.png
```

## The rules, as tried on LinkedIn

The one-line rules leave a lot open, so on 2026-11-18 a guest tried them on
the first board (sumbreak1.png):
- **Neighbours** are the cells above, below, left and right. Two equal tiles
  on a diagonal don't merge.
- **Tiles never move.** An emptied cell stays empty, a tile can't be dragged
  into one, and a merge never reaches across one.
- **The sum goes where the tile is dropped.** Clicking a tile and then its
  neighbour does the same as dragging it there.
- **Undo** takes back the last merge, one per click. Ctrl+Z does nothing.
- **Two looks.** Some guests see square tiles; others see circles that grow
  with their number (sumbreak2.png, sumbreak3.png), on the same grid. With
  squares, an invisible button covers each whole cell, so a press anywhere
  in it counts. The circles' page wasn't looked into. Presses land at
  random up to 0.3 of a cell off the middle, which can be outside a 1's
  circle (0.19 of a cell across from its middle), and the one guest play
  whose result icon showed circles merged every tile.
- After the last merge, the lone tile shows for a moment, then a blank page
  with LinkedIn's logo, then the result screen (sumbreak-result1.png). Since
  2026-11-20, the tiles first fall to the bottom of the page and lie there
  for a moment, so the player saves only a screen after the blank page (see
  [The final screen](../play/README.md#the-final-screen)).

On 2026-11-20 the daily board (sumbreak5.png) had two **x2 tiles**: purple
squares with "×2" on a pale diamond, called "Multiply by 2" for screen
readers. The How to play a guest sees still has only the one line above, so
a guest tried them on that board:
- **A x2 tile doubles the number it merges with, either way round.** A 1
  dragged onto it leaves 2 on the x2 tile's cell; the x2 tile dragged onto a
  1 leaves 2 on the 1's cell. The x2 tile dragged onto a 4 leaves 8, and a 16
  dragged onto it leaves 32. Only neighbours were tried, and the solver
  merges it only with a neighbour, as any tile.
- **Undo** brings a merged x2 tile back.
- The board was won with 7 merges, ending in 32. Without doubling its
  numbers add up to 27, which no merges of equal numbers can make.
- **Not known:** what two x2 tiles do when merged. sumbreak5's aren't
  neighbours, so it wasn't tried, and the solver never merges two of them.
- **The look with circles** draws a x2 tile as a purple scalloped circle
  with "×2" in it, as big as a 4's circle (sumbreak6.png, the same board).

On 2026-11-22 the daily board was the first **4x4** board (sumbreak8.png with
squares, sumbreak9.png with circles), and the first with numbers of three
digits: 128, 256 and 512, adding up to 1024. It holds only plain numbers, so
the rules above cover it. The card is as wide as on 3x3 boards, so the cells
are smaller (99 px rather than 132). A circle is 0.4 of a cell across for a
1 and grows by about 0.075 of a cell with each doubling, but stops at 0.9 of
a cell from 128 on, so the 128, 256 and 512 circles one above the other
don't touch. The owner reported it as not solvable: with circles, the thin
3 of the 32 was refused as an unknown sign (see
[Digit or symbol](#digit-or-symbol-how-well-a-mark-must-match)), so the
player found no board it could read.

On 2026-11-27 the daily board (sumbreak10.png, with circles) had the first
**x4 tile**: a purple scalloped circle with "×4" on it, in the x2 tile's
colours and as big as a 4's circle. The daily guest check refused it, as it
then refused every factor but 2 (issue #53). Assumed, as for x2: **a x4 tile
multiplies the number it merges with by 4, either way round.** Without
multiplying, the board's numbers add up to 58, and only a x4 tile on a 2
adds the 6 that makes 64. A guest won it on 2026-11-27 with 8 merges, ending
in 64: the two 1s merged, and that 2 dragged onto the x4 tile left an 8 on
its cell, which then merged with the 8 beside it. A x4 tile dragged onto a
number wasn't tried. **Not known:** what two factor tiles do when merged; the
solver never merges them.

On 2026-12-06 (Sumbreak #19) the daily boards had the first **+2 tiles**:
purple diamonds, in the factor tiles' colours, with "+2" on them, and the
first numbers that are no 1 doubled. The daily guest check, at 15:17, got a
3x3 board (sumbreak11.png: 1 1 1 / +2 2 +2 / 3 6 6) and refused the diamonds
as shapes that are no tile (issue #55). A guest at 15:27 got a 4x4 board with
four +2 tiles and three empty cells (sumbreak12.png), and so did the next
guest: LinkedIn showed guests two boards that day. Both are drawn with
circles; how a +2 tile looks among squares is not known.
- **A +2 tile adds 2 to the number it merges with.** sumbreak11's numbers add
  up to 20, and its two +2 tiles make it 24 (12 + 12); sumbreak12's add up to
  92, and its four make it 100. The guest player won sumbreak12 with 12
  merges, ending in 100: each +2 tile took a number dragged onto it (3, 4, 10
  and 48), and the sum stayed on the +2 tile's cell. A +2 tile dragged onto a
  number wasn't tried; the solver assumes, as for factor tiles, that it adds
  2 either way round.
- An emptied cell in the look with circles is a small beige disc, too pale
  to be taken for a tile.
- **Not known:** what a +2 tile does with another special tile; the solver
  never merges them.

On 2026-12-08 the daily guest check got a 3x3 board with circles
(sumbreak13.png: 1 1 2 / 4 x2 2 / 8 8 4) and refused it, as its tiles were
not evenly spaced (issue #57). The board itself has nothing new for the
rules. Its x2 tile is a 12-pointed starburst rather than a scalloped circle,
and was already read as a x2 tile by its "×2". Its numbers add up to 30, and
the x2 tile on a 2 makes it 32. What was new is a note under the Undo and
Hint buttons: "Sumbreak is getting a glow up! You may notice [a round 2]
instead of [a square 2], but the rules and gameplay stay the same". Its two
small tiles, 20 px across (0.15 of a cell), were taken for tiles of the
board: both are in line with a column, 1.2 and 1.3 cells below the last row,
close enough to be linked to it (see [OCR](#ocr), step 2). The board a guest
got on 2026-12-10 (Sumbreak #22: 1 2 1 / 1 2 1 / 2 2 4, circles) showed no
note, and the guest player won it in 0:23. The daily guest check got the
same board that day with the note (sumbreak14.png) and refused it the same
way (issue #68), but it ran at 00:14 UTC on the code from before that fix,
which was merged 23 minutes after the run started. With the fix it reads, at
1, 1.5 and 2; there the note's square 2 is in line with the first column,
whose last tile is a 2 too. Whether the note keeps coming back, or squares
go for good, is not known.

## Solver

Numbers only grow, so a tile with the smallest number on the board can only
ever merge with another tile of that number or with a special tile, and that
tile must already be its neighbour (a special tile that took something else
shows more than the smallest number). So the smallest tiles are paired off
first. Each one is a *unit*, and its options are its merges: onto an equal
or special neighbour, or that neighbour onto it. The search branches on the
unit with the fewest options. One with none is a dead end, and one with a
single option is forced.

A merge isn't an option if the board it leaves can't end in one tile:
* the tiles fall apart into groups with empty cells between them, which can
  never meet again;
* a tile has no neighbour with its number or a smaller one, which could grow
  to it, nor a special tile. Its neighbours only grow or leave, so it is
  stuck;
* the smallest tiles can't each get a partner of their own: a neighbour with
  their number, or a special tile. Neighbours are on cells of different
  colours of a chessboard, so this is a matching, found by augmenting paths;
* on a board without +2 tiles, the tiles up to some number t, in a group
  that touches, can't end up as tiles of 2t or 4t. They can only merge with
  each other and with the
  group's factor tiles until they pass t, and they can't stay at t or
  below, so each leaves as 2t or, multiplied by 4, as 4t: a multiple of 2t.
  Merging two keeps the group's sum; a x2 tile adds a number up to t, the
  smallest one doubled a few times, and a x4 tile three times such a number.
  So a group r short of a multiple of 2t, counted in smallest numbers, needs
  factor tiles that add at least as many ones in binary as r has: one for a
  x2 tile, two for a x4 tile (3 is 11 in binary).

The last check is only valid on boards where every number is the smallest
one doubled. Merging and multiplying by 2 or 4 keep a number's odd part, so
without +2 tiles no other board can end in one tile, and `solve` returns None
for it. A +2 tile changes the odd part (1 + 2 is 3), so on a board with one
the numbers may be anything, and the last check is left out; the others
still hold. On boards of the smallest number doubled, a smaller neighbour
always doubles up to a tile's number, so "smaller" in the second check asks
no less than "doubles up to it" did before +2 tiles. Merges that leave a hole
at the edge of the board are tried first, because a hole in the middle more
often cuts the tiles apart later. Boards already seen to fail are
remembered. Two special tiles are never merged, since what that does is not
known.

Measured on 30 random boards per size. The generator breaks a tile in halves
again and again until the grid is full; on boards with x2 tiles some breaks
leave a half and a x2 tile instead, and on boards with x4 tiles a quarter and
a x4 tile (`tests/sumbreak/generator.py`):

| Board | x2 tiles | Median | Slowest | Boards with a wrong guess |
|---|---|---|---|---|
| 3x3 | none | 0.9 ms | 1.4 ms | 0 of 30 |
| 3x3 | 2 | 0.8 ms | 1.6 ms | 1 of 30 |
| 5x5 | none | 11 ms | 27 ms | 17 of 30 |
| 5x5 | 3 | 14 ms | 94 ms | 25 of 30 |
| 5x5 | 6 | 14 ms | 128 ms | 28 of 30 |
| 7x7 | none | 44 ms | 282 ms | 23 of 30 |
| 7x7 | 6 | 87 ms | 0.9 s | 28 of 30 |
| 7x7 | 12 | 181 ms | 1.3 s | 30 of 30 |
| 8x8 | none | 104 ms | 1.2 s | 24 of 30 |
| 8x8 | 8 | 245 ms | 0.8 s | 29 of 30 |
| 8x8 | 16 | 643 ms | 35 s | 29 of 30 |

With x4 tiles, measured on 2026-11-27 the same way:

| Board | x2 tiles | x4 tiles | Median | Slowest | Boards with a wrong guess |
|---|---|---|---|---|---|
| 3x3 | none | 1 | 0.8 ms | 1.4 ms | 5 of 30 |
| 3x3 | 1 | 1 | 0.8 ms | 1.6 ms | 10 of 30 |
| 5x5 | 1 | 2 | 11 ms | 34 ms | 25 of 30 |
| 5x5 | none | 4 | 8 ms | 63 ms | 24 of 30 |
| 7x7 | 3 | 3 | 64 ms | 0.7 s | 29 of 30 |
| 7x7 | none | 6 | 62 ms | 1.5 s | 28 of 30 |
| 8x8 | 4 | 4 | 144 ms | 1.9 s | 29 of 30 |
| 8x8 | none | 8 | 114 ms | 1.7 s | 30 of 30 |

With +2 tiles, measured on 2026-12-06 the same way; a break that leaves a +2
tile leaves the number less 2 beside it, so the numbers are no longer powers
of 2:

| Board | +2 tiles | x2 tiles | x4 tiles | Median | Slowest | Boards with a wrong guess |
|---|---|---|---|---|---|---|
| 3x3 | 2 | none | none | 0.9 ms | 1.3 ms | 8 of 30 |
| 4x4 | 4 | none | none | 2.3 ms | 11 ms | 18 of 30 |
| 5x5 | 3 | none | none | 8 ms | 30 ms | 24 of 30 |
| 5x5 | 6 | none | none | 5 ms | 39 ms | 27 of 30 |
| 6x6 | 4 | 1 | 1 | 14 ms | 82 ms | 28 of 30 |
| 7x7 | 6 | none | none | 21 ms | 165 ms | 27 of 30 |
| 7x7 | 12 | none | none | 25 ms | 102 ms | 30 of 30 |
| 8x8 | 8 | none | none | 64 ms | 0.5 s | 30 of 30 |
| 8x8 | 6 | 2 | 2 | 65 ms | 2.6 s | 30 of 30 |
| 8x8 | 16 | none | none | 46 ms | 1.0 s | 30 of 30 |

Without the last check, which needs powers of 2, these are no slower than
boards with as many factor tiles. sumbreak11 takes 0.5 ms and no wrong
guess, sumbreak12 0.6 ms with a wrong guess, which the player shows.
sumbreak13, a 3x3 board with a x2 tile (2026-12-08), takes 0.6 ms and no
wrong guess; sumbreak14, a 3x3 board of numbers (2026-12-10), 0.4 ms and no
wrong guess, and sumbreak13 0.5 ms on the same machine that day.

These boards are crowded with small numbers, which pair up in the most ways.
A factor tile goes with any number, so it adds ways too: with a quarter of
an 8x8 board's cells x2 tiles, 13 of 30 boards take over a second, and the
slowest tries 68,000 merges. A x4 tile adds about as many ways as a x2 tile.
The daily boards so far are 3x3, with 2 x2 tiles on sumbreak5, which takes
0.3 ms, and a x4 tile on sumbreak10, which takes 0.4 ms, and one 4x4
(sumbreak8, up to 512), which takes 0.7 ms and no wrong guess. With numbers as spread out as
sumbreak1's (128 on a 3x3, three doublings more than the fewest that fill
it), 8x8 boards take at most 0.4 s, and with 8 x2 tiles 3.4 s (median
0.18 s). sumbreak1 itself takes 1 ms and no wrong guess. Without the checks, the search took up to 7 s on 7x7 boards.

## OCR

There are no grid lines, so the shared grid finder can't be used; the tiles
show where the cells are.

1. **Tiles:** pixels whose colour channels differ by more than 40 (tiles
   90–200; the card, the page and an empty beige cell under 15) are cut into
   blobs of touching pixels, with a union-find over each row's runs. A blob is
   a tile if it is about as high as wide and fills at least 65% of its box (a
   square 98%, a circle 79%, the scalloped x2 and x4 circles 75%). The +2
   tile's diamond fills 54%, and the x2 tile drawn as a 12-pointed starburst
   63% (sumbreak13.png; drawn ones 55-67%), so a blob filling at least 40%
   is a tile too if it shows "×2", "×4" or "+2".
2. **Board:** tiles whose middles are level make up a row, and tiles one
   above the other a column. The step between cells is the most usual
   distance from a tile to the nearest one in its row or column. On a board
   that can be solved, every tile has a neighbour one step away. So the board
   is the biggest group of tiles linked that way, and coloured things
   elsewhere aren't part of it, even right above a column: a signed-in
   member's top bar has LinkedIn's blue logo, a red dot and a round photo.
   Nor is a tile less than 0.3 of a step across: the smallest tile, a 1's
   circle, is 0.38 of a cell. Since 2026-12-08 a note below the board may
   show a round and a square 2 in its text (sumbreak13.png). They are 0.15
   of a cell across on a 3x3 board and would be 0.2 on a 4x4 one, whose
   board is as tall. Both are in line with a column, less than 1.5 cells
   below the last row, so that close they would be linked to the board.
3. **Grid:** the pitch is the board's span divided by its number of steps.
   Rows and columns may be empty, and every tile must sit within 15% of a
   pitch of its cell's middle. A board has at least 3 rows and 3 columns. The
   result screen's icon is a 2x2 board of numbers.
4. **Numbers:** a number is printed in a darker shade of its tile's colour.
   Its ink, the pixels darker than halfway from the tile's colour to the
   darkest one, is cut into marks at empty columns, by the shared
   `split_glyphs` that `read_number` uses too. Paler edges would close the
   gap of a small 6, which then reads as 8. The glyph reader cuts and counts
   holes at the same halfway, but compares each digit's shape on its shades,
   0 at the tile's colour and 1 at the darkest: they show where a thin stroke
   lies to a fraction of a pixel, which a cut at halfway loses.
5. **x2, x4 and +2:** the digits of a number are all as tall. A mark under
   80% of the tallest is a sign, and so is one shaped like an x (two
   diagonals, give or take a pixel, and nothing at the middles of its sides,
   as a + would have) or like a + (a stroke down the middle and one across
   it, and its corners empty). "×2" is printed in a greyish purple, its ×
   58-64% as tall as its 2 and only 9 px across on circles; "×4" is printed
   the same way. "+2" is printed in a dark purple, its + 86% as tall as its
   2 (sumbreak11.png), so only its shape tells it from a digit. An x before
   the digits stands for "times" and a + for "plus": the digits after it are
   read, and ×2 makes a x2 tile, ×4 a x4 tile and +2 a +2 tile. The shared
   glyph reader drops short marks, so a × would read as nothing and ×2 as 2:
   signs never reach it.
6. **Refused:** `scan` raises ValueError rather than guess for
   - a tile with any other sign: an x alone, as on the result screen's icon
     (sumbreak-result1.png), a + alone, another factor such as ×16, another
     addend such as +6, or a sign that is neither x nor +;
   - a mark as tall as the digits that the shared glyph reader finds like no
     digit, such as a star (see below). Symbols shaped like a digit are
     still read as that digit;
   - a coloured shape on a cell, at least 0.3 of a cell across, that is no
     tile and doesn't show "×2", "×4" or "+2", such as a special tile of an
     unknown shape.
     A tile that is not seen would otherwise be read as an empty cell. This
     only covers cells of the grid the tiles span: a row or column at the
     edge with nothing but such shapes on it is not seen at all.

   The daily check and the player take a board that `scan` refuses as no
   board: they never play it.

### Digit or symbol: how well a mark must match

The shared glyph reader (`engines/vision/glyphs.py`) compares a glyph with
each digit by the cosine of their descriptors (1 for the same shape), and by
default answers with the nearest digit however poor the match: a + painted
on a tile read as 1 (issue #34). Sumbreak asks it for a match of at least
**0.58**. A mark that matches its nearest digit less is refused as an
unknown sign. The other games don't ask; see below why.

Sumbreak's digits are compared on their shades (see step 4) since
2026-11-22, when a thin 3 cut at halfway was refused. The Sumbreak rows are
measured that way, each screenshot as it is and at twice its size, with what
a cut at halfway gave in brackets. The other games read their own ink, as
measured on 2026-11-20 on every example board and on that day's daily
boards seen by a guest.

| Glyphs | Lowest match, as is | at twice the size |
|---|---|---|
| sumbreak1 (and sumbreak4, the same board later on) | 0.684 (0.672) | 0.755 (0.757) |
| sumbreak2 | 0.741 (0.693) | 0.785 (0.761) |
| sumbreak3 | 0.759 (0.725) | 0.751 (0.754) |
| sumbreak5 | 0.871 (0.855) | 0.900 (0.897) |
| sumbreak6 | 0.871 (0.842) | 0.873 (0.856) |
| sumbreak8, 4x4 with squares | 0.722 (0.693) | 0.792 (0.724) |
| sumbreak9, 4x4 with circles: the 32's thin 3 | **0.636 (0.572)** | 0.743 (0.710) |
| sumbreak10, with circles and a x4 tile (2026-11-27, shades only) | 0.741 | 0.785 |
| sumbreak11, 3x3 with +2 tiles (2026-12-06, shades only; 0.746 at 1.5) | 0.783 | 0.694 |
| sumbreak12, 4x4 with +2 tiles (2026-12-06, shades only; 0.698 at 1.5) | 0.713 | 0.702 |
| sumbreak13, 3x3 with a starburst x2 tile (2026-12-08, shades only; 0.827 at 1.25, 0.903 at 1.5) | 0.893 | 0.894 |
| sumbreak14, 3x3 with circles and the note (2026-12-10, shades only; 0.827 at 1.25, 0.872 at 1.5) | 0.893 | 0.894 |
| sudoku1, patches1, zip1, zip2 | 0.649 (sudoku1's 3) | 0.727 |
| Zip of 2026-11-20 (zip3.png) | 0.572 (a thin 3) | |
| Patches of 2026-11-20 | 0.662 (a 3) | |
| Mini Sudoku of 2026-11-20 | over 0.66 | |
| patches2, a clone site's pixel font | 0.411 | 0.322 |
| + on the 16 tile (read as 1) | 0.371 (0.354) | 0.486 (0.476) |
| five-pointed star on the 16 tile | 0.391 (0.391) | 0.382 (0.374) |
| + in Pillow's font, its 1 as tall as the 16's digits, on the 16 tile | 0.532 (0.545) | 0.542 (0.544) |

- **Sumbreak only.** On the Sumbreak boards the lowest real digit matches
  0.636 and the highest + 0.542, so 0.58 keeps real digits with a margin of
  0.056 and refuses a + with a margin of 0.038 or more. Cut at halfway, the
  32's 3 on sumbreak9 matched 0.572 and today's board was refused (issue
  #41). Comparing shapes on the shades lifts thin digits most, 0.064 for
  that 3. Where a board's lowest match goes down, it goes down by 0.034 at
  most (sumbreak9 at 1.5 times its size, 0.773 to 0.739), well above 0.58.
  The highest + doesn't come closer (0.545 cut). Across all games there is
  no such gap: on the Zip of 2026-11-20 a thin 3 matched only 0.572 too, and
  a threshold shared by every game would have to fit between the + and that
  3. Since +2 tiles (2026-12-06), a + as tall as the digits is known as a
  sign by its shape before the glyph reader sees it, and alone it is refused
  as such; the threshold still refuses the star and the other symbols.
- **Fractional screens.** A Windows screen scaled to 125% or 150% has
  devicePixelRatio 1.25 or 1.5. Today's board resized that way matches 0.656
  or more on the shades (0.633 cut at halfway), and the tests read it at 1.5.
- **The sets overlap anyway.** Symbols shaped like a digit match it as well
  as real digits do: ] 0.865, ! 0.815 and | 0.767 as 1, ? 0.777 as 2, a
  disc 0.710 as 3, an up arrow 0.706 as 1, @ 0.686 as 0 (2026-11-20, 45
  symbols printed on the 16 tile as tall as its digits: 29 of the 90 symbol
  glyphs were read as a digit, and every +, -, =, ~, %, <, >, *,
  five-pointed star, heart, triangle, diamond and right or down arrow was
  refused). On 2026-11-22, 44 symbols (the 32 printable ASCII ones and 12
  shapes) were printed on the 16 tile again, anti-aliased in its ink, and
  read both ways. The shades refuse at both sizes every symbol the cut
  refused, but four that were close: $ (0.570 cut, 0.587 shaded, as 8), a
  comma (0.514, 0.599, as 7) and a ring (0.550, 0.585, as 6) as they are,
  and a dot at twice the size (0.482, 0.717, as 3, as a disc already was).
  A " is refused now as it is (0.585, 0.556). Every +, -, =, ~, %, <, >,
  *, #, :, ;, five-pointed star, heart, diamond, check mark, thick x and
  left, right or down arrow is still refused at both sizes.
- **LinkedIn's 1 on round tiles** has a slab foot, which Pillow's 1 hasn't
  got. It matched only 0.471, no better than a +, so the reader also
  compares a 1 with Pillow's 1 with a foot added. On sumbreak2 it now
  matches 0.69 or more. No board of any game reads differently for it.

Tested on the real board in both looks, at devicePixelRatio 1 and 2, on a
game in progress with emptied cells, on the board with x2 tiles in both
looks at both scales, on the 4x4 board with numbers up to 512 in both looks
at 1, 1.5 and 2, on the board with a x4 tile (circles) at 1, 1.5 and 2, on
both boards with +2 tiles (circles) at 1, 1.5 and 2, on the board with a
starburst x2 tile and a note with two small tiles below it (circles) at 1,
1.5 and 2, on the board of 2026-12-10 under the same note at 1, 1.5 and 2,
and on the result screen (no board). sumbreak5.png is also edited to show an x alone and a
×16, which are refused, and a + or a star instead of its 16, which are
refused at both scales; sumbreak11.png is edited to show a + alone and a +6
on a diamond, which are refused. 6x6 boards with empty cells are
drawn the way LinkedIn draws them, as squares and as circles, at both scales
(`tests/sumbreak/pictures.py`), and so is a top bar with things above two of
the columns. So are 6x6 boards with x2 tiles, and with x2 and x4 tiles:
squares with a diamond, and starbursts with shallow and with deep points,
which are read; and starbursts so spiky that they fill a third of their box,
which are refused. A 6x6 board with +2 diamonds and numbers such as 3, 6
and 14 is drawn in both looks at both scales, and read. So is a 4x4 board
of circles with a round and a square 2, 0.2 of a cell across, in line with
two of its columns 1.25 and 1.45 cells below the last row. sumbreak13 reads
in 0.05 s, and at twice its size in 0.16 s, as fast as sumbreak12 (0.15 s);
sumbreak11 takes 0.21 s at twice its size (measured 2026-12-10). sumbreak14
reads in 0.05 s, and at twice its size in 0.15 s (measured 2026-12-10).

## Moves

Each merge is a drag from the tile onto its neighbour, a special tile's
merges too. A merge the solver takes back is undone with the Undo button, one click
per merge, newest first.
The player finds the button on the page by its text, because it isn't on the
board. On a big board the solver may take back dozens of merges. A person
tries a few things and then thinks harder instead, so only the first 5
merges that fail are made on the board. The search's later dead ends are
thought through without touching it.
