# Where these fonts come from, and their terms

The code in this folder (the tools, the editor, the designer) is under the repository's
MIT License. The fonts are as follows.

## Original work

- **Mug Sans** (`src/mug-sans.json` and everything built from it) is an original design
  made for the PixelMug: proportional, kerned, 5 px capitals. It isn't derived from
  another font. MIT License, like the rest of the repository.
- **Mug Moji** and **Mug Moji 5** (`src/mug-moji*.json`) are original symbols, drawn by
  hand for the mug. MIT License.
- **Mug LCD 5x7** (`src/mug-lcd57.json`) is drawn after the 5 × 7 character set of the
  Hitachi HD44780 LCD controller (its A00 table), the look of classic character LCDs.
  The bitmaps were drawn for this project. MIT License.

## Derived from MicroPyxel's built-in font

- **`builtin.json` / `builtin.png`** record MicroPyxel's built-in 4 × 6 font exactly as
  it draws on a PixelMug S1. It was measured glyph by glyph on the mug by fontprobe, a
  probe app. MicroPyxel is part of the PixelMug firmware, made by Bubble (Jeejio), and
  the glyph shapes are theirs. This record is here so the tools can label specimen
  sheets and compare fonts with the one the mug has built in.
- **Mug OEM** (`src/mug-oem.json`) is that built-in font with two characters redrawn
  (`k` and `m`). Everything else is MicroPyxel's design. Our changes are under the MIT
  License; the original glyphs remain Bubble's.

## Third party

- **Fusion Pixel 10px** (`fusion-pixel-10.json` / `fusion-pixel-10.png`, and its glyphs
  inside `designer.html`) is by TakWolf. It's the sample font in the PixelMug SDK's
  font example, measured here as MicroPyxel draws it. These files are under the SIL
  Open Font License 1.1: see [`LICENSES/OFL-1.1-fusion-pixel.txt`](LICENSES/OFL-1.1-fusion-pixel.txt).
  Get the font itself from <https://github.com/TakWolf/fusion-pixel-font>.

## Not included: Bubble's Bot text fonts

The fonts the Bot's `talPrintText` draws with (SMALL, MEDIUM, LARGE) belong to Bubble
(Jeejio), so they aren't in this repository. `tools/bubble/` fetches and decodes them
from Bubble's own text service for your own use (see its README). Git here ignores
what it writes.
