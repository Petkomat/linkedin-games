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
   rendered from Pillow's bundled font. Four pairs that differ by one part
   are then decided by looking for the part, not by HOG: a J's foot reaches
   left of its stem (an I is a straight bar), an N's ink sinks across its
   middle third (an M's V goes down and up again), and a G's bar or a Q's
   tail makes its bottom right heavier than its bottom left (a C's or an
   O's isn't). Where the shape can't tell, because its measure lies between
   what the two letters measure or there is too little to measure, the HOG's
   choice stands.
4. **Word lengths:** below the board, each word is a row of light grey
   squares. The squares in each row are counted; the wide grey Undo button
   isn't square, so it doesn't count. wend1.png is cropped above them, so it
   reads no lengths. A row of squares must be at least 0.15 of the pitch
   tall. The squares measure 0.24 to 0.28 of it on wend2 and wend4 at every
   size from half to 3 times. Without that floor, resized pages gained words
   of one letter: the "How to play" box below has a light grey border with
   rounded corners, and its letters have grey anti-aliased edges, and a
   corner or an edge could leave a speck of grey as wide as it was tall. On
   wend4 at 0.5 to 3 times, in steps of 0.05, that happened at 31 sizes,
   among them Chrome's zoom of 67%, 80%, 90% and 110% and Windows' scaling of
   175%. Those specks measure 0.03 of the pitch at most, and once 0.09 (a
   letter's edge at 0.65 times).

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

Its M, C and O were close to the wrong letter too. The M's V stops three
quarters of the way down, where Pillow's reaches the line, so it matched
Pillow's M only 0.71; enlarged 1.5 times, a pixel of anti-aliasing beside
it made it Pillow's N. The C and O matched Pillow's G and Q within 0.06,
and printed a little lighter, the O read as a Q. These pairs are now decided
by shape (step 3 above):

| Linux letter | HOG: best, runner-up | shape measure | clearly this letter / the other |
|---|---|---|---|
| M, own size | M 0.71, Y 0.45 (N 0.40) | ink sinks 0.02 of the height | M up to 0.2, N from 0.4 |
| M, 1.5 times | N 0.72, U 0.63 (M 0.62) | 0.01 | |
| C, own size | C 0.79, G 0.73 | bottom right / bottom left 0.65 | C up to 0.85, G from 1.15 |
| C, 1.5 times | C 0.81, G 0.75 | 0.67 | |
| O, own size | O 0.86, Q 0.80 | the same about the hole, 1.04 | O up to 1.1, Q from 1.2 |
| O, 1.5 times | O 0.88, Q 0.86 | 1.02 | |

Between the bounds in the last column the shape can't tell, and the HOG's
choice stands. They come from 2,796 letters: every M, N, C, G and O on
wend1, wend2 and wend4, shrunk to 3/4 or enlarged up to 3 times, printed
lighter or darker, a pixel bolder, or with a stray pixel beside the box; and
M, N, C, G, O and Q from 12 to 54 px in DejaVu Sans Bold (the font Chrome on
Linux prints them in: its J is wend4's to the pixel), Arial, Arial Bold,
Segoe UI, Segoe UI Semibold, Verdana Bold and Tahoma Bold, and Pillow's.
- M sinks 0.34 at most and N 0.24 at least, both in small or black letters:
  in a small M the middle third is a few columns and its V looks lopsided
  there. Nine M's in ten sink less than 0.1, and 99 N's in 100 0.4 or more.
- C's bottom right holds up to 1.00 of its bottom left (Arial, 16 px tall)
  and G's from 0.97 (DejaVu Sans Bold, 16 px tall), because a G's bar lies
  about on the line between the halves. 94% of C's hold under 0.85 and 97%
  of G's over 1.15.
- O's hold up to 1.10, apart from some under 13 px tall, and Q's from 1.20
  (Pillow's; 1.22 in the system fonts).

Against the HOG alone, the reader now gets 77 of those letters more right,
among them DejaVu Sans Bold's O 16, 19 and 20 px tall (the HOG reads it as
Q), Segoe UI's C 13 and 14 px tall (G) and Arial Bold's M 26, 29, 36 and 39
px tall (N), and one more wrong, Arial's O 12 px tall (Q). The 27 they both get wrong the
HOG takes for a letter of no pair: an M for W, H, L or V, a C for L or E, an
O for D. The first measures went by the glyph's box, and one stray pixel
moved its middle enough to turn an N into an M or an O into a Q; now they go
by the middle of the ink's spread or of the hole.

wend4.png reads at its own size and enlarged 1.25 to 3 times, and its letters
read printed lighter. The daily check takes its screenshots at device pixel
ratio 1, and the Windows screenshots read at every size from 0.75 to 3 times.
Left as they are: made a pixel bolder and enlarged 1.25 or 1.5 times, the
Linux M reads as a W or an H, and shrunk to 3/4, its A reads as an O.
