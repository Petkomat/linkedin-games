# Wend

The board is a grid of letter tiles, some cells grey (no tile). Find the hidden
words of the given lengths:
- Each word runs along a path of tiles, stepping up, down, left or right.
- Every tile is used by exactly one word.

```
uv run python -m engines.wend examples/wend/wend2.png -o solved.png
```

## Dictionary

[`enable1.txt`](enable1.txt) is the ENABLE word list (172,823 words, public
domain), unchanged from github.com/dolph/dictionary. It includes rare words,
but every example still has exactly one answer with it.

## Solver: placements, then an exact cover

1. **Placements:** for each word length asked for, every path of tiles that
   spells a word of that length. The path search stops as soon as its letters
   stop being the start of any word of that length (a prefix set).
2. **Exact cover:** choose placements so that every tile is used exactly once
   and each length is used as often as asked. **Branch on the free tile that
   the fewest placements can still cover**, the same principle as the other
   solvers: no placements left is a dead end, and one is a forced move.

Boards hide decoy words, and the solver never commits to a word on its own:
a word is only kept if the rest of the board can still be covered. wend2
spells 10 three-letter words (HOG, GIN, NIL, ...), 8 four-letter words (GOLD,
WING, LINE, ...) and two six-letter ones (ENGINE, ENGILD), yet only one set
of words uses every tile.

Random 8×8 boards (random words written along a random path through every
cell):
- Picking one placement per length, in the order given, took more than 1 s on
  half of them.
- Branching on the tile with the fewest placements takes at most 17 ms.
- 10×10 takes at most 0.9 s and 12×12 up to 46 s. Real boards are 5×5.

## OCR

1. **Grid:** the shared lattice finder in [`engines/vision`](../vision).
   wend2.png is a high-resolution screenshot whose lines are too thick for it,
   so the finder retries on a half-size copy when the cells it finds aren't
   square.
2. **Grey cells:** a cell whose middle is a flat mid grey has no tile. Tiles
   are white, or green / pink while the player is selecting a word.
3. **Letters:** the tile's dark pixels go to the shared HOG glyph reader
   (`engines/vision/glyphs.py`). It narrows the candidates by number of holes
   (A, D, O, P, Q, R have one; B has two), then compares them with letters
   rendered from Pillow's bundled font. An I or a J is then decided by its
   shape: a J's foot reaches left of its stem, an I is a straight bar.
4. **Word lengths:** below the board, each word is a row of light grey
   squares. The squares in each row are counted; the wide grey Undo button
   isn't square, so it doesn't count. wend1.png is cropped above them, so it
   reads no lengths.

A tile covered by the mouse pointer can't be read, so take screenshots with
the pointer off the board.

### Fonts: Windows and the daily check

LinkedIn prints the letters in the browser's own font, so they look different
on different machines. wend1.png and wend2.png come from Chrome on Windows.
wend4.png is the board of 2026-12-10 as the daily guest check saw it, in
Chrome on Linux, with bolder, wider letters. Its J is a stem that drops below
the line and turns left in a short foot. Pillow's J sits on the line and
curls round, so the J's HOG matched Pillow's I 0.94 and Pillow's J only 0.12.
The J was read as an I, and the board had no answer. That is why the reader
now tells I from J by shape. The grid, the grey cells and the word lengths
(five rows of 4 squares, under a grey "Use a hint" bar that isn't square)
read as before.

wend4.png reads at its own size and enlarged 1.25, 1.75, 2, 2.5 and 3 times.
Enlarged 1.5 times, its M reads as an N. Even at its own size that M
matches Pillow's M only 0.71, because its V stops three quarters of the way
down, where Pillow's reaches the line. The daily check takes its screenshots
at device pixel ratio 1, and the Windows screenshots read at every size from
0.75 to 3 times.
